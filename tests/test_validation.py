"""Unit tests for models and record validation."""

from decimal import Decimal
import unittest

from sales_analyser.models import Sale
from sales_analyser.validation import validate


class TestValidation(unittest.TestCase):
    """Tests for validate(raw)."""

    def test_valid_record_trims_product_and_ignores_extra_fields(self) -> None:
        result = validate(
            {
                "product": "  Notebook  ",
                "quantity": 3,
                "unit_price": Decimal("2.50"),
                "extra": "ignored",
            }
        )
        self.assertEqual(
            result,
            Sale(product="Notebook", quantity=3, unit_price=Decimal("2.50")),
        )

    def test_valid_unit_price_variants(self) -> None:
        cases = [
            0,
            Decimal("0"),
            Decimal("0.00"),
            Decimal("-0.00"),
            5,
            Decimal("1.2"),
            Decimal("1.25"),
        ]
        for price in cases:
            with self.subTest(price=price):
                result = validate({"product": "Pen", "quantity": 1, "unit_price": price})
                self.assertIsInstance(result, Sale)

    def test_non_dict_record_rejected(self) -> None:
        for raw in (None, "Pen", 42, [1, 2], True):
            with self.subTest(raw=raw):
                result = validate(raw)
                self.assertIsInstance(result, str)

    def test_invalid_product_cases(self) -> None:
        invalid_records = [
            {"quantity": 1, "unit_price": Decimal("1.00")},
            {"product": None, "quantity": 1, "unit_price": Decimal("1.00")},
            {"product": "", "quantity": 1, "unit_price": Decimal("1.00")},
            {"product": "   \t ", "quantity": 1, "unit_price": Decimal("1.00")},
            {"product": 123, "quantity": 1, "unit_price": Decimal("1.00")},
            {"product": True, "quantity": 1, "unit_price": Decimal("1.00")},
            {"product": ["Pen"], "quantity": 1, "unit_price": Decimal("1.00")},
        ]
        for raw in invalid_records:
            with self.subTest(raw=raw):
                result = validate(raw)
                self.assertIsInstance(result, str)

    def test_invalid_quantity_cases(self) -> None:
        invalid_quantities = [
            0,
            -1,
            Decimal("5.0"),
            Decimal("1.5"),
            5.0,
            1.5,
            "2",
            "two",
            True,
            False,
            float("nan"),
            float("inf"),
            None,
        ]
        for qty in invalid_quantities:
            with self.subTest(quantity=qty):
                result = validate(
                    {"product": "Pen", "quantity": qty, "unit_price": Decimal("1.00")}
                )
                self.assertIsInstance(result, str)

        missing = validate({"product": "Pen", "unit_price": Decimal("1.00")})
        self.assertIsInstance(missing, str)

    def test_invalid_unit_price_cases(self) -> None:
        invalid_prices = [
            -1,
            Decimal("-0.01"),
            "1.20",
            "abc",
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("1.234"),
            Decimal("1.200"),
            Decimal("1e-3"),
            1.234,
            True,
            False,
            None,
        ]
        for price in invalid_prices:
            with self.subTest(unit_price=price):
                result = validate({"product": "Pen", "quantity": 1, "unit_price": price})
                self.assertIsInstance(result, str)

        missing = validate({"product": "Pen", "quantity": 1})
        self.assertIsInstance(missing, str)


if __name__ == "__main__":
    unittest.main()
