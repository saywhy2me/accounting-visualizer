"""Aggregations over a normalized transaction DataFrame.

All functions are pure (no I/O, no plotting) so they are easy to unit-test.
They expect the schema produced by `parser.load_transactions`.
"""
from __future__ import annotations

import pandas as pd


def summary_metrics(df: pd.DataFrame) -> dict:
    """Headline totals for the metric cards."""
    credits = df.loc[df["type"] == "credit", "amount"].sum()
    debits = df.loc[df["type"] == "debit", "amount"].sum()
    return {
        "count": int(len(df)),
        "total_credits": float(credits),
        "total_debits": float(debits),
        "net": float(credits - debits),
    }


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Credits, debits, and net grouped by calendar month."""
    g = df.copy()
    g["month"] = g["date"].dt.to_period("M").dt.to_timestamp()
    pivot = (
        g.pivot_table(
            index="month", columns="type", values="amount",
            aggfunc="sum", fill_value=0.0,
        )
        .reset_index()
    )
    for col in ("credit", "debit"):
        if col not in pivot.columns:
            pivot[col] = 0.0
    pivot = pivot.rename(columns={"credit": "credits", "debit": "debits"})
    pivot["net"] = pivot["credits"] - pivot["debits"]
    return pivot[["month", "credits", "debits", "net"]].sort_values("month")


def category_breakdown(df: pd.DataFrame, types: tuple[str, ...] = ("debit",)) -> pd.DataFrame:
    """Total spend (or income) per category, descending."""
    subset = df[df["type"].isin(types)]
    out = (
        subset.groupby("category", as_index=False)["amount"].sum()
        .sort_values("amount", ascending=False)
        .reset_index(drop=True)
    )
    return out


def top_vendors(df: pd.DataFrame, n: int = 10, types: tuple[str, ...] = ("debit",)) -> pd.DataFrame:
    """Largest counterparties by total amount."""
    subset = df[df["type"].isin(types) & (df["vendor"].astype(str).str.len() > 0)]
    out = (
        subset.groupby("vendor", as_index=False)["amount"].sum()
        .sort_values("amount", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
    return out


def running_cashflow(df: pd.DataFrame) -> pd.DataFrame:
    """Cumulative net balance over time (date, balance)."""
    g = df.sort_values("date").copy()
    g["balance"] = g["signed_amount"].cumsum()
    return g[["date", "description", "signed_amount", "balance"]].reset_index(drop=True)
