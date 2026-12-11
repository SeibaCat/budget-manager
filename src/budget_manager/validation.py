"""Validation: turns raw text into a Transaction or raises a clear error.

Used at the boundaries only (user input in the CLI and rows from the file).
"""

import re
from datetime import date

from .models import CATEGORIES, CURRENCIES, FIELDS, KINDS, Transaction


class ValidationError(ValueError):
    """Error with a message the user can read and act on."""


class DataError(Exception):
    """Problem with a whole file (missing file, missing columns, no data)."""


def parse_id(text):
    # Rule: "T" followed by digits, e.g. T001. next_id() relies on this format.
    tx_id = text.strip()
    if not re.fullmatch(r"T\d+", tx_id):
        raise ValidationError(f"id must be T followed by digits, like T001 (got '{text}').")
    return tx_id


def parse_date(text):
    text = text.strip()
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValidationError(f"date must be a real date in YYYY-MM-DD format (got '{text}').")


def parse_kind(text):
    kind = text.strip().lower()
    if kind not in KINDS:
        raise ValidationError(f"kind must be expense or income (got '{text}').")
    return kind


def parse_category(text):
    # Policy: unknown categories are rejected (not changed to "other"),
    # so a typo like "fodo" doesn't end up in the wrong place.
    category = text.strip().lower()
    if category not in CATEGORIES:
        raise ValidationError(
            f"unknown category '{text}'. Allowed: {', '.join(CATEGORIES)}."
        )
    return category


def parse_amount(text):
    try:
        amount = float(text)
    except ValueError:
        raise ValidationError(f"amount must be a number (got '{text}').")
    if amount != amount or amount in (float("inf"), float("-inf")):  # nan / inf
        raise ValidationError(f"amount must be a finite number (got '{text}').")
    if amount <= 0:
        raise ValidationError(f"amount must be > 0 (got {text}).")
    return amount


def parse_currency(text):
    currency = text.strip().upper()
    if currency not in CURRENCIES:
        raise ValidationError(f"currency must be one of {', '.join(CURRENCIES)} (got '{text}').")
    return currency


def make_transaction(tx_id, date_text, kind, category, amount, currency):
    return Transaction(
        id=tx_id,
        date=parse_date(date_text),
        kind=parse_kind(kind),
        category=parse_category(category),
        amount=parse_amount(amount),
        currency=parse_currency(currency),
    )


def transaction_from_row(row):
    """Validate one CSV row (a dict)."""
    for field in FIELDS:
        if not (row.get(field) or "").strip():
            raise ValidationError(f"{field} is missing.")
    return make_transaction(parse_id(row["id"]), row["date"], row["kind"],
                            row["category"], row["amount"], row["currency"])
