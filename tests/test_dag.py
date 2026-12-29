"""Unit tests for DAG topological sorting and cycle detection."""

from __future__ import annotations

import pytest

from etlflow.dag import DAGCycleError, DAGError, resolve_execution_order
from etlflow.models import SinkConfig, SourceConfig, TaskSpec


def _task(tid: str, deps: list[str] | None = None) -> TaskSpec:
    return TaskSpec(
        id=tid,
        depends_on=deps or [],
        source=SourceConfig(type="csv", path="in.csv"),
        sink=SinkConfig(type="json", path="out.json"),
    )


def test_topological_order() -> None:
    tasks = [_task("load", ["transform"]), _task("extract"), _task("transform", ["extract"])]
    order = [t.id for t in resolve_execution_order(tasks)]
    assert order == ["extract", "transform", "load"]


def test_cycle_raises() -> None:
    tasks = [_task("a", ["b"]), _task("b", ["a"])]
    with pytest.raises(DAGCycleError):
        resolve_execution_order(tasks)


def test_missing_dependency_raises() -> None:
    with pytest.raises(DAGError):
        resolve_execution_order([_task("a", ["ghost"])])
