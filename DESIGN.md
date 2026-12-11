# Design rationale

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
