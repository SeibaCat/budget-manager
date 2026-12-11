"""Transaction schema and the allowed values for each field."""

from dataclasses import dataclass
from datetime import date

KINDS = ["expense", "income"]
CATEGORIES = ["food", "rent", "transport", "utilities", "health",
              "entertainment", "shopping", "salary", "other"]
CURRENCIES = ["EUR", "USD", "GBP"]

# column order in the CSV file
FIELDS = ["id", "date", "kind", "category", "amount", "currency"]


@dataclass
class Transaction:
    id: str          # e.g. "T001"
    date: date       # e.g. 2026-09-04
    kind: str        # "expense" or "income"
    category: str    # one of CATEGORIES
    amount: float    # always > 0
    currency: str    # e.g. "EUR"

    def to_row(self):
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "kind": self.kind,
            "category": self.category,
            "amount": f"{self.amount:.2f}",
            "currency": self.currency,
        }
