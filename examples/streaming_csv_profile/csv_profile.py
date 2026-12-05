"""Streaming CSV column profiler, with CLI and executable self-tests.

Usage: python csv_profile.py data.csv
Tests: python csv_profile.py --self-test
Reports nonblank and blank counts per column without retaining rows.
Rejects duplicate headers and ragged records rather than silently losing data.
"""
import argparse
import csv
import json
import sys
import unittest
from io import StringIO


def profile(stream):
    reader = csv.reader(stream, strict=True)
    headers = next(reader, None)
    if not headers or any(not h.strip() for h in headers):
        raise ValueError("CSV requires nonempty column names")
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate column names")
    columns = {h: {"blank": 0, "nonblank": 0} for h in headers}
    rows = 0
    for row in reader:
        if len(row) != len(headers):
            raise ValueError(f"Wrong column count at line {reader.line_num}")
        rows += 1
        for header, value in zip(headers, row):
            columns[header]["nonblank" if value.strip() else "blank"] += 1
    return {"rows": rows, "columns": columns}


class ProfileTests(unittest.TestCase):
    def test_counts(self):
        result = profile(StringIO('name,score\n"A,B",10\nC, \n'))
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["columns"]["score"], {"blank": 1, "nonblank": 1})

    def test_header_only(self):
        self.assertEqual(profile(StringIO("a,b\n"))["rows"], 0)

    def test_invalid(self):
        for data in ("", "a,a\n", "a,b\n1\n", "a\n1,2\n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                profile(StringIO(data))

    def test_multiline(self):
        self.assertEqual(profile(StringIO('a\n"x\ny"\n'))["rows"], 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ProfileTests)
        return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1
    if not args.path:
        parser.error("provide a CSV path or --self-test")
    try:
        with open(args.path, encoding="utf-8-sig", newline="") as stream:
            print(json.dumps(profile(stream), indent=2, ensure_ascii=False))
    except (OSError, ValueError, csv.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
