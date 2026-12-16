"""Streaming CSV inventory summary.

Input columns: sku, quantity, unit_price (nonnegative, at most two decimals).
Repeated SKUs are aggregated. Values are exact integer cents.
Usage: python inventory.py inventory.csv
Tests: python -m unittest inventory
Memory: O(distinct SKUs). Invalid rows abort the entire report.
"""
import argparse
import csv
import re
import unittest
from io import StringIO


def summarize(stream):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != ["sku", "quantity", "unit_price"]:
        raise ValueError("expected sku,quantity,unit_price header")
    totals = {}
    for row in reader:
        sku, qty, price = (row[k] for k in reader.fieldnames)
        if (None in row or not sku or not sku.strip() or qty is None
                or price is None or not re.fullmatch(r"[0-9]+", qty)
                or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", price)):
            raise ValueError(f"invalid inventory row ending at line {reader.line_num}")
        whole, _, fraction = price.partition(".")
        cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
        units, value = totals.get(sku.strip(), (0, 0))
        totals[sku.strip()] = (units + int(qty), value + int(qty) * cents)
    return totals


class InventoryTests(unittest.TestCase):
    def test_repeated_sku(self):
        self.assertEqual({"A": (5, 650)}, summarize(StringIO(
            "sku,quantity,unit_price\nA,2,1.00\nA,3,1.50\n")))

    def test_exact_cents(self):
        self.assertEqual({"B": (3, 30)}, summarize(StringIO(
            "sku,quantity,unit_price\nB,3,0.1\n")))

    def test_empty_inventory(self):
        self.assertEqual({}, summarize(StringIO("sku,quantity,unit_price\n")))

    def test_invalid_rows(self):
        for row in ("A,-1,2", "A,1,2.001", "A,1", "A,1,2,extra", ",1,2"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize(StringIO("sku,quantity,unit_price\n" + row + "\n"))

    def test_quoted_sku(self):
        self.assertEqual({"A,B": (1, 200)}, summarize(StringIO(
            'sku,quantity,unit_price\n"A,B",1,2\n')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    args = parser.parse_args()
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
            totals = summarize(stream)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"Inventory error: {exc}\n")
    writer = csv.writer(__import__("sys").stdout)
    writer.writerow(["sku", "quantity", "value_cents"])
    for sku, (quantity, cents) in sorted(totals.items()):
        writer.writerow([sku, quantity, cents])


if __name__ == "__main__":
    main()
