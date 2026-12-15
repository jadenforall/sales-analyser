"""CSV and JSON summary exporters for Sales Analyser."""

from collections.abc import Callable, Sequence
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
from typing import IO

from sales_analyser.models import InputError, ProductSummary


def _format_money(amount: Decimal) -> str:
    return f"{amount:.2f}"


def _atomic_write(file_path: Path, write_fn: Callable[[IO[str]], None], newline: str) -> None:
    # A plain open() keeps normal permissions; tempfile would make the export private (0600).
    candidate = file_path.with_name(f".{file_path.name}.{os.getpid()}.tmp")
    tmp_path: Path | None = None
    try:
        with open(candidate, "x", encoding="utf-8", newline=newline) as handle:
            tmp_path = candidate
            write_fn(handle)
        os.replace(tmp_path, file_path)
    except OSError as exc:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        detail = exc.strerror or str(exc)
        raise InputError(f"Cannot write output file '{file_path}': {detail}") from exc


def export_csv(summary: Sequence[ProductSummary], path: str | Path) -> None:
    """Write ordered product summaries to a UTF-8 CSV file."""
    file_path = Path(path)

    def _write(handle: IO[str]) -> None:
        writer = csv.writer(handle)
        writer.writerow(["product", "quantity", "revenue"])
        for item in summary:
            writer.writerow(
                [item.product, item.quantity, _format_money(item.revenue)]
            )

    _atomic_write(file_path, _write, newline="")


def export_json(
    summary: Sequence[ProductSummary],
    path: str | Path,
    total_quantity: int | None = None,
    total_revenue: Decimal | None = None,
) -> None:
    """Write ordered product summaries and totals to a UTF-8 JSON file."""
    file_path = Path(path)
    if total_quantity is None:
        total_quantity = sum(item.quantity for item in summary)
    if total_revenue is None:
        total_revenue = sum((item.revenue for item in summary), Decimal("0.00"))

    payload = {
        "products": [
            {
                "product": item.product,
                "quantity": item.quantity,
                "revenue": _format_money(item.revenue),
            }
            for item in summary
        ],
        "total_quantity": total_quantity,
        "total_revenue": _format_money(total_revenue),
    }

    def _write(handle: IO[str]) -> None:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    _atomic_write(file_path, _write, newline="\n")
