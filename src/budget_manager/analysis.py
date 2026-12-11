"""Release 2: pandas analysis of a transactions CSV.

No printing here. The CLI calls these functions and decides what to show.

Steps:
  1. load_csv          -> raw DataFrame (everything read as text)
  2. validate          -> (valid DataFrame, invalid DataFrame with a reason per row)
  3. overview, monthly_summary, expense_ranking, category_percentage, filter_transactions
  4. export_reports    -> monthly_summary.csv and category_ranking.csv
"""

from pathlib import Path

import pandas as pd

from .models import FIELDS
from .validation import DataError, ValidationError, parse_category, transaction_from_row


# ---------- 1. loading ----------

def load_csv(path):
    """Read the CSV as text so nothing gets converted before we validate it."""
    path = Path(path)
    if not path.exists():
        raise DataError(f"file not found: {path}. Check the path and try again.")
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        raise DataError(f"{path} is empty (no header and no rows).")

    missing = [c for c in FIELDS if c not in df.columns]
    if missing:
        raise DataError(
            f"{path} is missing column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(FIELDS)}."
        )
    if df.empty:
        raise DataError(f"{path} has a header but no transactions.")

    df = df[FIELDS].copy()
    # row number as you would see it in a spreadsheet (row 1 is the header)
    df.insert(0, "row", range(2, len(df) + 2))
    return df


# ---------- 2. validation ----------

def _check_row(row):
    """Same rules as Release 1 (validation.py). Returns '' if OK, else the reason."""
    try:
        transaction_from_row(row.to_dict())
    except ValidationError as e:
        return str(e)
    return ""


def validate(df):
    """Split into valid and invalid rows. Nothing is changed or deleted in the file.

    Duplicate ids: every row that shares an id is marked invalid, because we
    can't know which one is the real transaction.
    """
    df = df.copy()
    df["reason"] = df.apply(_check_row, axis=1)

    ids = df["id"].str.strip()
    dup = ids.duplicated(keep=False) & (ids != "")
    for i in df.index[dup]:
        other_rows = df.loc[dup & (ids == ids[i]) & (df.index != i), "row"].tolist()
        msg = f"duplicate id {ids[i]} (also in row {', '.join(map(str, other_rows))})"
        df.loc[i, "reason"] = f"{df.loc[i, 'reason']}; {msg}" if df.loc[i, "reason"] else msg

    invalid = df[df["reason"] != ""].reset_index(drop=True)
    valid = df[df["reason"] == ""].drop(columns="reason").reset_index(drop=True)

    # clean types for analysis (these values already passed validation)
    valid["id"] = valid["id"].str.strip()
    valid["date"] = pd.to_datetime(valid["date"].str.strip(), format="%Y-%m-%d")
    valid["kind"] = valid["kind"].str.strip().str.lower()
    valid["category"] = valid["category"].str.strip().str.lower()
    valid["amount"] = valid["amount"].astype(float)
    valid["currency"] = valid["currency"].str.strip().str.upper()
    valid["month"] = valid["date"].dt.strftime("%Y-%m")
    return valid, invalid


# ---------- 3. analysis (always per currency) ----------

def _totals(df):
    """income, expenses, balance per currency."""
    t = df.pivot_table(index="currency", columns="kind", values="amount",
                       aggfunc="sum", fill_value=0.0)
    t = t.reindex(columns=["income", "expense"], fill_value=0.0)
    t = t.rename(columns={"expense": "expenses"})
    t["balance"] = t["income"] - t["expenses"]
    return t.round(2)


def overview(valid):
    """Number of transactions, total income, total expenses and balance per currency."""
    totals = _totals(valid)
    totals.insert(0, "transactions", valid.groupby("currency").size())
    return totals.reset_index().rename_axis(None, axis=1)


def monthly_summary(valid):
    """Income, expenses and balance for each year-month (and currency)."""
    rows = []
    for (month, currency), group in valid.groupby(["month", "currency"]):
        t = _totals(group).iloc[0]
        rows.append({"year_month": month, "currency": currency,
                     "income": t["income"], "expenses": t["expenses"],
                     "balance": round(t["balance"], 2)})
    return pd.DataFrame(rows, columns=["year_month", "currency", "income", "expenses", "balance"])


def expense_ranking(valid):
    """Total spending by category per currency, highest first."""
    expenses = valid[valid["kind"] == "expense"]
    ranking = (expenses.groupby(["currency", "category"], as_index=False)["amount"].sum()
               .rename(columns={"amount": "total_spent"}))
    ranking["total_spent"] = ranking["total_spent"].round(2)
    return ranking.sort_values(["currency", "total_spent"], ascending=[True, False]).reset_index(drop=True)


def category_percentage(valid):
    """Each category's share of the total expenses of the same currency.

    Denominator: total expenses in that currency (income is not included).
    If a currency has no expenses at all (total 0), it gets one row with
    share 'N/A' instead of dividing by zero.
    """
    ranking = expense_ranking(valid)
    totals = ranking.groupby("currency")["total_spent"].transform("sum")
    ranking["total_expenses_in_currency"] = totals.round(2)
    ranking["share_of_expenses"] = [
        f"{spent / total * 100:.1f}%" if total > 0 else "N/A"
        for spent, total in zip(ranking["total_spent"], totals)
    ]
    no_expenses = sorted(set(valid["currency"]) - set(ranking["currency"]))
    if no_expenses:
        empty = pd.DataFrame({"currency": no_expenses, "category": "(no expenses)",
                              "total_spent": 0.0, "total_expenses_in_currency": 0.0,
                              "share_of_expenses": "N/A"})
        ranking = pd.concat([ranking, empty], ignore_index=True)
    return ranking.sort_values("currency", kind="stable").reset_index(drop=True)


def filter_transactions(valid, month=None, category=None):
    """Valid transactions for a year-month (YYYY-MM) and/or a category."""
    result = valid
    if month:
        if not pd.Series([month]).str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").iloc[0]:
            raise ValidationError(f"month must look like YYYY-MM (got '{month}').")
        result = result[result["month"] == month]
    if category:
        result = result[result["category"] == parse_category(category)]
    return result.reset_index(drop=True)


# ---------- 4. export ----------

def export_reports(valid, out_dir, source_file):
    """Write monthly_summary.csv and category_ranking.csv to out_dir.

    Refuses to write over the original transactions file.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "monthly_summary.csv": monthly_summary(valid),
        "category_ranking.csv": category_percentage(valid),
    }
    source = Path(source_file).resolve()
    written = []
    for name, table in files.items():
        target = out_dir / name
        if target.resolve() == source:
            raise DataError(f"refusing to overwrite the original file {source_file}.")
        table.to_csv(target, index=False, float_format="%.2f")
        written.append(target)
    return written
