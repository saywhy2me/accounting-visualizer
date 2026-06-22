# Accounting Visualizer

An interactive dashboard that turns a transaction CSV into financial charts —
running cash balance, monthly income vs. expense, spending by category, and top
vendors. Built with **Python + Streamlit + Plotly**.

It reads the same CSV format produced by the companion
[`accounting-tools`](https://github.com/saywhy2me/accounting-tools) project, so
the two work together: reconcile and clean your data there, then visualize it
here.

---

## Features

| View | What it shows |
|---|---|
| **Metric cards** | Transaction count, total income, total expense, net |
| **Running cash balance** | Cumulative net over time (area chart) |
| **Monthly income vs expense** | Grouped bars per calendar month |
| **Spending by category** | Donut chart with auto-inferred categories |
| **Top vendors** | Horizontal bar of largest counterparties |
| **Detail table** | Cleaned, normalized rows + one-click CSV download |
| **Category filter** | Slice every chart by category from the sidebar |

---

## Quick start

```bash
# 1. install dependencies
pip install -r requirements.txt

# 2. launch the dashboard
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. Tick **Use bundled sample data**
to explore immediately, or upload your own CSV in the sidebar.

---

## CSV format

The parser is tolerant: column names are matched case-insensitively and several
aliases are accepted. The minimum required columns are **date**, **description**,
and **amount**.

```csv
date,description,amount,type,reference,vendor
2026-05-01,Office Rent Payment,2500.00,debit,REF-001,Prime Properties LLC
2026-05-02,Client Invoice Payment,8750.00,credit,INV-045,ABC Corp
```

- `type` is optional — if absent, a positive amount is treated as a credit and a
  negative amount as a debit.
- `amount` is normalized to a positive magnitude; direction is carried by `type`
  and the derived `signed_amount`.
- **Category** is inferred from the description (revenue, payroll, tax, expense,
  transfer, other) using the same keyword rules as `accounting-tools`.

---

## Project structure

```
accounting-visualizer/
├── app.py                 # Streamlit dashboard (UI only)
├── requirements.txt
├── data/
│   └── sample_transactions.csv
├── src/
│   ├── parser.py          # tolerant CSV ingestion -> normalized DataFrame
│   ├── analytics.py       # pure aggregations (testable, no I/O)
│   └── charts.py          # Plotly figure builders
└── tests/
    └── test_analytics.py  # 9 unit tests (parser + analytics)
```

The UI (`app.py`), data shaping (`analytics.py`), and rendering (`charts.py`) are
separated so the logic is unit-tested independently of Streamlit.

---

## Running the tests

```bash
python -m pytest -q
```

All 9 tests pass with no running server required.

---

## Design notes

- **Separation of concerns** — parsing, analytics, and charting are independent
  modules; only `app.py` knows about Streamlit.
- **Pure analytics** — every function in `analytics.py` takes a DataFrame and
  returns a DataFrame/dict, making it trivial to test and reuse.
- **Graceful failures** — bad files surface a readable error in the UI instead
  of crashing.
- **No cloud** — runs entirely locally; no accounts or API keys.
