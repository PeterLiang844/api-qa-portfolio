import unittest
from pathlib import Path

from case_studies.catalog_import.catalog import Issue, validate_csv


HEADER = "sku,warehouse,on_hand\n"


class CatalogImportTests(unittest.TestCase):
    def test_accepts_zero_and_normalizes_inventory_keys(self):
        self.assertEqual(
            validate_csv("\ufeff" + HEADER + "  item-a , dc-1 ,0\nITEM-B,DC-1,1000000\n"),
            ({("ITEM-A", "DC-1"): 0, ("ITEM-B", "DC-1"): 1_000_000}, []),
        )

    def test_preserves_two_warehouses_for_one_sku(self):
        self.assertEqual(
            validate_csv(HEADER + "ITEM-A,DC-1,5\nITEM-A,DC-2,7\n"),
            ({("ITEM-A", "DC-1"): 5, ("ITEM-A", "DC-2"): 7}, []),
        )

    def test_rejects_empty_or_mismatched_header(self):
        for source in ("", "sku,on_hand,warehouse\n"):
            with self.subTest(source=source):
                self.assertEqual(validate_csv(source), ({}, [Issue(1, "invalid_header")]))

    def test_rejects_missing_key_and_wrong_column_count(self):
        self.assertEqual(
            validate_csv(HEADER + ",DC-1,5\nITEM-A,DC-2\n"),
            ({}, [Issue(2, "missing_sku_or_warehouse"), Issue(3, "wrong_column_count")]),
        )

    def test_rejects_quantities_outside_contract(self):
        for quantity in ("", "-1", "2.5", "1000001", "１２", "10000000"):
            with self.subTest(quantity=quantity):
                self.assertEqual(
                    validate_csv(HEADER + f"ITEM-A,DC-1,{quantity}\n"),
                    ({}, [Issue(2, "invalid_quantity")]),
                )

    def test_rejects_malformed_quoted_input(self):
        self.assertEqual(
            validate_csv(HEADER + '"ITEM-A,DC-1,5\ncontinues here'),
            ({}, [Issue(2, "invalid_csv_syntax")]),
        )

    def test_duplicate_fixture_rejects_entire_batch_with_record_numbers(self):
        source = Path(__file__).with_name("duplicate-sku.csv").read_text(encoding="utf-8")
        self.assertEqual(validate_csv(source), ({}, [Issue(4, "duplicate_inventory_key", 2)]))
