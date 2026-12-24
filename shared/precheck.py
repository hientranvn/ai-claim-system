"""Check a claim BEFORE it is submitted, and explain any problem to the customer in plain words.

Uses exactly the same rules as the rules engine (shared/rules.py), so what the customer sees here is what the
rules engine will decide. Each problem comes with a suggestion and the wizard step where it can be fixed.
"""
import json
from typing import List

from shared.config import AUTO_APPROVE_MAX_AMOUNT
from shared.rules import evaluate

# Documents we ask for, per claim type: (doc_type, label, required)
REQUIRED_DOCS = {
    "outpatient": [("invoice", "Invoice or receipt", True),
                   ("prescription", "Prescription (if medicine was charged)", False),
                   ("medical_certificate", "Medical certificate", False)],
    "hospitalisation": [("invoice", "Final hospital bill", True),
                        ("discharge_summary", "Discharge summary", True),
                        ("prescription", "Prescription (if medicine was charged)", False)],
    "surgery": [("invoice", "Final bill", True),
                ("discharge_summary", "Discharge or operation summary", True)],
    "dental": [("invoice", "Dental invoice or receipt", True)],
    "other": [("invoice", "Invoice or receipt", True)],
}

STEP_DOCS, STEP_DETAILS = 2, 3   # wizard steps where problems can be fixed

# (key words in the rule message, level, title for the customer, what to do, step to fix it)
ADVICE = [
    ("Patient name", "warn", "The patient name is not the same on every document",
     "If the clinic only misspelt the name, you can still submit and an officer will check it. "
     "Otherwise, go back and upload the right document.", STEP_DOCS),
    ("not on the prescription", "warn", "A medicine on the bill is not on the prescription",
     "Upload the prescription that includes it, or remove that line from the charges.", STEP_DOCS),
    ("no prescription uploaded", "warn", "Medicine was charged but no prescription was uploaded",
     "Go back and upload the prescription.", STEP_DOCS),
    ("No invoice", "error", "No invoice or receipt was found",
     "An invoice is needed for every claim. Go back and upload it.", STEP_DOCS),
    ("Missing", "error", "Some required information is missing",
     "Go back and fill in the missing field.", STEP_DETAILS),
    ("outside the treatment period", "warn", "A document is dated outside the treatment period",
     "Check the visit / admission dates, or upload the document from this visit.", STEP_DETAILS),
    ("Discharge date is before", "error", "The discharge date is before the admission date",
     "Go back and correct the dates.", STEP_DETAILS),
    ("Customer edited the total", "warn", "You changed the total that we read from the invoice",
     "That is fine if the invoice was read wrongly, but an officer will compare it with the invoice.", STEP_DETAILS),
    ("add up to", "warn", "The charges do not add up to the total",
     "Check the charge lines and the total amount.", STEP_DETAILS),
    ("duplicate", "error", "This looks like a claim you already submitted",
     "Check 'My claims' before submitting it again.", None),
    ("auto-approval limit", "info", f"Claims above SGD {AUTO_APPROVE_MAX_AMOUNT:,.0f} are always checked by an officer",
     "Nothing to fix. An officer usually decides within 3-5 working days.", None),
]


def build_draft_claim(form: dict, items: List[dict], ai_total, ai_documents: List[dict]) -> dict:
    """Shape the not-yet-saved claim like a saved one, so the normal rules can check it."""
    claim = dict(form)
    claim.update(claim_id=10 ** 12,            # 'newer' than every saved claim, for the duplicate check
                 items=items, ai_total_amount=ai_total, ai_documents=json.dumps(ai_documents),
                 hospital=form.get("hospital_or_clinic"))
    return claim


def precheck(form: dict, items: List[dict], ai_total, ai_documents: List[dict]) -> List[dict]:
    """Return one advice dict per problem: {level, title, detail, action, step}. Empty list = will auto-approve."""
    advice = []
    for flag in evaluate(build_draft_claim(form, items, ai_total, ai_documents)):
        for key, level, title, action, step in ADVICE:
            if key.lower() in flag.lower():
                advice.append(dict(level=level, title=title, detail=flag, action=action, step=step))
                break
        else:
            advice.append(dict(level="warn", title="Please check this", detail=flag,
                               action="An officer will review it.", step=None))
    return advice


def document_checklist(claim_type: str, ai_documents: List[dict]) -> List[dict]:
    """Which of the documents we ask for were found by the AI."""
    found = {d.get("doc_type") for d in ai_documents or []}
    return [dict(doc_type=t, label=label, required=req, found=t in found)
            for t, label, req in REQUIRED_DOCS.get(claim_type or "other", REQUIRED_DOCS["other"])]
