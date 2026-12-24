"""APP 3 - Claim officer workbench: review flagged claims with the original documents, approve or reject.

Run: streamlit run officer_app.py --server.port 8502
"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from shared import db, ui
from shared.config import ALL_STATUSES, APPROVED, PENDING_REVIEW, REJECTED

ui.setup("Claim officer", "👩‍💼", "officer", "Claim officer workbench",
         "Claims the rules engine could not approve on its own: check the reasons and the documents, then decide.")

officer = st.sidebar.text_input("👤 Your name", "Claim Officer")
statuses = st.sidebar.multiselect("Show statuses", ALL_STATUSES, default=[PENDING_REVIEW])
if st.sidebar.button("🔄 Refresh"):
    st.rerun()

all_claims = db.get_claims()
c1, c2, c3 = st.columns(3)
ui.kpi(c1, "Waiting for review", str(sum(c["status"] == PENDING_REVIEW for c in all_claims)), "🔎",
       ui.KPI_COLORS[3])
ui.kpi(c2, "Approved by officers", str(sum(c["status"] == APPROVED for c in all_claims)), "✅",
       ui.STATUS_COLORS["APPROVED"])
ui.kpi(c3, "Rejected", str(sum(c["status"] == REJECTED for c in all_claims)), "❌",
       ui.RED)
st.write("")

claims = db.get_claims(statuses)
if not claims:
    st.info("🎉 No claims with the selected status.")
    st.stop()

table = pd.DataFrame(claims)
table["flags"] = table["flags"].apply(lambda f: len(json.loads(f)) if f else 0)
table = table[["claim_id", "created_at", "patient_name", "policy_number", "claim_type", "total_amount", "status",
               "flags"]]
st.dataframe(ui.color_status(table), width="stretch", hide_index=True)

claim_id = st.selectbox("📂 Open claim", [c["claim_id"] for c in claims],
                        format_func=lambda i: f"#{i} - " + next(c["patient_name"] or "?" for c in claims
                                                                if c["claim_id"] == i))
claim = db.get_claim(claim_id)

left, right = st.columns([1, 1])
with left:
    with st.container(border=True):
        st.markdown(f"### Claim #{claim_id} &nbsp; {ui.badge(claim['status'])}", unsafe_allow_html=True)
        flags = json.loads(claim["flags"] or "[]")
        if flags:
            st.markdown(f"**Why this claim needs a person ({len(flags)})**")
        for f in flags:
            ui.flag_box(f)
        if not flags and claim["status"] != PENDING_REVIEW:
            ui.ok_box("No issues found by the rules engine.")
        if claim.get("customer_name"):
            st.caption(f"👤 Submitted by {claim['customer_name']} · {claim['customer_email']} · "
                       f"{claim['customer_phone']}")
        st.info(f"🤖 **AI summary:** {claim['ai_summary']}")
        st.table(pd.DataFrame([{
            "Patient": claim["patient_name"], "Policy": claim["policy_number"], "Type": claim["claim_type"],
            "Hospital": claim["hospital"], "Admission": claim["admission_date"], "Discharge": claim["discharge_date"],
            "Diagnosis": claim["diagnosis"], "Total": claim["total_amount"], "AI-read total": claim["ai_total_amount"],
            "Currency": claim["currency"]}]).T.rename(columns={0: "value"}).astype(str))
        st.markdown("**🧾 Charges**")
        st.dataframe(pd.DataFrame(claim["items"])[["description", "category", "amount"]], hide_index=True,
                     width="stretch")

    if claim["status"] == PENDING_REVIEW:
        with st.container(border=True):
            st.markdown("#### ✍️ Your decision")
            note = st.text_area("Decision note", placeholder="e.g. Name typo on X-ray, same patient. Approve.")
            a, r = st.columns(2)
            if a.button("✅ Approve", type="primary", width="stretch"):
                db.set_status(claim_id, APPROVED, officer, note=note or "Approved by officer")
                st.toast(f"Claim #{claim_id} approved", icon="✅")
                st.rerun()
            if r.button("❌ Reject", width="stretch"):
                db.set_status(claim_id, REJECTED, officer, note=note or "Rejected by officer")
                st.toast(f"Claim #{claim_id} rejected", icon="❌")
                st.rerun()

    with st.expander("🕒 History"):
        st.dataframe(ui.color_status(pd.DataFrame(claim["events"])[["at", "actor", "status", "note"]]),
                     hide_index=True)

with right:
    with st.container(border=True):
        st.markdown("### 📎 Original documents")
        for d in claim["documents"]:
            st.markdown(f"**{d['file_name']}** · `{d['doc_type']}`")
            if d["preview_path"] and Path(d["preview_path"]).exists():
                st.image(d["preview_path"], width="stretch")
            if Path(d["file_path"]).exists():
                st.download_button("⬇️ Download original", Path(d["file_path"]).read_bytes(),
                                   file_name=d["file_name"], key=f"dl{d['document_id']}")
