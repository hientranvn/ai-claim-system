"""Create 20 fake claim cases (photos + PDFs) to test the claim system. All people, clinics and numbers are made up.

Run:  python make_test_cases_20.py      -> folder sample_docs_20/ with one sub-folder per case + ANSWER_KEY.md
Each case is designed to test one or more rules in shared/rules.py (see ANSWER_KEY.md for the expected result).
"""
from pathlib import Path

import pymupdf

OUT = Path(__file__).parent / "sample_docs_20"


# ---------------------------------------------------------------- drawing helpers
def page(title, lines, clinic):
    doc = pymupdf.open()
    p = doc.new_page(width=420, height=595)
    p.draw_rect(pymupdf.Rect(0, 0, 420, 70), color=None, fill=(0.93, 0.95, 1))
    p.insert_text((30, 32), clinic, fontsize=13, fontname="helv")
    p.insert_text((30, 54), title, fontsize=11, fontname="helv")
    p.draw_line((30, 66), (390, 66))
    y = 95
    for line in lines:
        p.insert_text((30, y), line, fontsize=9.5, fontname="cour")
        y += 15
    return doc


def save(doc, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".pdf":
        doc.save(str(path))
    else:  # a "photo" of the paper document
        doc[0].get_pixmap(dpi=130).save(str(path))


TRUTH = {}   # what a perfect AI should read from each case (used only for self-testing the rules)


def _doc(case, folder, file_name, doc_type, name=None, date=None, medicines=None):
    TRUTH.setdefault(folder.name, {"case": case, "docs": [], "total": None})["docs"].append(
        dict(file_name=file_name, doc_type=doc_type, patient_name=name or case["patient"],
             document_date=date or case["admit"], medicines=medicines or []))


def money(x):
    return f"SGD {x:>9,.2f}"


def invoice(case, folder, total_override=None, photo=True, show_policy=True, date=None, title="TAX INVOICE"):
    lines = [f"Patient: {case['patient']}"]
    if show_policy:
        lines.append(f"Policy no.: {case['policy']}")
    if case.get("discharge"):
        lines.append(f"Admitted: {case['admit']}   Discharged: {case['discharge']}")
    else:
        lines.append(f"Date: {date or case['admit']}")
    lines.append("")
    for desc, amt in case["items"]:
        lines.append(f"{desc:<34}{money(amt)}")
    total = total_override if total_override is not None else sum(a for _, a in case["items"])
    lines += ["", f"{'TOTAL':<34}{money(total)}", "", "Paid by: NETS    Thank you!"]
    name = "invoice_photo.png" if photo else "invoice.pdf"
    save(page(title, lines, case["clinic"]), folder / name)
    TRUTH.setdefault(folder.name, {"case": case, "docs": [], "total": total})["docs"].append(
        dict(file_name=name, doc_type="invoice", patient_name=case["patient"],
             document_date=case.get("discharge") or date or case["admit"], medicines=[]))
    TRUTH[folder.name]["total"] = total


def prescription(case, folder, name=None, date=None, medicines=None):
    meds = medicines if medicines is not None else case["rx"]
    lines = [f"Patient: {name or case['patient']}", f"Date: {date or case['admit']}",
             f"Diagnosis: {case['diagnosis']}", "", "Rx:"]
    lines += [f" {i}. {m}" for i, m in enumerate(meds, 1)]
    lines += ["", case["doctor"]]
    save(page("PRESCRIPTION", lines, case["clinic"]), folder / "prescription_photo.png")
    _doc(case, folder, "prescription_photo.png", "prescription", name, date, [m.split(",")[0] for m in meds])


def mc(case, folder, date=None, name=None):
    d = date or case["admit"]
    lines = [f"This is to certify that {name or case['patient']}", f"was seen on {d} for {case['diagnosis'].lower()}",
             f"and is unfit for work for 1 day from {d}.", "", case["doctor"]]
    save(page("MEDICAL CERTIFICATE", lines, case["clinic"]), folder / "medical_certificate.pdf")
    _doc(case, folder, "medical_certificate.pdf", "medical_certificate", name, d)


def discharge(case, folder, name=None):
    lines = [f"Patient: {name or case['patient']}", f"Admission: {case['admit']}", f"Discharge: {case['discharge']}",
             f"Diagnosis: {case['diagnosis']}", "Treatment: completed, patient recovered well.",
             "Follow-up: clinic review in 1-2 weeks.", "", case["doctor"]]
    save(page("DISCHARGE SUMMARY", lines, case["clinic"]), folder / "discharge_summary.pdf")
    _doc(case, folder, "discharge_summary.pdf", "discharge_summary", name, case["discharge"])


def report(case, folder, kind, findings, name=None, date=None):
    lines = [f"Patient: {name or case['patient']}", f"Exam date: {date or case['admit']}", f"Exam: {kind}", ""]
    lines += findings + ["", "Reported by: Dr. Lee Hui Min (Radiology)"]
    fname = "xray_report_photo.png" if "ray" in kind.lower() else "lab_result.pdf"
    save(page("RADIOLOGY / LAB REPORT", lines, case["clinic"]), folder / fname)
    _doc(case, folder, fname, "xray_report" if "ray" in kind.lower() else "lab_result", name, date)


# ---------------------------------------------------------------- the 20 cases
CLINICS = {
    "hf": "HARBOURFRONT FAMILY CLINIC", "tp": "TAMPINES CARE MEDICAL CENTRE", "jd": "JURONG DENTAL STUDIO",
    "sr": "SUNRISE GENERAL HOSPITAL", "nv": "NOVENA SPECIALIST HOSPITAL", "bb": "BUKIT BATOK POLYCLINIC",
    "eye": "ORCHARD EYE CENTRE", "phy": "ACTIVEMOVE PHYSIOTHERAPY",
}
DR = "Dr. Sarah Ong (MCR 12345A)"
key = []


def case(no, slug, patient, policy, clinic, admit, diagnosis, items, rx, expect, why, discharge_d=None,
         doctor=DR):
    c = dict(patient=patient, policy=policy, clinic=CLINICS[clinic], admit=admit, discharge=discharge_d,
             diagnosis=diagnosis, items=items, rx=rx, doctor=doctor)
    folder = OUT / f"case_{no:02d}_{slug}"
    key.append((no, folder.name, patient, sum(a for _, a in items), expect, why))
    return c, folder


# ---- Should be AUTO_APPROVED (everything matches, amount <= SGD 500)
c, f = case(1, "flu_outpatient", "Lim Wei Jie", "LH-2027-0010001", "hf", "2026-12-02", "Influenza",
            [("Consultation fee", 55.00), ("Oseltamivir 75mg x 10", 62.00), ("Paracetamol 500mg x 20", 8.50)],
            ["Oseltamivir 75mg, 1 cap twice daily, 5 days", "Paracetamol 500mg, 1-2 tabs when needed"],
            "AUTO_APPROVED", "Clean outpatient claim")
invoice(c, f); prescription(c, f); mc(c, f)

c, f = case(2, "dental_scaling", "Tan Mei Ling", "LH-2027-0010002", "jd", "2026-12-03", "Gingivitis",
            [("Dental consultation", 40.00), ("Scaling and polishing", 120.00)], [],
            "AUTO_APPROVED", "Dental, no medicines, so no prescription needed")
invoice(c, f, photo=False)

c, f = case(3, "physio_back_pain", "Muhammad Hafiz", "LH-2027-0010003", "phy", "2026-12-04", "Lower back strain",
            [("Physiotherapy session (60 min)", 110.00), ("Hot pack therapy", 25.00)], [],
            "AUTO_APPROVED", "Physiotherapy, no medicines")
invoice(c, f)

c, f = case(4, "eye_conjunctivitis", "Priya Raman", "LH-2027-0010004", "eye", "2026-12-05", "Bacterial conjunctivitis",
            [("Specialist consultation", 150.00), ("Tobramycin eye drops 5ml x 1", 28.00)],
            ["Tobramycin eye drops 5ml, 1 drop 4x daily, 7 days"], "AUTO_APPROVED", "Clean claim, 2 documents")
invoice(c, f); prescription(c, f)

c, f = case(5, "gastritis_lab", "Chen Jia Hui", "LH-2027-0010005", "tp", "2026-12-06", "Acute gastritis",
            [("Consultation fee", 50.00), ("Full blood count", 45.00), ("Omeprazole 20mg x 14", 32.00)],
            ["Omeprazole 20mg, 1 cap daily before breakfast, 14 days"], "AUTO_APPROVED",
            "Clean claim with a lab result")
invoice(c, f); prescription(c, f); report(c, f, "Full blood count", ["Haemoglobin 13.8 g/dL (normal)",
                                                                       "White cells 7.2 x10^9/L (normal)"])

c, f = case(6, "sprained_ankle_xray", "Daniel Koh", "LH-2027-0010006", "bb", "2026-12-07", "Ankle sprain",
            [("Consultation fee", 35.00), ("Ankle X-ray", 85.00), ("Ibuprofen 400mg x 20", 9.00)],
            ["Ibuprofen 400mg, 1 tab 3x daily after food, 5 days"], "AUTO_APPROVED", "Clean claim with an X-ray")
invoice(c, f); prescription(c, f)
report(c, f, "X-ray right ankle, 2 views", ["No fracture seen.", "Soft tissue swelling, lateral side."])

c, f = case(7, "skin_rash", "Nur Aisyah", "LH-2027-0010007", "hf", "2026-12-08", "Contact dermatitis",
            [("Consultation fee", 55.00), ("Hydrocortisone cream 1% 15g x 1", 14.50),
             ("Cetirizine 10mg x 10", 7.50)],
            ["Hydrocortisone cream 1% 15g, apply twice daily", "Cetirizine 10mg, 1 tab at night"],
            "AUTO_APPROVED", "Clean claim, invoice as PDF")
invoice(c, f, photo=False); prescription(c, f)

c, f = case(8, "follow_up_review", "Rajesh Kumar", "LH-2027-0010008", "tp", "2026-12-09", "Hypertension review",
            [("Follow-up consultation", 45.00), ("Amlodipine 5mg x 30", 18.00)],
            ["Amlodipine 5mg, 1 tab daily, 30 days"], "AUTO_APPROVED", "Clean chronic-disease review")
invoice(c, f); prescription(c, f)

# ---- Should go to PENDING_REVIEW: one problem each
c, f = case(9, "name_mismatch", "Nguyen Van An", "LH-2027-0010009", "hf", "2026-12-10", "Acute bronchitis",
            [("Consultation fee", 55.00), ("Azithromycin 250mg x 6", 38.00)],
            ["Azithromycin 250mg, 2 tabs day 1 then 1 tab daily"], "PENDING_REVIEW",
            "Prescription says 'Nguyen Van Anh' (name differs from the invoice)")
invoice(c, f); prescription(c, f, name="Nguyen Van Anh")

c, f = case(10, "vitamin_not_prescribed", "Goh Siew Lan", "LH-2027-0010010", "tp", "2026-12-11", "Upper respiratory tract infection",
            [("Consultation fee", 50.00), ("Amoxicillin 500mg x 21", 45.50), ("Vitamin C 1000mg x 30", 26.00)],
            ["Amoxicillin 500mg, 1 cap 3x daily, 7 days"], "PENDING_REVIEW",
            "Vitamin C is on the invoice but not on the prescription")
invoice(c, f); prescription(c, f)

c, f = case(11, "medicine_no_prescription", "Ahmad Firdaus", "LH-2027-0010011", "bb", "2026-12-12", "Migraine",
            [("Consultation fee", 35.00), ("Sumatriptan 50mg x 6", 48.00)], [], "PENDING_REVIEW",
            "Medicine charged but no prescription uploaded")
invoice(c, f); mc(c, f)

c, f = case(12, "hospital_stay_over_limit", "Lee Jun Hao", "LH-2027-0010012", "sr", "2026-12-01", "Dengue fever",
            [("Ward (3 nights)", 1050.00), ("Blood tests (daily)", 360.00), ("IV fluids", 220.00),
             ("Paracetamol 500mg x 30", 12.00)],
            ["Paracetamol 500mg, 1-2 tabs every 6 hours when needed"], "PENDING_REVIEW",
            "Amount SGD 1,642 is above the SGD 500 auto-approval limit (all documents are correct)",
            discharge_d="2026-12-04", doctor="Dr. Tan Wei Ming (MCR 23456B)")
invoice(c, f, photo=False, title="FINAL BILL"); prescription(c, f); discharge(c, f)

c, f = case(13, "missing_policy_number", "Siti Rahmah", "LH-2027-0010013", "hf", "2026-12-13", "Sore throat",
            [("Consultation fee", 55.00), ("Lozenges x 24", 9.80)], ["Lozenges, 1 every 3 hours when needed"],
            "PENDING_REVIEW", "No policy number on any document (customer can type it in; leave it empty to test)")
invoice(c, f, show_policy=False); prescription(c, f)

c, f = case(14, "no_invoice", "Wong Kai Xiang", "LH-2027-0010014", "tp", "2026-12-14", "Gastroenteritis",
            [("Oral rehydration salts x 10", 0.0)], ["Oral rehydration salts, 1 sachet after each loose stool"],
            "PENDING_REVIEW", "Only prescription + medical certificate, no invoice")
prescription(c, f); mc(c, f)

c, f = case(15, "old_document_date", "Lim Hui Min", "LH-2027-0010015", "hf", "2026-12-15", "Allergic rhinitis",
            [("Consultation fee", 55.00), ("Loratadine 10mg x 30", 16.00)], ["Loratadine 10mg, 1 tab daily"],
            "PENDING_REVIEW", "Prescription dated 2026-09-20, outside the treatment period")
invoice(c, f); prescription(c, f, date="2026-09-20")

c, f = case(16, "invoice_does_not_add_up", "Kelvin Ng", "LH-2027-0010016", "bb", "2026-12-16", "Eczema",
            [("Consultation fee", 35.00), ("Emollient cream 100g x 1", 22.00)], ["Emollient cream 100g, apply twice daily"],
            "PENDING_REVIEW", "Invoice lines add up to SGD 57.00 but the printed TOTAL is SGD 97.00")
invoice(c, f, total_override=97.00); prescription(c, f)

c, f = case(17, "discharge_before_admission", "Farah Binte Ali", "LH-2027-0010017", "nv", "2026-12-10",
            "Day surgery - carpal tunnel release", [("Day surgery package", 420.00), ("Dressing set", 30.00)], [],
            "PENDING_REVIEW", "Bill says discharged 2026-12-08, before admission on 2026-12-10",
            discharge_d="2026-12-08", doctor="Dr. Marcus Lim (MCR 34567C)")
invoice(c, f, photo=False, title="FINAL BILL")

c, f = case(18, "change_the_total", "Joanne Teo", "LH-2027-0010018", "eye", "2026-12-17", "Dry eye",
            [("Specialist consultation", 150.00), ("Artificial tears 10ml x 2", 24.00)],
            ["Artificial tears 10ml, 1 drop 4x daily"], "PENDING_REVIEW",
            "Clean documents. TEST: in the form, change the total from 174.00 to 274.00 before submitting")
invoice(c, f); prescription(c, f)

# ---- Several problems at once
c, f = case(19, "many_problems", "Pham Thi Lan", "LH-2027-0010019", "sr", "2026-12-05", "Pneumonia",
            [("Ward (4 nights)", 1400.00), ("Chest X-ray", 180.00), ("Ceftriaxone 1g injection x 8", 410.00),
             ("Collagen supplement x 30", 95.00)],
            ["Ceftriaxone 1g injection, twice daily, 4 days"], "PENDING_REVIEW",
            "Name 'Pham Thi Lang' on the X-ray + collagen not prescribed + amount above limit",
            discharge_d="2026-12-09", doctor="Dr. Tan Wei Ming (MCR 23456B)")
invoice(c, f, photo=False, title="FINAL BILL"); prescription(c, f); discharge(c, f)
report(c, f, "Chest X-ray, PA view", ["Consolidation in the left lower lobe.", "Impression: pneumonia."],
       name="Pham Thi Lang")

# ---- Duplicate of case 01 (submit case 01 FIRST)
c, f = case(20, "duplicate_of_case_01", "Lim Wei Jie", "LH-2027-0010001", "hf", "2026-12-02", "Influenza",
            [("Consultation fee", 55.00), ("Oseltamivir 75mg x 10", 62.00), ("Paracetamol 500mg x 20", 8.50)],
            ["Oseltamivir 75mg, 1 cap twice daily, 5 days", "Paracetamol 500mg, 1-2 tabs when needed"],
            "PENDING_REVIEW", "Same policy, date and amount as case 01 -> possible duplicate (submit case 01 first)")
invoice(c, f, photo=False); prescription(c, f)

# ---------------------------------------------------------------- answer key
rows = ["# Answer key - 20 test claims (all data is fake)", "",
        "Submit the cases in number order (case 20 is a duplicate of case 01).", "",
        "| # | Folder | Patient | Expected result | What it tests |", "|---|---|---|---|---|"]
for no, folder, patient, _amt, expect, why in key:
    rows.append(f"| {no:02d} | {folder} | {patient} | {expect} | {why} |")
rows += ["", "Expected totals: 8 AUTO_APPROVED (cases 01-08), 12 PENDING_REVIEW (cases 09-20).",
         "AI reading can vary a little: if a result differs, open the claim in the officer app and compare the",
         "AI-read values with the documents - that is part of the test."]
OUT.mkdir(exist_ok=True)
(OUT / "ANSWER_KEY.md").write_text("\n".join(rows), encoding="utf-8")
print(f"Created {len(key)} cases in {OUT}")
