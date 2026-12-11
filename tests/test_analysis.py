"""Release 2 tests (pandas analysis).

Run from the project folder: python3 -m unittest discover -s tests -v
Expected values were worked out by hand from data/sample_valid.csv.
"""

import hashlib
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from budget_manager import analysis, cli
from budget_manager.validation import DataError, ValidationError

DATA = Path(__file__).parent.parent / "data"
VALID = DATA / "sample_valid.csv"
INVALID = DATA / "sample_invalid.csv"


def load(path):
    return analysis.validate(analysis.load_csv(path))


def write_csv(folder, text, name="t.csv"):
    path = Path(folder) / name
    path.write_text(text, encoding="utf-8")
    return path


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class TestSummaries(unittest.TestCase):

    def setUp(self):
        self.valid, self.invalid = load(VALID)

    def test_overview_normal(self):
        # EUR income: 1800*3 + 150 = 5550 ; EUR expenses = 912.75 + 1038.10 + 1061.14 = 3011.99
        ov = analysis.overview(self.valid).set_index("currency")
        self.assertEqual(len(self.invalid), 0)
        self.assertEqual(ov.loc["EUR", "transactions"], 23)
        self.assertAlmostEqual(ov.loc["EUR", "income"], 5550.00)
        self.assertAlmostEqual(ov.loc["EUR", "expenses"], 3011.99)
        self.assertAlmostEqual(ov.loc["EUR", "balance"], 2538.01)

    def test_currencies_are_not_added_together(self):
        # the 3 USD expenses (22 + 58 + 80 = 160) must not appear in the EUR totals
        ov = analysis.overview(self.valid).set_index("currency")
        self.assertAlmostEqual(ov.loc["USD", "expenses"], 160.00)
        self.assertAlmostEqual(ov.loc["USD", "balance"], -160.00)
        self.assertAlmostEqual(ov.loc["EUR", "expenses"], 3011.99)

    def test_monthly_summary(self):
        monthly = analysis.monthly_summary(self.valid)
        oct_eur = monthly[(monthly["year_month"] == "2026-10") & (monthly["currency"] == "EUR")].iloc[0]
        # October EUR: income 1800 + 150 ; expenses 650+54.10+120+40+35+47.60+91.40
        self.assertAlmostEqual(oct_eur["income"], 1950.00)
        self.assertAlmostEqual(oct_eur["expenses"], 1038.10)
        self.assertAlmostEqual(oct_eur["balance"], 911.90)
        self.assertEqual(list(monthly["year_month"].unique()), ["2026-09", "2026-10", "2026-11"])

    def test_ranking_and_percentage(self):
        pct = analysis.category_percentage(self.valid)
        eur = pct[pct["currency"] == "EUR"]
        # rent is the biggest EUR expense: 650 * 3 = 1950 -> 1950 / 3011.99 = 64.7%
        self.assertEqual(eur.iloc[0]["category"], "rent")
        self.assertAlmostEqual(eur.iloc[0]["total_spent"], 1950.00)
        self.assertEqual(eur.iloc[0]["share_of_expenses"], "64.7%")
        # sorted from highest to lowest
        self.assertEqual(list(eur["total_spent"]), sorted(eur["total_spent"], reverse=True))
        # USD shares use the USD total (160) as denominator: 80 / 160 = 50%
        usd = pct[pct["currency"] == "USD"].set_index("category")
        self.assertEqual(usd.loc["entertainment", "share_of_expenses"], "50.0%")


class TestFilter(unittest.TestCase):

    def setUp(self):
        self.valid, _ = load(VALID)

    def test_filter_month_and_category(self):
        result = analysis.filter_transactions(self.valid, month="2026-10", category="food")
        self.assertEqual(list(result["id"]), ["T011", "T016", "T018"])

    def test_month_boundary(self):
        # 2026-09-30 belongs to September and 2026-10-01 to October
        sep = analysis.filter_transactions(self.valid, month="2026-09")
        octo = analysis.filter_transactions(self.valid, month="2026-10")
        self.assertIn("T008", list(sep["id"]))
        self.assertNotIn("T009", list(sep["id"]))
        self.assertEqual(octo.iloc[0]["id"], "T009")

    def test_bad_filter_values(self):
        with self.assertRaisesRegex(ValidationError, "YYYY-MM"):
            analysis.filter_transactions(self.valid, month="2026-13")
        with self.assertRaisesRegex(ValidationError, "unknown category 'fodo'"):
            analysis.filter_transactions(self.valid, category="fodo")

    def test_zero_expenses_gives_na(self):
        # only salary rows -> total expenses are 0 -> N/A instead of dividing by zero
        income_only = analysis.filter_transactions(self.valid, category="salary")
        pct = analysis.category_percentage(income_only)
        self.assertEqual(len(pct), 1)
        self.assertEqual(pct.iloc[0]["share_of_expenses"], "N/A")
        self.assertEqual(pct.iloc[0]["total_expenses_in_currency"], 0.0)


class TestDataQuality(unittest.TestCase):

    def test_invalid_rows_are_reported_not_used(self):
        before = file_hash(INVALID)
        valid, invalid = load(INVALID)
        self.assertEqual(list(valid["id"]), ["T101", "T102", "T113"])
        reasons = dict(zip(invalid["row"], invalid["reason"]))
        self.assertEqual(reasons[4], "date must be a real date in YYYY-MM-DD format (got '2026-11-31').")
        self.assertEqual(reasons[5], "amount must be > 0 (got -12.00).")
        self.assertEqual(reasons[6], "amount must be a number (got 'abc').")
        self.assertEqual(reasons[12], "amount must be a finite number (got 'inf').")
        # the original file is not changed
        self.assertEqual(file_hash(INVALID), before)

    def test_duplicate_ids_both_flagged(self):
        _, invalid = load(INVALID)
        dup = invalid[invalid["id"] == "T106"]
        self.assertEqual(list(dup["row"]), [7, 8])
        self.assertEqual(list(dup["reason"]), ["duplicate id T106 (also in row 8)",
                                               "duplicate id T106 (also in row 7)"])

    def test_missing_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_csv(folder, "id,date,kind,amount\nT001,2026-09-01,income,10\n")
            with self.assertRaisesRegex(DataError, "missing column\\(s\\): category, currency"):
                analysis.load_csv(path)

    def test_missing_file_and_empty_dataset(self):
        with self.assertRaisesRegex(DataError, "file not found"):
            analysis.load_csv(DATA / "does_not_exist.csv")
        with tempfile.TemporaryDirectory() as folder:
            header_only = write_csv(folder, "id,date,kind,category,amount,currency\n")
            with self.assertRaisesRegex(DataError, "header but no transactions"):
                analysis.load_csv(header_only)
            blank = write_csv(folder, "", "blank.csv")
            with self.assertRaisesRegex(DataError, "is empty"):
                analysis.load_csv(blank)


class TestExport(unittest.TestCase):

    def test_export_and_read_back(self):
        valid, _ = load(VALID)
        with tempfile.TemporaryDirectory() as folder:
            files = analysis.export_reports(valid, folder, VALID)
            self.assertEqual(sorted(f.name for f in files),
                             ["category_ranking.csv", "monthly_summary.csv"])
            monthly = pd.read_csv(Path(folder) / "monthly_summary.csv")
            ranking = pd.read_csv(Path(folder) / "category_ranking.csv")
        self.assertEqual(list(monthly.columns), ["year_month", "currency", "income", "expenses", "balance"])
        self.assertEqual(len(monthly), 4)  # Sep EUR, Oct EUR, Oct USD, Nov EUR
        nov = monthly[monthly["year_month"] == "2026-11"].iloc[0]
        self.assertAlmostEqual(nov["expenses"], 1061.14)
        self.assertAlmostEqual(nov["balance"], 738.86)
        self.assertEqual(ranking.iloc[0]["category"], "rent")
        self.assertEqual(ranking.iloc[0]["share_of_expenses"], "64.7%")

    def test_export_never_overwrites_the_source(self):
        with tempfile.TemporaryDirectory() as folder:
            # a transactions file that happens to be called monthly_summary.csv
            source = write_csv(folder, VALID.read_text(), "monthly_summary.csv")
            before = file_hash(source)
            valid, _ = load(source)
            with self.assertRaisesRegex(DataError, "refusing to overwrite"):
                analysis.export_reports(valid, folder, source)
            self.assertEqual(file_hash(source), before)


class TestReleaseOneFix(unittest.TestCase):
    """Feedback from Practice 1: add/undo must not wipe invalid rows from the file."""

    def test_add_refuses_when_file_has_invalid_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_csv(folder, INVALID.read_text())
            before = file_hash(path)
            with redirect_stdout(io.StringIO()) as out:
                code = cli.main(["--file", str(path), "add", "2026-11-20", "expense", "food", "5"])
            self.assertEqual(code, 1)
            self.assertIn("Nothing was saved", out.getvalue())
            self.assertEqual(file_hash(path), before)


if __name__ == "__main__":
    unittest.main()
