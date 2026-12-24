"""Data structures the AI must return (one claim = several documents)."""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

DocType = Literal["claim_form", "invoice", "prescription", "xray_report", "lab_result",
                  "discharge_summary", "medical_certificate", "other"]


class DocumentInfo(BaseModel):
    file_name: str = Field(description="File name exactly as given in the label before the document.")
    doc_type: DocType = Field(description="What kind of document this is.")
    patient_name: Optional[str] = Field(None, description="Patient name written on this document, exactly as written.")
    document_date: Optional[str] = Field(None, description="Date on this document, format YYYY-MM-DD.")
    medicines: List[str] = Field(default_factory=list,
                                 description="Only for prescriptions: medicine names prescribed. Empty otherwise.")
    key_points: Optional[str] = Field(None, description="One short sentence with the key content of this document.")


class LineItem(BaseModel):
    description: str = Field(description="Charge description from the invoice.")
    category: Literal["room", "consultation", "medication", "test", "procedure", "other"] = Field(
        description="Charge category.")
    amount: float = Field(description="Amount of this line, number only.")


class ClaimDraft(BaseModel):
    patient_name: Optional[str] = Field(None, description="Patient / insured person's full name.")
    policy_number: Optional[str] = Field(None, description="Insurance policy number if written on any document.")
    claim_type: Optional[Literal["hospitalisation", "outpatient", "surgery", "dental", "other"]] = None
    hospital_or_clinic: Optional[str] = None
    admission_date: Optional[str] = Field(None, description="Admission or visit date, YYYY-MM-DD.")
    discharge_date: Optional[str] = Field(None, description="Discharge date, YYYY-MM-DD; null for outpatient.")
    diagnosis: Optional[str] = Field(None, description="Main diagnosis, short.")
    items: List[LineItem] = Field(default_factory=list, description="Itemised charges from the invoice(s).")
    total_amount: Optional[float] = Field(None, description="Final total on the invoice(s), number only.")
    currency: Optional[str] = Field(None, description="3-letter currency code, e.g. SGD.")
    summary: str = Field(description="2-3 sentence plain-English summary of the claim for the customer.")
    documents: List[DocumentInfo] = Field(default_factory=list, description="One entry per uploaded file.")
