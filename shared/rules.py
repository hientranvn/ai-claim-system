"""Business rules: decide if a claim can be auto-approved or must go to a claim officer."""
import json
import re
from datetime import date, timedelta
from typing import List

from shared.config import AMOUNT_TOLERANCE, AUTO_APPROVE_MAX_AMOUNT, DATE_TOLERANCE_DAYS
from shared.db import find_duplicates


def _norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", (name or "").lower())


def _d(s):
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def evaluate(claim: dict) -> List[str]:
    """Return a list of reasons to send the claim to an officer. Empty list = auto-approve."""
    flags = []
    docs = json.loads(claim.get("ai_documents") or "[]")
    items = claim.get("items", [])

    # 1. Mandatory fields
    for field in ("patient_name", "policy_number", "admission_date", "total_amount"):
        if claim.get(field) in (None, ""):
            flags.append(f"Missing {field}")

    # 2. Required documents
    if not any(d.get("doc_type") == "invoice" for d in docs):
        flags.append("No invoice among the documents")

    # 3. Same patient on every document
    claim_name = _norm(claim.get("patient_name"))
    for d in docs:
        if d.get("patient_name") and claim_name and _norm(d["patient_name"]) != claim_name:
            flags.append(f"Patient name on {d['file_name']} ('{d['patient_name']}') differs from the claim")

    # 4. Dates: discharge after admission, documents within the stay
    start, end = _d(claim.get("admission_date")), _d(claim.get("discharge_date"))
    if start and end and end < start:
        flags.append("Discharge date is before admission date")
    if start:
        last_ok = (end or start) + timedelta(days=DATE_TOLERANCE_DAYS)
        for d in docs:
            dd = _d(d.get("document_date"))
            if dd and not (start <= dd <= last_ok):
                flags.append(f"{d['file_name']} is dated {dd}, outside the treatment period")

    # 5. Customer changed the amount the AI read from the invoice
    total, ai_total = claim.get("total_amount"), claim.get("ai_total_amount")
    if total is not None and ai_total is not None and abs(total - ai_total) > AMOUNT_TOLERANCE * max(ai_total, 1):
        flags.append(f"Customer edited the total ({ai_total:,.2f} read from invoice -> {total:,.2f} submitted)")

    # 6. Invoice lines add up to the total
    if items and total is not None:
        s = sum(i.get("amount") or 0 for i in items)
        if abs(s - total) > AMOUNT_TOLERANCE * max(total, 1):
            flags.append(f"Invoice lines add up to {s:,.2f}, not {total:,.2f}")

    # 7. Medicines charged must be on a prescription
    prescribed = {_norm(m) for d in docs if d.get("doc_type") == "prescription" for m in d.get("medicines", [])}
    for i in items:
        if i.get("category") == "medication":
            if not prescribed:
                flags.append("Medication charged but no prescription uploaded")
                break
            if not any(p and (p in _norm(i["description"]) or _norm(i["description"]) in p) for p in prescribed):
                flags.append(f"'{i['description']}' on the invoice is not on the prescription")

    # 8. Amount limit for automatic approval
    if total is not None and total > AUTO_APPROVE_MAX_AMOUNT:
        flags.append(f"Amount {total:,.2f} is above the auto-approval limit of {AUTO_APPROVE_MAX_AMOUNT:,.0f}")

    # 9. Duplicate claim
    dups = find_duplicates(claim)
    if dups:
        flags.append(f"Possible duplicate of claim(s) {dups}")
    return flags
