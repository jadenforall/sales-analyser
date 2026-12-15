"""Unit tests for sales analysis and totals calculation."""

from decimal import Decimal
import unittest

from sales_analyser.analysis import calculate_totals, summarise
from sales_analyser.models import ProductSummary, Sale


class TestAnalysis(unittest.TestCase):
    """Tests for summarise(sales) and calculate_totals(summaries)."""

    def test_groups_by_product_case_sensitively_and_orders_results(self) -> None:
        sales = [
            Sale(product="Notebook", quantity=3, unit_price=Decimal("2.50")),
            Sale(product="Pen", quantity=10, unit_price=Decimal("1.20")),
            Sale(product="Notebook", quantity=2, unit_price=Decimal("2.50")),
            Sale(product="pen", quantity=1, unit_price=Decimal("5.00")),
            Sale(product="Backpack", quantity=1, unit_price=Decimal("35.90")),
            Sale(product="Pen", quantity=5, unit_price=Decimal("1.20")),
        ]
        summaries = summarise(sales)
        self.assertEqual(
            summaries,
            [
                ProductSummary(product="Backpack", quantity=1, revenue=Decimal("35.90")),
                ProductSummary(product="Pen", quantity=15, revenue=Decimal("18.00")),
                ProductSummary(product="Notebook", quantity=5, revenue=Decimal("12.50")),
                ProductSummary(product="pen", quantity=1, revenue=Decimal("5.00")),
            ],
        )

    def test_revenue_tie_broken_by_product_name_ascending(self) -> None:
        sales = [
            Sale(product="Zebra", quantity=1, unit_price=Decimal("10.00")),
            Sale(product="Alpha", quantity=2, unit_price=Decimal("5.00")),
            Sale(product="Beta", quantity=1, unit_price=Decimal("10.00")),
        ]
        summaries = summarise(sales)
        self.assertEqual([item.product for item in summaries], ["Alpha", "Beta", "Zebra"])

    def test_exact_decimal_arithmetic(self) -> None:
        sales = [
            Sale(product="Sticker", quantity=3, unit_price=Decimal("0.10")),
        ]
        summaries = summarise(sales)
        self.assertEqual(
            summaries,
            [ProductSummary(product="Sticker", quantity=3, revenue=Decimal("0.30"))],
        )
        self.assertEqual(summaries[0].revenue, Decimal("0.30"))

    def test_calculate_totals(self) -> None:
        summaries = [
            ProductSummary(product="Backpack", quantity=1, revenue=Decimal("35.90")),
            ProductSummary(product="Pen", quantity=15, revenue=Decimal("18.00")),
            ProductSummary(product="Notebook", quantity=5, revenue=Decimal("12.50")),
        ]
        self.assertEqual(calculate_totals(summaries), (21, Decimal("66.40")))
        self.assertEqual(calculate_totals([]), (0, Decimal("0.00")))


if __name__ == "__main__":
    unittest.main()
