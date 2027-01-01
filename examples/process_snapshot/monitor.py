"""Portable process inspection helpers using only the Python standard library.

The module avoids claiming to expose another process's command line or memory
usage: those details are platform-specific and often restricted.
"""
from __future__ import annotations

import math
import os
import platform
import sys
import time
from dataclasses import asdict, dataclass
from typing import Callable


@dataclass(frozen=True, slots=True)
class ProcessSnapshot:
    """Identity and runtime context for the current Python process."""

    pid: int
    parent_pid: int
    executable: str
    working_directory: str
    platform: str
    python_version: str
    captured_at: float

    def to_dict(self) -> dict[str, int | float | str]:
        """Return a JSON-serializable representation."""
        return asdict(self)


def capture_process(pid: int | None = None) -> ProcessSnapshot:
    """Capture metadata for this process only."""
    current_pid = os.getpid()
    if pid is not None and (
        isinstance(pid, bool) or not isinstance(pid, int) or pid != current_pid
    ):
        raise ValueError("metadata is available only for the current process")

    return ProcessSnapshot(
        pid=current_pid,
        parent_pid=os.getppid(),
        executable=sys.executable,
        working_directory=os.getcwd(),
        platform=platform.platform(),
        python_version=platform.python_version(),
        captured_at=time.time(),
    )


def is_process_running(pid: int) -> bool:
    """Check whether a PID exists without third-party packages.

    PermissionError means the process exists but cannot be signalled by this
    user. PID 0 and negative PIDs are rejected because they have special
    process-group semantics on POSIX systems.
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        raise ValueError("pid must be a positive integer")

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _validate_duration(value: float, name: str, *, allow_zero: bool) -> None:
    """Reject booleans, non-numbers, infinities, NaN, and invalid signs."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"{name} must be a finite number")

    if value < 0 or (not allow_zero and value == 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be {qualifier}")


def wait_for_exit(
    pid: int,
    timeout: float,
    poll_interval: float = 0.1,
    *,
    is_running: Callable[[int], bool] = is_process_running,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Wait for exit; return False if the finite timeout expires.

    Clock, sleep, and the process checker are injectable for deterministic
    tests. No signal other than the existence probe is sent. A zero timeout
    performs one process check before returning False for a running process.
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        raise ValueError("pid must be a positive integer")
    _validate_duration(timeout, "timeout", allow_zero=True)
    _validate_duration(poll_interval, "poll_interval", allow_zero=False)

    deadline = clock() + timeout
    while is_running(pid):
        remaining = deadline - clock()
        if remaining <= 0:
            return False
        sleep(min(poll_interval, remaining))
    return True
