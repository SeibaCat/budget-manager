# AI disclosure

## 1. Tool and what it generated or modified

I used **Claude (Anthropic)** for Release 2.

- **Generated parts of:** `src/budget_manager/analysis.py`, the Release 2 commands in
  `cli.py` (`analyse`, `filter`, `export`), `tests/test_analysis.py`, the sample
  files `data/sample_valid.csv` and `data/sample_invalid.csv`, the exported
  examples in `reports/`, and the drafts of `README.md` and `DESIGN.md`.
- **Modified:** `validation.py` (new id rule, a separate message for `inf`/`nan`
  amounts, `DataError`), `cli.py` (`add`/`undo` no longer overwrite invalid rows,
  the issue from the Practice 1 feedback) and `__init__.py`.
- Release 1 (Practice 1) was also written with Claude, as disclosed then.

## 2. Why I used it and what I did myself

I used it to build Release 2 within the deadline, starting from my Practice 1
project and the Practice 2 brief.

- I chose to build Release 2 on top of my own Practice 1 project instead of
  starting a new one, and asked for the professor's Practice 1 feedback (add/undo
  deleting invalid rows) to be fixed as part of it.
- I decided how the repository is published (public, so it can be reviewed).
- Before pushing, I ran the documented setup and the full test suite on my own
  laptop (`pip install -r requirements.txt`, then
  `python3 -m unittest discover -s tests`). All 22 tests passed, and the push only
  happens if they do.

## 3. Two examples of AI output that was checked

These problems were found by running the code against hand-worked expected
results, and were corrected before submission:

**Example 1: infinite amounts.**
- Input: row `T110,2026-11-12,expense,health,inf,EUR` in `data/sample_invalid.csv`.
- Expected: the row is invalid, with a message saying the amount is not a valid finite number.
- Actual (first version): rejected, but with the message `amount must be > 0 (got inf)`,
  which is wrong because infinity *is* greater than 0.
- Correction: `parse_amount` now checks for `inf`/`nan` first and says
  `amount must be a finite number (got 'inf')`. Checked in
  `test_invalid_rows_are_reported_not_used`.

**Example 2: N/A when total expenses are zero.**
- Input: `python3 budget.py analyse data/sample_valid.csv --category salary`
  (only income rows, so total expenses = 0).
- Expected: the category percentage shows `N/A` instead of dividing by zero.
- Actual (first version): the percentage table was empty. The `N/A` branch could
  never run, because the table was built only from expense rows.
- Correction: currencies with no expenses now get one row `(no expenses)` with share `N/A`.
  Checked in `test_zero_expenses_gives_na`.

The summary numbers were also checked by hand against `data/sample_valid.csv`,
e.g. October EUR expenses = 650 + 54.10 + 120 + 40 + 35 + 47.60 + 91.40 = 1038.10,
which is what `monthly_summary` returns (`test_monthly_summary`).

## 4. How the main parts work

**Monthly grouping.** After validation every valid row has a real date, so the
program adds a `month` column with the date written as `YYYY-MM` (for example
2026-09-30 becomes `2026-09`). Then it groups the rows by month *and* currency, and
in each group it adds up the income and the expenses separately. Balance is
income minus expenses. Because currency is part of the group, EUR and USD never
end up in the same total.

**Category percentage.** Only expense rows are used. For each currency, the
program adds up the spending per category, then divides each category by the
total expenses *of that same currency* and multiplies by 100. So the denominator
is "all expenses in that currency", not income and not other currencies. If a
currency has no expenses (total 0), it shows `N/A` instead of dividing by zero.

**Invalid rows.** Every row is checked with the same rules as Practice 1 (id,
date, kind, category, amount, currency). If a check fails, the reason is saved
next to the row instead of crashing. Rows that share an id are all marked as
duplicates. Then the data is split in two: valid rows go into the analysis, and
invalid rows are listed with their row number and reason. The CSV file itself is
only read, never changed, so nothing is deleted or "fixed" without the user
deciding.
