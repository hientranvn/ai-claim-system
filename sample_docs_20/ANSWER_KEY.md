# Answer key - 20 test claims (all data is fake)

Submit the cases in number order (case 20 is a duplicate of case 01).

| # | Folder | Patient | Expected result | What it tests |
|---|---|---|---|---|
| 01 | case_01_flu_outpatient | Lim Wei Jie | AUTO_APPROVED | Clean outpatient claim |
| 02 | case_02_dental_scaling | Tan Mei Ling | AUTO_APPROVED | Dental, no medicines, so no prescription needed |
| 03 | case_03_physio_back_pain | Muhammad Hafiz | AUTO_APPROVED | Physiotherapy, no medicines |
| 04 | case_04_eye_conjunctivitis | Priya Raman | AUTO_APPROVED | Clean claim, 2 documents |
| 05 | case_05_gastritis_lab | Chen Jia Hui | AUTO_APPROVED | Clean claim with a lab result |
| 06 | case_06_sprained_ankle_xray | Daniel Koh | AUTO_APPROVED | Clean claim with an X-ray |
| 07 | case_07_skin_rash | Nur Aisyah | AUTO_APPROVED | Clean claim, invoice as PDF |
| 08 | case_08_follow_up_review | Rajesh Kumar | AUTO_APPROVED | Clean chronic-disease review |
| 09 | case_09_name_mismatch | Nguyen Van An | PENDING_REVIEW | Prescription says 'Nguyen Van Anh' (name differs from the invoice) |
| 10 | case_10_vitamin_not_prescribed | Goh Siew Lan | PENDING_REVIEW | Vitamin C is on the invoice but not on the prescription |
| 11 | case_11_medicine_no_prescription | Ahmad Firdaus | PENDING_REVIEW | Medicine charged but no prescription uploaded |
| 12 | case_12_hospital_stay_over_limit | Lee Jun Hao | PENDING_REVIEW | Amount SGD 1,642 is above the SGD 500 auto-approval limit (all documents are correct) |
| 13 | case_13_missing_policy_number | Siti Rahmah | PENDING_REVIEW | No policy number on any document (customer can type it in; leave it empty to test) |
| 14 | case_14_no_invoice | Wong Kai Xiang | PENDING_REVIEW | Only prescription + medical certificate, no invoice |
| 15 | case_15_old_document_date | Lim Hui Min | PENDING_REVIEW | Prescription dated 2026-09-20, outside the treatment period |
| 16 | case_16_invoice_does_not_add_up | Kelvin Ng | PENDING_REVIEW | Invoice lines add up to SGD 57.00 but the printed TOTAL is SGD 97.00 |
| 17 | case_17_discharge_before_admission | Farah Binte Ali | PENDING_REVIEW | Bill says discharged 2026-12-08, before admission on 2026-12-10 |
| 18 | case_18_change_the_total | Joanne Teo | PENDING_REVIEW | Clean documents. TEST: in the form, change the total from 174.00 to 274.00 before submitting |
| 19 | case_19_many_problems | Pham Thi Lan | PENDING_REVIEW | Name 'Pham Thi Lang' on the X-ray + collagen not prescribed + amount above limit |
| 20 | case_20_duplicate_of_case_01 | Lim Wei Jie | PENDING_REVIEW | Same policy, date and amount as case 01 -> possible duplicate (submit case 01 first) |

Expected totals: 8 AUTO_APPROVED (cases 01-08), 12 PENDING_REVIEW (cases 09-20).
AI reading can vary a little: if a result differs, open the claim in the officer app and compare the
AI-read values with the documents - that is part of the test.