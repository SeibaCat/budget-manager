"""Command-line interface (based on the cli.py example from class).

Usage (from the project folder):
  python3 budget.py add 2026-09-04 expense food 18.50
  python3 budget.py list
  python3 budget.py report
  python3 budget.py undo
  python3 budget.py menu
"""

import argparse
from datetime import date

from . import services, storage
from .models import CATEGORIES
from .validation import ValidationError


def load(path):
    transactions, errors = storage.load(path)
    for error in errors:
        print("Warning -", error)
    return transactions


def show(t):
    return f"{t.id}  {t.date}  {t.kind:<7}  {t.category:<13} {t.amount:>9.2f} {t.currency}"


def do_add(path, date_text, kind, category, amount, currency):
    transactions = load(path)
    tx = services.add_transaction(transactions, date_text, kind, category, amount, currency)
    storage.save(path, transactions)
    print("Added:", show(tx))


def do_list(path):
    transactions = load(path)
    if not transactions:
        print("No transactions yet.")
    for t in transactions:
        print(show(t))


def do_report(path):
    report = services.summarize(load(path))
    if not report:
        print("No transactions yet.")
    for currency, totals in report.items():
        print(f"{currency}: income {totals['income']:.2f} | "
              f"expense {totals['expense']:.2f} | balance {totals['balance']:.2f}")


def do_undo(path):
    # undo reads the file again (not memory) so it also works after a restart
    transactions = load(path)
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="Personal budget manager")
    parser.add_argument("--file", default="data/transactions.csv")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add")
    add.add_argument("date")
    add.add_argument("kind")
    add.add_argument("category")
    add.add_argument("amount")
    add.add_argument("--currency", default="EUR")

    commands.add_parser("list")
    commands.add_parser("report")
    commands.add_parser("undo")
    commands.add_parser("menu")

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
    except ValidationError as e:
        print("Error:", e)
        return 1
    return 0
