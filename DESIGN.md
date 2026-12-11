# Design rationale

## Release 1 (Practice 1)

I split the program into layers so each file has one job: `cli.py` only reads
input and prints output, `services.py` has the budget rules, `storage.py`
reads and writes the CSV file, and `validation.py` checks the data. This way
I can test the budget logic without typing into the terminal or creating
files. All checks are done in `validation.py`, when data comes in from the
user or from the file, so the rules are only written once. I also decided
never to "fix" bad data automatically. For example, an unknown category is
rejected instead of being saved as "other", because a budget with wrong
numbers is worse than one that asks you to correct a typo. For the same
reason, different currencies are reported separately instead of being added
together.

## Release 2 (Practice 2)

**Cleaning decision: duplicate ids.** When two rows have the same id, *both*
are marked invalid instead of keeping the first one. With `T106` twice, the
program can't know if it's the same expense entered twice or two different
expenses where one id is a typo. Keeping the first would silently pick one,
and dropping both from the totals makes the problem visible: both rows are
listed with the other row number, the file is not touched, and the user
decides. The same idea applies to everything else: spaces and upper/lower case
are accepted because they have only one meaning, but values like `fodo` or
`2026-11-31` are never guessed.

**Architectural choice: one set of rules, pandas only for the analysis.** The
new `analysis.py` checks each row with the same `transaction_from_row()`
function from `validation.py` that Release 1 uses when loading the file, so a
row can't be valid for one release and invalid for the other. pandas is used
where it actually helps: reading the file, finding duplicate ids
(`duplicated(keep=False)`), and the summaries (`pivot_table` and `groupby` on
currency, month and category). `analysis.py` only returns DataFrames and never
prints; `cli.py` decides what to show. That is why the tests can check exact
numbers without running the CLI, and the Release 1 commands still work without
pandas installed.

**Practice 1 feedback.** Release 1 skipped invalid rows when loading, so a
later `add` or `undo` saved only the valid rows and the invalid ones
disappeared from the file. Now `add` and `undo` stop with a message when the
file has invalid rows, and nothing is saved until they are fixed.
