"""Record validation rules for Sales Analyser."""

from decimal import Decimal
import math
from typing import Any

from sales_analyser.models import Sale


class _ValidationError(Exception):
    """Internal error carrying a single record rejection reason."""


def _parse_product(value: Any) -> str:
    if value is None:
        raise _ValidationError("missing product")
    if not isinstance(value, str):
        raise _ValidationError("product must be text")
    trimmed = value.strip()
    if not trimmed:
        raise _ValidationError("product cannot be empty")
    return trimmed


def _parse_quantity(value: Any) -> int:
    if value is None:
        raise _ValidationError("missing quantity")
    if isinstance(value, bool) or not isinstance(value, int):
        raise _ValidationError("quantity must be a whole number")
    if value <= 0:
        raise _ValidationError("quantity must be greater than 0")
    return value


def _to_decimal(value: Any) -> Decimal:
    if value is None:
        raise _ValidationError("missing unit_price")
    if isinstance(value, bool):
        raise _ValidationError("unit_price must be a number")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _ValidationError("unit_price must be a finite number")
        return Decimal(str(value))
    raise _ValidationError("unit_price must be a number")


def _parse_unit_price(value: Any) -> Decimal:
    price = _to_decimal(value)
    if not price.is_finite():
        raise _ValidationError("unit_price must be a finite number")
    if price < 0:
        raise _ValidationError("unit_price must be 0 or more")
    exponent = price.as_tuple().exponent
    assert isinstance(exponent, int)
    if exponent < -2:
        raise _ValidationError("unit_price must have at most 2 decimals")
    if price == 0 and price.is_signed():
        return Decimal("0")
    return price


def validate(raw: Any) -> Sale | str:
    """Validate a raw record into a Sale or return a rejection reason."""
    if not isinstance(raw, dict):
        return "record must be an object"
    try:
        product = _parse_product(raw.get("product"))
        quantity = _parse_quantity(raw.get("quantity"))
        unit_price = _parse_unit_price(raw.get("unit_price"))
    except _ValidationError as exc:
        return str(exc)
    return Sale(product=product, quantity=quantity, unit_price=unit_price)
