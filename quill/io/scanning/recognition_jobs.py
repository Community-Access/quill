"""Durable, bounded recognition queue for QUILL Scan sessions."""

from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from threading import Event

MAX_ATTEMPTS = 3


@dataclass(frozen=True, slots=True)
class RecognitionJob:
    id: int
    document_id: str
    page_id: str
    options: dict[str, object]
    priority: int
    attempts: int


class RecognitionJobQueue:
    def __init__(self, database: Path) -> None:
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.wake = Event()
        self.paused = Event()
        self.connection = sqlite3.connect(self.database, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA synchronous=FULL")
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS recognition_jobs("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "document_id TEXT NOT NULL,"
            "page_id TEXT NOT NULL,"
            "options TEXT NOT NULL,"
            "priority INTEGER NOT NULL,"
            "attempts INTEGER NOT NULL DEFAULT 0,"
            "state TEXT NOT NULL,"
            "error TEXT NOT NULL DEFAULT '')"
        )
        self.connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS recognition_job_once "
            "ON recognition_jobs(document_id, page_id, state)"
        )
        self.connection.execute("UPDATE recognition_jobs SET state='queued' WHERE state='running'")
        self.connection.commit()

    def close(self) -> None:
        with self.lock:
            self.connection.close()

    def pause(self) -> None:
        self.paused.set()

    def resume(self) -> None:
        self.paused.clear()
        self.wake.set()

    @property
    def is_paused(self) -> bool:
        return self.paused.is_set()

    def add(
        self, document_id: str, page_id: str, options: dict[str, object], priority: int = 5
    ) -> bool:
        if not document_id or not page_id:
            raise ValueError("A recognition job needs a document and page.")
        with self.lock:
            try:
                self.connection.execute(
                    "INSERT INTO recognition_jobs("
                    "document_id, page_id, options, priority, attempts, state"
                    ") VALUES (?, ?, ?, ?, 0, 'queued')",
                    (
                        document_id,
                        page_id,
                        json.dumps(options, ensure_ascii=False),
                        max(0, priority),
                    ),
                )
            except sqlite3.IntegrityError:
                return False
            self.connection.commit()
        self.wake.set()
        return True

    def claim(self) -> RecognitionJob | None:
        with self.lock:
            row = self.connection.execute(
                "SELECT id, document_id, page_id, options, priority, attempts "
                "FROM recognition_jobs "
                "WHERE state='queued' ORDER BY priority, id LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            job_id, document_id, page_id, options_text, priority, attempts = row
            self.connection.execute(
                "UPDATE recognition_jobs SET state='running', attempts=? WHERE id=?",
                (attempts + 1, job_id),
            )
            self.connection.commit()
        try:
            options = json.loads(options_text)
        except json.JSONDecodeError:
            options = {}
        if not isinstance(options, dict):
            options = {}
        return RecognitionJob(job_id, document_id, page_id, options, priority, attempts + 1)

    def finish(self, job_id: int) -> None:
        with self.lock:
            self.connection.execute(
                "DELETE FROM recognition_jobs WHERE id=?",
                (job_id,),
            )
            self.connection.commit()

    def release(self, job_id: int, error: str = "") -> bool:
        """Return a running job to the queue without consuming another attempt."""
        with self.lock:
            cursor = self.connection.execute(
                "UPDATE recognition_jobs SET state='queued', error=? "
                "WHERE id=? AND state='running'",
                (error[:2000], job_id),
            )
            self.connection.commit()
            return cursor.rowcount == 1

    def fail(self, job_id: int, error: str) -> bool:
        """Return True when the job should retry, False when attempts are exhausted."""
        with self.lock:
            row = self.connection.execute(
                "SELECT attempts FROM recognition_jobs WHERE id=?",
                (job_id,),
            ).fetchone()
            if row is None:
                return False
            attempts = int(row[0])
            if attempts < MAX_ATTEMPTS:
                state = "queued"
                retry = True
            else:
                state = "failed"
                retry = False
            self.connection.execute(
                "UPDATE recognition_jobs SET state=?, error=? WHERE id=?",
                (state, error[:2000], job_id),
            )
            self.connection.commit()
        self.wake.set()
        return retry

    def waiting(self) -> int:
        with self.lock:
            row = self.connection.execute(
                "SELECT COUNT(*) FROM recognition_jobs WHERE state IN ('queued', 'running')"
            ).fetchone()
            return int(row[0] if row else 0)

    def failed_jobs(self) -> tuple[RecognitionJob, ...]:
        with self.lock:
            rows = self.connection.execute(
                "SELECT id, document_id, page_id, options, priority, attempts "
                "FROM recognition_jobs WHERE state='failed' ORDER BY id"
            ).fetchall()
        jobs = []
        for job_id, document_id, page_id, options_text, priority, attempts in rows:
            try:
                options = json.loads(options_text)
            except json.JSONDecodeError:
                options = {}
            jobs.append(
                RecognitionJob(
                    job_id,
                    document_id,
                    page_id,
                    options if isinstance(options, dict) else {},
                    priority,
                    attempts,
                )
            )
        return tuple(jobs)
