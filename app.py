"""Accounting Visualizer — interactive dashboard for transaction CSVs.

Run with:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src import analytics, charts
from src.parser import load_transactions

SAMPLE = Path(__file__).parent / "data" / "sample_transactions.csv"

st.set_page_config(page_title="Accounting Visualizer", page_icon="📊", layout="wide")
st.title("📊 Accounting Visualizer")
st.caption("Upload a transaction CSV (date, description, amount, [type, vendor]) to explore it visually.")

# --- Data source -----------------------------------------------------------
with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload transactions CSV", type="csv")
    use_sample = st.checkbox("Use bundled sample data", value=uploaded is None)

source = None
if uploaded is not None and not use_sample:
    source = uploaded
elif use_sample and SAMPLE.exists():
    source = SAMPLE

if source is None:
    st.info("Upload a CSV in the sidebar, or tick **Use bundled sample data** to explore.")
    st.stop()

try:
    df = load_transactions(source)
except Exception as exc:  # surface parsing problems to the user, don't crash
    st.error(f"Could not read that file: {exc}")
    st.stop()

# --- Filters ---------------------------------------------------------------
with st.sidebar:
    st.header("Filters")
    categories = sorted(df["category"].unique())
    chosen = st.multiselect("Categories", categories, default=categories)
    df = df[df["category"].isin(chosen)] if chosen else df

if df.empty:
    st.warning("No transactions match the current filters.")
    st.stop()

# --- Metric cards ----------------------------------------------------------
m = analytics.summary_metrics(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Transactions", f"{m['count']:,}")
c2.metric("Total Income", f"${m['total_credits']:,.2f}")
c3.metric("Total Expense", f"${m['total_debits']:,.2f}")
c4.metric("Net", f"${m['net']:,.2f}", delta=f"{m['net']:,.2f}")

# --- Charts ----------------------------------------------------------------
st.plotly_chart(charts.cashflow_chart(df), use_container_width=True)

left, right = st.columns(2)
left.plotly_chart(charts.monthly_chart(df), use_container_width=True)
right.plotly_chart(charts.category_chart(df), use_container_width=True)

st.plotly_chart(charts.vendors_chart(df), use_container_width=True)

# --- Detail table + download ----------------------------------------------
st.subheader("Transaction detail")
st.dataframe(df, use_container_width=True, hide_index=True)
st.download_button(
    "Download cleaned CSV",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="transactions_cleaned.csv",
    mime="text/csv",
)
