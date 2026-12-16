"""File readers and format selection for Sales Analyser."""

from collections.abc import Callable
import csv
from decimal import Decimal, InvalidOperation
import io
import json
from pathlib import Path
import re
from typing import Any

from sales_analyser.models import InputError

_REQUIRED_COLUMNS = frozenset({"product", "quantity", "unit_price"})
_INT_PATTERN = re.compile(r"[+-]?\d+")


def _read_text(path: Path, encoding: str) -> str:
    try:
        return path.read_text(encoding=encoding)
    except FileNotFoundError as exc:
        raise InputError(f"File not found: {path}") from exc
    except UnicodeDecodeError as exc:
        raise InputError(f"Invalid UTF-8 encoding in '{path}'") from exc
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise InputError(f"Cannot read file '{path}': {detail}") from exc


def _parse_csv_quantity(raw: str) -> int | str | None:
    text = raw.strip()
    if not text:
        return None
    if _INT_PATTERN.fullmatch(text):
        try:
            return int(text)
        except ValueError:  # Python limits integer conversion to 4300 digits
            return text
    return text


def _parse_csv_unit_price(raw: str) -> Decimal | str | None:
    text = raw.strip()
    if not text:
        return None
    if "_" in text:
        return text
    try:
        return Decimal(text)
    except InvalidOperation:
        return text


def _is_blank_csv_row(row: list[str]) -> bool:
    return not row or (len(row) == 1 and not row[0].strip())


def _csv_row_to_record(header: list[str], row: list[str]) -> dict[str, Any]:
    record: dict[str, Any] = {}
    for index, column in enumerate(header):
        if index >= len(row):
            continue
        value = row[index]
        if column == "quantity":
            record[column] = _parse_csv_quantity(value)
        elif column == "unit_price":
            record[column] = _parse_csv_unit_price(value)
        else:
            record[column] = value
    return record


def read_csv(path: str | Path) -> list[dict[str, Any]]:
    """Read a UTF-8 CSV file into raw record dictionaries."""
    file_path = Path(path)
    content = _read_text(file_path, encoding="utf-8-sig")

    try:
        rows = list(csv.reader(io.StringIO(content, newline=""), strict=True))
    except csv.Error as exc:
        raise InputError(f"Malformed CSV file '{file_path}': {exc}") from exc

    header: list[str] | None = None
    records: list[dict[str, Any]] = []

    for row in rows:
        if _is_blank_csv_row(row):
            continue
        if header is None:
            header = row
            if not _REQUIRED_COLUMNS.issubset(header):
                raise InputError(
                    f"Malformed CSV file '{file_path}': missing required columns"
                )
            continue
        records.append(_csv_row_to_record(header, row))

    if header is None:
        raise InputError(f"Malformed CSV file '{file_path}': missing header row")

    return records


def read_json(path: str | Path) -> list[Any]:
    """Read a UTF-8 JSON file containing a list of records."""
    file_path = Path(path)
    content = _read_text(file_path, encoding="utf-8")

    try:
        data = json.loads(content, parse_float=Decimal)
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        detail = exc.msg if isinstance(exc, json.JSONDecodeError) else str(exc)
        raise InputError(f"Malformed JSON file '{file_path}': {detail}") from exc

    if not isinstance(data, list):
        raise InputError(
            f"Malformed JSON file '{file_path}': top-level value must be a list"
        )

    return data


_READERS: dict[str, Callable[[str | Path], list[Any]]] = {
    ".csv": read_csv,
    ".json": read_json,
}


def get_reader(path: str | Path) -> Callable[[str | Path], list[Any]]:
    """Select the reader function matching the file extension."""
    file_path = Path(path)
    extension = file_path.suffix.lower()
    reader = _READERS.get(extension)
    if reader is None:
        raise InputError(f"Unsupported file format: {file_path}")
    return reader
