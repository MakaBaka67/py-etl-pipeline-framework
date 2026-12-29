"""Declarative row transformation engine."""

from __future__ import annotations

from typing import Any

from etlflow.models import TransformConfig

Row = dict[str, Any]


def _cast_value(val: Any, target_type: str) -> Any:
    if val is None or val == "":
        return None
    if target_type == "int":
        return int(float(val))
    if target_type == "float":
        return float(val)
    if target_type == "str":
        return str(val)
    if target_type == "bool":
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in {"1", "true", "yes", "y"}
    raise ValueError(f"Unsupported cast type: {target_type}")


def _matches_filter(val: Any, operator: str, expected: Any) -> bool:
    if operator == "eq":
        return bool(val == expected)
    if operator == "ne":
        return bool(val != expected)
    if operator == "in":
        return val in expected
    if val is None:
        return False
    if operator == "gt":
        return bool(val > expected)
    if operator == "gte":
        return bool(val >= expected)
    if operator == "lt":
        return bool(val < expected)
    if operator == "lte":
        return bool(val <= expected)
    raise ValueError(f"Unsupported filter operator: {operator}")


def apply_transforms(rows: list[Row], transforms: list[TransformConfig]) -> list[Row]:
    """Apply a sequence of declarative transforms to a list of row dicts."""
    current = [dict(r) for r in rows]

    for tf in transforms:
        if tf.op == "rename":
            current = [{tf.mapping.get(k, k): v for k, v in row.items()} for row in current]
        elif tf.op == "cast":
            for row in current:
                for col, typ in tf.mapping.items():
                    if col in row:
                        row[col] = _cast_value(row[col], typ)
        elif tf.op == "filter":
            if not tf.column or not tf.operator:
                raise ValueError("filter transform requires 'column' and 'operator'")
            current = [
                r for r in current if _matches_filter(r.get(tf.column), tf.operator, tf.value)
            ]
        elif tf.op == "drop_nulls":
            cols = tf.columns
            current = [
                r for r in current if all(r.get(c) is not None and r.get(c) != "" for c in cols)
            ]
        elif tf.op == "deduplicate":
            seen: set[tuple[Any, ...]] = set()
            deduped: list[Row] = []
            for r in current:
                key = tuple(r.get(c) for c in tf.columns)
                if key not in seen:
                    seen.add(key)
                    deduped.append(r)
            current = deduped
        elif tf.op == "compute":
            if not tf.target or not tf.expression or len(tf.columns) < 2:
                raise ValueError("compute requires 'target', 'expression', and at least 2 columns")
            for r in current:
                vals = [r.get(c) for c in tf.columns]
                if tf.expression == "multiply":
                    prod = 1.0
                    for v in vals:
                        prod *= float(v)
                    r[tf.target] = round(prod, 6)
                elif tf.expression == "add":
                    r[tf.target] = round(sum(float(v) for v in vals), 6)
                elif tf.expression == "concat":
                    r[tf.target] = tf.separator.join(str(v) for v in vals if v is not None)
    return current
