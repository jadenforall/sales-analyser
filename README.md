# Sales Analyser

A Python 3.12 command-line tool (standard library only) that reads sales records from CSV and JSON files, validates each record, computes exact decimal totals per product, prints an ordered summary, and optionally exports results to CSV and JSON.

## Local Python usage

Run against one or more CSV/JSON files:

```bash
python -m sales_analyser acceptance/sales.csv
python -m sales_analyser acceptance/sales.csv acceptance/sales.json
```

Export summaries to CSV and JSON:

```bash
mkdir -p out
python -m sales_analyser acceptance/sales.csv acceptance/sales.json \
  --out-csv out/summary.csv \
  --out-json out/summary.json
```

Show and export only the first N products (totals still include all of them):

```bash
python -m sales_analyser acceptance/sales.csv acceptance/sales.json --top 2
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

## Docker usage (Linux bash)

Build the image:

```bash
docker build -t sales-analyser .
```

Run against sample inputs mounted at `/data`:

```bash
docker run --rm -v "$(pwd)/acceptance:/data" sales-analyser /data/sales.csv
docker run --rm -v "$(pwd)/acceptance:/data" sales-analyser /data/sales.csv /data/sales.json
```

Export CSV and JSON outputs through `/data` (using a separate writable folder so `acceptance/` stays unmodified):

```bash
mkdir -p data
cp acceptance/sales.csv acceptance/sales.json data/
docker run --rm -v "$(pwd)/data:/data" sales-analyser \
  /data/sales.csv /data/sales.json \
  --out-csv /data/summary.csv \
  --out-json /data/summary.json
```

Run the test suite inside the container:

```bash
docker run --rm --entrypoint python sales-analyser -m unittest discover -s tests -v
```

## Exit codes

- `0`: Summary produced and all records valid.
- `1`: Summary produced, but one or more records were rejected (reported on `stderr`).
- `2`: Fatal error (missing/unreadable/malformed file, unsupported format, no valid records, colliding or unwritable export paths) or invalid command-line arguments.
