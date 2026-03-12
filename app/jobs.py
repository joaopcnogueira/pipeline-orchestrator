"""
app/jobs.py
-----------
Gerencia o estado dos jobs usando SQLite.
O banco de dados é criado automaticamente no arquivo jobs.db na raiz do projeto.
"""

import sqlite3
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from enum import Enum


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


DB_PATH = Path(__file__).resolve().parent.parent / "jobs.db"
_lock = threading.Lock()


def _get_conn() -> sqlite3.Connection:
    """Retorna uma conexão SQLite configurada."""
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    """Cria a tabela de jobs se não existir."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                started_at TEXT,
                finished_at TEXT,
                result TEXT,
                error TEXT
            )
        """)


_init_db()


def _row_to_dict(row: sqlite3.Row) -> dict:
    """Converte uma linha do SQLite em dicionário com JobStatus."""
    d = dict(row)
    d["status"] = JobStatus(d["status"])
    return d


def create_job() -> str:
    job_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    with _lock:
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO jobs (job_id, status, created_at) VALUES (?, ?, ?)",
                (job_id, JobStatus.PENDING.value, now),
            )
    return job_id


def update_job(job_id: str, **kwargs):
    if not kwargs:
        return
    for key, value in kwargs.items():
        if isinstance(value, JobStatus):
            kwargs[key] = value.value
    columns = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [job_id]
    with _lock:
        with _get_conn() as conn:
            conn.execute(f"UPDATE jobs SET {columns} WHERE job_id = ?", values)


def get_job(job_id: str) -> Optional[dict]:
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_jobs() -> list:
    with _get_conn() as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    return [_row_to_dict(row) for row in rows]
