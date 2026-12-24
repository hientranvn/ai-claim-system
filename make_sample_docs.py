"""Create fake claim documents (photos + PDFs) for 2 test cases. All data is made up.

Case A (Lim Wei Jie, outpatient, small amount, everything matches)  -> should be AUTO_APPROVED
Case B (Nguyen Van An, hospital stay, name mismatch on X-ray, vitamin not prescribed, amount > 500)
                                                                       -> should go to the claim officer
"""
from pathlib import Path

import pymupdf

OUT = Path(__file__).parent / "sample_docs"


def page(lines, title):
    doc = pymupdf.open()
    p = doc.new_page(width=420, height=595)
    p.insert_text((30, 50), title, fontsize=14, fontname="helv")
    p.draw_line((30, 60), (390, 60))
    y = 85
    for line in lines:
        p.insert_text((30, y), line, fontsize=10, fontname="cour")
        y += 16
    return doc


def save(doc, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".pdf":
        doc.save(str(path))
    else:  # "photo": render to an image
        pix = doc[0].get_pixmap(dpi=130)
        pix.save(str(path))
    print("created", path)


A = OUT / "case_A_Lim_Wei_Jie"
save(page(["Patient: Lim Wei Jie", "Policy no.: LH-2026-0031177", "Date: 2026-11-02", "",
           "Consultation fee                SGD  60.00",
           "Amoxicillin 500mg x 21          SGD  45.50",
           "Paracetamol 500mg x 20          SGD  12.00", "",
           "TOTAL                           SGD 117.50"], "HARBOURFRONT FAMILY CLINIC - TAX INVOICE"),
     A / "invoice_photo.png")
save(page(["Patient: Lim Wei Jie", "Date: 2026-11-02", "Diagnosis: Acute tonsillitis", "",
           "Rx:", " 1. Amoxicillin 500mg, 1 cap 3x daily, 7 days",
           " 2. Paracetamol 500mg, 1-2 tabs when needed", "", "Dr. Sarah Ong (MCR 12345A)"],
          "HARBOURFRONT FAMILY CLINIC - PRESCRIPTION"), A / "prescription_photo.png")
save(page(["This is to certify that Lim Wei Jie", "was seen on 2026-11-02 for acute tonsillitis",
           "and is unfit for work from 2026-11-02 to 2026-11-03.", "", "Dr. Sarah Ong"],
          "MEDICAL CERTIFICATE"), A / "medical_certificate.pdf")

B = OUT / "case_B_Nguyen_Van_An"
save(page(["Patient: Nguyen Van An", "Policy no.: LH-2026-0045812",
           "Admitted: 2026-10-05   Discharged: 2026-10-08", "",
           "Ward (3 nights)                 SGD 1,050.00",
           "Chest X-ray                     SGD   180.00",
           "Blood tests                     SGD   240.00",
           "Ceftriaxone 1g injection x 6    SGD   310.00",
           "Vitamin C supplement 1000mg     SGD    85.00", "",
           "TOTAL                           SGD 1,865.00"], "SUNRISE GENERAL HOSPITAL - FINAL BILL"),
     B / "hospital_bill.pdf")
save(page(["Patient: Nguyen Van An", "Date: 2026-10-05", "",
           "Rx:", " 1. Ceftriaxone 1g IV, twice daily, 3 days",
           " 2. Azithromycin 500mg, once daily, 3 days", "", "Dr. Tan Wei Ming"],
          "SUNRISE GENERAL HOSPITAL - PRESCRIPTION"), B / "prescription_photo.png")
save(page(["Patient: Nguyen Van Anh", "Exam date: 2026-10-05", "Exam: Chest X-ray, PA view", "",
           "Findings: Consolidation in the right lower lobe.", "Impression: Right lower lobe pneumonia.", "",
           "Radiologist: Dr. Lee Hui Min"], "SUNRISE GENERAL HOSPITAL - RADIOLOGY REPORT"),
     B / "xray_report_photo.png")
save(page(["Patient: Nguyen Van An", "Admission: 2026-10-05", "Discharge: 2026-10-08",
           "Diagnosis: Community-acquired pneumonia", "Treatment: IV antibiotics, recovered well.",
           "Follow-up: clinic review in 1 week."], "SUNRISE GENERAL HOSPITAL - DISCHARGE SUMMARY"),
     B / "discharge_summary.pdf")
