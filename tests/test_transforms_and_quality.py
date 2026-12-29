"""Unit tests for declarative transforms and data-quality checks."""

from __future__ import annotations

from etlflow.models import QualityCheckConfig, TransformConfig
from etlflow.quality import run_quality_checks
from etlflow.transforms import apply_transforms


def test_transforms_pipeline() -> None:
    rows = [
        {"id": "1", "qty": "2", "price": "10.5", "tier": "pro"},
        {"id": "1", "qty": "2", "price": "10.5", "tier": "pro"},
        {"id": "2", "qty": "0", "price": "5.0", "tier": "free"},
    ]
    tfs = [
        TransformConfig(op="deduplicate", columns=["id"]),
        TransformConfig(op="cast", mapping={"qty": "int", "price": "float"}),
        TransformConfig(op="filter", column="qty", operator="gt", value=0),
        TransformConfig(
            op="compute", target="revenue", expression="multiply", columns=["qty", "price"]
        ),
        TransformConfig(op="rename", mapping={"id": "order_id"}),
    ]
    out = apply_transforms(rows, tfs)
    assert len(out) == 1
    assert out[0]["order_id"] == "1"
    assert out[0]["revenue"] == 21.0


def test_quality_checks_errors_and_warnings() -> None:
    rows = [
        {"id": 1, "email": "a@example.com", "amount": 50, "status": "paid"},
        {"id": 1, "email": "invalid", "amount": -5, "status": "unknown"},
    ]
    checks = [
        QualityCheckConfig(type="unique", column="id", severity="error"),
        QualityCheckConfig(type="range", column="amount", min_value=0, severity="error"),
        QualityCheckConfig(type="regex", column="email", pattern=r"@", severity="warn"),
        QualityCheckConfig(
            type="accepted_values", column="status", values=["paid", "refunded"], severity="warn"
        ),
    ]
    errors, warnings = run_quality_checks(rows, checks)
    assert len(errors) == 2
    assert len(warnings) == 2
