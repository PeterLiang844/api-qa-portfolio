# Inventory CSV import QA

An inventory import should reject ambiguous stock counts before they reach the
catalog. This demo treats SKU and warehouse as a pair. It trims whitespace and
normalizes case, accepts integer quantities from 0 through 1,000,000, and
rejects the whole batch if a record fails. Record numbers count the header as
record 1.

From the repository root, run:

```sh
python3 -m unittest -v case_studies.catalog_import.test_catalog
```

**All 7 baseline tests passed.** The checks cover quantity boundaries,
invalid CSV, normalization, duplicate keys and separate warehouses for one SKU.
[View the tests](test_catalog.py).

## Defect report · INV-01

The [synthetic export](duplicate-sku.csv) lists the same SKU and warehouse
twice with different quantities.

| Record | SKU | Warehouse | Quantity |
| --- | --- | --- | ---: |
| 2 | ITEM-A | DC-1 | 20 |
| 4 | item-a | dc-1 | 25 |

Run the suite above to reproduce the issue. The
`test_duplicate_fixture_rejects_entire_batch_with_record_numbers` case reads
the original CSV and checks its result.

The import should reject the batch and report record 4 as a duplicate of record 2.

After normalization, both records in the fixture refer to
`ITEM-A / DC-1` and disagree by 5 units. The corrected import behavior rejects
the batch and reports both record numbers. Zero rows are accepted.

An importer that keeps the last row would silently replace 20
units with 25. Resolve the duplicate at the export source before importing.
