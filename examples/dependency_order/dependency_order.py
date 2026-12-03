"""Dependency ordering with cycle detection (Python 3.9+).

Run: python dependency_order.py
Graph maps each task to its prerequisites. Unknown prerequisites are rejected
to catch typos. Independent tasks follow input insertion order where possible.
Uses Kahn's algorithm: O(V+E) time and space, no recursion or dependencies.
"""
from collections import deque
import unittest


def dependency_order(graph):
    """Return a valid execution order without mutating the input."""
    prerequisites = {task: set(deps) for task, deps in graph.items()}
    followers = {task: [] for task in prerequisites}
    for task, deps in prerequisites.items():
        for dep in deps:
            if dep not in followers:
                raise ValueError(f"Unknown prerequisite {dep!r} for {task!r}")
            followers[dep].append(task)
    remaining = {task: len(deps) for task, deps in prerequisites.items()}
    ready = deque(task for task, count in remaining.items() if count == 0)
    result = []
    while ready:
        task = ready.popleft()
        result.append(task)
        for follower in followers[task]:
            remaining[follower] -= 1
            if remaining[follower] == 0:
                ready.append(follower)
    if len(result) != len(prerequisites):
        blocked = [task for task, count in remaining.items() if count]
        raise ValueError(f"Cycle prevents execution of: {blocked!r}")
    return result


class DependencyOrderTests(unittest.TestCase):
    def test_diamond(self):
        graph = {"deploy": ["test", "build"], "test": ["setup"],
                 "build": ["setup"], "setup": []}
        order = dependency_order(graph)
        self.assertEqual(set(order), set(graph))
        for task, deps in graph.items():
            for dep in deps:
                self.assertLess(order.index(dep), order.index(task))

    def test_empty(self):
        self.assertEqual(dependency_order({}), [])

    def test_duplicate_edges(self):
        self.assertEqual(dependency_order({"b": ["a", "a"], "a": []}),
                         ["a", "b"])

    def test_unknown(self):
        with self.assertRaisesRegex(ValueError, "Unknown prerequisite"):
            dependency_order({"build": ["missing"]})

    def test_cycle(self):
        with self.assertRaisesRegex(ValueError, "Cycle"):
            dependency_order({"a": ["b"], "b": ["a"], "c": ["a"]})

    def test_self_cycle(self):
        with self.assertRaisesRegex(ValueError, "Cycle"):
            dependency_order({"a": ["a"]})

    def test_long_chain(self):
        graph = {i: [i - 1] if i else [] for i in range(2000)}
        self.assertEqual(dependency_order(graph), list(range(2000)))


if __name__ == "__main__":
    unittest.main()
