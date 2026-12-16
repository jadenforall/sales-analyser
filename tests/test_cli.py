"""Unit and acceptance tests for the Sales Analyser CLI."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from sales_analyser.cli import main

ACCEPTANCE_DIR = Path(__file__).resolve().parent.parent / "acceptance"


def _run_main(argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class TestCli(unittest.TestCase):
    """Tests for CLI behavior and acceptance examples A1-A8."""

    def test_a1_single_csv(self) -> None:
        code, out, err = _run_main([str(ACCEPTANCE_DIR / "sales.csv")])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(
            out.splitlines(),
            [
                "Notebook 5 / 12.50",
                "Pen 10 / 12.00",
                "Total 15 / 24.50",
            ],
        )

    def test_a2_and_a3_mixed_csv_json_with_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_csv = Path(tmp) / "out.csv"
            out_json = Path(tmp) / "out.json"
            code, out, err = _run_main(
                [
                    str(ACCEPTANCE_DIR / "sales.csv"),
                    str(ACCEPTANCE_DIR / "sales.json"),
                    "--out-csv",
                    str(out_csv),
                    "--out-json",
                    str(out_json),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(err, "")
            self.assertEqual(
                out.splitlines(),
                [
                    "Backpack 1 / 35.90",
                    "Pen 15 / 18.00",
                    "Notebook 5 / 12.50",
                    "Total 21 / 66.40",
                ],
            )
            self.assertEqual(
                out_csv.read_text(encoding="utf-8").splitlines(),
                [
                    "product,quantity,revenue",
                    "Backpack,1,35.90",
                    "Pen,15,18.00",
                    "Notebook,5,12.50",
                ],
            )
            self.assertEqual(
                json.loads(out_json.read_text(encoding="utf-8")),
                {
                    "products": [
                        {"product": "Backpack", "quantity": 1, "revenue": "35.90"},
                        {"product": "Pen", "quantity": 15, "revenue": "18.00"},
                        {"product": "Notebook", "quantity": 5, "revenue": "12.50"},
                    ],
                    "total_quantity": 21,
                    "total_revenue": "66.40",
                },
            )

    def test_a4_mixed_records_writes_exports_on_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_csv = Path(tmp) / "mixed_out.csv"
            code, out, err = _run_main(
                [
                    str(ACCEPTANCE_DIR / "mixed.csv"),
                    "--out-csv",
                    str(out_csv),
                ]
            )
            self.assertEqual(code, 1)
            self.assertEqual(out.splitlines(), ["Pen 4 / 4.80", "Total 4 / 4.80"])
            err_lines = err.splitlines()
            self.assertEqual(len(err_lines), 4)
            self.assertTrue(err_lines[0].startswith("mixed.csv: record 2: "))
            self.assertTrue(err_lines[1].startswith("mixed.csv: record 3: "))
            self.assertTrue(err_lines[2].startswith("mixed.csv: record 4: "))
            self.assertTrue(err_lines[3].startswith("mixed.csv: record 5: "))
            self.assertTrue(out_csv.exists())

    def test_a5_a6_a7_a8_fatal_errors_return_exit_2_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            a7_out = Path(tmp) / "should_not_exist.csv"
            cases = [
                [str(ACCEPTANCE_DIR / "broken.json")],
                [str(ACCEPTANCE_DIR / "notes.txt")],
                [
                    str(ACCEPTANCE_DIR / "sales.csv"),
                    str(ACCEPTANCE_DIR / "broken.json"),
                    "--out-csv",
                    str(a7_out),
                ],
                [str(ACCEPTANCE_DIR / "missing_column.csv")],
            ]
            for argv in cases:
                with self.subTest(argv=argv):
                    code, out, err = _run_main(argv)
                    self.assertEqual(code, 2)
                    self.assertEqual(out, "")
                    self.assertEqual(len(err.splitlines()), 1)
                    self.assertNotIn("Traceback", err)
            self.assertFalse(a7_out.exists())

    def test_no_valid_records_overall_returns_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_json = Path(tmp) / "empty.json"
            empty_json.write_text("[]", encoding="utf-8")
            out_csv = Path(tmp) / "out.csv"
            code, out, err = _run_main([str(empty_json), "--out-csv", str(out_csv)])
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertEqual(len(err.splitlines()), 1)
            self.assertFalse(out_csv.exists())

    def test_all_rejected_reports_every_reason_before_the_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "bad.csv"
            bad_csv.write_text(
                "product,quantity,unit_price\nPen,-1,1.20\n,2,3.00\n", encoding="utf-8"
            )
            code, out, err = _run_main([str(bad_csv)])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertEqual(
            err.splitlines(),
            [
                "bad.csv: record 1: quantity must be greater than 0",
                "bad.csv: record 2: product cannot be empty",
                "Error: No valid records found",
            ],
        )

    def test_unwritable_export_path_returns_exit_2_with_one_line_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_out = Path(tmp) / "missing_dir" / "out.csv"
            code, out, err = _run_main(
                [str(ACCEPTANCE_DIR / "sales.csv"), "--out-csv", str(bad_out)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertEqual(len(err.splitlines()), 1)
            self.assertNotIn("Traceback", err)

    def test_partial_export_failure_leaves_no_new_file_and_keeps_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            new_csv = Path(tmp) / "new_out.csv"
            bad_json = Path(tmp) / "missing_dir" / "out.json"
            code, out, err = _run_main(
                [
                    str(ACCEPTANCE_DIR / "sales.csv"),
                    "--out-csv",
                    str(new_csv),
                    "--out-json",
                    str(bad_json),
                ]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertEqual(len(err.splitlines()), 1)
            self.assertFalse(new_csv.exists())

            existing_csv = Path(tmp) / "existing.csv"
            existing_csv.write_text("original-content\n", encoding="utf-8")
            code2, out2, err2 = _run_main(
                [
                    str(ACCEPTANCE_DIR / "sales.csv"),
                    "--out-csv",
                    str(existing_csv),
                    "--out-json",
                    str(bad_json),
                ]
            )
            self.assertEqual(code2, 2)
            self.assertEqual(out2, "")
            self.assertEqual(len(err2.splitlines()), 1)
            self.assertEqual(
                existing_csv.read_text(encoding="utf-8"),
                "original-content\n",
            )

    def test_export_cannot_overwrite_input_or_collide_with_other_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sales_copy = Path(tmp) / "sales.csv"
            original = (ACCEPTANCE_DIR / "sales.csv").read_text(encoding="utf-8")
            sales_copy.write_text(original, encoding="utf-8")

            code, out, err = _run_main(
                [str(sales_copy), "--out-csv", str(sales_copy)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertEqual(len(err.splitlines()), 1)
            self.assertEqual(sales_copy.read_text(encoding="utf-8"), original)

            same_out = Path(tmp) / "same_out.txt"
            code2, out2, err2 = _run_main(
                [
                    str(sales_copy),
                    "--out-csv",
                    str(same_out),
                    "--out-json",
                    str(same_out),
                ]
            )
            self.assertEqual(code2, 2)
            self.assertEqual(out2, "")
            self.assertEqual(len(err2.splitlines()), 1)
            self.assertFalse(same_out.exists())

    def test_top_limits_output_and_exports_but_not_totals(self) -> None:
        inputs = [str(ACCEPTANCE_DIR / "sales.csv"), str(ACCEPTANCE_DIR / "sales.json")]
        with tempfile.TemporaryDirectory() as tmp:
            out_csv = Path(tmp) / "out.csv"
            out_json = Path(tmp) / "out.json"
            code, out, err = _run_main(
                [*inputs, "--top", "2", "--out-csv", str(out_csv), "--out-json", str(out_json)]
            )
            csv_lines = out_csv.read_text(encoding="utf-8").splitlines()
            payload = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(
            out.splitlines(), ["Backpack 1 / 35.90", "Pen 15 / 18.00", "Total 21 / 66.40"]
        )
        self.assertEqual(
            csv_lines, ["product,quantity,revenue", "Backpack,1,35.90", "Pen,15,18.00"]
        )
        self.assertEqual([item["product"] for item in payload["products"]], ["Backpack", "Pen"])
        self.assertEqual((payload["total_quantity"], payload["total_revenue"]), (21, "66.40"))

    def test_top_larger_than_product_count_shows_all(self) -> None:
        code, out, _ = _run_main([str(ACCEPTANCE_DIR / "sales.csv"), "--top", "99"])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 3)

    def test_invalid_top_returns_exit_2(self) -> None:
        for value in ("0", "-1", "1.5", "two", ""):
            with self.subTest(value=value):
                code, out, err = _run_main([str(ACCEPTANCE_DIR / "sales.csv"), f"--top={value}"])
                self.assertEqual((code, out), (2, ""))
                self.assertIn("whole number greater than 0", err)

    def test_main_always_returns_int_and_no_version_flag(self) -> None:
        for argv in ([], ["--unknown"], ["--version"]):
            with self.subTest(argv=argv):
                code, _, _ = _run_main(argv)
                self.assertIsInstance(code, int)
                self.assertEqual(code, 2)

        help_code, help_out, _ = _run_main(["--help"])
        self.assertIsInstance(help_code, int)
        self.assertEqual(help_code, 0)
        self.assertIn("INPUT", help_out)

    def test_module_entrypoint_subprocess(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "sales_analyser", str(ACCEPTANCE_DIR / "sales.csv")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(
            proc.stdout.splitlines(),
            [
                "Notebook 5 / 12.50",
                "Pen 10 / 12.00",
                "Total 15 / 24.50",
            ],
        )


if __name__ == "__main__":
    unittest.main()
