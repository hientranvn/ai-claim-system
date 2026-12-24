"""SQLite database: the shared 'meeting point' between the separate apps."""
import json
import sqlite3
from datetime import datetime
from typing import List, Optional

from shared.config import DB_PATH, SUBMITTED

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name      TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,   -- stored in lower case
    phone          TEXT NOT NULL UNIQUE,   -- stored as +<country code><number>
    created_at     TEXT NOT NULL,
    verified_at    TEXT,                   -- first successful OTP
    last_login_at  TEXT
);
CREATE TABLE IF NOT EXISTS otp_codes (
    otp_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    channel      TEXT NOT NULL,            -- 'email' or 'sms'
    destination  TEXT NOT NULL,
    code_hash    TEXT NOT NULL,            -- the code itself is never stored
    salt         TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    expires_at   TEXT NOT NULL,
    attempts     INTEGER NOT NULL DEFAULT 0,
    used_at      TEXT
);
CREATE TABLE IF NOT EXISTS ai_usage (
    usage_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    at         TEXT NOT NULL,
    day        TEXT NOT NULL,          -- YYYY-MM-DD, for the daily limit
    user_id    INTEGER,
    files      INTEGER,
    model      TEXT,
    ok         INTEGER                 -- 1 = AI read the documents, 0 = failed
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at       TEXT NOT NULL,
    patient_name     TEXT,
    policy_number    TEXT,
    claim_type       TEXT,
    hospital         TEXT,
    admission_date   TEXT,
    discharge_date   TEXT,
    diagnosis        TEXT,
    total_amount     REAL,      -- amount the customer submitted
    ai_total_amount  REAL,      -- amount the AI read from the documents
    currency         TEXT,
    ai_summary       TEXT,
    ai_documents     TEXT,      -- JSON: what the AI found in each document
    status           TEXT NOT NULL,
    flags            TEXT,      -- JSON list of reasons from the rules engine
    decided_by       TEXT,      -- 'rules_engine' or the officer's name
    decision_note    TEXT,
    decided_at       TEXT
);
CREATE TABLE IF NOT EXISTS claim_items (
    item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id     INTEGER NOT NULL REFERENCES claims(claim_id),
    description  TEXT,
    category     TEXT,
    amount       REAL
);
CREATE TABLE IF NOT EXISTS documents (
    document_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id      INTEGER NOT NULL REFERENCES claims(claim_id),
    file_name     TEXT,
    doc_type      TEXT,
    file_path     TEXT,     -- original file
    preview_path  TEXT,     -- PNG preview for the officer
    uploaded_at   TEXT
);
CREATE TABLE IF NOT EXISTS claim_events (
    event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id   INTEGER NOT NULL REFERENCES claims(claim_id),
    at         TEXT NOT NULL,
    actor      TEXT,
    status     TEXT,
    note       TEXT
);
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    # upgrade older databases: link every claim to the customer account that submitted it
    if "user_id" not in {r["name"] for r in conn.execute("PRAGMA table_info(claims)")}:
        conn.execute("ALTER TABLE claims ADD COLUMN user_id INTEGER REFERENCES users(user_id)")
    return conn


def log_event(conn, claim_id: int, actor: str, status: str, note: str = "") -> None:
    conn.execute("INSERT INTO claim_events (claim_id, at, actor, status, note) VALUES (?,?,?,?,?)",
                 (claim_id, now(), actor, status, note))


def create_claim(form: dict, items: List[dict], ai_total: Optional[float], ai_summary: str,
                 ai_documents: List[dict], user_id: Optional[int] = None) -> int:
    """Insert a submitted claim and its items. Returns the new claim_id."""
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO claims (created_at, patient_name, policy_number, claim_type, hospital, admission_date,
               discharge_date, diagnosis, total_amount, ai_total_amount, currency, ai_summary, ai_documents, status,
               user_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (now(), form.get("patient_name"), form.get("policy_number"), form.get("claim_type"),
             form.get("hospital_or_clinic"), form.get("admission_date"), form.get("discharge_date"),
             form.get("diagnosis"), form.get("total_amount"), ai_total, form.get("currency"), ai_summary,
             json.dumps(ai_documents), SUBMITTED, user_id))
        claim_id = cur.lastrowid
        conn.executemany("INSERT INTO claim_items (claim_id, description, category, amount) VALUES (?,?,?,?)",
                         [(claim_id, i.get("description"), i.get("category"), i.get("amount")) for i in items])
        log_event(conn, claim_id, "customer", SUBMITTED, "Claim submitted")
    return claim_id


def add_document(claim_id: int, file_name: str, doc_type: str, file_path: str, preview_path: str) -> None:
    with connect() as conn:
        conn.execute("""INSERT INTO documents (claim_id, file_name, doc_type, file_path, preview_path, uploaded_at)
                        VALUES (?,?,?,?,?,?)""", (claim_id, file_name, doc_type, file_path, preview_path, now()))


def set_status(claim_id: int, status: str, actor: str, flags: Optional[List[str]] = None, note: str = "") -> None:
    with connect() as conn:
        if flags is not None:
            conn.execute("UPDATE claims SET flags=? WHERE claim_id=?", (json.dumps(flags), claim_id))
        conn.execute("UPDATE claims SET status=?, decided_by=?, decision_note=?, decided_at=? WHERE claim_id=?",
                     (status, actor, note, now(), claim_id))
        log_event(conn, claim_id, actor, status, note)


def get_claims(statuses: Optional[List[str]] = None) -> List[dict]:
    with connect() as conn:
        if statuses:
            q = "SELECT * FROM claims WHERE status IN (%s) ORDER BY claim_id DESC" % ",".join("?" * len(statuses))
            rows = conn.execute(q, statuses).fetchall()
        else:
            rows = conn.execute("SELECT * FROM claims ORDER BY claim_id DESC").fetchall()
    return [dict(r) for r in rows]


def get_claims_for_user(user_id: int) -> List[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM claims WHERE user_id=? ORDER BY claim_id DESC", (user_id,)).fetchall()
    return [dict(r) for r in rows]


def get_claim(claim_id: int) -> Optional[dict]:
    with connect() as conn:
        row = conn.execute("""SELECT c.*, u.full_name AS customer_name, u.email AS customer_email,
                              u.phone AS customer_phone
                              FROM claims c LEFT JOIN users u ON u.user_id = c.user_id
                              WHERE c.claim_id=?""", (claim_id,)).fetchone()
        if not row:
            return None
        claim = dict(row)
        claim["items"] = [dict(r) for r in conn.execute("SELECT * FROM claim_items WHERE claim_id=?", (claim_id,))]
        claim["documents"] = [dict(r) for r in conn.execute("SELECT * FROM documents WHERE claim_id=?", (claim_id,))]
        claim["events"] = [dict(r) for r in conn.execute(
            "SELECT * FROM claim_events WHERE claim_id=? ORDER BY event_id", (claim_id,))]
    return claim


def find_duplicates(claim: dict) -> List[int]:
    """EARLIER claims (not rejected) with the same policy, admission date and amount."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT claim_id FROM claims WHERE claim_id<? AND status<>'REJECTED' AND policy_number=?
               AND admission_date=? AND ABS(total_amount - ?) < 0.01""",
            (claim["claim_id"], claim["policy_number"], claim["admission_date"], claim["total_amount"] or 0)).fetchall()
    return [r["claim_id"] for r in rows]


# ---------------------------------------------------------------- customer accounts
def count_users() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def get_claims_for_dashboard() -> List[dict]:
    """All claims with the customer's name (for the management dashboard)."""
    with connect() as conn:
        rows = conn.execute("""SELECT c.*, u.full_name AS customer_name
                               FROM claims c LEFT JOIN users u ON u.user_id = c.user_id
                               ORDER BY c.claim_id""").fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- AI usage (daily limit)
def ai_calls_today() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM ai_usage WHERE day=?", (now()[:10],)).fetchone()[0]


def log_ai_call(user_id: Optional[int], files: int, model: Optional[str], ok: bool) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO ai_usage (at, day, user_id, files, model, ok) VALUES (?,?,?,?,?,?)",
                     (now(), now()[:10], user_id, files, model, int(ok)))


def count_claims() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
