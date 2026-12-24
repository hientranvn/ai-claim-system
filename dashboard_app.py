"""APP 4 - Management dashboard: volumes, amounts over time, customers, speed, review reasons.

Run: streamlit run dashboard_app.py --server.port 8503
"""
import json
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from shared import db, ui
from shared.config import APPROVED, AUTO_APPROVED, PENDING_REVIEW, REJECTED, SUBMITTED

ui.setup("Claims dashboard", "📊", "dashboard", "Claims dashboard",
         "Volumes, amounts, customers and how fast claims are decided.", show_icon=False)

raw = pd.DataFrame(db.get_claims_for_dashboard())
if raw.empty:
    st.info("No claims yet.")
    st.stop()

# ---------------------------------------------------------------- prepare the data
raw["created"] = pd.to_datetime(raw["created_at"])
raw["day"] = raw["created"].dt.normalize()
raw["decided"] = pd.to_datetime(raw["decided_at"], errors="coerce")
raw["client"] = raw["customer_name"].fillna(raw["patient_name"]).fillna("Unknown")
raw["claim_type"] = raw["claim_type"].fillna("other")
raw["total_amount"] = raw["total_amount"].fillna(0.0)
OUTCOME = {AUTO_APPROVED: "Approved", APPROVED: "Approved", REJECTED: "Rejected",
           PENDING_REVIEW: "Under review", SUBMITTED: "Under review"}
raw["outcome"] = raw["status"].map(OUTCOME).fillna("Under review")
OUTCOME_COLORS = alt.Scale(domain=["Approved", "Under review", "Rejected"], range=["#15803D", "#B45309", ui.RED])
WAIT_ORDER = ["Today", "1-2 days", "3-5 days", "Over 5 days"]

# ---------------------------------------------------------------- filters
f1, f2, f3, f4 = st.columns([1.2, 2, 2, 0.8], vertical_alignment="bottom")
period = f1.selectbox("Period", ["Last 7 days", "Last 30 days", "Last 90 days", "All time"], index=1)
types = f2.multiselect("Claim type", sorted(raw["claim_type"].unique()), placeholder="All types")
clients = f3.multiselect("Client", sorted(raw["client"].unique()), placeholder="All clients")
if f4.button("Refresh", width="stretch"):
    st.rerun()

df = raw.copy()
if period != "All time":
    days = int(period.split()[1])
    df = df[df["day"] >= pd.Timestamp(date.today() - timedelta(days=days - 1))]
if types:
    df = df[df["claim_type"].isin(types)]
if clients:
    df = df[df["client"].isin(clients)]
if df.empty:
    st.info("No claims for these filters.")
    st.stop()

# ---------------------------------------------------------------- KPIs
final = df[df["status"].isin([AUTO_APPROVED, APPROVED, REJECTED])]
auto_rate = (final["status"] == AUTO_APPROVED).mean() if len(final) else 0
claimed = df["total_amount"].sum()
approved_amt = df.loc[df["outcome"] == "Approved", "total_amount"].sum()
officer = final[final["status"].isin([APPROVED, REJECTED])]
hours = ((officer["decided"] - officer["created"]).dt.total_seconds() / 3600).dropna()
k = st.columns(5)
ui.kpi_plain(k[0], "Claims", f"{len(df):,}", f"from {df['client'].nunique()} clients")
ui.kpi_plain(k[1], "Amount claimed", f"{claimed:,.0f}", f"average {df['total_amount'].mean():,.0f} per claim")
ui.kpi_plain(k[2], "Amount approved", f"{approved_amt:,.0f}", f"{approved_amt / max(claimed, 1):.0%} of claimed")
ui.kpi_plain(k[3], "Auto-approved", f"{auto_rate:.0%}", "of decided claims")
ui.kpi_plain(k[4], "Waiting for officer", f"{(df['outcome'] == 'Under review').sum()}",
             f"officers decide in {hours.mean():.0f} h on average" if len(hours) else "no officer decisions yet")
st.write("")


def box(title: str, subtitle: str = ""):
    """Bordered section with a plain heading; use as `with box(...):`."""
    c = st.container(border=True)
    with c:
        ui.heading(title, subtitle)
    return c


def show(chart, height=280):
    st.altair_chart(ui.chart(chart.properties(height=height)), width="stretch", theme=None)


# ---------------------------------------------------------------- 1. claim amount over days
with box("Claim amount over days", "Bars: amount per day, split by outcome. Line: 7-day average."):
    daily = df.groupby(["day", "outcome"], as_index=False)["total_amount"].sum()
    all_days = pd.date_range(df["day"].min(), df["day"].max(), freq="D")
    total = df.groupby("day")["total_amount"].sum().reindex(all_days, fill_value=0).rename_axis("day")
    trend = total.rolling(7, min_periods=1).mean().rename("avg7").reset_index()
    bars = alt.Chart(daily).mark_bar(size=12).encode(
        x=alt.X("day:T", title=None, axis=alt.Axis(format="%d %b", labelAngle=0, tickCount=10)),
        y=alt.Y("total_amount:Q", title="Amount (SGD)", stack=True),
        color=alt.Color("outcome:N", scale=OUTCOME_COLORS, legend=alt.Legend(title=None, orient="top")),
        tooltip=[alt.Tooltip("day:T", format="%d %b %Y"), "outcome",
                 alt.Tooltip("total_amount:Q", format=",.2f", title="amount")])
    line = alt.Chart(trend).mark_line(color="#1A1A1A", strokeWidth=2).encode(
        x="day:T", y="avg7:Q",
        tooltip=[alt.Tooltip("day:T", format="%d %b"), alt.Tooltip("avg7:Q", format=",.0f", title="7-day average")])
    show(bars + line, 300)

# ---------------------------------------------------------------- 2. clients + claim types
left, right = st.columns([3, 2])
by_client = (df.groupby("client").agg(avg=("total_amount", "mean"), claims=("claim_id", "count"),
                                      total=("total_amount", "sum")).reset_index()
             .sort_values("avg", ascending=False).head(10))
row_h = max(220, 34 * len(by_client))
with left:
    with box("Average claim amount by client", "Top 10 clients by average amount. Number = claims."):
        base_c = alt.Chart(by_client).encode(y=alt.Y("client:N", sort="-x", title=None,
                                                     axis=alt.Axis(labelLimit=220)))
        show(base_c.mark_bar(color=ui.RED, cornerRadiusEnd=4, size=18).encode(
                 x=alt.X("avg:Q", title="Average amount (SGD)"),
                 tooltip=["client", alt.Tooltip("avg:Q", format=",.2f", title="average"), "claims",
                          alt.Tooltip("total:Q", format=",.2f", title="total")])
             + base_c.mark_text(align="left", dx=4, color="#4B5563").encode(x="avg:Q", text="claims:Q"), row_h)
with right:
    with box("Amount by claim type"):
        by_type = df.groupby("claim_type", as_index=False)["total_amount"].sum()
        show(alt.Chart(by_type).mark_arc(innerRadius=60, cornerRadius=3).encode(
            theta="total_amount:Q",
            color=alt.Color("claim_type:N", scale=alt.Scale(range=ui.CHART_COLORS),
                            legend=alt.Legend(title=None, orient="bottom", columns=3)),
            tooltip=["claim_type", alt.Tooltip("total_amount:Q", format=",.2f", title="amount")]), row_h)

# ---------------------------------------------------------------- 3. automation + providers
left, right = st.columns(2)
with left:
    with box("Auto-approval rate by week", "Share of decided claims approved without a person."):
        if len(final):
            wk = final.assign(week=final["created"].dt.to_period("W").dt.start_time)
            wk = wk.groupby("week").agg(rate=("status", lambda s: (s == AUTO_APPROVED).mean()),
                                        claims=("claim_id", "count")).reset_index()
            show(alt.Chart(wk).mark_line(point=True, color=ui.RED, strokeWidth=3).encode(
                x=alt.X("week:T", title=None, axis=alt.Axis(format="%d %b")),
                y=alt.Y("rate:Q", title=None, axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
                tooltip=[alt.Tooltip("week:T", format="week of %d %b"), alt.Tooltip("rate:Q", format=".0%"),
                         "claims"]), 240)
        else:
            st.caption("No decided claims yet.")
with right:
    with box("Top hospitals and clinics", "By amount claimed."):
        prov = (df.assign(provider=df["hospital"].fillna("Unknown").str.title())
                  .groupby("provider").agg(total=("total_amount", "sum"), claims=("claim_id", "count"))
                  .reset_index().sort_values("total", ascending=False).head(8))
        show(alt.Chart(prov).mark_bar(color="#374151", cornerRadiusEnd=4, size=16).encode(
            y=alt.Y("provider:N", sort="-x", title=None, axis=alt.Axis(labelLimit=240)),
            x=alt.X("total:Q", title="Amount (SGD)"),
            tooltip=["provider", alt.Tooltip("total:Q", format=",.2f", title="amount"), "claims"]), 240)

# ---------------------------------------------------------------- 4. reviews
left, right = st.columns(2)
with left:
    with box("Most common reasons for manual review"):
        reasons = [ui.reason_group(f) for flags in df["flags"].dropna() for f in json.loads(flags)]
        if reasons:
            r = pd.Series(reasons).value_counts().rename_axis("reason").reset_index(name="claims")
            show(alt.Chart(r).mark_bar(color=ui.RED, cornerRadiusEnd=4, size=16).encode(
                y=alt.Y("reason:N", sort="-x", title=None, axis=alt.Axis(labelLimit=300)),
                x=alt.X("claims:Q", title="Claims", axis=alt.Axis(tickMinStep=1, format="d")),
                tooltip=["reason", "claims"]), max(160, 34 * len(r)))
        else:
            st.caption("No claims needed a manual review.")
with right:
    with box("Review queue by waiting time", "Claims still waiting for an officer."):
        q = df[df["status"] == PENDING_REVIEW].copy()
        if len(q):
            age = (pd.Timestamp.now() - q["created"]).dt.days
            q["waiting"] = pd.cut(age, [-1, 0, 2, 5, 10_000], labels=WAIT_ORDER)
            qa = q.groupby("waiting", observed=False)["claim_id"].count().reset_index(name="claims")
            show(alt.Chart(qa).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=40).encode(
                x=alt.X("waiting:N", title=None, sort=WAIT_ORDER, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("claims:Q", title="Claims", axis=alt.Axis(tickMinStep=1, format="d")),
                color=alt.Color("waiting:N", legend=None, sort=WAIT_ORDER,
                                scale=alt.Scale(domain=WAIT_ORDER, range=["#9CA3AF", "#F59E0B", "#B45309", ui.RED])),
                tooltip=["waiting", "claims"]), 200)
        else:
            st.caption("The review queue is empty.")

# ---------------------------------------------------------------- table + export
with st.expander("All claims in this view"):
    cols = ["claim_id", "created_at", "client", "patient_name", "claim_type", "hospital", "total_amount", "status"]
    st.dataframe(ui.color_status(df[cols]), width="stretch", hide_index=True)
st.download_button("Download this view (CSV)",
                   df.drop(columns=["created", "day", "decided"]).to_csv(index=False).encode("utf-8"),
                   "claims.csv", "text/csv")
