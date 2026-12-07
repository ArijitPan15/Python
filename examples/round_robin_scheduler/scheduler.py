"""Round-robin CPU scheduling with all jobs available at time zero."""
from collections import deque


def schedule(bursts, quantum):
    """Return execution slices (job, start, end) and completion times."""
    if type(quantum) is not int or quantum <= 0:
        raise ValueError("quantum must be a positive integer")
    if any(type(n) is not int or n <= 0 for n in bursts.values()):
        raise ValueError("bursts must be positive integers")
    queue = deque(bursts.items())
    timeline, completion = [], {}
    now = 0
    while queue:
        job, remaining = queue.popleft()
        duration = min(remaining, quantum)
        timeline.append((job, now, now + duration))
        now += duration
        if remaining > duration:
            queue.append((job, remaining - duration))
        else:
            completion[job] = now
    return timeline, completion
