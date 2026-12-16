# Sales Analyser - Implementation plan

Version 1.0. Implements `requirements.md`.

## Responsibilities and interfaces

| Module | Responsibility | Interface |
|--------|----------------|-----------|
| `sales_analyser/models.py` | Plain data types and the fatal error type | `Sale`, `ProductSummary`, `Rejection`, `InputError` |
| `sales_analyser/readers.py` | Turn a file into raw records | `read_csv(path)`, `read_json(path)`, `get_reader(path)`; each reader returns a list of raw records |
| `sales_analyser/validation.py` | Turn one raw record into a `Sale` or a reason for rejection | `validate(raw)` |
| `sales_analyser/analysis.py` | Group and calculate; no file access or printing | `summarise(sales)` returns ordered `ProductSummary` items; `calculate_totals(summaries)` returns `(total_quantity, total_revenue)` |
| `sales_analyser/exporters.py` | Write a summary to CSV or JSON | `export_csv(summary, path)`, `export_json(summary, path)` |
| `sales_analyser/cli.py` | Arguments, coordination, messages, exit codes | `main(argv) -> int` |
| `sales_analyser/__main__.py` | Entry point | Calls `main` |

Dependencies: `cli` uses the other modules. `readers`, `validation`, `analysis` and `exporters` depend only on `models`, not on each other. No third-party packages.

CSV supplies text and JSON supplies typed values. Validation must handle both without accepting numeric strings from JSON (for example, the CSV reader converts valid integer/decimal numeric text—and skips blank CSV lines—before validation, leaving non-numeric text as `str` so `validate` rejects it). JSON decimals must be parsed as `Decimal`, not `float`, while JSON `NaN`/`Infinity` constants are passed to `validate` as record-level rejections rather than treated as malformed JSON. `quantity` values with decimals (such as `5.0`) and `unit_price` values written with more than 2 decimals (such as `1.200`) are rejected.

## Principles and patterns

### Single Responsibility (SOLID)

- Problem: mixing reading, rules, calculation and output makes each hard to test and change.
- Participants: `readers`, `validation`, `analysis`, `exporters`, `cli`.
- Benefit: calculations can be tested without files; a rule change affects one module.
- Simpler alternative: one script. Shorter, but tests would need real files for everything.

### Open/Closed (SOLID) and Strategy

- Problem: the reading algorithm depends on the file format, while the rest of the program should not.
- Participants: strategies `read_csv` and `read_json`; selection through a dictionary from extension to function in `get_reader`; context `cli`.
- Benefit: a new format needs one function and one dictionary entry.
- Simpler alternative: `if/elif` in `cli`. Acceptable for two formats, but it mixes selection with coordination.
- Proportionality: strategies are functions, not a class hierarchy.

### Deliberately not used

- Abstract Factory, Singleton, Observer and Repository: no product families, shared state, events or persistence.
- Dependency-injection framework or abstract base classes: only two readers with the same simple signature.

## Ordered steps

Each feature branch starts from `develop` and is reviewed before merging.

| Step | Branch | Work | Requirements | Verification |
|------|--------|------|--------------|--------------|
| 1 | `feature/validation` | Models and record validation | R2, R3 | Unit tests for each valid and invalid case in the table |
| 2 | `feature/readers` | CSV and JSON readers, selection by extension | R1, R2, R9 | Tests for valid, malformed, missing and unsupported files |
| 3 | `feature/analysis` | Grouping, decimal totals, ordering | R4, R5, R6 | Tests for grouping, ties and 0.10 x 3 = 0.30 |
| 4 | `feature/cli-export` | Exporters, CLI, messages, exit codes | R3, R6-R11 | Acceptance examples A1-A8 |
| 5 | `feature/docker` | Dockerfile, .dockerignore, README | All | Author Dockerfile/README (Linux bash commands); verify build, run and test commands in Docker via GitHub Codespaces |
| 6 | `release/1.0.0` | Version and final check; merge to `main` and `develop`; tag `v1.0.0` | All | Full local unit tests and user-verified A1-A8 in Docker |
| 7 | `feature/top-n` | `--top N`: argument check in `cli`, list limited after totals are calculated | R12 | Unit tests, A9 and A10 |
| 8 | `release/1.1.0` | Version, changelog; merge to `main` and `develop`; tag `v1.1.0` | All | Full tests, A1-A10 in Docker |

Step 7 needs no new module or pattern: one argument and one list slice are enough.

## Docker

- Base image `python:3.12-slim`; image name `sales-analyser`; `WORKDIR /app`; `/data` created and writable; entry point `python -m sales_analyser`.
- Source and tests are included so that tests can run in the image.
- Run (Linux bash): `docker run --rm -v "$(pwd)/acceptance:/data" sales-analyser /data/sales.csv`
- Test (Linux bash): `docker run --rm --entrypoint python sales-analyser -m unittest discover -s tests -v`
