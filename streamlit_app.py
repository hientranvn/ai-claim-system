"""ONE-APP ENTRY POINT (used for the online demo on Streamlit Community Cloud).

Streamlit Cloud runs a single app, so the three pages share one process and one database here, and the rules
engine runs inside the app (after every page load) instead of as a separate program.

Run locally:  streamlit run streamlit_app.py        (or keep using `bash run_all.sh` for the 4 separate apps)
Secrets (Streamlit Cloud > App settings > Secrets):
    GEMINI_API_KEY = "..."
    GEMINI_MODEL = "gemini-3.5-flash-lite"
    AI_DAILY_LIMIT = "30"
    AI_SESSION_LIMIT = "5"
"""
import os

import streamlit as st

# copy Streamlit secrets into environment variables BEFORE the shared settings are imported
try:
    for _k, _v in st.secrets.items():
        if isinstance(_v, (str, int, float)):
            os.environ.setdefault(_k, str(_v))
except Exception:      # no secrets file when running locally: environment variables are used as usual
    pass
os.environ.setdefault("AI_DAILY_LIMIT", "30")
os.environ.setdefault("AI_SESSION_LIMIT", "5")

from shared import db   # noqa: E402
import rules_engine     # noqa: E402


@st.cache_resource
def prepare_demo_database() -> bool:
    """Once per server start: if the database is empty (fresh cloud container), add the demo claims."""
    if db.count_claims() == 0:
        import make_demo_data
        make_demo_data.add()
    return True


prepare_demo_database()
rules_engine.process_new_claims()      # decide any newly submitted claims

pages = [
    st.Page("customer_app.py", title="Submit a claim", url_path="claim", default=True),
    st.Page("officer_app.py", title="Claim officer", url_path="officer"),
    st.Page("dashboard_app.py", title="Dashboard", url_path="dashboard"),
]
st.navigation(pages, position="top").run()
