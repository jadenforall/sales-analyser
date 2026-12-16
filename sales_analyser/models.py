"""Domain data types and error classes for Sales Analyser."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Sale:
    """A validated sale record."""

    product: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True, slots=True)
class ProductSummary:
    """Aggregated sales totals for a single product."""

    product: str
    quantity: int
    revenue: Decimal


@dataclass(frozen=True, slots=True)
class Rejection:
    """Details of a single rejected input record."""

    filename: str
    record_number: int
    reason: str


class InputError(Exception):
    """Fatal error caused by invalid CLI input, unreadable files, or malformed data."""
