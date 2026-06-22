"""Unit tests for the parser and analytics layer (no Streamlit needed)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import analytics  # noqa: E402
from src.parser import infer_category, load_transactions  # noqa: E402

SAMPLE = ROOT / "data" / "sample_transactions.csv"


@pytest.fixture(scope="module")
def df():
    return load_transactions(SAMPLE)


def test_loads_all_rows(df):
    assert len(df) == 25
    assert set(["date", "amount", "type", "category", "signed_amount"]).issubset(df.columns)


def test_amount_is_positive_magnitude(df):
    assert (df["amount"] >= 0).all()


def test_signed_amount_matches_type(df):
    credits = df[df["type"] == "credit"]
    debits = df[df["type"] == "debit"]
    assert (credits["signed_amount"] > 0).all()
    assert (debits["signed_amount"] < 0).all()


def test_summary_metrics_balance(df):
    m = analytics.summary_metrics(df)
    assert m["count"] == 25
    assert m["net"] == pytest.approx(m["total_credits"] - m["total_debits"])


def test_category_inference():
    assert infer_category("Payroll - May Week 1") == "payroll"
    assert infer_category("Federal Tax Payment Q1") == "tax"
    assert infer_category("Client Invoice Payment") == "revenue"
    assert infer_category("Bank Transfer to Savings") == "transfer"
    assert infer_category("Something unmapped") == "other"


def test_monthly_summary_shape(df):
    monthly = analytics.monthly_summary(df)
    assert list(monthly.columns) == ["month", "credits", "debits", "net"]
    assert len(monthly) == 3  # March, April, May
    assert (monthly["net"] == monthly["credits"] - monthly["debits"]).all()


def test_running_cashflow_is_cumulative(df):
    flow = analytics.running_cashflow(df)
    assert flow["balance"].iloc[-1] == pytest.approx(df["signed_amount"].sum())


def test_top_vendors_sorted(df):
    vendors = analytics.top_vendors(df, n=5)
    assert len(vendors) <= 5
    assert vendors["amount"].is_monotonic_decreasing


def test_missing_required_column_raises(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("foo,bar\n1,2\n")
    with pytest.raises(ValueError):
        load_transactions(bad)
