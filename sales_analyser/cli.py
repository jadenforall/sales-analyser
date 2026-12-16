"""Command-line interface and orchestration for Sales Analyser."""

import argparse
from collections.abc import Callable, Sequence
from decimal import Decimal
import os
from pathlib import Path
import sys

from sales_analyser.analysis import calculate_totals, summarise
from sales_analyser.exporters import export_csv, export_json
from sales_analyser.models import InputError, ProductSummary, Rejection, Sale
from sales_analyser.readers import get_reader
from sales_analyser.validation import validate


def _positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError("must be a whole number greater than 0")
    return value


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
    parser.add_argument(
        "--top",
        type=_positive_int,
        metavar="N",
        help="Show and export only the first N products; totals include all products",
    )
    return parser


def _normalized_path(raw_path: str) -> Path:
    return Path(os.path.normcase(str(Path(raw_path).resolve())))


def _validate_output_paths(
    input_paths: Sequence[str],
    out_csv: str | None,
    out_json: str | None,
) -> None:
    if out_csv is not None and out_json is not None:
        if _normalized_path(out_csv) == _normalized_path(out_json):
            raise InputError("CSV and JSON output paths must be different")

    normalized_inputs = {_normalized_path(path) for path in input_paths}
    for export_path in (out_csv, out_json):
        if export_path is not None and _normalized_path(export_path) in normalized_inputs:
            raise InputError(f"Output path cannot overwrite input file: {export_path}")


def _write_exports(
    summaries: list[ProductSummary],
    total_quantity: int,
    total_revenue: Decimal,
    out_csv: str | None,
    out_json: str | None,
) -> None:
    targets: list[tuple[Path, Callable[[], None]]] = []
    if out_csv is not None:
        targets.append((Path(out_csv), lambda: export_csv(summaries, out_csv)))
    if out_json is not None:
        targets.append(
            (
                Path(out_json),
                lambda: export_json(
                    summaries,
                    out_json,
                    total_quantity=total_quantity,
                    total_revenue=total_revenue,
                ),
            )
        )

    backups: list[tuple[Path, bytes | None]] = []
    for path, _ in targets:
        try:
            if path.is_dir():
                raise InputError(f"Cannot write output file '{path}': path is a directory")
            backups.append((path, path.read_bytes() if path.exists() else None))
        except OSError as exc:
            detail = exc.strerror or str(exc)
            raise InputError(f"Cannot write output file '{path}': {detail}") from exc

    written: list[tuple[Path, bytes | None]] = []
    try:
        for (path, write_fn), (_, original) in zip(targets, backups):
            write_fn()
            written.append((path, original))
    except InputError:
        for path, original in reversed(written):
            if original is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(original)
        raise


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

    return sales, rejections


def _print_rejections(rejections: Sequence[Rejection]) -> None:
    for rejection in rejections:
        print(
            f"{rejection.filename}: record {rejection.record_number}: {rejection.reason}",
            file=sys.stderr,
        )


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
        _validate_output_paths(args.inputs, args.out_csv, args.out_json)
        sales, rejections = _load_records(args.inputs)
        if not sales:
            _print_rejections(rejections)
            raise InputError("No valid records found")
        summaries = summarise(sales)
        total_quantity, total_revenue = calculate_totals(summaries)
        summaries = summaries[: args.top]
        _write_exports(
            summaries,
            total_quantity,
            total_revenue,
            args.out_csv,
            args.out_json,
        )
    except InputError as exc:
        message = " ".join(str(exc).splitlines())
        print(f"Error: {message}", file=sys.stderr)
        return 2

    _print_rejections(rejections)

    for item in summaries:
        print(f"{item.product} {item.quantity} / {item.revenue:.2f}", file=sys.stdout)
    print(f"Total {total_quantity} / {total_revenue:.2f}", file=sys.stdout)

    return 1 if rejections else 0
