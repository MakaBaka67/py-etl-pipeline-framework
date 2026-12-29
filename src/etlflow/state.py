"""Watermark state stores for incremental ETL loads."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol


class StateStore(Protocol):
    def get_watermark(self, pipeline: str, task_id: str) -> str | None: ...
    def set_watermark(self, pipeline: str, task_id: str, watermark: str) -> None: ...


class InMemoryStateStore:
    """In-memory watermark store useful for tests and ephemeral runs."""

    def __init__(self) -> None:
        self._data: dict[tuple[str, str], str] = {}

    def get_watermark(self, pipeline: str, task_id: str) -> str | None:
        return self._data.get((pipeline, task_id))

    def set_watermark(self, pipeline: str, task_id: str, watermark: str) -> None:
        self._data[(pipeline, task_id)] = watermark


class SQLiteStateStore:
    """Persistent SQLite-backed watermark store for incremental loads."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_watermarks (
                    pipeline TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    watermark TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (pipeline, task_id)
                )
                """
            )

    def get_watermark(self, pipeline: str, task_id: str) -> str | None:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                "SELECT watermark FROM etl_watermarks WHERE pipeline = ? AND task_id = ?",
                (pipeline, task_id),
            )
            row = cur.fetchone()
            return str(row[0]) if row else None

    def set_watermark(self, pipeline: str, task_id: str, watermark: str) -> None:
        now = datetime.now(UTC).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO etl_watermarks (pipeline, task_id, watermark, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(pipeline, task_id) DO UPDATE
                  SET watermark = excluded.watermark, updated_at = excluded.updated_at
                """,
                (pipeline, task_id, watermark, now),
            )
