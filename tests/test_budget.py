"""Run from the project folder: python3 -m unittest discover -s tests -v"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from budget_manager import services, storage
from budget_manager.validation import ValidationError

SAMPLE = Path(__file__).parent.parent / "data" / "sample_transactions.csv"


class TestBudget(unittest.TestCase):

    # --- normal case ---
    def test_add_and_report(self):
        # expected: 1800 - 650 - 18.50 = 1131.50
        txs = []
        services.add_transaction(txs, "2026-09-01", "income", "salary", "1800", "EUR")
        services.add_transaction(txs, "2026-09-02", "expense", "rent", "650", "EUR")
        services.add_transaction(txs, "2026-09-04", "expense", "food", "18.50", "EUR")
        self.assertEqual([t.id for t in txs], ["T001", "T002", "T003"])
        self.assertEqual(services.summarize(txs)["EUR"]["balance"], 1131.50)

    # --- boundary cases ---
    def test_amount_zero_rejected_but_one_cent_ok(self):
        txs = []
        with self.assertRaises(ValidationError):
            services.add_transaction(txs, "2026-09-04", "expense", "food", "0", "EUR")
        tx = services.add_transaction(txs, "2026-09-04", "expense", "food", "0.01", "EUR")
        self.assertEqual(tx.amount, 0.01)

    def test_impossible_date_rejected(self):
        with self.assertRaises(ValidationError):
            services.add_transaction([], "2026-09-31", "expense", "food", "5", "EUR")

    def test_unknown_category_rejected(self):
        with self.assertRaisesRegex(ValidationError, "unknown category 'fodo'"):
            services.add_transaction([], "2026-09-04", "expense", "fodo", "5", "EUR")

    # --- malformed input file ---
    def test_sample_file_bad_rows_are_reported(self):
        txs, errors = storage.load(SAMPLE)
        self.assertEqual([t.id for t in txs], ["T001", "T002", "T003", "T008"])
        self.assertEqual(len(errors), 4)
        self.assertIn("Row 5: amount must be > 0 (got -12.00).", errors)

    # --- persistence ---
    def test_save_and_load_round_trip(self):
        txs = []
        services.add_transaction(txs, "2026-09-04", "expense", "food", "18.50", "EUR")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.csv"
            storage.save(path, txs)
            loaded, errors = storage.load(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, txs)

    # --- stretch: undo after a restart ---
    def test_undo_after_reload(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.csv"
            txs = []
            services.add_transaction(txs, "2026-09-01", "income", "salary", "100", "EUR")
            services.add_transaction(txs, "2026-09-02", "expense", "food", "5", "EUR")
            storage.save(path, txs)

            # "restart": load from the file again, then undo and save
            txs, _ = storage.load(path)
            removed = services.undo_last(txs)
            storage.save(path, txs)

            self.assertEqual(removed.id, "T002")
            self.assertEqual([t.id for t in storage.load(path)[0]], ["T001"])


if __name__ == "__main__":
    unittest.main()
