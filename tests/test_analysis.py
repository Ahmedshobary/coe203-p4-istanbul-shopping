import tempfile
import unittest
from pathlib import Path
from analyze import clean, summarize


class AnalysisTests(unittest.TestCase):
    def test_audit_and_rollups(self):
        rows, audit = clean(Path(__file__).resolve().parents[1] / "example/demo.csv")
        self.assertEqual(audit, dict(input_rows=7, accepted_rows=4, missing_value=1,
                                     invalid_value=1, duplicate_invoice=1))
        self.assertEqual(rows[0][0], "2024-01-13")
        categories, units, months, malls = summarize(rows)
        self.assertEqual(categories["Clothing"], 2)
        self.assertEqual(units["Books"], 4)
        self.assertEqual(months["2024-02"], 2)
        self.assertEqual(malls["Demo Mall A"], 2)

    def test_bad_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            csv = Path(folder) / "broken.csv"
            csv.write_text("invoice_no,category\n1,Books\n")
            with self.assertRaisesRegex(ValueError, "Missing CSV columns"):
                clean(csv)

    def test_conflicting_invoice(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "conflict.csv"
            target.write_text("invoice_no,category,quantity,price,invoice_date,shopping_mall\n"
                              "A,Books,1,2,1/2/2024,Mall\nA,Books,3,2,1/2/2024,Mall\n")
            with self.assertRaisesRegex(ValueError, "Conflicting data for invoice A"):
                clean(target)


if __name__ == "__main__":
    unittest.main()
