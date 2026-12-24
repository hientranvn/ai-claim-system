"""APP 1 - Customer portal: log in (OTP), then a 5-step wizard:
   1 claim type -> 2 upload documents (AI reads them, checklist) -> 3 check details -> 4 review + pre-submit checks
   -> 5 done (claim number and live status). A second tab lists the customer's claims.

Run: streamlit run customer_app.py --server.port 8501
"""
import os

import pandas as pd
import streamlit as st

from shared import ai_extract, auth, db, notify, precheck, storage, ui
from shared.ai_extract import extract_claim
from shared.config import (AI_DAILY_LIMIT, AI_SESSION_LIMIT, GEMINI_MODEL, MAX_FILE_MB, MAX_FILES_PER_READ,
                           OTP_TTL_MINUTES)

ui.setup("Submit a claim", "🧾", "customer", "Health insurance claims",
         "Submit a claim in a few minutes. We read your documents for you.", show_icon=False,
         sidebar="collapsed")
ss = st.session_state


# ---------- log in / create account (one-time password) ----------
def send_code(user: dict, channel: str) -> None:
    code, destination = auth.create_otp(user, channel)
    how = notify.send_otp(channel, destination, code)
    ss["otp_user"] = user
    ss["otp_sent"] = {"to": auth.mask(destination), "demo_code": code if how == "demo" else None}


def login_screen() -> None:
    left, right = st.columns([3, 2], gap="large")
    with left, st.container(border=True):
        pending = ss.get("otp_user")
        if pending:   # a code was sent: ask for it
            sent = ss["otp_sent"]
            ui.heading("Enter your one-time code")
            st.write(f"We sent a 6-digit code to **{sent['to']}**. It expires in {OTP_TTL_MINUTES} minutes.")
            if sent["demo_code"]:
                st.info(f"Demo mode (no real e-mail or SMS is sent). Your code is **{sent['demo_code']}**")
            with st.form("verify"):
                code = st.text_input("6-digit code", max_chars=6, placeholder="123456")
                ok = st.form_submit_button("Verify and continue", type="primary", width="stretch")
            if ok:
                try:
                    ss["user"] = auth.verify_otp(pending, code)
                    for k in ("otp_user", "otp_sent"):
                        ss.pop(k, None)
                    st.rerun()
                except auth.AuthError as e:
                    st.error(str(e))
            a, b = st.columns(2)
            if a.button("Send a new code", width="stretch"):
                try:
                    send_code(pending, ss.get("otp_channel", "email"))
                    st.rerun()
                except auth.AuthError as e:
                    st.warning(str(e))
            if b.button("Back", width="stretch"):
                for k in ("otp_user", "otp_sent"):
                    ss.pop(k, None)
                st.rerun()
            return

        channel_label = lambda c: "E-mail" if c == "email" else "SMS"
        tab_login, tab_signup = st.tabs(["Log in", "Create account"])
        with tab_login:
            with st.form("login"):
                who = st.text_input("E-mail or mobile number", placeholder="you@email.com or 8123 4567")
                channel = st.radio("Send my code by", ["email", "sms"], horizontal=True, format_func=channel_label)
                go_ = st.form_submit_button("Send me a code", type="primary", width="stretch")
            if go_:
                try:
                    ss["otp_channel"] = channel
                    send_code(auth.find_user(who), channel)
                    st.rerun()
                except auth.AuthError as e:
                    st.error(str(e))
        with tab_signup:
            with st.form("signup"):
                name = st.text_input("Full name (as on your policy)")
                email = st.text_input("E-mail")
                phone = st.text_input("Mobile number", placeholder="8123 4567 or +65 8123 4567")
                channel = st.radio("Verify with", ["email", "sms"], horizontal=True, format_func=channel_label)
                agree = st.checkbox("I agree that my data is used to process my claims (PDPA).")
                go_ = st.form_submit_button("Create account", type="primary", width="stretch")
            if go_:
                if not agree:
                    st.error("Please tick the consent box to continue.")
                else:
                    try:
                        ss["otp_channel"] = channel
                        send_code(auth.register(name, email, phone), channel)
                        st.rerun()
                    except auth.AuthError as e:
                        st.error(str(e))
    with right:
        st.markdown('<div class="card"><h4>Why do I need to log in?</h4>'
                    '<p>Your claims contain medical information. A one-time code keeps them private '
                    'and lets you follow every claim in one place.</p>'
                    '<p>No password to remember. The code expires in 5 minutes. Only you can see your claims.</p>'
                    '</div>', unsafe_allow_html=True)


def log_out() -> None:
    ss.clear()          # forget the user, the draft claim and any uploaded files
    ss["logged_out"] = True


user = ss.get("user")
if not user:
    if ss.pop("logged_out", False):
        ui.ok_box("You have signed out. See you next time.")
    login_screen()
    st.stop()

# one small bar with the user and the only Sign out button
bar_left, bar_right = st.columns([5, 1], vertical_alignment="center")
bar_left.markdown(f'<span class="who">{user["full_name"]}</span> <span class="muted">· {user["email"]}</span>',
                  unsafe_allow_html=True)
bar_right.button("Sign out", on_click=log_out, width="stretch", key="signout")

api_key = os.environ.get("GEMINI_API_KEY") or st.sidebar.text_input("Gemini API key", type="password")
if not api_key:
    st.warning("The AI key is missing: open the sidebar (top left) and paste your Gemini API key.")

STEPS = ["Claim type", "Documents", "Details", "Review", "Done"]
CLAIM_TYPES = {   # code: (name, short explanation)
    "outpatient": ("Clinic visit", "GP or specialist, no overnight stay"),
    "hospitalisation": ("Hospital stay", "Admitted for one night or more"),
    "surgery": ("Surgery", "Day surgery or operation"),
    "dental": ("Dental", "Dentist treatment"),
    "other": ("Other", "Physiotherapy, eye care and others"),
}
WIZARD_KEYS = ("step", "claim_type", "files", "draft", "model", "form", "items", "submitted_id", "celebrate")
ss.setdefault("step", 1)


def go(step: int) -> None:
    ss["step"] = step


def restart() -> None:
    for k in WIZARD_KEYS:
        ss.pop(k, None)
    ss["step"] = 1


def nav(back_to=None, next_label=None, next_disabled=False, on_next=None):
    """Back / Next buttons at the bottom of a step. Returns True when Next was clicked."""
    left, _, right = st.columns([1, 2, 1])
    if back_to:
        left.button("Back", on_click=go, args=(back_to,), width="stretch", key=f"back{ss['step']}")
    if next_label:
        return right.button(next_label, type="primary", disabled=next_disabled, width="stretch",
                            on_click=on_next, key=f"next{ss['step']}")


tab_new, tab_mine = st.tabs(["New claim", "My claims"])

with tab_new:
    ui.stepper(ss["step"], STEPS)

    # ---------- 1. claim type ----------
    if ss["step"] == 1:
        with st.container(border=True):
            ui.heading("What is this claim for?")
            cols = st.columns(len(CLAIM_TYPES))
            for col, (code, (name, hint)) in zip(cols, CLAIM_TYPES.items()):
                chosen = ss.get("claim_type") == code
                col.markdown(f'<div class="typecard{" chosen" if chosen else ""}">'
                             f'<div class="tname">{name}</div><div class="thint">{hint}</div></div>',
                             unsafe_allow_html=True)
                if col.button("Selected" if chosen else "Select", key=f"type_{code}", width="stretch",
                              type="primary" if chosen else "secondary"):
                    ss["claim_type"] = code
                    ss["step"] = 2
                    st.rerun()

    # ---------- 2. documents ----------
    elif ss["step"] == 2:
        name, _ = CLAIM_TYPES[ss["claim_type"]]
        draft = ss.get("draft")
        with st.container(border=True):
            ui.heading("Upload your documents", name)
            left, right = st.columns([3, 2], gap="large")
            with left:
                files = st.file_uploader("Photos or PDFs. You can select several files at once.",
                                         type=["pdf", "jpg", "jpeg", "png"], accept_multiple_files=True)
                st.caption("Demo app: please use the sample documents or fake data, never real medical documents.")
                # protect the AI key: limits per day (whole app) and per visitor
                used_today, used_here = db.ai_calls_today(), ss.get("ai_reads", 0)
                blocked = None
                if files and len(files) > MAX_FILES_PER_READ:
                    blocked = f"Please upload at most {MAX_FILES_PER_READ} files per claim."
                elif files and any(f.size > MAX_FILE_MB * 1024 * 1024 for f in files):
                    blocked = f"Each file must be smaller than {MAX_FILE_MB} MB."
                elif AI_DAILY_LIMIT and used_today >= AI_DAILY_LIMIT:
                    blocked = "The AI has reached today's demo limit. Please come back tomorrow."
                elif AI_SESSION_LIMIT and used_here >= AI_SESSION_LIMIT:
                    blocked = f"You have used the {AI_SESSION_LIMIT} AI reads of this demo session."
                if blocked:
                    st.warning(blocked)
                if st.button("Read my documents", type="primary", disabled=not (files and api_key) or bool(blocked)):
                    with st.spinner(f"Reading {len(files)} document(s)..."):
                        try:
                            new = extract_claim(api_key, [(f.name, f.getvalue()) for f in files])
                            db.log_ai_call(user["user_id"], len(files), ai_extract.LAST_MODEL, True)
                            ss["ai_reads"] = used_here + 1
                            ss["draft"] = new.model_dump()
                            ss["files"] = [(f.name, f.getvalue()) for f in files]
                            ss["model"] = ai_extract.LAST_MODEL or GEMINI_MODEL
                            ss.pop("form", None)
                            ss.pop("items", None)
                            st.rerun()
                        except Exception as e:
                            db.log_ai_call(user["user_id"], len(files), None, False)
                            ss["ai_reads"] = used_here + 1
                            st.error(f"Could not read the documents: {e}")
                if AI_DAILY_LIMIT:
                    st.caption(f"AI reads left today: {max(AI_DAILY_LIMIT - used_today, 0)} of {AI_DAILY_LIMIT}.")
                if draft:
                    st.markdown(f'<div class="note">We read {len(ss["files"])} document(s). '
                                f'{draft["summary"]}</div>', unsafe_allow_html=True)
                    ai_type = draft.get("claim_type")
                    if ai_type and ai_type != ss["claim_type"]:
                        st.warning(f"These documents look like a {CLAIM_TYPES.get(ai_type, (ai_type,))[0]} "
                                   f"claim, but you chose {name}. Go back to change it if needed.")
            with right:
                st.markdown("**Documents we need**")
                rows = []
                for c in precheck.document_checklist(ss["claim_type"], (draft or {}).get("documents", [])):
                    if c["found"]:
                        state, cls = "Received", "ok"
                    elif draft and c["required"]:
                        state, cls = "Missing", "miss"
                    else:
                        state, cls = "Required" if c["required"] else "Optional", "opt"
                    rows.append(f'<div class="docrow"><span>{c["label"]}</span>'
                                f'<span class="state {cls}">{state}</span></div>')
                st.markdown("".join(rows), unsafe_allow_html=True)
            nav(back_to=1, next_label="Continue", next_disabled=not draft, on_next=lambda: go(3))

    # ---------- 3. details ----------
    elif ss["step"] == 3:
        draft = ss["draft"]
        saved = ss.get("form") or {}
        with st.container(border=True):
            ui.heading("Check the details", "We filled this in from your documents. Correct anything that is wrong.")
            c1, c2, c3 = st.columns(3)
            val = lambda k, default="": saved.get(k) if saved.get(k) is not None else (draft.get(k) or default)
            form = {
                "patient_name": c1.text_input("Patient name", val("patient_name", user["full_name"])),
                "policy_number": c2.text_input("Policy number", val("policy_number")),
                "hospital_or_clinic": c3.text_input("Hospital or clinic", val("hospital_or_clinic")),
                "admission_date": c1.text_input("Visit / admission date (YYYY-MM-DD)", val("admission_date")),
                "discharge_date": c2.text_input("Discharge date (YYYY-MM-DD)", val("discharge_date")),
                "diagnosis": c3.text_input("Diagnosis", val("diagnosis")),
                "currency": c1.text_input("Currency", val("currency", "SGD")),
            }
            form["total_amount"] = c2.number_input("Total amount claimed", min_value=0.0, step=1.0,
                                                   value=float(val("total_amount", 0.0) or 0.0))
            form["claim_type"] = ss["claim_type"]
            st.markdown("**Charges**")
            items = st.data_editor(
                pd.DataFrame(ss.get("items") or draft["items"] or
                             [{"description": "", "category": "other", "amount": 0.0}]),
                num_rows="dynamic", width="stretch")
            with st.expander("What we found in each document"):
                st.dataframe(pd.DataFrame(draft["documents"]), width="stretch")
            # read the widgets in THIS run (a callback would see the values from before the last edit)
            if nav(back_to=2, next_label="Review"):
                ss["form"] = {k: (v if v != "" else None) for k, v in form.items()}
                ss["items"] = items.dropna(how="all").to_dict("records")
                ss["step"] = 4
                st.rerun()

    # ---------- 4. review + pre-submit checks ----------
    elif ss["step"] == 4:
        draft, form, items = ss["draft"], ss["form"], ss["items"]
        advice = precheck.precheck(form, items, draft.get("total_amount"), draft["documents"])
        blocking = [a for a in advice if a["level"] != "info"]
        with st.container(border=True):
            ui.heading("Review before you submit")
            left, right = st.columns([1, 1], gap="large")
            with left:
                ui.summary_rows([
                    ("Claim type", CLAIM_TYPES[ss["claim_type"]][0]),
                    ("Patient", form.get("patient_name") or "-"),
                    ("Policy number", form.get("policy_number") or "-"),
                    ("Hospital or clinic", form.get("hospital_or_clinic") or "-"),
                    ("Dates", f"{form.get('admission_date') or '-'}"
                              + (f" to {form['discharge_date']}" if form.get("discharge_date") else "")),
                    ("Diagnosis", form.get("diagnosis") or "-"),
                    ("Documents", f"{len(ss['files'])} file(s)"),
                    ("Total amount", f"{form.get('currency') or ''} {form.get('total_amount') or 0:,.2f}"),
                ])
            with right:
                if not advice:
                    ui.ok_box("Everything looks complete. This claim can be approved automatically.")
                else:
                    if blocking:
                        st.markdown(f"**Please check {len(blocking)} thing(s) before you submit**")
                    for a in advice:
                        ui.advice_box(a["level"], a["title"], a["action"])
                    fix_steps = sorted({a["step"] for a in advice if a["step"]})
                    for col, stp in zip(st.columns(max(len(fix_steps), 1)), fix_steps):
                        col.button("Fix documents" if stp == 2 else "Fix details", on_click=go, args=(stp,),
                                   width="stretch", key=f"fix{stp}")
            st.divider()
            confirm = st.checkbox("I confirm the information is correct and complete.")
            if blocking:
                st.caption("You can submit without fixing. An officer will then review the claim.")

            def submit():
                claim_id = db.create_claim(form, items, draft.get("total_amount"), draft["summary"],
                                           draft["documents"], user_id=user["user_id"])
                types_by_name = {d["file_name"]: d["doc_type"] for d in draft["documents"]}
                for fname, data in ss["files"]:
                    path, preview = storage.save_document(claim_id, fname, data)
                    db.add_document(claim_id, fname, types_by_name.get(fname, "other"), path, preview)
                ss.update(submitted_id=claim_id, celebrate=True, step=5)
            nav(back_to=3, next_label="Submit anyway" if blocking else "Submit claim", next_disabled=not confirm,
                on_next=submit)

    # ---------- 5. done ----------
    elif ss["step"] == 5:
        if ss.pop("celebrate", False):
            st.balloons()
        claim = db.get_claim(ss["submitted_id"])
        with st.container(border=True):
            ui.heading(f"Claim #{claim['claim_id']} submitted")
            st.markdown(f"Status: {ui.badge(claim['status'], plain=True)}", unsafe_allow_html=True)
            if claim["status"] == "SUBMITTED":
                st.caption("We are checking your claim. This takes a few seconds. Press Refresh.")
            elif claim["status"] == "AUTO_APPROVED":
                ui.ok_box("Approved. The payment will be sent to your bank account within 3 working days.")
            elif claim["status"] == "PENDING_REVIEW":
                ui.advice_box("info", "An officer is reviewing your claim",
                              "We usually decide within 3 to 5 working days. You can follow it under My claims.")
            a, b, _ = st.columns([1, 1, 2])
            if a.button("Refresh", width="stretch"):
                st.rerun()
            b.button("New claim", on_click=restart, width="stretch")

with tab_mine:
    with st.container(border=True):
        top_l, top_r = st.columns([5, 1], vertical_alignment="center")
        with top_l:
            ui.heading("My claims")
        if top_r.button("Refresh", key="refresh_mine", width="stretch"):
            st.rerun()
        mine = db.get_claims_for_user(user["user_id"])
        if mine:
            st.markdown("".join(
                f'<div class="docrow"><span><b>Claim #{c["claim_id"]}</b> · {c["created_at"][:10]} · '
                f'{CLAIM_TYPES.get(c["claim_type"], (c["claim_type"] or "-",))[0]} · '
                f'{c["currency"] or ""} {c["total_amount"] or 0:,.2f}</span>{ui.badge(c["status"], plain=True)}</div>'
                for c in mine), unsafe_allow_html=True)
        else:
            st.write("You have not submitted any claims yet.")
