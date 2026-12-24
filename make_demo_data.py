"""Fill the database with realistic DEMO claims, so the dashboard has something to show (portfolio screenshots).

Run:  python make_demo_data.py          -> adds 12 demo customers and about 120 claims over the last 60 days
      python make_demo_data.py --clear  -> removes the demo data again (everything with a 'DEMO-' policy number)

All names, clinics and amounts are made up. Real claims you submitted yourself are not touched.
"""
import json
import random
import sys
from datetime import datetime, timedelta

from shared import db
from shared.config import APPROVED, AUTO_APPROVED, PENDING_REVIEW, REJECTED
from shared.rules import evaluate

random.seed(7)
CUSTOMERS = ["Lim Wei Jie", "Tan Mei Ling", "Muhammad Hafiz", "Priya Raman", "Chen Jia Hui", "Daniel Koh",
             "Nur Aisyah", "Rajesh Kumar", "Goh Siew Lan", "Ahmad Firdaus", "Lee Jun Hao", "Joanne Teo"]
CLINICS = {"outpatient": ["Harbourfront Family Clinic", "Tampines Care Medical Centre", "Bukit Batok Polyclinic"],
           "dental": ["Jurong Dental Studio", "Orchard Smile Dental"],
           "hospitalisation": ["Sunrise General Hospital", "Novena Specialist Hospital"],
           "surgery": ["Novena Specialist Hospital", "Sunrise General Hospital"],
           "other": ["ActiveMove Physiotherapy", "Orchard Eye Centre"]}
TYPES = ["outpatient"] * 9 + ["dental"] * 3 + ["other"] * 3 + ["hospitalisation"] * 2 + ["surgery"]
AMOUNT = {"outpatient": (40, 260), "dental": (80, 450), "other": (90, 380), "hospitalisation": (900, 6500),
          "surgery": (1500, 9000)}
PROBLEMS = ["vitamin", "name", "none_rx"]


def clear():
    with db.connect() as conn:
        ids = [r[0] for r in conn.execute("SELECT claim_id FROM claims WHERE policy_number LIKE 'DEMO-%'")]
        for t in ("claim_items", "documents", "claim_events"):
            conn.executemany(f"DELETE FROM {t} WHERE claim_id=?", [(i,) for i in ids])
        conn.executemany("DELETE FROM claims WHERE claim_id=?", [(i,) for i in ids])
        conn.execute("DELETE FROM otp_codes WHERE user_id IN (SELECT user_id FROM users WHERE email LIKE '%@demo.example')")
        conn.execute("DELETE FROM users WHERE email LIKE '%@demo.example'")
    print(f"Removed {len(ids)} demo claims and the demo customers.")


def add():
    now = datetime.now()
    users = []
    with db.connect() as conn:
        for i, name in enumerate(CUSTOMERS):
            email = name.lower().replace(" ", ".") + "@demo.example"
            row = conn.execute("SELECT user_id FROM users WHERE email=?", (email,)).fetchone()
            if row:
                users.append((row[0], name, i))
                continue
            uid = conn.execute("INSERT INTO users (full_name, email, phone, created_at, verified_at) VALUES (?,?,?,?,?)",
                               (name, email, f"+6590{i:06d}", db.now(), db.now())).lastrowid
            users.append((uid, name, i))
    n = 0
    for day in range(60, -1, -1):
        for _ in range(random.choice([0, 1, 1, 2, 2, 3, 4])):
            uid, name, i = random.choice(users)
            ctype = random.choice(TYPES)
            lo, hi = AMOUNT[ctype]
            amount = round(random.uniform(lo, hi), 2)
            created = (now - timedelta(days=day, hours=random.randint(0, 9), minutes=random.randint(0, 59))).replace(microsecond=0)
            visit = (created - timedelta(days=random.randint(0, 3))).date().isoformat()
            stay = ctype in ("hospitalisation", "surgery")
            discharge = ((created - timedelta(days=random.randint(0, 1))).date().isoformat() if stay else None)
            if stay:
                visit = (created - timedelta(days=random.randint(3, 6))).date().isoformat()
            items = [{"description": "Consultation / treatment", "category": "consultation", "amount": amount}]
            docs = [{"file_name": "invoice.pdf", "doc_type": "invoice", "patient_name": name, "document_date": visit,
                     "medicines": []}]
            problem = random.random() < 0.18 and random.choice(PROBLEMS)
            if problem == "vitamin":
                items = [{"description": "Consultation", "category": "consultation", "amount": round(amount - 30, 2)},
                         {"description": "Vitamin C 1000mg x 30", "category": "medication", "amount": 30.0}]
                docs.append({"file_name": "prescription.png", "doc_type": "prescription", "patient_name": name,
                             "document_date": visit, "medicines": ["Amoxicillin 500mg"]})
            elif problem == "name":
                docs.append({"file_name": "report.png", "doc_type": "lab_result", "patient_name": name + "h",
                             "document_date": visit, "medicines": []})
            elif problem == "none_rx":
                items = [{"description": "Consultation", "category": "consultation", "amount": round(amount - 25, 2)},
                         {"description": "Ibuprofen 400mg x 20", "category": "medication", "amount": 25.0}]
            form = {"patient_name": name, "policy_number": f"DEMO-{1000 + i}", "claim_type": ctype,
                    "hospital_or_clinic": random.choice(CLINICS[ctype]), "admission_date": visit,
                    "discharge_date": discharge, "diagnosis": "Demo case", "currency": "SGD", "total_amount": amount}
            cid = db.create_claim(form, items, amount, f"Demo claim for {name}.", docs, user_id=uid)
            claim = db.get_claim(cid)
            flags = evaluate(claim)
            if not flags:
                status, actor, when = AUTO_APPROVED, "rules_engine", created + timedelta(seconds=random.randint(4, 30))
            else:
                age_days = (now - created).days
                if age_days <= 8 and random.random() < 0.75:      # most recent ones are still waiting
                    status, actor, when = PENDING_REVIEW, "rules_engine", created + timedelta(seconds=10)
                else:
                    status = REJECTED if random.random() < 0.2 else APPROVED
                    actor, when = "Claim Officer", created + timedelta(hours=random.randint(3, 70))
            with db.connect() as conn:
                conn.execute("UPDATE claims SET created_at=?, status=?, flags=?, decided_by=?, decided_at=? "
                             "WHERE claim_id=?", (created.isoformat(), status, json.dumps(flags), actor,
                                                  when.isoformat(timespec="seconds"), cid))
                conn.execute("UPDATE claim_events SET at=? WHERE claim_id=?", (created.isoformat(), cid))
            n += 1
    print(f"Added {n} demo claims for {len(users)} demo customers (policy numbers start with DEMO-).")


if __name__ == "__main__":
    clear() if "--clear" in sys.argv else add()
