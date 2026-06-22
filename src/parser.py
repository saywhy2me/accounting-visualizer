"""Tolerant CSV ingestion for accounting transaction data.

Accepts any CSV with (at minimum) a date, description, and amount column.
Column names are matched case-insensitively, mirroring the format produced by
the sibling `accounting-tools` project so the two interoperate.
"""
from __future__ import annotations

import pandas as pd

# Canonical column -> list of accepted aliases (lower-cased, stripped).
_COLUMN_ALIASES: dict[str, list[str]] = {
    "date": ["date", "transaction date", "posted", "posting date"],
    "description": ["description", "desc", "memo", "details", "narrative"],
    "amount": ["amount", "amt", "value", "total"],
    "type": ["type", "dr/cr", "direction"],
    "reference": ["reference", "ref", "ref no", "reference number"],
    "vendor": ["vendor", "payee", "merchant", "counterparty"],
}

# Category inference keywords (kept in sync with accounting-tools).
_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "revenue": ("invoice", "payment received", "sales", "deposit", "revenue", "consulting"),
    "payroll": ("salary", "payroll", "wages", "compensation"),
    "tax": ("tax", "irs", "hmrc", "vat", "gst"),
    "expense": ("supplies", "rent", "utilities", "software", "subscription",
                "marketing", "ads", "internet", "phone", "electricity"),
    "transfer": ("transfer", "wire", "ach", "interbank", "savings"),
}

_CREDIT_TOKENS = {"credit", "cr", "deposit", "in"}
_DEBIT_TOKENS = {"debit", "dr", "withdrawal", "out"}


def _resolve_columns(columns: list[str]) -> dict[str, str]:
    """Map canonical names to the actual column names present in the file."""
    lookup = {c.strip().lower(): c for c in columns}
    resolved: dict[str, str] = {}
    for canonical, aliases in _COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                resolved[canonical] = lookup[alias]
                break
    return resolved


def infer_category(description: str) -> str:
    text = (description or "").lower()
    for category, keywords in _CATEGORY_KEYWORDS.items():
        if any(k in text for k in keywords):
            return category
    return "other"


def _infer_type(row_type: object, amount: float) -> str:
    if isinstance(row_type, str) and row_type.strip():
        token = row_type.strip().lower()
        if token in _CREDIT_TOKENS:
            return "credit"
        if token in _DEBIT_TOKENS:
            return "debit"
    # Fall back to sign: positive -> credit, negative -> debit.
    return "credit" if amount >= 0 else "debit"


def load_transactions(source) -> pd.DataFrame:
    """Read a transaction CSV (path or file-like) into a normalized DataFrame.

    Returns columns: date, description, amount, type, category, vendor,
    reference, signed_amount. `amount` is always the positive magnitude;
    `signed_amount` is positive for credits and negative for debits.
    """
    raw = pd.read_csv(source)
    if raw.empty:
        raise ValueError("CSV file contains no rows.")

    cols = _resolve_columns(list(raw.columns))
    for required in ("date", "description", "amount"):
        if required not in cols:
            raise ValueError(
                f"Could not find a '{required}' column. "
                f"Found columns: {', '.join(raw.columns)}"
            )

    df = pd.DataFrame()
    df["date"] = pd.to_datetime(raw[cols["date"]], errors="coerce")
    df["description"] = raw[cols["description"]].astype(str).str.strip()
    df["amount"] = pd.to_numeric(raw[cols["amount"]], errors="coerce")

    df["vendor"] = (
        raw[cols["vendor"]].astype(str).str.strip() if "vendor" in cols else ""
    )
    df["reference"] = (
        raw[cols["reference"]].astype(str).str.strip() if "reference" in cols else ""
    )
    raw_type = raw[cols["type"]] if "type" in cols else pd.Series([None] * len(raw))

    # Drop rows that failed to parse a date or amount.
    df = df.assign(_raw_type=raw_type.values)
    df = df.dropna(subset=["date", "amount"]).reset_index(drop=True)
    if df.empty:
        raise ValueError("No valid rows after parsing (check date/amount columns).")

    df["type"] = [
        _infer_type(t, a) for t, a in zip(df["_raw_type"], df["amount"])
    ]
    df["amount"] = df["amount"].abs()
    df["category"] = df["description"].map(infer_category)
    df["signed_amount"] = df.apply(
        lambda r: r["amount"] if r["type"] == "credit" else -r["amount"], axis=1
    )

    return df.drop(columns=["_raw_type"]).sort_values("date").reset_index(drop=True)
