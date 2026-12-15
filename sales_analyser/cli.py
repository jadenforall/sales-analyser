"""Command-line interface and orchestration for Sales Analyser."""

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys

from sales_analyser.analysis import calculate_totals, summarise
from sales_analyser.exporters import export_csv, export_json
from sales_analyser.models import InputError, Rejection, Sale
from sales_analyser.readers import get_reader
from sales_analyser.validation import validate


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sales_analyser",
        description="Analyse sales from CSV and JSON files.",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        metavar="INPUT",
        help="Input .csv or .json sales file",
    )
    parser.add_argument(
        "--out-csv",
        metavar="FILE",
        help="Export summary to a CSV file",
    )
    parser.add_argument(
        "--out-json",
        metavar="FILE",
        help="Export summary to a JSON file",
    )
    return parser


def _load_records(
    input_paths: Sequence[str],
) -> tuple[list[Sale], list[Rejection]]:
    sales: list[Sale] = []
    rejections: list[Rejection] = []

    for raw_path in input_paths:
        reader = get_reader(raw_path)
        raw_records = reader(raw_path)
        filename = Path(raw_path).name

        for record_number, raw in enumerate(raw_records, start=1):
            result = validate(raw)
            if isinstance(result, Sale):
                sales.append(result)
            else:
                rejections.append(
                    Rejection(
                        filename=filename,
                        record_number=record_number,
                        reason=result,
                    )
                )

    if not sales:
        raise InputError("No valid records found")

    return sales, rejections


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Sales Analyser CLI and return an integer exit code."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code == 0:
            return 0
        return exc.code if isinstance(exc.code, int) else 2

    try:
        sales, rejections = _load_records(args.inputs)
        summaries = summarise(sales)
        total_quantity, total_revenue = calculate_totals(summaries)

        if args.out_csv:
            export_csv(summaries, args.out_csv)
        if args.out_json:
            export_json(
                summaries,
                args.out_json,
                total_quantity=total_quantity,
                total_revenue=total_revenue,
            )
    except InputError as exc:
        message = " ".join(str(exc).splitlines())
        print(f"Error: {message}", file=sys.stderr)
        return 2

    for rejection in rejections:
        print(
            f"{rejection.filename}: record {rejection.record_number}: {rejection.reason}",
            file=sys.stderr,
        )

    for item in summaries:
        print(f"{item.product} {item.quantity} / {item.revenue:.2f}", file=sys.stdout)
    print(f"Total {total_quantity} / {total_revenue:.2f}", file=sys.stdout)

    return 1 if rejections else 0
