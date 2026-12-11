# Personal Budget Manager: Release 2 (pandas)

A command-line budget manager. Release 1 (Practice 1) lets you add, list, report
and undo transactions saved in a CSV file. Release 2 (Practice 2) adds a pandas
analysis of any transactions CSV: a data quality check, an overview, a monthly
summary, a ranking of expenses by category with percentages, a filtered view,
and CSV exports. Every total is calculated separately for each currency.

**Reviewed commit:** see the last section of this file.

## Setup

Needs Python 3.10+ and pandas. From the `budget-manager` folder:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Commands

Release 2 (analysis of a supplied file):

```bash
# data quality report + overview + monthly summary + category ranking
python3 budget.py analyse data/sample_valid.csv

# same, plus a filtered view
python3 budget.py analyse data/sample_valid.csv --month 2026-10 --category food

# only the filtered view (month and/or category)
python3 budget.py filter data/sample_valid.csv --month 2026-10
python3 budget.py filter data/sample_valid.csv --category food
python3 budget.py filter data/sample_valid.csv --month 2026-10 --category food

# export the monthly summary and the category ranking as CSV files
python3 budget.py export data/sample_valid.csv --out reports

# the file with invalid rows
python3 budget.py analyse data/sample_invalid.csv
```

Release 1 (still works, data file is `data/transactions.csv` or `--file`):

```bash
python3 budget.py add 2026-09-04 expense food 18.50
python3 budget.py add 2026-09-05 expense food 20 --currency USD
python3 budget.py list
python3 budget.py report
python3 budget.py undo
python3 budget.py menu        # interactive menu
```

## Data and validation rules

Schema (same as Practice 1): `id, date, kind, category, amount, currency`.

| Field | Rule |
|---|---|
| id | `T` followed by digits (e.g. `T001`), unique in the file |
| date | a real date in `YYYY-MM-DD` format (`2026-11-31` is rejected) |
| kind | `expense` or `income` |
| category | food, rent, transport, utilities, health, entertainment, shopping, salary, other |
| amount | a finite number greater than 0 (`0`, `-12`, `abc`, `inf`, `nan` are rejected) |
| currency | EUR, USD or GBP |

- Missing columns stop the program with a message listing them.
- A missing file, an empty file and a file with only a header each give a clear message.
- Invalid rows are listed with their row number and the reason. They are **not** used in the
  analysis, and the original file is **never** changed or cleaned.
- Duplicate ids: **all** rows that share an id are marked invalid (see `DESIGN.md`).
- Leading/trailing spaces and upper/lower case in kind, category and currency are accepted
  (`Food ` = `food`) because there is only one possible meaning. Anything else is rejected,
  never guessed (e.g. `fodo` is not turned into `food`).
- Exports never overwrite the transactions file.

Sample files:

- `data/sample_valid.csv`: 26 valid transactions, Sep-Nov 2026, income and expenses,
  7 categories, EUR plus 3 USD expenses from a trip.
- `data/sample_invalid.csv`: 3 valid rows and 11 invalid ones (duplicate id, impossible date,
  negative / text / infinite / missing amount, unknown category, wrong kind, wrong currency, bad id).
- `data/sample_transactions.csv`: the Practice 1 sample, still used by the Release 1 tests.

## Examples (real output)

```text
$ python3 budget.py analyse data/sample_valid.csv

== Data quality ==
26 rows read: 26 valid, 0 invalid (invalid rows are left untouched in the file and not used below).

== Overview (per currency) ==
currency  transactions  income  expenses  balance
     EUR            23 5550.00   3011.99  2538.01
     USD             3    0.00    160.00  -160.00

== Monthly summary ==
year_month currency  income  expenses  balance
   2026-09      EUR 1800.00    912.75   887.25
   2026-10      EUR 1950.00   1038.10   911.90
   2026-10      USD    0.00    160.00  -160.00
   2026-11      EUR 1800.00   1061.14   738.86

== Expenses by category, highest first (share = category total / total expenses in the same currency) ==
currency      category  total_spent  total_expenses_in_currency share_of_expenses
     EUR          rent      1950.00                     3011.99             64.7%
     EUR      shopping       330.99                     3011.99             11.0%
     EUR          food       285.70                     3011.99              9.5%
     EUR     utilities       265.30                     3011.99              8.8%
     EUR     transport       120.00                     3011.99              4.0%
     EUR        health        35.00                     3011.99              1.2%
     EUR entertainment        25.00                     3011.99              0.8%
     USD entertainment        80.00                      160.00             50.0%
     USD     transport        58.00                      160.00             36.2%
     USD          food        22.00                      160.00             13.8%
```

```text
$ python3 budget.py filter data/sample_valid.csv --month 2026-10 --category food
...
== Filtered view: 2026-10, food (3 transactions) ==
  id       date    kind category  amount currency
T011 2026-10-05 expense     food   54.10      EUR
T016 2026-10-22 expense     food   47.60      EUR
T018 2026-10-27 expense     food   22.00      USD
```

```text
$ python3 budget.py analyse data/sample_invalid.csv

== Data quality ==
14 rows read: 3 valid, 11 invalid (invalid rows are left untouched in the file and not used below).
  Row 4 (T103): date must be a real date in YYYY-MM-DD format (got '2026-11-31').
  Row 5 (T104): amount must be > 0 (got -12.00).
  Row 6 (T105): amount must be a number (got 'abc').
  Row 7 (T106): duplicate id T106 (also in row 8)
  Row 8 (T106): duplicate id T106 (also in row 7)
  Row 9 (T107): unknown category 'fodo'. Allowed: food, rent, transport, utilities, health, entertainment, shopping, salary, other.
  Row 10 (T108): kind must be expense or income (got 'spending').
  Row 11 (T109): currency must be one of EUR, USD, GBP (got 'JPY').
  Row 12 (T110): amount must be a finite number (got 'inf').
  Row 13 (T111): amount is missing.
  Row 14 (112): id must be T followed by digits, like T001 (got '112').
...
```

```text
$ python3 budget.py filter data/sample_valid.csv --category fodo
...
Error: unknown category 'fodo'. Allowed: food, rent, transport, utilities, health, entertainment, shopping, salary, other.

$ python3 budget.py analyse missing.csv
Error: file not found: missing.csv. Check the path and try again.
```

The exported files from `data/sample_valid.csv` are in `reports/`:
`monthly_summary.csv` (year_month, currency, income, expenses, balance) and
`category_ranking.csv` (currency, category, total_spent, total_expenses_in_currency, share_of_expenses).

**Percentage denominator:** a category's share is its total divided by the total expenses
**in the same currency**. Income is not part of the denominator. If a currency has no
expenses (for example when filtering on `salary`), the share is shown as `N/A`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

22 tests (7 from Release 1 in `tests/test_budget.py`, 15 new in `tests/test_analysis.py`).
The expected values were worked out by hand from the sample files. The Release 2 ones:

- **Normal summary:** EUR income 5550.00, expenses 3011.99, balance 2538.01; October EUR
  1950.00 / 1038.10 / 911.90; rent is first with 64.7%.
- **Currency separation:** the 160.00 of USD expenses is not in the EUR total.
- **Filter:** October + food returns exactly T011, T016, T018.
- **Boundary:** 2026-09-30 is in September and 2026-10-01 in October; zero expenses gives `N/A`;
  bad month (`2026-13`) and unknown category give errors.
- **Invalid data:** the invalid sample keeps only T101, T102, T113; exact reasons for the bad
  date and amounts; both T106 rows are flagged; the file is byte-for-byte unchanged.
- **Schema / empty:** missing columns are listed; missing file, empty file and header-only file.
- **Export / read-back:** the exported CSVs are read back with pandas and the values match;
  export refuses to overwrite the source file.
- **Practice 1 feedback:** `add` on a file with invalid rows stops and leaves the file unchanged.

## Interpretation (sample_valid.csv)

1. **Rent dominates spending:** 1950.00 EUR out of 3011.99 EUR of expenses, **64.7%**. The next
   category (shopping, 330.99 EUR) is only 11.0%, so cutting small categories would change little.
2. **November had the smallest surplus:** the EUR balance went from 911.90 in October to
   **738.86** in November, mainly because of a 210.99 EUR shopping expense (T025).
   Over the three months, 2538.01 EUR of the 5550.00 EUR income was left (45.7%).

**Limitation:** this is a small made-up sample for testing (26 transactions, 3 months), and the 3 USD
expenses can't be compared with the EUR ones because there is no exchange rate. The numbers
show that the analysis works, not how a real person spends.

## Known limitations

- No currency conversion: each currency is reported on its own.
- Only one file and one user; no editing of a specific transaction (Release 1 undo only
  removes the last one).
- If a file has invalid rows, `add` and `undo` refuse to save until they are fixed
  (on purpose, so no rows are lost), which means you have to fix the file by hand.
- Percentages are rounded to one decimal, so they may not add up to exactly 100.0%.
- Release 2 reads the whole file into memory, which is fine for a personal budget.

## Project structure

```text
budget-manager/
├── budget.py                  # entry point: python3 budget.py --help
├── requirements.txt           # pandas
├── data/                      # sample CSV files
├── reports/                   # exported examples
├── src/budget_manager/
│   ├── models.py              # schema and allowed values
│   ├── validation.py          # rules + clear error messages (used by both releases)
│   ├── services.py            # Release 1 budget logic
│   ├── storage.py             # Release 1 load/save
│   ├── analysis.py            # Release 2 pandas analysis and export
│   └── cli.py                 # commands (no calculations here)
└── tests/
```

## Reviewed version

Code commit: `d8c7eef9170f105942fdec77cf62b7653e34a7ba`

The only commit after it adds this section to the README.
