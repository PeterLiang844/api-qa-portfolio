"""Validate a synthetic SKU/warehouse inventory import before writing inventory."""

import csv
import io
from dataclasses import dataclass


HEADER = ("sku", "warehouse", "on_hand")
MAX_ON_HAND = 1_000_000


@dataclass(frozen=True)
class Issue:
    record: int
    code: str
    first_record: int | None = None


def validate_csv(source: str) -> tuple[dict[tuple[str, str], int], list[Issue]]:
    """Return normalized inventory only if the entire input passes validation."""
    reader = csv.reader(io.StringIO(source.removeprefix("\ufeff"), newline=""), strict=True)
    inventory: dict[tuple[str, str], int] = {}
    origins: dict[tuple[str, str], int] = {}
    issues: list[Issue] = []
    number = 0
    try:
        if tuple(next(reader, ())) != HEADER:
            return {}, [Issue(1, "invalid_header")]
        number = 1
        for fields in reader:
            number += 1
            if len(fields) != len(HEADER):
                issues.append(Issue(number, "wrong_column_count"))
                continue

            sku, warehouse, count = (field.strip() for field in fields)
            if not sku or not warehouse:
                issues.append(Issue(number, "missing_sku_or_warehouse"))
                continue

            key = (sku.upper(), warehouse.upper())
            if key in origins:
                issues.append(Issue(number, "duplicate_inventory_key", origins[key]))
            else:
                origins[key] = number

            if not (count.isascii() and count.isdecimal() and len(count) <= 7):
                issues.append(Issue(number, "invalid_quantity"))
                continue
            quantity = int(count)
            if quantity > MAX_ON_HAND:
                issues.append(Issue(number, "invalid_quantity"))
                continue
            inventory[key] = quantity
    except csv.Error:
        issues.append(Issue(number + 1, "invalid_csv_syntax"))

    return ({} if issues else inventory), issues
