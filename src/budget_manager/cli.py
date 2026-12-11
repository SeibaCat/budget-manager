"""Command-line interface (based on the cli.py example from class).

Release 1 commands (work on data/transactions.csv, or --file):
  python3 budget.py add 2026-09-04 expense food 18.50
  python3 budget.py list
  python3 budget.py report
  python3 budget.py undo
  python3 budget.py menu

Release 2 commands (pandas analysis of any CSV file):
  python3 budget.py analyse data/sample_valid.csv
  python3 budget.py filter data/sample_valid.csv --month 2026-10 --category food
  python3 budget.py export data/sample_valid.csv --out reports
"""

import argparse
from datetime import date

from . import services, storage
from .models import CATEGORIES
from .validation import DataError, ValidationError


# ---------- Release 1 ----------

def load(path):
    transactions, errors = storage.load(path)
    for error in errors:
        print("Warning -", error)
    return transactions, errors


def load_for_saving(path):
    """Load before add/undo. If the file has invalid rows we stop, because
    saving would write only the valid rows and the invalid ones would be lost."""
    transactions, errors = load(path)
    if errors:
        raise ValidationError(
            f"{path} has {len(errors)} invalid row(s) (see warnings above). "
            "Fix them in the file first. Nothing was saved, so no rows were lost."
        )
    return transactions


def show(t):
    return f"{t.id}  {t.date}  {t.kind:<7}  {t.category:<13} {t.amount:>9.2f} {t.currency}"


def do_add(path, date_text, kind, category, amount, currency):
    transactions = load_for_saving(path)
    tx = services.add_transaction(transactions, date_text, kind, category, amount, currency)
    storage.save(path, transactions)
    print("Added:", show(tx))


def do_list(path):
    transactions, _ = load(path)
    if not transactions:
        print("No transactions yet.")
    for t in transactions:
        print(show(t))


def do_report(path):
    transactions, _ = load(path)
    report = services.summarize(transactions)
    if not report:
        print("No transactions yet.")
    for currency, totals in report.items():
        print(f"{currency}: income {totals['income']:.2f} | "
              f"expense {totals['expense']:.2f} | balance {totals['balance']:.2f}")


def do_undo(path):
    # undo reads the file again (not memory) so it also works after a restart
    transactions = load_for_saving(path)
    removed = services.undo_last(transactions)
    storage.save(path, transactions)
    print("Removed:", show(removed))


def menu(path):
    while True:
        print("\n1) Add  2) List  3) Report  4) Undo  5) Quit")
        choice = input("> ").strip()
        try:
            if choice == "1":
                date_text = input("Date (YYYY-MM-DD, empty = today): ").strip() or date.today().isoformat()
                kind = input("Kind (expense/income): ")
                category = input(f"Category ({', '.join(CATEGORIES)}): ")
                amount = input("Amount: ")
                currency = input("Currency (empty = EUR): ").strip() or "EUR"
                do_add(path, date_text, kind, category, amount, currency)
            elif choice == "2":
                do_list(path)
            elif choice == "3":
                do_report(path)
            elif choice == "4":
                do_undo(path)
            elif choice == "5":
                break
            else:
                print("Choose 1-5.")
        except ValidationError as e:
            print("Error:", e)


# ---------- Release 2 (pandas) ----------

def title(text):
    print(f"\n== {text} ==")


def table(df):
    if df.empty:
        print("(nothing to show)")
    else:
        print(df.to_string(index=False, float_format=lambda x: f"{x:.2f}"))


def load_valid(path):
    """Load + validate with pandas and print the data quality report."""
    from . import analysis  # pandas is only needed for the Release 2 commands

    raw = analysis.load_csv(path)
    valid, invalid = analysis.validate(raw)
    title("Data quality")
    print(f"{len(raw)} rows read: {len(valid)} valid, {len(invalid)} invalid "
          f"(invalid rows are left untouched in the file and not used below).")
    for _, r in invalid.iterrows():
        print(f"  Row {r['row']} ({r['id'] or 'no id'}): {r['reason']}")
    if valid.empty:
        raise DataError("there are no valid transactions to analyse.")
    return valid


def do_analyse(path, month=None, category=None):
    from . import analysis

    valid = load_valid(path)
    title("Overview (per currency)")
    table(analysis.overview(valid))
    title("Monthly summary")
    table(analysis.monthly_summary(valid))
    title("Expenses by category, highest first "
          "(share = category total / total expenses in the same currency)")
    table(analysis.category_percentage(valid))
    if month or category:
        do_filter_view(valid, month, category)


def do_filter_view(valid, month, category):
    from . import analysis

    selected = analysis.filter_transactions(valid, month, category)
    label = ", ".join(x for x in [month, category] if x)
    title(f"Filtered view: {label} ({len(selected)} transactions)")
    if selected.empty:
        print("No transactions match this filter.")
        return
    shown = selected[["id", "date", "kind", "category", "amount", "currency"]].copy()
    shown["date"] = shown["date"].dt.strftime("%Y-%m-%d")
    table(shown)
    print()
    table(analysis.overview(selected))
    print()
    table(analysis.category_percentage(selected))


def do_filter(path, month, category):
    if not month and not category:
        raise ValidationError("give --month YYYY-MM and/or --category NAME.")
    valid = load_valid(path)
    do_filter_view(valid, month, category)


def do_export(path, out_dir):
    from . import analysis

    valid = load_valid(path)
    title("Export")
    for file in analysis.export_reports(valid, out_dir, path):
        print("Wrote", file)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Personal budget manager")
    parser.add_argument("--file", default="data/transactions.csv",
                        help="data file for add/list/report/undo/menu")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a transaction")
    add.add_argument("date")
    add.add_argument("kind")
    add.add_argument("category")
    add.add_argument("amount")
    add.add_argument("--currency", default="EUR")

    commands.add_parser("list", help="list transactions")
    commands.add_parser("report", help="totals per currency")
    commands.add_parser("undo", help="remove the last transaction")
    commands.add_parser("menu", help="interactive menu")

    analyse = commands.add_parser("analyse", help="data quality check + pandas summaries")
    analyse.add_argument("csv")
    analyse.add_argument("--month", help="YYYY-MM")
    analyse.add_argument("--category")

    filt = commands.add_parser("filter", help="show transactions for a month and/or category")
    filt.add_argument("csv")
    filt.add_argument("--month", help="YYYY-MM")
    filt.add_argument("--category")

    export = commands.add_parser("export", help="write monthly summary and category ranking CSVs")
    export.add_argument("csv")
    export.add_argument("--out", default="reports", help="output folder (default: reports)")

    args = parser.parse_args(argv)
    try:
        if args.command == "add":
            do_add(args.file, args.date, args.kind, args.category, args.amount, args.currency)
        elif args.command == "list":
            do_list(args.file)
        elif args.command == "report":
            do_report(args.file)
        elif args.command == "undo":
            do_undo(args.file)
        elif args.command == "menu":
            menu(args.file)
        elif args.command == "analyse":
            do_analyse(args.csv, args.month, args.category)
        elif args.command == "filter":
            do_filter(args.csv, args.month, args.category)
        elif args.command == "export":
            do_export(args.csv, args.out)
    except (ValidationError, DataError) as e:
        print("Error:", e)
        return 1
    return 0
