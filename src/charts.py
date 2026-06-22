"""Plotly figure builders. Each takes a DataFrame and returns a Figure."""
from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go

from . import analytics

# A calm, professional palette suitable for financial reporting.
CREDIT_COLOR = "#2e7d32"  # green
DEBIT_COLOR = "#c62828"   # red
ACCENT = "#1565c0"        # blue


def cashflow_chart(df) -> go.Figure:
    flow = analytics.running_cashflow(df)
    fig = px.area(
        flow, x="date", y="balance",
        title="Running Cash Balance",
        labels={"date": "Date", "balance": "Balance ($)"},
    )
    fig.update_traces(line_color=ACCENT, fillcolor="rgba(21,101,192,0.15)")
    fig.add_hline(y=0, line_dash="dot", line_color="gray")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return fig


def monthly_chart(df) -> go.Figure:
    monthly = analytics.monthly_summary(df)
    fig = go.Figure()
    fig.add_bar(x=monthly["month"], y=monthly["credits"], name="Income", marker_color=CREDIT_COLOR)
    fig.add_bar(x=monthly["month"], y=monthly["debits"], name="Expense", marker_color=DEBIT_COLOR)
    fig.update_layout(
        barmode="group",
        title="Monthly Income vs Expense",
        xaxis_title="Month", yaxis_title="Amount ($)",
        margin=dict(t=50, l=10, r=10, b=10),
    )
    return fig


def category_chart(df) -> go.Figure:
    breakdown = analytics.category_breakdown(df)
    fig = px.pie(
        breakdown, names="category", values="amount",
        title="Spending by Category", hole=0.45,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return fig


def vendors_chart(df, n: int = 10) -> go.Figure:
    vendors = analytics.top_vendors(df, n=n)
    fig = px.bar(
        vendors, x="amount", y="vendor", orientation="h",
        title=f"Top {n} Vendors by Spend",
        labels={"amount": "Amount ($)", "vendor": ""},
    )
    fig.update_traces(marker_color=ACCENT)
    fig.update_layout(
        yaxis=dict(autorange="reversed"),
        margin=dict(t=50, l=10, r=10, b=10),
    )
    return fig
