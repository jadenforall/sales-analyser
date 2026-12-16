# Ambiguities, Contradictions, and Resolutions

Identified during initial review of `requirements.md` and `implementation-plan.md` prior to implementation.

1. **Docker verification steps vs. local environment**
   - **Issue**: `implementation-plan.md` specifies executing Docker build, run, and test commands in Steps 5 and 6, while Docker cannot run on this Windows host because virtualization is disabled in firmware.
   - **Resolution**: Author `Dockerfile`, `.dockerignore`, and `README.md` locally (with Linux bash Docker commands), verify locally with `python -m unittest`, and defer Docker execution and A1–A8 container verification to the user in GitHub Codespaces before release tagging.

2. **Docker `/data` permissions and working directory**
   - **Issue**: `requirements.md` requires the container to read from and write to `/data`, while `implementation-plan.md` did not specify `WORKDIR` or container user/permissions.
   - **Resolution**: Use `WORKDIR /app`, ensure `/data` exists, and keep the default container user so bind-mounted `/data` directories remain writable in Codespaces.

3. **CSV numeric parsing vs. record-level validation**
   - **Issue**: `implementation-plan.md` states both that `readers.py` returns raw records and that `read_csv` converts numeric text before validation, which could cause invalid CSV cells (e.g., `two`, `NaN`, empty) to fail the whole file instead of being rejected per record.
   - **Resolution**: Have `read_csv` convert valid integer strings to `int` and valid decimal/special-number strings (`NaN`, `Infinity`) to `Decimal`, leaving non-numeric or empty strings as `str` (or `None` when missing). `validate(raw)` then uniformly checks types and rules for both CSV and JSON.

4. **JSON `NaN` / `Infinity` handling**
   - **Issue**: Python's `json` module parses non-standard `NaN`/`Infinity` into `float` by default, leaving it ambiguous whether those should fail the whole file as malformed JSON (exit 2) or be rejected per record (exit 1).
   - **Resolution (User Decision)**: Reject that record (exit 1); do not treat the file as malformed.

5. **Numeric formatting edge cases (`5.0`, `1.200`, whitespace, `-0.00`)**
   - **Issue**: `requirements.md` did not specify whether `quantity` `5.0`, `unit_price` `1.200`, surrounding CSV whitespace, or `-0.00` are valid.
   - **Resolution (User Decisions + Proposal)**:
     - `quantity` `5.0` is invalid in both CSV and JSON; only whole numbers written without decimals (`int`, not `bool` or `Decimal`) are valid.
     - `unit_price` `1.200` is invalid because it is written with more than 2 decimals (`Decimal.as_tuple().exponent < -2` or exponential notation with `exponent < -2`).
     - Trim surrounding whitespace on CSV numeric fields before conversion; reject negative values (`< 0`) and normalize `-0.00` to `0.00` (or reject leading minus).

6. **Exact stdout and stderr message formats**
   - **Issue**: `requirements.md` did not define the exact formatting for stdout summary lines or stderr rejection lines.
   - **Resolution (User Decisions)**:
     - `stdout`: one line per product as `<product> <quantity> / <revenue>` (e.g., `Notebook 5 / 12.50`), last line `Total <total_quantity> / <total_revenue>` (e.g., `Total 15 / 24.50`).
     - `stderr` rejections: `<filename>: record <n>: <reason>` (e.g., `mixed.csv: record 2: ...`), using the input file's basename.

7. **CSV blank lines, missing values, and empty inputs across multiple files**
   - **Issue**: `requirements.md` did not specify how to handle completely blank CSV lines, rows shorter than the header, or an empty file (`[]` or header-only CSV) in a multi-file run.
   - **Resolution (User Decision + Proposal)**:
     - Skip completely blank CSV lines (do not count them as data records).
     - Reject rows with missing column values (per-record rejection, exit 1). Ignore extra fields per R2.
     - Check "no valid records at all" (R9, exit 2) across all input files combined.

8. **`analysis.py` totals responsibility**
   - **Issue**: `implementation-plan.md` specified `summarise(sales)` returning ordered `ProductSummary` items without stating where overall totals are computed.
   - **Resolution (User Decision)**: Add `calculate_totals(summaries)` in `analysis.py` so totals are calculated in one place.

9. **Export behavior on exit 1 and export write failures**
   - **Issue**: `requirements.md` states no exports on R9 errors, without explicitly stating exit 1 export behavior or unwritable export paths.
   - **Resolution (User Decision)**: Write exports on exit `0` and `1`, never on `2`. An unwritable export path prints a one-line error on stderr without a traceback and exits with `2`.

10. **`main(argv)` return type and versioning**
    - **Issue**: `argparse` normally raises `SystemExit` on invalid arguments, whereas `implementation-plan.md` specifies `main(argv) -> int`, and Step 6 mentions version `1.0.0`.
    - **Resolution (User Decision)**: `main(argv)` always returns an `int` (catching `SystemExit` from argument parsing). Do not add `--version`.
