# Acceptance Findings (`feature/cli-export`)

## User checks (defects found during review)

The user ran independent checks against `feature/cli-export` (prior to commit `cf80c92`) and identified two defects that the initial 34-test suite missed:

### Defect 1: Partial export on multi-export failure
- **Request**: Run with a valid `--out-csv` path and an unwritable `--out-json` path.
- **Result**: The program exited with code `2`, printed the error for the unwritable JSON path, but left the CSV file written on disk. This violated the clarification *"Write exports on exit 0 and 1, never on 2"*.
- **Why agent tests missed it**: `tests/test_cli.py` only tested a single unwritable `--out-csv` path (`test_unwritable_export_path_returns_exit_2_with_one_line_error`) and tested `sales.csv broken.json --out-csv ...` (A7), where input loading failed before any export ran. It did not test combining one valid export path with a second failing export path, nor preserving an existing export file's content when a later export fails.

### Defect 2: Input file overwritten by `--out-csv`
- **Request**: Run with `--out-csv` pointing to the same file as an input file.
- **Result**: Because inputs were loaded into memory first and exports ran afterwards, the program replaced the input sales file with the summary CSV and exited `0`. `requirements.md` had not previously specified this case.
- **Why agent tests missed it**: All unit and acceptance tests used fresh temporary output paths distinct from input files (`acceptance/`), and `--out-csv` vs `--out-json` collision was not tested either.

---

## Agent reproduction, correction, and verification checks

### Reproduction before fix (`cf80c92`)
Added two failing tests in `tests/test_cli.py`:
- `test_partial_export_failure_leaves_no_new_file_and_keeps_existing`
- `test_export_cannot_overwrite_input_or_collide_with_other_export`

Running `python -m unittest discover -s tests -v` produced `Ran 36 tests ... FAILED (failures=2)`:
- `test_export_cannot_overwrite_input_or_collide_with_other_export`: `AssertionError: 0 != 2`
- `test_partial_export_failure_leaves_no_new_file_and_keeps_existing`: `AssertionError: True is not false`

### Correction (`1c08368`, `73d9921`)
1. Updated `requirements.md` under **Clarifications** (`1c08368`) to prohibit export paths matching any input file or each other (one-line error, exit `2`, no files changed) and to require no leftover new files or modified existing files when any export fails.
2. Updated `sales_analyser/exporters.py` (`73d9921`) with `_atomic_write` (write to a temporary file in the target directory, then `os.replace`) so single-file write failures do not truncate existing files.
3. Updated `sales_analyser/cli.py` (`73d9921`) with:
   - `_validate_output_paths`: normalizes paths via `Path.resolve()` and `os.path.normcase(...)` and raises `InputError` before reading/writing if `--out-csv` equals `--out-json` or either matches any input path.
   - `_write_exports`: checks target directory/readability up front, snapshots existing target bytes before writing, and rolls back any written export (unlinking newly created files or restoring original bytes) if any export raises `InputError`.

### Later check after fix (`73d9921`)
Ran `python -m unittest discover -s tests -v` after the final code edit: all 36 tests passed (`Ran 36 tests in 0.295s`, `OK`).

---

## Later findings (`feature/report-all-rejections`)

Antigravity reached its weekly quota (`Individual quota reached`, reset in about 167 hours) before it could write this correction, so it was written with Claude (see `06-change-of-agent.md`). The original code under test was written by Antigravity.

### Defect 3: Rejection reasons lost when every record is invalid
- **Request**: R3, report each rejection on stderr with file name, record number and reason.
- **Result**: a CSV with the records `Pen,-1,1.20` and `,2,3.00` printed only `Error: No valid records found` and exited `2`. Claude found this while reviewing the code; the student reproduced it on Windows.
- **Cause**: `_load_records` raised the fatal error before `main` printed the rejections.
- **Why the tests missed it**: `test_no_valid_records_overall_returns_exit_2` covered the fatal result but not the missing rejection messages.
- **Correction**: print every rejection first, then the fatal error. Exit code `2` is unchanged.
- **Check**: `test_all_rejected_reports_every_reason_before_the_error` failed before the correction and passes after it.

### Defect 4: Crash with an extremely long quantity
- **Request**: R3 and R9, reject invalid records and never show a traceback.
- **Result**: a CSV quantity with 5000 digits ended with an uncaught `ValueError`. Claude found this by testing the code.
- **Cause**: Python refuses to convert integers longer than 4300 digits, and `read_csv` did not handle that error.
- **Correction**: the text is left unconverted, so validation rejects the record.
- **Check**: `test_huge_quantity_is_left_for_validation_to_reject` failed before the correction and passes after it.
- **Remaining limitation**: the same number in a JSON file makes the whole file malformed (clear error, exit `2`) instead of rejecting one record.
