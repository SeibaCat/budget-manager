# Personal Budget Manager: Release 1

A simple command-line budget manager. You can add income and expenses, list them,
see a report and undo the last one. Everything is saved in a CSV file
(`data/transactions.csv`). It only needs Python 3.

## Setup

Nothing needs installing. Just open a terminal in the `budget-manager` folder.

## Run

```bash
python3 budget.py add 2026-09-01 income salary 1800
python3 budget.py add 2026-09-04 expense food 18.50
python3 budget.py add 2026-09-05 expense food 20 --currency USD
python3 budget.py list
python3 budget.py report
python3 budget.py undo
python3 budget.py menu        # interactive menu
```

## Example

```text
$ python3 budget.py add 2026-09-04 expense fodo 3
Error: unknown category 'fodo'. Allowed: food, rent, transport, utilities, health, entertainment, shopping, salary, other.

$ python3 budget.py report
EUR: income 1800.00 | expense 18.50 | balance 1781.50
```

Sample data with valid and invalid rows:

```bash
python3 budget.py --file data/sample_transactions.csv list
```

This shows the 4 valid rows plus a warning for each bad row
(negative amount, unknown category, impossible date, amount that isn't a number).

## Test

```bash
python3 -m unittest discover -s tests -v
```

There are 7 tests:

- **Normal case:** add three transactions and check the balance is 1131.50.
- **Boundary cases:** an amount of `0` is rejected while `0.01` is accepted; the impossible date `2026-09-31` is rejected; an unknown category is rejected.
- **Malformed input:** the bad rows in the sample file are reported with their row number.
- **Persistence:** a save/load round-trip, and undo after reloading the file (the stretch goal).

## Validation rules

- **date:** a real date in `YYYY-MM-DD` format.
- **kind:** `expense` or `income`.
- **category:** must be in the list. Unknown categories are rejected, not changed to "other".
- **amount:** a number greater than 0.
- **currency:** EUR, USD or GBP. Each currency is reported separately.

## Known limitations

- There is no way to edit or delete a specific transaction; undo only removes the last one.
- There is no currency conversion.
- There is only one data file and one user.
- If the data file itself has bad rows, they are skipped with a warning and disappear the next time the file is saved.

## Reflection

- **What did I verify?** That the sample file gives 4 valid rows and errors like `Row 5: amount must be > 0 (got -12.00).`, checked in `test_sample_file_bad_rows_are_reported`.
- **Which boundary changed my design?** Undo after a restart. Undo was going to just remove the item from the list in memory. To keep the file correct, it now reloads the file, removes the transaction with the highest id and saves again.
- **What would I refactor next?** The `menu` function in `cli.py` has all the input prompts inside one loop. I would split them into smaller functions and add edit/delete in Release 2.
