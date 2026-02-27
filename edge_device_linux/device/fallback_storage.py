from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any


class FallbackStorage:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS telemetry_buffer (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    location TEXT,
                    pest_counts TEXT NOT NULL,
                    source TEXT NOT NULL,
                    synced INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def save_local_record(self, data: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO telemetry_buffer (timestamp, device_id, location, pest_counts, source, synced)
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                (
                    data["timestamp"],
                    data["device_id"],
                    data.get("location", ""),
                    json.dumps(data.get("pest_counts", {})),
                    data.get("source", "synced"),
                ),
            )
            conn.commit()

    def load_unsynced(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, timestamp, device_id, location, pest_counts, source
                FROM telemetry_buffer
                WHERE synced = 0
                ORDER BY id ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        records: list[dict[str, Any]] = []
        for row in rows:
            records.append(
                {
                    "id": row[0],
                    "timestamp": row[1],
                    "device_id": row[2],
                    "location": row[3],
                    "pest_counts": json.loads(row[4]),
                    "source": row[5],
                    "synced": False,
                }
            )
        return records

    def mark_synced(self, record_id: int) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE telemetry_buffer SET synced = 1 WHERE id = ?", (record_id,))
            conn.commit()

    def pending_count(self) -> int:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(1) FROM telemetry_buffer WHERE synced = 0").fetchone()
        return int(row[0] if row else 0)
