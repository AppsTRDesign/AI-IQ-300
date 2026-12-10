# Expense tracker (SPEC)

Build a command-line expense tracker as the Python package `expenses/` with these modules. Standard library only.

## Modules

1. `expenses/models.py` - `Expense` dataclass: `id` (int), `date` (`datetime.date`), `amount` (`Decimal`, > 0),
   `category` (str, stored lower-case), `note` (str, default ""). Creating one with amount <= 0 raises `ValueError`.
2. `expenses/storage.py` - `Store(path)`: keeps expenses in a JSON file (amounts as strings, dates as YYYY-MM-DD).
   Methods: `add(date, amount, category, note="") -> Expense` (ids start at 1 and increase), `all() -> list[Expense]`
   sorted by date then id, `delete(id) -> bool`, `get(id) -> Expense | None`. A missing file means an empty store.
3. `expenses/reports.py`
   - `total(expenses) -> Decimal`
   - `by_category(expenses) -> dict[str, Decimal]` (keys sorted alphabetically)
   - `by_month(expenses) -> dict[str, Decimal]` keyed "YYYY-MM", sorted
   - `top_categories(expenses, n=3) -> list[tuple[str, Decimal]]` highest first, ties by name
4. `expenses/budgets.py` - `Budgets(path)`: monthly limits per category in a JSON file.
   `set(category, limit)`, `limit(category) -> Decimal | None`,
   `over_budget(expenses, month) -> dict[str, Decimal]` category -> amount over the limit in that month (only
   categories that are over).
5. `expenses/csvio.py` - `export_csv(expenses, path)` with header `id,date,amount,category,note`;
   `import_csv(store, path) -> int` adds every valid row (ignores the id column, skips rows with a bad date or a
   non-positive / non-numeric amount) and returns how many were added.
6. `expenses/cli.py` - run as `python -m expenses.cli --db FILE --budgets FILE <command>`:
   - `add DATE AMOUNT CATEGORY [--note TEXT]` prints `added #ID`
   - `list [--month YYYY-MM]` prints one line per expense: `#ID DATE CATEGORY AMOUNT NOTE` (amount with 2 decimals)
   - `delete ID` (exit code 1 and a message on stderr when the id does not exist)
   - `report` prints `Total: X.XX` then one `category: X.XX` line per category
   - `budget CATEGORY LIMIT` sets a limit; `check YYYY-MM` prints `OVER category by X.XX` lines (or `All within budget`)
   - `import FILE` prints `imported N`, `export FILE`
   Default files: `expenses.json` and `budgets.json` in the current folder.

## Also

7. Your own tests in `tests/` (pytest) - at least 10 test functions, all passing.
8. `README.md` with installation-free usage examples of every CLI command.
