# AI Claim System (4 small apps, one shared database)

```
 Customer ──► [1] customer_app.py  ──► log in with a one-time code (OTP) by e-mail or SMS
                    │                  AI (Gemini) reads photos/PDFs, fills the claim form
                    │  customer checks & submits
                    ▼
           data/claims.db (SQLite)  +  data/documents/ (original files)
                    ▲  │
                    │  ▼
              [2] rules_engine.py  ── all checks pass ──► AUTO_APPROVED
                    │
                    └─ any check fails ──► PENDING_REVIEW
                                              │
 Claim officer ──► [3] officer_app.py ◄───────┘  sees reasons + original documents → APPROVED / REJECTED
 Manager ───────► [4] dashboard_app.py           volumes, auto-approval rate, top review reasons
```

The apps never call each other directly: they only share the database and the document folder.
That is what keeps them separate but connected.

| App | File | What it does |
|---|---|---|
| 1. Customer portal | `customer_app.py` (port 8501) | Sign up / log in with OTP, upload documents, AI pre-fills the form, customer edits/confirms, submit, "My claims" |
| 2. Rules engine | `rules_engine.py` (no web page) | Every 5 s: checks new claims, auto-approves or sends to an officer with reasons |
| 3. Officer workbench | `officer_app.py` (port 8502) | Queue of flagged claims, reasons, who submitted, original documents, approve/reject, history |
| 4. Dashboard | `dashboard_app.py` (port 8503) | KPIs and charts, registered customers, CSV export (can also feed Power BI) |
| Shared code | `shared/` | `models.py` AI output schema, `ai_extract.py` Gemini call (retry + backup models), `auth.py` accounts + OTP, `notify.py` sends codes, `db.py` database, `storage.py` files, `rules.py` checks, `ui.py` colours, `config.py` settings |

## Customer login (one-time password)
```
Create account: name + e-mail + mobile + consent ─► 6-digit code ─► verify ─► account active, logged in
Log in:         e-mail or mobile ─► 6-digit code (e-mail or SMS) ─► verify ─► logged in, sees only own claims
```
- The code is never stored: only a salted SHA-256 hash (`otp_codes.code_hash`).
- A code expires after 5 minutes, allows 5 wrong tries, and a new code can be asked for every 30 seconds
  (all in `shared/config.py`). Asking for a new code cancels the old one.
- **Demo mode (default):** no e-mail/SMS account is needed; the code is shown on the page and printed in the terminal.
- **Real e-mail:** `export OTP_DELIVERY=email SMTP_HOST=smtp.gmail.com SMTP_PORT=587 SMTP_USER=you@gmail.com SMTP_PASSWORD=<app password>`.
  Real SMS needs a paid provider (e.g. Twilio); in this prototype SMS always uses demo mode.

## Where the data is stored
| What | Where | Format |
|---|---|---|
| Customer accounts | `data/claims.db` → table `users` | one row per customer (name, e-mail, phone, verified, last login) |
| One-time codes | `data/claims.db` → table `otp_codes` | hash only, expiry, tries, used |
| Claims (form data, as a table) | `data/claims.db` → tables `claims`, `claim_items` | one row per claim; one row per invoice line |
| Claim history | `data/claims.db` → table `claim_events` | who changed the status, when, note |
| Documents (photos, PDFs) | `data/documents/claim_<id>/` | original file + PNG preview; the path is in table `documents` |

```
users 1──* claims 1──* claim_items
                  1──* documents   (file_path → data/documents/claim_<id>/...)
                  1──* claim_events
users 1──* otp_codes
```
- See the tables: `python export_tables.py` → one CSV per table in `exports/` (open in Excel / Power BI), or open
  `data/claims.db` with the free app **DB Browser for SQLite**.
- In production: the database would be PostgreSQL (or Azure SQL), the documents an object store such as
  Amazon S3 / Azure Blob, encrypted, with access logs and a retention policy (PDPA).

## Auto-approval rules (`shared/rules.py`)
A claim is auto-approved only if ALL pass: required fields present, an invoice is attached, same patient name on
every document, document dates inside the treatment period, customer did not change the AI-read total, invoice
lines add up, every medicine charged is on a prescription, amount <= SGD 500 (`config.py`), not a duplicate.

## Run on Mac (first time)
```bash
cd ~/Downloads/claim_system
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"
bash run_all.sh
```
Then open http://localhost:8501 (customer), :8502 (officer), :8503 (dashboard).

## Test it
1. Customer portal: **Create account** (any name, e-mail, mobile) → type the demo code shown on the page.
2. Upload all files in `sample_docs/case_A_Lim_Wei_Jie` -> Read -> check -> Submit.
   After ~5 s it becomes AUTO_APPROVED (small outpatient claim, everything matches).
3. Upload `sample_docs/case_B_Nguyen_Van_An` -> Submit. It goes to the officer because: the X-ray says
   "Nguyen Van Anh", the vitamin C on the bill is not prescribed, and the amount is above SGD 500.
4. Officer app: open the claim, look at the reasons and the original documents, approve or reject.
5. Dashboard: see the numbers update. More test cases: `python make_test_cases_20.py` (20 cases + answer key).
6. Fill the dashboard for screenshots: `python make_demo_data.py` adds about 110 demo claims over the last 60 days
   (policy numbers start with `DEMO-`); `python make_demo_data.py --clear` removes them again.

All sample data is fake. Real claims contain personal medical data: never use real documents in this demo.

## Online demo (Streamlit Community Cloud)
Streamlit Cloud runs one app, so `streamlit_app.py` puts the three pages in one app with a top menu
(Submit a claim / Claim officer / Dashboard) and runs the rules engine inside the app after every page load.
On a fresh server it fills the database with the demo claims from `make_demo_data.py`.

1. Upload the project to a GitHub repository (without `.venv/`, `data/` and `exports/`).
2. share.streamlit.io → **Create app** → choose the repository, branch `main`, main file `streamlit_app.py`,
   Python 3.12 → **Advanced settings → Secrets**:
   ```toml
   GEMINI_API_KEY = "your-key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   AI_DAILY_LIMIT = "30"      # AI reads per day for the whole app
   AI_SESSION_LIMIT = "5"     # AI reads per visitor
   ```
3. Deploy. The key stays in Streamlit's secret store, never in the code.

Notes: the cloud database is temporary (it resets when the app restarts or sleeps); OTP codes are shown on screen
(demo mode); visitors should only upload the sample documents.
