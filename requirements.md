# Sales Analyser - Requirements

Version 1.0 (first release)

## Intended user

A small-shop owner or administrative assistant who has sales in CSV and JSON files and needs totals per product from the command line.

## Interface, language and commands

- Language: Python 3.12, standard library only.
- Interface: command line.
- Run: `python -m sales_analyser INPUT [INPUT ...] [--out-csv FILE] [--out-json FILE] [--top N]`
- Test: `python -m unittest discover -s tests -v`

## Functional requirements

| ID | Requirement |
|----|-------------|
| R1 | Read one or more input files in one run. The format is chosen by extension (`.csv`, `.json`), ignoring case. CSV and JSON files can be mixed. |
| R2 | Every record has `product`, `quantity` and `unit_price`. Extra fields are ignored. |
| R3 | Validate each record using the rules below. Reject invalid records, continue with the rest, and report each rejection on stderr with file name, record number (first data record = 1) and reason. |
| R4 | Group valid records by product across all files. Names are trimmed and case-sensitive. |
| R5 | For each product, calculate total quantity and total revenue (sum of quantity x unit price). Use exact decimal arithmetic, not binary floating point. |
| R6 | Print a summary on stdout: one line per product, then total quantity and total revenue. Sort by revenue descending, then product name ascending. |
| R7 | `--out-csv` exports columns `product,quantity,revenue` in the R6 order. Revenue has exactly 2 decimals. |
| R8 | `--out-json` exports `{"products": [{"product", "quantity", "revenue"}], "total_quantity", "total_revenue"}` in the R6 order. Quantities are integers; revenues are strings with exactly 2 decimals. |
| R9 | Stop with a clear one-line error on stderr, without a traceback, for: missing or unreadable file, unsupported extension, malformed file, or no valid records at all. |
| R10 | If any input file causes an R9 error, write no output files. |
| R11 | Exit codes: `0` all records valid; `1` summary produced but some records rejected; `2` fatal error or wrong arguments. |
| R12 | Added in 1.1.0. Optional `--top N` prints and exports only the first N products in the R6 order. Total quantity and revenue still include all products. If N is larger than the number of products, show all. N must be a whole number greater than 0; otherwise exit `2`. |

## Valid and invalid inputs

| Field | Valid | Invalid |
|-------|-------|---------|
| `product` | Text, not empty after trimming | Missing, empty, only spaces, not text |
| `quantity` | Whole number greater than 0 | 0, negative, decimal, text, boolean, missing |
| `unit_price` | Finite number, 0 or more, at most 2 decimals | Negative, text, `NaN`, `Infinity`, more than 2 decimals, boolean, missing |

- CSV: UTF-8 (with or without BOM), comma-separated, with a header row. A missing required column makes the whole file malformed.
- JSON: UTF-8, a list of objects. `quantity` and `unit_price` must be JSON numbers, not strings. Invalid syntax or a top level that is not a list makes the whole file malformed. A list item that is not an object is a rejected record.

## Acceptance examples

Input files are in `acceptance/`.

| ID | Input | Expected result | Covers |
|----|-------|-----------------|--------|
| A1 | `sales.csv` | Notebook 5 / 12.50, then Pen 10 / 12.00. Total 15 / 24.50. Exit 0 | R1-R6, R11 |
| A2 | `sales.csv sales.json` | Backpack 1 / 35.90, Pen 15 / 18.00, Notebook 5 / 12.50. Total 21 / 66.40. Exit 0 | R1, R4-R6 |
| A3 | A2 with both export options | CSV and JSON files with the same values as A2 | R7, R8 |
| A4 | `mixed.csv` | Pen 4 / 4.80. Records 2, 3, 4 and 5 reported as rejected. Exit 1 | R3, R11 |
| A5 | `broken.json` | Clear error, no traceback. Exit 2 | R9, R11 |
| A6 | `notes.txt` | Unsupported format error. Exit 2 | R9, R11 |
| A7 | `sales.csv broken.json` with `--out-csv` | Error, output file not created. Exit 2 | R10 |
| A8 | `missing_column.csv` | Malformed file error. Exit 2 | R9 |
| A9 | A2 with `--top 2` | Backpack 1 / 35.90, Pen 15 / 18.00. Total 21 / 66.40 (all products). Exit 0 | R12 |
| A10 | `sales.csv --top 0` | Argument error. Exit 2 | R11, R12 |

## Persistence

None. The application reads inputs and writes exports; it keeps no state between runs. In Docker, inputs and outputs are exchanged through a folder mounted at `/data`, which the container must be able to write to.

## Scope exclusions

No graphical or web interface, database, currencies, taxes, discounts, dates, charts, Excel files or stock management.

## Clarifications

- **JSON `NaN` / `Infinity`**: Reject the affected record rather than treating the whole JSON file as malformed.
- **`quantity` format**: Whole numbers written without decimals only (`5.0` is invalid in both CSV and JSON).
- **`unit_price` decimal places**: Numbers written with more than 2 decimals (such as `1.200`) are invalid.
- **`stdout` format**: One line per product formatted as `Notebook 5 / 12.50`, and a final line formatted as `Total 15 / 24.50`.
- **`stderr` rejection format**: `<filename>: record <n>: <reason>` (for example, `mixed.csv: record 2: ...`), using the input file basename.
- **CSV blank lines and incomplete rows**: Skip completely blank CSV lines; reject rows with missing column values as invalid records.
- **Exports and error handling**: Write export files on exit codes `0` and `1`, never on `2`. An unwritable export path prints a one-line error on stderr without a traceback and exits with code `2`. An export path must not be the same file as any input, and `--out-csv` and `--out-json` must not be the same file; both give a one-line error, exit `2`, and leave no files changed. If any export fails, no new output file is left and existing files keep their content.
- **CLI entry point**: `main(argv)` always returns an `int`. Do not add a `--version` flag.
