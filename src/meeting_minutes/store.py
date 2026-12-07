import json
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from meeting_minutes import config

DB_PATH: Path = config.DATA_DIR / "meeting_minutes.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    status TEXT NOT NULL,
    audio_name TEXT NOT NULL,
    audio_path TEXT NOT NULL,
    duration_seconds REAL,
    error TEXT,
    transcript TEXT,
    minutes TEXT
);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(connect()) as conn, conn:
        conn.executescript(SCHEMA)


def create_job(audio_name: str, audio_path: str, job_id: str | None = None) -> str:
    job_id = job_id or uuid.uuid4().hex
    now = time.time()
    with closing(connect()) as conn, conn:
        conn.execute(
            "INSERT INTO jobs (id, created_at, updated_at, status, audio_name, audio_path)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (job_id, now, now, "pending", audio_name, audio_path),
        )
    return job_id


def update_job(job_id: str, **fields: Any) -> None:
    fields["updated_at"] = time.time()
    columns = ", ".join(f"{name} = ?" for name in fields)
    with closing(connect()) as conn, conn:
        conn.execute(f"UPDATE jobs SET {columns} WHERE id = ?", (*fields.values(), job_id))


def get_job(job_id: str) -> dict | None:
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return _row_to_dict(row)


def list_jobs(limit: int = 50) -> list[dict]:
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    for key in ("transcript", "minutes"):
        if result.get(key):
            result[key] = json.loads(result[key])
    return result
