import unittest
from range_parser import parse_range

class RangeTests(unittest.TestCase):
    def test_valid(self):
        for header, expected in [
            ("bytes=0-0", (0, 0)), ("bytes=3-", (3, 9)),
            ("bytes=-3", (7, 9)), ("bytes=-20", (0, 9)),
            ("bytes=8-99", (8, 9))
        ]:
            with self.subTest(header=header):
                self.assertEqual(parse_range(header, 10), expected)

    def test_invalid(self):
        for header in ["bytes=-0", "bytes=-", "bytes=10-", "bytes=5-2",
                       "bytes=0-1,3-4", "items=0-1", "bytes=+1-2"]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                parse_range(header, 10)

    def test_empty(self):
        with self.assertRaises(ValueError):
            parse_range("bytes=0-", 0)
