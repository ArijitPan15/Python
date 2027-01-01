# Portable Process Snapshot

A dependency-free Python example for capturing the current process identity,
checking whether a PID exists, and waiting for a process to exit.

## Files

- `monitor.py`: immutable process snapshot plus PID existence and wait helpers.
- `test_monitor.py`: unit tests using mocks and an injected monotonic clock.

## Requirements

- Python 3.10 or newer.
- No third-party packages.

## Run the tests

From this directory:

    python -m unittest -v

The suite covers current-process snapshots, PID validation, permission and
missing-process behavior, deterministic polling, timeout boundaries, and
rejection of non-finite or non-numeric timing values.

## Example

    from monitor import capture_process, is_process_running, wait_for_exit

    snapshot = capture_process()
    print(snapshot.to_dict())

    if is_process_running(12345):
        print("Process exists")

    exited = wait_for_exit(12345, timeout=5.0)
    print("Exited:", exited)

## Design notes

- Process metadata is deliberately limited to the current Python process.
  Reading another process's command line, memory, or owner requires
  platform-specific APIs and permissions; this example does not invent those
  values.
- PID existence is checked with `os.kill(pid, 0)`, which sends no signal.
  PermissionError is treated as evidence that the process exists.
- PID values must be positive integers. This avoids POSIX process-group
  semantics for zero and negative values.
- Waiting uses `time.monotonic()` so wall-clock adjustments do not affect
  timeout measurement.
- Timeout and poll interval must be finite numeric values. The timeout may be
  zero; the poll interval must be strictly positive.
- The process checker, clock, and sleep function can be injected for tests.
- A successful existence check is only a momentary observation. The process
  may exit immediately afterward (the usual time-of-check/time-of-use race).
- On some systems, zombie processes may still appear to exist until reaped.

This is an educational process-monitoring primitive, not a replacement for
a full process supervisor or operating-system monitoring agent.
