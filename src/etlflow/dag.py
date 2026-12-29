"""DAG topological sorter with cycle and missing-dependency detection."""

from __future__ import annotations

from collections import deque

from etlflow.models import TaskSpec


class DAGError(ValueError):
    """Base error for invalid pipeline DAGs."""


class DAGCycleError(DAGError):
    """Raised when a cycle is detected in task dependencies."""


def resolve_execution_order(tasks: list[TaskSpec]) -> list[TaskSpec]:
    """Return tasks in deterministic topological execution order (Kahn's algorithm)."""
    by_id: dict[str, TaskSpec] = {}
    for task in tasks:
        if task.id in by_id:
            raise DAGError(f"Duplicate task id: '{task.id}'")
        by_id[task.id] = task

    in_degree: dict[str, int] = {t.id: 0 for t in tasks}
    dependents: dict[str, list[str]] = {t.id: [] for t in tasks}

    for task in tasks:
        for dep in task.depends_on:
            if dep not in by_id:
                raise DAGError(f"Task '{task.id}' depends on unknown task '{dep}'")
            dependents[dep].append(task.id)
            in_degree[task.id] += 1

    queue: deque[str] = deque(sorted(tid for tid, deg in in_degree.items() if deg == 0))
    ordered: list[TaskSpec] = []

    while queue:
        current = queue.popleft()
        ordered.append(by_id[current])
        for nxt in sorted(dependents[current]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(ordered) != len(tasks):
        remaining = sorted(tid for tid, deg in in_degree.items() if deg > 0)
        raise DAGCycleError(f"Cycle detected involving tasks: {', '.join(remaining)}")

    return ordered
