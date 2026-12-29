"""Data-quality validation engine with error and warning severities."""

from __future__ import annotations

import re
from typing import Any

from etlflow.models import QualityCheckConfig, QualityViolation

Row = dict[str, Any]


class DataQualityError(RuntimeError):
    """Raised when one or more error-severity quality checks fail."""

    def __init__(self, violations: list[QualityViolation]) -> None:
        self.violations = violations
        summary = "; ".join(v.message for v in violations)
        super().__init__(f"Data quality failed: {summary}")


def run_quality_checks(
    rows: list[Row],
    checks: list[QualityCheckConfig],
) -> tuple[list[QualityViolation], list[QualityViolation]]:
    """Evaluate quality rules and return (errors, warnings)."""
    errors: list[QualityViolation] = []
    warnings: list[QualityViolation] = []

    def record(chk: QualityCheckConfig, message: str) -> None:
        violation = QualityViolation(
            check_type=chk.type,
            column=chk.column,
            severity=chk.severity,
            message=message,
        )
        if chk.severity == "error":
            errors.append(violation)
        else:
            warnings.append(violation)

    for chk in checks:
        if chk.type == "min_rows":
            expected = chk.min_rows or 0
            if len(rows) < expected:
                record(chk, f"Row count {len(rows)} is below minimum {expected}")
        elif chk.type == "not_null":
            col = chk.column or ""
            null_count = sum(1 for r in rows if r.get(col) is None or r.get(col) == "")
            if null_count > 0:
                record(chk, f"Column '{col}' contains {null_count} null/empty values")
        elif chk.type == "unique":
            col = chk.column or ""
            vals = [r.get(col) for r in rows]
            if len(vals) != len(set(vals)):
                dups = len(vals) - len(set(vals))
                record(chk, f"Column '{col}' has {dups} duplicate values")
        elif chk.type == "range":
            col = chk.column or ""
            bad = 0
            for r in rows:
                v = r.get(col)
                if v is None:
                    continue
                num = float(v)
                if (chk.min_value is not None and num < chk.min_value) or (
                    chk.max_value is not None and num > chk.max_value
                ):
                    bad += 1
            if bad > 0:
                record(
                    chk,
                    f"Column '{col}' has {bad} values outside [{chk.min_value}, {chk.max_value}]",
                )
        elif chk.type == "regex":
            col = chk.column or ""
            pat = re.compile(chk.pattern or "")
            bad = sum(1 for r in rows if not pat.search(str(r.get(col, ""))))
            if bad > 0:
                record(chk, f"Column '{col}' has {bad} values not matching /{chk.pattern}/")
        elif chk.type == "accepted_values":
            col = chk.column or ""
            allowed = set(chk.values)
            bad = sum(1 for r in rows if r.get(col) not in allowed)
            if bad > 0:
                record(chk, f"Column '{col}' has {bad} values outside accepted set")

    return errors, warnings
