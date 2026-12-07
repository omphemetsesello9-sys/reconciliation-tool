"""
Tests for recon_tool.py
Run them with:  python -m unittest -v
"""

import csv
import os
import tempfile
import unittest

import recon_tool as rt


def row(reference, amount, date="2026-11-01", description="x"):
    return {"reference": reference, "date": date, "description": description, "amount": amount}


class TestCleaning(unittest.TestCase):
    def test_reference_is_trimmed_and_uppercased(self):
        cleaned = rt.clean_row({"reference": " inv-1011 ", "date": "2026-11-01", "description": "salary", "amount": "-10"})
        self.assertEqual(cleaned["reference"], "INV-1011")

    def test_bad_date_is_rejected(self):
        self.assertIsNone(rt.clean_row({"reference": "A", "date": "nope", "description": "", "amount": "1"}))

    def test_bad_amount_is_rejected(self):
        self.assertIsNone(rt.clean_row({"reference": "A", "date": "2026-11-01", "description": "", "amount": "abc"}))

    def test_missing_reference_is_rejected(self):
        self.assertIsNone(rt.clean_row({"reference": "  ", "date": "2026-11-01", "description": "", "amount": "1"}))

    def test_transform_counts_rejected(self):
        good, rejected = rt.transform(
            [
                {"reference": "A", "date": "2026-11-01", "description": "", "amount": "1"},
                {"reference": "B", "date": "bad", "description": "", "amount": "1"},
            ]
        )
        self.assertEqual((len(good), rejected), (1, 1))


class TestChecks(unittest.TestCase):
    def setUp(self):
        self.conn = rt.connect(":memory:")
        rt.load(
            self.conn,
            "ledger",
            [
                row("INV-1", 100.0),  # matches exactly
                row("INV-2", 200.0),  # bank has a different amount
                row("INV-3", 300.0),  # missing from the bank
                row("INV-4", 400.0),  # bank lists it twice
            ],
        )
        rt.load(
            self.conn,
            "bank",
            [
                row("INV-1", 100.0),
                row("INV-2", 190.0),
                row("INV-4", 400.0),
                row("INV-4", 400.0),
                row("INV-9", 900.0),  # missing from the ledger
            ],
        )

    def tearDown(self):
        self.conn.close()

    def test_duplicates(self):
        self.assertEqual(rt.find_bank_duplicates(self.conn), [("INV-4", 2)])

    def test_missing_in_bank(self):
        self.assertEqual([r[0] for r in rt.missing_in_bank(self.conn)], ["INV-3"])

    def test_missing_in_ledger(self):
        self.assertEqual([r[0] for r in rt.missing_in_ledger(self.conn)], ["INV-9"])

    def test_amount_mismatch(self):
        self.assertEqual(rt.amount_mismatches(self.conn), [("INV-2", 200.0, 190.0, -10.0)])

    def test_matched_count_counts_each_reference_once(self):
        # INV-1 and INV-4 match exactly (INV-4 is a duplicate but still one reference)
        self.assertEqual(rt.matched_count(self.conn), 2)

    def test_run_checks_returns_everything(self):
        results = rt.run_checks(self.conn)
        self.assertEqual(results["ledger_rows"], 4)
        self.assertEqual(results["bank_rows"], 5)
        self.assertEqual(len(results["duplicates"]), 1)


class TestExport(unittest.TestCase):
    def test_issues_are_written_to_csv(self):
        results = {
            "duplicates": [("INV-4", 2)],
            "missing_in_bank": [("INV-3", "2026-11-01", 300.0)],
            "missing_in_ledger": [],
            "mismatches": [("INV-2", 200.0, 190.0, -10.0)],
        }
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "issues.csv")
            saved = rt.export_issues(results, path)
            with open(path, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(saved, 3)
        self.assertEqual({r["problem"] for r in rows}, {"duplicate_in_bank", "missing_in_bank", "amount_mismatch"})


class TestEndToEnd(unittest.TestCase):
    def test_messy_references_still_match(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger = os.path.join(folder, "ledger.csv")
            bank = os.path.join(folder, "bank.csv")
            for path, ref in ((ledger, "INV-1"), (bank, " inv-1 ")):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(["reference", "date", "description", "amount"])
                    w.writerow([ref, "2026-11-01", "Payment", "-50.00"])
            results = rt.reconcile_files(ledger, bank, os.path.join(folder, "t.db"))
        self.assertEqual(results["matched"], 1)
        self.assertEqual(results["missing_in_bank"], [])
        self.assertEqual(results["missing_in_ledger"], [])


if __name__ == "__main__":
    unittest.main()
