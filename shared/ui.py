"""Shared look and feel: colours, header banner, KPI cards and status badges for all three apps."""
import html

import streamlit as st

DESIGNER = "Tran Thi Kim Hien"

# Brand colours (red, like Prudential / OCBC). All text on coloured blocks is white and bold for contrast.
RED = "#DA291C"
RED_DARK = "#A6192E"
RED_DEEP = "#7A0E12"
INK = "#1A1A1A"        # main text
MUTED = "#4B5563"      # secondary text

# One colour per claim status (dark enough for white text), used for badges, tables and charts everywhere
STATUS_COLORS = {
    "SUBMITTED": "#1D4ED8",        # blue   - waiting for the rules engine
    "AUTO_APPROVED": "#15803D",    # green  - approved by the rules engine
    "PENDING_REVIEW": "#B45309",   # amber  - waiting for an officer
    "APPROVED": "#166534",         # dark green - approved by an officer
    "REJECTED": "#B91C1C",         # red
}
STATUS_LABELS = {
    "SUBMITTED": "⏳ Submitted",
    "AUTO_APPROVED": "⚡ Auto-approved",
    "PENDING_REVIEW": "🔎 Under review",
    "APPROVED": "✅ Approved",
    "REJECTED": "❌ Rejected",
}

# Header banners: all red, a little darker for the staff apps
GRADIENTS = {
    "customer": f"linear-gradient(120deg, #ED1B2E 0%, {RED_DARK} 100%)",
    "officer": f"linear-gradient(120deg, {RED_DARK} 0%, {RED_DEEP} 100%)",
    "dashboard": f"linear-gradient(120deg, {RED} 0%, {RED_DEEP} 100%)",
}
KPI_COLORS = [RED, "#374151", RED_DARK, "#B45309"]
CHART_COLORS = [RED, "#374151", "#F28B82", RED_DEEP, "#9CA3AF", "#B45309"]

CSS = f"""
<style>
.stApp {{background: #FFFFFF; color: {INK};}}
.block-container {{padding-top: 3.2rem; padding-bottom: 4rem;}}
.credit {{position: fixed; bottom: 0; left: 0; right: 0; z-index: 999; text-align: center; padding: 8px 0;
        font-size: .85rem; color: {MUTED}; background: rgba(255,255,255,.95); border-top: 1px solid #EEEEEE;}}
h1, h2, h3, h4, h5, p, label, li, span {{color: inherit;}}
.hero {{border-radius: 12px; padding: 16px 24px; margin-bottom: 14px; box-shadow: 0 4px 12px rgba(166,25,46,.18);}}
.hero h1 {{color: #FFFFFF !important; font-size: 1.6rem; font-weight: 800; margin: 0; padding: 0;}}
.hero p {{color: #FFFFFF !important; margin: 6px 0 0 0; font-size: 1.05rem; font-weight: 500;}}
.card {{background: #FFFFFF; color: {INK}; border-radius: 14px; padding: 18px 20px; border: 1px solid #E5E7EB;
       border-top: 4px solid {RED}; box-shadow: 0 2px 10px rgba(0,0,0,.06); margin-bottom: 14px;}}
.card h4 {{color: {RED_DARK}; margin-top: 0;}}
.card p {{color: {INK};}}
.kpi {{border-radius: 14px; padding: 16px 18px; min-height: 120px; box-shadow: 0 4px 12px rgba(0,0,0,.12);}}
.kpi, .kpi .label, .kpi .value, .kpi .icon {{color: #FFFFFF !important;}}
.kpi .label {{font-size: .85rem; font-weight: 600; text-transform: uppercase; letter-spacing: .04em;}}
.kpi .value {{font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: 4px;}}
.kpi .icon {{float: right; font-size: 1.6rem;}}
.badge {{display: inline-block; padding: 4px 12px; border-radius: 999px; color: #FFFFFF !important; font-weight: 700;
        font-size: .85rem;}}
.step {{display: flex; align-items: center; gap: 10px; margin: 6px 0 10px 0;}}
.step .num {{width: 32px; height: 32px; border-radius: 50%; color: #FFFFFF !important; display: flex;
            align-items: center; justify-content: center; font-weight: 800;}}
.step .title {{font-size: 1.2rem; font-weight: 800; color: {INK} !important;}}
.flag {{border-left: 5px solid #B45309; background: #FEF3C7; color: #5B3A06 !important; padding: 10px 14px;
       border-radius: 10px; margin-bottom: 8px; font-weight: 500;}}
.okbox {{border-left: 5px solid #15803D; background: #DCFCE7; color: #14532D !important; padding: 10px 14px;
        border-radius: 10px; margin-bottom: 8px; font-weight: 500;}}
div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button {{
        border-radius: 10px; font-weight: 700;}}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primaryFormSubmit"],
div.stFormSubmitButton > button[kind="primary"] {{
        background: {RED}; border: 0; color: #FFFFFF !important;}}
div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button:hover {{background: {RED_DARK};
        color: #FFFFFF !important;}}
div.stButton > button[kind="primary"]:disabled {{background: #F6D3D1; color: {RED_DEEP} !important; opacity: 1;}}
div.stButton > button[kind="primary"]:disabled * {{color: {RED_DEEP} !important;}}
[data-testid="stSidebar"] {{background: #F4F4F5; border-right: 3px solid {RED};}}
[data-testid="stSidebar"] * {{color: {INK};}}
[data-baseweb="tag"], [data-baseweb="tag"] *,
[data-testid="stMultiSelectTagsContainer"] span {{color: #FFFFFF !important;}}
[role="tab"], [role="tab"] p {{color: {INK} !important;}}
[role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] p {{color: {RED} !important; font-weight: 700;}}
/* Keep every widget light and readable even if Streamlit falls back to its dark theme (Mac dark mode) */
[data-testid="stHeader"] {{background: #FFFFFF;}}
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * , [data-testid="stCaptionContainer"] * {{color: {INK} !important;}}
div.stButton > button[kind="secondary"], div.stDownloadButton > button, div.stFormSubmitButton > button[kind="secondary"],
div.stFormSubmitButton > button[kind="secondaryFormSubmit"] {{background: #FFFFFF; color: {INK} !important;
        border: 1px solid #D1D5DB;}}
div.stButton > button[kind="secondary"] *, div.stDownloadButton > button * {{color: {INK} !important;}}
div.stButton > button[kind="secondary"]:hover, div.stDownloadButton > button:hover {{border-color: {RED};
        color: {RED} !important;}}
[data-testid="stFileUploaderDropzone"] {{background: #F4F4F5; border: 2px dashed #D1D5DB;}}
[data-testid="stFileUploaderDropzone"] *, [data-testid="stFileUploaderFile"] * {{color: {INK} !important;}}
[data-testid="stFileUploaderDropzone"] button {{background: #FFFFFF; border: 1px solid #D1D5DB;}}
input, textarea, [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {{
        background: #FFFFFF !important; color: {INK} !important;}}
[data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] {{background: #FFFFFF;}}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {{background: #FFFFFF; color: {INK};}}
[data-testid="stMarkdownContainer"] a {{color: {RED_DARK};}}
/* wizard: progress stepper */
.stepper {{display: flex; align-items: flex-start; margin: 4px 0 18px 0;}}
.stepper .st {{flex: 1; text-align: center; position: relative;}}
.stepper .st:not(:last-child)::after {{content: ""; position: absolute; top: 17px; left: 50%; width: 100%; height: 3px;
        background: #E5E7EB; z-index: 0;}}
.stepper .st.done:not(:last-child)::after {{background: {RED};}}
.stepper .dot {{position: relative; z-index: 1; width: 36px; height: 36px; border-radius: 50%; margin: 0 auto;
        display: flex; align-items: center; justify-content: center; font-weight: 800; background: #FFFFFF;
        border: 3px solid #D1D5DB; color: #6B7280;}}
.stepper .done .dot {{background: {RED}; border-color: {RED}; color: #FFFFFF;}}
.stepper .now .dot {{border-color: {RED}; color: {RED}; box-shadow: 0 0 0 5px rgba(218,41,28,.15);}}
.stepper .lbl {{margin-top: 6px; font-size: .9rem; color: #6B7280; font-weight: 600;}}
.stepper .now .lbl, .stepper .done .lbl {{color: {INK};}}
/* wizard: big claim-type cards */
.typecard {{border: 2px solid #E5E7EB; border-radius: 14px; padding: 18px 12px; text-align: center; height: 128px;
        display: flex; flex-direction: column; justify-content: center;
        background: #FFFFFF; margin-bottom: 8px; transition: all .15s;}}
.typecard:hover {{border-color: {RED}; box-shadow: 0 4px 14px rgba(218,41,28,.15);}}
.typecard.chosen {{border-color: {RED}; background: #FFF1F0;}}
.typecard .tname {{font-weight: 800; font-size: 1.12rem; color: {INK};}}
.typecard.chosen .tname {{color: {RED_DARK};}}
.typecard .thint {{font-size: .88rem; color: {MUTED}; margin-top: 4px;}}
/* pre-submit check results */
.adv {{border-radius: 10px; padding: 12px 16px; margin-bottom: 10px; border-left: 6px solid;}}
.adv b {{display: block; margin-bottom: 2px;}}
.adv.error {{background: #FEE2E2; border-color: #B91C1C; color: #7F1D1D !important;}}
.adv.warn {{background: #FEF3C7; border-color: #B45309; color: #5B3A06 !important;}}
.adv.info {{background: #E0EAFF; border-color: #1D4ED8; color: #1E3A8A !important;}}
.adv small {{opacity: .85;}}
.check {{padding: 8px 12px; border-radius: 10px; margin-bottom: 6px; font-weight: 600;}}
.check.ok {{background: #DCFCE7; color: #14532D !important;}}
.check.miss {{background: #FEE2E2; color: #7F1D1D !important;}}
.check.opt {{background: #F4F4F5; color: #374151 !important;}}
.summary-row {{display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #F1F1F1;}}
.summary-row span:first-child {{color: {MUTED};}}
.summary-row span:last-child {{font-weight: 700; color: {INK};}}
/* calm, text-only building blocks for the customer page */
.heading {{font-size: 1.25rem; font-weight: 800; color: {INK}; margin: 2px 0 2px 0;}}
.hsub {{color: {MUTED}; margin-bottom: 12px;}}
.who {{font-weight: 700; color: {INK};}}
.muted {{color: {MUTED};}}
.note {{background: #F4F4F5; border-radius: 10px; padding: 10px 14px; margin: 12px 0 18px 0; color: {INK};}}
.muted a {{color: {MUTED} !important; text-decoration: none; pointer-events: none;}}
.docrow {{display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 2px;
        border-bottom: 1px solid #EEEEEE; color: {INK};}}
.docrow .state {{font-size: .85rem; font-weight: 700; padding: 2px 10px; border-radius: 999px; white-space: nowrap;}}
.docrow .state.ok {{background: #DCFCE7; color: #14532D;}}
.docrow .state.miss {{background: #FEE2E2; color: #7F1D1D;}}
.docrow .state.opt {{background: #F4F4F5; color: #4B5563;}}
.kpip {{background: #FFFFFF; border: 1px solid #E5E7EB; border-top: 4px solid {RED}; border-radius: 12px;
        padding: 14px 16px; min-height: 112px;}}
.kpip .kl {{font-size: .8rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: {MUTED};}}
.kpip .kv {{font-size: 1.8rem; font-weight: 800; color: {INK}; line-height: 1.25; margin-top: 2px;}}
.kpip .kn {{font-size: .82rem; color: {MUTED};}}
[data-testid="stRadio"] label, [data-testid="stRadio"] label *,
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label * {{color: {INK} !important;}}
input::placeholder, textarea::placeholder {{color: #9CA3AF !important;}}
</style>
"""


def setup(page_title: str, icon: str, app: str, title: str, subtitle: str, show_icon: bool = True,
          sidebar: str = "auto") -> None:
    """Call once at the top of each app: page config, CSS and the coloured header banner."""
    st.set_page_config(page_title=page_title, page_icon=icon, layout="wide", initial_sidebar_state=sidebar)
    st.markdown(CSS, unsafe_allow_html=True)
    shown = f"{icon} {html.escape(title)}" if show_icon else html.escape(title)
    st.markdown(f'<div class="hero" style="background:{GRADIENTS[app]}"><h1>{shown}</h1>'
                f'<p>{html.escape(subtitle)}</p></div>', unsafe_allow_html=True)
    # credit line, fixed at the bottom of every page
    st.markdown(f'<div class="credit">Designed by {html.escape(DESIGNER)}</div>', unsafe_allow_html=True)


def heading(title: str, subtitle: str = "") -> None:
    """Plain section title with an optional grey line under it (no icons, no numbers)."""
    sub = f'<div class="hsub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(f'<div class="heading">{html.escape(title)}</div>{sub}', unsafe_allow_html=True)


def kpi_plain(col, label: str, value: str, note: str = "") -> None:
    """Calm KPI card: white, red top border, big number, small grey note (no icons)."""
    col.markdown(f'<div class="kpip"><div class="kl">{html.escape(label)}</div><div class="kv">{html.escape(value)}</div>'
                 f'<div class="kn">{html.escape(note)}</div></div>', unsafe_allow_html=True)


def stepper(current: int, labels) -> None:
    """Progress bar of the wizard: finished steps are red with a tick, the current one is outlined."""
    parts = []
    for i, label in enumerate(labels, 1):
        cls = "done" if i < current else "now" if i == current else ""
        dot = "✓" if i < current else str(i)
        parts.append(f'<div class="st {cls}"><div class="dot">{dot}</div><div class="lbl">{html.escape(label)}</div></div>')
    st.markdown(f'<div class="stepper">{"".join(parts)}</div>', unsafe_allow_html=True)


def advice_box(level: str, title: str, action: str, detail: str = "") -> None:
    """Coloured box (red = must fix, amber = please check, blue = for information), text only."""
    extra = f"<br><small>{html.escape(detail)}</small>" if detail else ""
    st.markdown(f'<div class="adv {level}"><b>{html.escape(title)}</b>{html.escape(action)}{extra}</div>',
                unsafe_allow_html=True)


def summary_rows(rows) -> None:
    st.markdown("".join(f'<div class="summary-row"><span>{html.escape(str(k))}</span>'
                        f'<span>{html.escape(str(v))}</span></div>' for k, v in rows), unsafe_allow_html=True)


PLAIN_LABELS = {"SUBMITTED": "Submitted", "AUTO_APPROVED": "Approved", "PENDING_REVIEW": "Under review",
                "APPROVED": "Approved", "REJECTED": "Rejected"}


def badge(status: str, plain: bool = False) -> str:
    """Coloured status pill. plain=True: customer wording, no icon."""
    color = STATUS_COLORS.get(status, "#6B7280")
    label = PLAIN_LABELS.get(status, status) if plain else STATUS_LABELS.get(status, status)
    return f'<span class="badge" style="background:{color}">{label}</span>'


def kpi(col, label: str, value: str, icon: str, color: str) -> None:
    col.markdown(f'<div class="kpi" style="background:{color}"><span class="icon">{icon}</span>'
                 f'<div class="label">{html.escape(label)}</div><div class="value">{html.escape(value)}</div></div>',
                 unsafe_allow_html=True)


def step(number: int, title: str, color: str = RED) -> None:
    st.markdown(f'<div class="step"><div class="num" style="background:{color}">{number}</div>'
                f'<div class="title">{html.escape(title)}</div></div>', unsafe_allow_html=True)


def flag_box(text: str) -> None:
    st.markdown(f'<div class="flag">⚠️ {html.escape(text)}</div>', unsafe_allow_html=True)


def ok_box(text: str) -> None:
    st.markdown(f'<div class="okbox">{html.escape(text)}</div>', unsafe_allow_html=True)


def color_status(df, column: str = "status"):
    """Pandas Styler that paints the status column in its colour (for st.dataframe)."""
    def paint(value):
        c = STATUS_COLORS.get(value)
        return f"background-color: {c}; color: white; font-weight: 700" if c else ""
    return df.style.map(paint, subset=[column]).format(precision=2)


# Group the rules engine's detailed messages into a few readable reasons (for the dashboard chart)
REASON_GROUPS = [
    ("Patient name", "Patient name differs between documents"),
    ("not on the prescription", "Medicine not on the prescription"),
    ("no prescription uploaded", "No prescription uploaded"),
    ("auto-approval limit", "Amount above auto-approval limit"),
    ("Missing", "Missing information"),
    ("No invoice", "No invoice uploaded"),
    ("outside the treatment period", "Document dated outside the treatment period"),
    ("Discharge date is before", "Discharge date before admission"),
    ("Customer edited the total", "Customer changed the AI-read total"),
    ("add up to", "Invoice lines do not add up"),
    ("duplicate", "Possible duplicate claim"),
]


def reason_group(flag: str) -> str:
    for key, label in REASON_GROUPS:
        if key.lower() in flag.lower():
            return label
    return "Other"


def chart(c):
    """Altair chart on a white background with dark labels, whatever the Streamlit theme is."""
    return (c.configure(background="#FFFFFF")
             .configure_view(stroke=None)
             .configure_axis(labelColor=INK, titleColor=INK, gridColor="#E5E7EB", domainColor="#9CA3AF")
             .configure_legend(labelColor=INK, titleColor=INK))
