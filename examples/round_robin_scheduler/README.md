# Round-robin CPU scheduler

A standard-library teaching example for operating systems. All jobs arrive at time zero, in mapping insertion order. Each receives at most one quantum before returning to the queue.

```python
from scheduler import schedule
timeline, completion = schedule({"A": 5, "B": 3}, 2)
print(completion)  # {'B': 7, 'A': 8}
```

Turnaround time equals completion time in this model; waiting time is completion minus burst length. The example ignores context-switch overhead, I/O and later arrivals. Runtime and output space are proportional to the number of execution slices.

Run from this directory: `python -m unittest -v`.
