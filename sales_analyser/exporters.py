"""CSV and JSON summary exporters for Sales Analyser."""

from collections.abc import Sequence
import csv
from decimal import Decimal
import json
from pathlib import Path

from sales_analyser.models import InputError, ProductSummary


def _format_money(amount: Decimal) -> str:
    return f"{amount:.2f}"


def export_csv(summary: Sequence[ProductSummary], path: str | Path) -> None:
    """Write ordered product summaries to a UTF-8 CSV file."""
    file_path = Path(path)
    try:
        with file_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["product", "quantity", "revenue"])
            for item in summary:
                writer.writerow(
                    [item.product, item.quantity, _format_money(item.revenue)]
                )
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise InputError(f"Cannot write output file '{file_path}': {detail}") from exc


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

    try:
        with file_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise InputError(f"Cannot write output file '{file_path}': {detail}") from exc
