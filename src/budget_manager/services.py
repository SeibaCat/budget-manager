"""Budget logic: add, summarize and undo. No printing or files here."""

from .validation import ValidationError, make_transaction


def next_id(transactions):
    numbers = [int(t.id[1:]) for t in transactions]
    return f"T{max(numbers, default=0) + 1:03d}"


def add_transaction(transactions, date_text, kind, category, amount, currency):
    """Validate the input and add it to the list. Returns the new transaction."""
    tx = make_transaction(next_id(transactions), date_text, kind,
                          category, amount, currency)
    transactions.append(tx)
    return tx


def summarize(transactions):
    """Income, expense and balance per currency (currencies are not mixed)."""
    report = {}
    for t in transactions:
        if t.currency not in report:
            report[t.currency] = {"income": 0.0, "expense": 0.0}
        report[t.currency][t.kind] += t.amount
    for totals in report.values():
        totals["balance"] = round(totals["income"] - totals["expense"], 2)
    return report


def undo_last(transactions):
    """Remove and return the most recently added transaction (highest id)."""
    if not transactions:
        raise ValidationError("nothing to undo.")
    last = max(transactions, key=lambda t: int(t.id[1:]))
    transactions.remove(last)
    return last
