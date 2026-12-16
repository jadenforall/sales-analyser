"""Unit tests for CSV and JSON exporters."""

from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
import unittest

from sales_analyser.exporters import export_csv, export_json
from sales_analyser.models import InputError, ProductSummary


class TestExporters(unittest.TestCase):
    """Tests for export_csv and export_json."""

    def test_export_csv_writes_headers_order_and_two_decimals(self) -> None:
        summaries = [
            ProductSummary(product="Backpack", quantity=1, revenue=Decimal("35.90")),
            ProductSummary(product="Pen", quantity=15, revenue=Decimal("18.00")),
            ProductSummary(product="Notebook", quantity=5, revenue=Decimal("12.50")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "summary.csv"
            export_csv(summaries, out_path)
            content = out_path.read_text(encoding="utf-8")

        self.assertEqual(
            content.splitlines(),
            [
                "product,quantity,revenue",
                "Backpack,1,35.90",
                "Pen,15,18.00",
                "Notebook,5,12.50",
            ],
        )

    def test_export_json_writes_expected_schema_and_types(self) -> None:
        summaries = [
            ProductSummary(product="Café", quantity=2, revenue=Decimal("3.00")),
            ProductSummary(product="Pen", quantity=1, revenue=Decimal("1.20")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "summary.json"
            export_json(
                summaries,
                out_path,
                total_quantity=3,
                total_revenue=Decimal("4.20"),
            )
            payload = json.loads(out_path.read_text(encoding="utf-8"))

        self.assertEqual(
            payload,
            {
                "products": [
                    {"product": "Café", "quantity": 2, "revenue": "3.00"},
                    {"product": "Pen", "quantity": 1, "revenue": "1.20"},
                ],
                "total_quantity": 3,
                "total_revenue": "4.20",
            },
        )
        self.assertIsInstance(payload["total_quantity"], int)
        self.assertIsInstance(payload["total_revenue"], str)

    @unittest.skipIf(os.name == "nt", "POSIX file permissions")
    def test_exported_files_use_normal_permissions(self) -> None:
        summaries = [ProductSummary(product="Pen", quantity=1, revenue=Decimal("1.20"))]
        with tempfile.TemporaryDirectory() as tmp:
            normal = Path(tmp) / "normal.txt"
            normal.write_text("x", encoding="utf-8")
            out_csv = Path(tmp) / "out.csv"
            export_csv(summaries, out_csv)
            self.assertEqual(out_csv.stat().st_mode, normal.stat().st_mode)

    def test_unwritable_paths_raise_input_error(self) -> None:
        summaries = [ProductSummary(product="Pen", quantity=1, revenue=Decimal("1.20"))]
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir_csv = Path(tmp) / "missing_dir" / "out.csv"
            missing_dir_json = Path(tmp) / "missing_dir" / "out.json"
            with self.assertRaises(InputError):
                export_csv(summaries, missing_dir_csv)
            with self.assertRaises(InputError):
                export_json(summaries, missing_dir_json)


if __name__ == "__main__":
    unittest.main()
