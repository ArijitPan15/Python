import unittest
from scheduler import schedule


class SchedulerTests(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(schedule({"A": 5, "B": 3}, 2),
                         ([("A", 0, 2), ("B", 2, 4), ("A", 4, 6),
                           ("B", 6, 7), ("A", 7, 8)], {"B": 7, "A": 8}))

    def test_empty(self):
        self.assertEqual(schedule({}, 2), ([], {}))

    def test_large_quantum(self):
        self.assertEqual(schedule({"A": 2, "B": 1}, 10),
                         ([("A", 0, 2), ("B", 2, 3)], {"A": 2, "B": 3}))

    def test_invalid(self):
        for bursts, quantum in [({"A": 0}, 1), ({"A": True}, 1), ({}, 0), ({}, 1.5)]:
            with self.subTest(bursts=bursts, quantum=quantum):
                with self.assertRaises(ValueError):
                    schedule(bursts, quantum)

    def test_input_unchanged(self):
        bursts = {"A": 3}
        schedule(bursts, 1)
        self.assertEqual(bursts, {"A": 3})
