"""Load and save transactions in a CSV file."""

import csv
import os
from pathlib import Path

from .models import FIELDS
from .validation import ValidationError, transaction_from_row


def load(path):
    """Return (transactions, errors). Bad rows are skipped and reported."""
    path = Path(path)
    if not path.exists():
        return [], []

    transactions, errors = [], []
    with open(path, newline="", encoding="utf-8-sig") as f:  # utf-8-sig handles CSVs saved by Excel
        reader = csv.DictReader(f)
        # row 1 is the header, so data starts at row 2
        for row_number, row in enumerate(reader, start=2):
            try:
                tx = transaction_from_row(row)
            except ValidationError as e:
                errors.append(f"Row {row_number}: {e}")
                continue
            if any(t.id == tx.id for t in transactions):
                errors.append(f"Row {row_number}: duplicate id {tx.id}.")
                continue
            transactions.append(tx)
    return transactions, errors


def save(path, transactions):
    """Write to a temp file first, then replace the real file.
    This way a crash during saving can't leave a half-written file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(str(path) + ".tmp")
    with open(temp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for t in transactions:
            writer.writerow(t.to_row())
    os.replace(temp, path)
