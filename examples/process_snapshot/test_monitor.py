"""Unit tests for the process snapshot helpers."""
import os
import unittest
from unittest.mock import patch

from monitor import capture_process, is_process_running, wait_for_exit


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def now(self):
        return self.value

    def sleep(self, seconds):
        self.value += seconds


class ProcessSnapshotTests(unittest.TestCase):
    def test_snapshot_describes_current_process(self):
        snapshot = capture_process()
        self.assertEqual(snapshot.pid, os.getpid())
        self.assertEqual(snapshot.parent_pid, os.getppid())
        self.assertTrue(snapshot.executable)
        self.assertTrue(snapshot.working_directory)
        self.assertIn("python_version", snapshot.to_dict())

    def test_snapshot_rejects_different_or_boolean_pid(self):
        with self.assertRaises(ValueError):
            capture_process(os.getpid() + 1)
        with self.assertRaises(ValueError):
            capture_process(True)

    def test_running_process(self):
        with patch("monitor.os.kill") as kill:
            self.assertTrue(is_process_running(123))
            kill.assert_called_once_with(123, 0)

    def test_missing_process(self):
        with patch("monitor.os.kill", side_effect=ProcessLookupError):
            self.assertFalse(is_process_running(123))

    def test_permission_denied_means_process_exists(self):
        with patch("monitor.os.kill", side_effect=PermissionError):
            self.assertTrue(is_process_running(123))

    def test_invalid_pid_values(self):
        for pid in (0, -1, True, "123"):
            with self.subTest(pid=pid), self.assertRaises(ValueError):
                is_process_running(pid)

    def test_wait_returns_when_process_exits(self):
        states = iter((True, True, False))
        clock = FakeClock()
        result = wait_for_exit(
            123, 2, 0.25,
            is_running=lambda _pid: next(states),
            clock=clock.now,
            sleep=clock.sleep,
        )
        self.assertTrue(result)
        self.assertEqual(clock.value, 0.5)

    def test_wait_returns_false_at_timeout(self):
        clock = FakeClock()
        result = wait_for_exit(
            123, 0.5, 0.25,
            is_running=lambda _pid: True,
            clock=clock.now,
            sleep=clock.sleep,
        )
        self.assertFalse(result)
        self.assertEqual(clock.value, 0.5)

    def test_wait_validates_negative_and_zero_interval(self):
        with self.assertRaises(ValueError):
            wait_for_exit(123, -1)
        with self.assertRaises(ValueError):
            wait_for_exit(123, 1, 0)

    def test_wait_rejects_nonfinite_and_non_numeric_durations(self):
        invalid = (float("nan"), float("inf"), float("-inf"), True, "1")
        for value in invalid:
            with self.subTest(timeout=value), self.assertRaises(ValueError):
                wait_for_exit(123, value, 0.1)
            with self.subTest(poll_interval=value), self.assertRaises(ValueError):
                wait_for_exit(123, 1, value)

    def test_zero_timeout_checks_running_process_once(self):
        checks = []
        result = wait_for_exit(
            123, 0, is_running=lambda _pid: checks.append(1) or True
        )
        self.assertFalse(result)
        self.assertEqual(len(checks), 1)


if __name__ == "__main__":
    unittest.main()
