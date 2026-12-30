"""Crash-resistant same-directory text replacement with focused tests.

Run:
    python atomic_file.py

The helper writes UTF-8 text to a temporary sibling, flushes it, optionally
syncs file data, then atomically replaces the destination. Atomic visibility
depends on the filesystem and does not guarantee directory-entry durability
on every platform. The destination's existing permissions are not preserved.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def atomic_write_text(
    destination: str | os.PathLike[str],
    content: str,
    *,
    encoding: str = "utf-8",
    sync: bool = True,
) -> None:
    """Atomically replace *destination* with encoded text.

    The parent directory must already exist. A temporary file is created in
    that directory so os.replace stays on the same filesystem. If writing or
    replacement fails, the old destination is left untouched where the
    underlying filesystem provides atomic replace semantics.
    """
    if not isinstance(content, str):
        raise TypeError("content must be str")
    if not isinstance(encoding, str) or not encoding:
        raise ValueError("encoding must be a non-empty string")

    target = Path(destination)
    parent = target.parent
    if not parent.is_dir():
        raise FileNotFoundError(f"parent directory does not exist: {parent}")

    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding=encoding,
            newline="",
            dir=parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = temporary.name
            temporary.write(content)
            temporary.flush()
            if sync:
                os.fsync(temporary.fileno())

        os.replace(temporary_path, target)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass


class AtomicWriteTests(unittest.TestCase):
    def test_creates_new_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "settings.txt"
            atomic_write_text(target, "mode=development\\n")
            self.assertEqual("mode=development\\n", target.read_text())

    def test_replaces_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "settings.txt"
            target.write_text("old")
            atomic_write_text(target, "new")
            self.assertEqual("new", target.read_text())

    def test_preserves_old_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "settings.txt"
            target.write_text("old")
            with patch("os.replace", side_effect=OSError("simulated failure")):
                with self.assertRaisesRegex(OSError, "simulated failure"):
                    atomic_write_text(target, "new")
            self.assertEqual("old", target.read_text())
            self.assertEqual(["settings.txt"], sorted(p.name for p in Path(directory).iterdir()))

    def test_rejects_non_string_content(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(TypeError):
                atomic_write_text(Path(directory) / "x", b"bytes")  # type: ignore[arg-type]

    def test_parent_directory_must_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "missing" / "settings.txt"
            with self.assertRaises(FileNotFoundError):
                atomic_write_text(target, "value")

    def test_custom_encoding(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "message.txt"
            atomic_write_text(target, "café", encoding="utf-8")
            self.assertEqual("café".encode(), target.read_bytes())

    def test_sync_can_be_disabled(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "quick.txt"
            with patch("os.fsync") as sync:
                atomic_write_text(target, "ok", sync=False)
            sync.assert_not_called()
            self.assertEqual("ok", target.read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
