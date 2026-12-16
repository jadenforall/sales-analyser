"""Unit tests for CSV/JSON readers and extension dispatch."""

from decimal import Decimal
import math
from pathlib import Path
import tempfile
import unittest

from sales_analyser.models import InputError
from sales_analyser.readers import get_reader, read_csv, read_json

ACCEPTANCE_DIR = Path(__file__).resolve().parent.parent / "acceptance"


class TestGetReader(unittest.TestCase):
    """Tests for get_reader(path)."""

    def test_selects_reader_case_insensitively(self) -> None:
        self.assertIs(get_reader("sales.csv"), read_csv)
        self.assertIs(get_reader("SALES.CSV"), read_csv)
        self.assertIs(get_reader("sales.json"), read_json)
        self.assertIs(get_reader("Sales.Json"), read_json)

    def test_rejects_unsupported_extensions(self) -> None:
        for path in (ACCEPTANCE_DIR / "notes.txt", "sales.xlsx", "no_extension"):
            with self.subTest(path=path):
                with self.assertRaises(InputError):
                    get_reader(path)


class TestReadCsv(unittest.TestCase):
    """Tests for read_csv(path)."""

    def test_reads_valid_acceptance_csv(self) -> None:
        records = read_csv(ACCEPTANCE_DIR / "sales.csv")
        self.assertEqual(
            records,
            [
                {"product": "Notebook", "quantity": 3, "unit_price": Decimal("2.50")},
                {"product": "Pen", "quantity": 10, "unit_price": Decimal("1.20")},
                {"product": "Notebook", "quantity": 2, "unit_price": Decimal("2.50")},
            ],
        )

    def test_reads_bom_skips_blank_lines_and_handles_mixed_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "bom_blank.csv"
            csv_path.write_bytes(
                "\ufeffproduct,quantity,unit_price,notes\n"
                "\n"
                " Pen , 4 , 1.20 ,ok\n"
                "   \n"
                "Eraser,5.0,1.200,extra\n"
                "Book,two,NaN,extra\n"
                "Short,1\n".encode("utf-8")
            )
            records = read_csv(csv_path)

        self.assertEqual(len(records), 4)
        self.assertEqual(records[0]["quantity"], 4)
        self.assertEqual(records[0]["unit_price"], Decimal("1.20"))
        self.assertEqual(records[1]["quantity"], "5.0")
        self.assertEqual(records[1]["unit_price"], Decimal("1.200"))
        self.assertEqual(records[2]["quantity"], "two")
        self.assertTrue(records[2]["unit_price"].is_nan())
        self.assertNotIn("unit_price", records[3])

    def test_huge_quantity_is_left_for_validation_to_reject(self) -> None:
        digits = "9" * 5000
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "huge.csv"
            csv_path.write_text(
                f"product,quantity,unit_price\nPen,{digits},1.20\n", encoding="utf-8"
            )
            records = read_csv(csv_path)
        self.assertEqual(records[0]["quantity"], digits)

    def test_missing_required_column_raises_input_error(self) -> None:
        with self.assertRaises(InputError):
            read_csv(ACCEPTANCE_DIR / "missing_column.csv")

    def test_empty_file_raises_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_path = Path(tmp) / "empty.csv"
            empty_path.write_text("", encoding="utf-8")
            with self.assertRaises(InputError):
                read_csv(empty_path)

    def test_missing_and_invalid_encoding_raise_input_error(self) -> None:
        with self.assertRaises(InputError):
            read_csv(ACCEPTANCE_DIR / "does_not_exist.csv")

        with tempfile.TemporaryDirectory() as tmp:
            bad_utf8 = Path(tmp) / "bad.csv"
            bad_utf8.write_bytes(b"\xff\xfeproduct,quantity,unit_price\n")
            with self.assertRaises(InputError):
                read_csv(bad_utf8)

    def test_malformed_csv_quoting_raises_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "bad_quote.csv"
            bad_csv.write_text('product,quantity,unit_price\n"Pen,1,1.00\n', encoding="utf-8")
            with self.assertRaises(InputError):
                read_csv(bad_csv)


class TestReadJson(unittest.TestCase):
    """Tests for read_json(path)."""

    def test_reads_valid_acceptance_json(self) -> None:
        records = read_json(ACCEPTANCE_DIR / "sales.json")
        self.assertEqual(
            records,
            [
                {"product": "Pen", "quantity": 5, "unit_price": Decimal("1.20")},
                {"product": "Backpack", "quantity": 1, "unit_price": Decimal("35.90")},
            ],
        )
        self.assertIsInstance(records[0]["unit_price"], Decimal)

    def test_preserves_decimals_strings_nan_infinity_and_non_objects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "cases.json"
            json_path.write_text(
                "[\n"
                '  {"product": "Pen", "quantity": 5.0, "unit_price": 1.200},\n'
                '  {"product": "Book", "quantity": "2", "unit_price": "1.50"},\n'
                '  {"product": "Ruler", "quantity": 1, "unit_price": NaN},\n'
                '  {"product": "Tape", "quantity": 1, "unit_price": Infinity},\n'
                '  "not_an_object"\n'
                "]\n",
                encoding="utf-8",
            )
            records = read_json(json_path)

        self.assertEqual(len(records), 5)
        self.assertEqual(records[0]["quantity"], Decimal("5.0"))
        self.assertEqual(records[0]["unit_price"], Decimal("1.200"))
        self.assertEqual(records[0]["unit_price"].as_tuple().exponent, -3)
        self.assertEqual(records[1]["quantity"], "2")
        self.assertEqual(records[1]["unit_price"], "1.50")
        self.assertTrue(math.isnan(records[2]["unit_price"]))
        self.assertTrue(math.isinf(records[3]["unit_price"]))
        self.assertEqual(records[4], "not_an_object")

    def test_broken_json_raises_input_error(self) -> None:
        with self.assertRaises(InputError):
            read_json(ACCEPTANCE_DIR / "broken.json")

    def test_non_list_top_level_raises_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            obj_path = Path(tmp) / "obj.json"
            obj_path.write_text(
                '{"product": "Pen", "quantity": 1, "unit_price": 1.00}',
                encoding="utf-8",
            )
            with self.assertRaises(InputError):
                read_json(obj_path)

    def test_missing_and_invalid_encoding_raise_input_error(self) -> None:
        with self.assertRaises(InputError):
            read_json(ACCEPTANCE_DIR / "missing.json")

        with tempfile.TemporaryDirectory() as tmp:
            bad_utf8 = Path(tmp) / "bad.json"
            bad_utf8.write_bytes(b"\xff\xfe[]")
            with self.assertRaises(InputError):
                read_json(bad_utf8)


if __name__ == "__main__":
    unittest.main()
