"""Sales grouping, exact decimal totals, and ordering."""

from collections.abc import Iterable
from decimal import Decimal

from sales_analyser.models import ProductSummary, Sale


def summarise(sales: Iterable[Sale]) -> list[ProductSummary]:
    """Group sales by product and return summaries ordered by revenue desc, name asc."""
    quantities: dict[str, int] = {}
    revenues: dict[str, Decimal] = {}

    for sale in sales:
        quantities[sale.product] = quantities.get(sale.product, 0) + sale.quantity
        revenues[sale.product] = revenues.get(sale.product, Decimal("0.00")) + (
            sale.unit_price * sale.quantity
        )

    summaries = [
        ProductSummary(product=product, quantity=quantities[product], revenue=revenues[product])
        for product in quantities
    ]
    summaries.sort(key=lambda item: (-item.revenue, item.product))
    return summaries


def calculate_totals(summaries: Iterable[ProductSummary]) -> tuple[int, Decimal]:
    """Compute overall quantity and exact decimal revenue from product summaries."""
    total_quantity = 0
    total_revenue = Decimal("0.00")

    for summary in summaries:
        total_quantity += summary.quantity
        total_revenue += summary.revenue

    return total_quantity, total_revenue
