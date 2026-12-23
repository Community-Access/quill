"""Durable, bounded recognition queue for QUILL Scan sessions."""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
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
    #: Why the last attempt failed, and when the job gave up (ISO 8601, local time).
    error: str = ""
    failed_at: str = ""


def _now() -> datetime:
    return datetime.now().astimezone()


class RecognitionJobQueue:
    def __init__(self, database: Path, *, clock: Callable[[], datetime] = _now) -> None:
        self.database = Path(database)
        self.clock = clock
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
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(recognition_jobs)")}
        if "failed_at" not in columns:  # a queue made before failures kept their time
            self.connection.execute(
                "ALTER TABLE recognition_jobs ADD COLUMN failed_at TEXT NOT NULL DEFAULT ''"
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
            failed_at = "" if retry else self.clock().isoformat(timespec="seconds")
            try:
                self.connection.execute(
                    "UPDATE recognition_jobs SET state=?, error=?, failed_at=? WHERE id=?",
                    (state, error[:2000], failed_at, job_id),
                )
            except sqlite3.IntegrityError:
                # The same page already failed once before: keep the newer record.
                self.connection.execute(
                    "DELETE FROM recognition_jobs WHERE document_id=? AND page_id=? "
                    "AND state=? AND id<>?",
                    (*self._page_of(job_id), state, job_id),
                )
                self.connection.execute(
                    "UPDATE recognition_jobs SET state=?, error=?, failed_at=? WHERE id=?",
                    (state, error[:2000], failed_at, job_id),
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

    def _page_of(self, job_id: int) -> tuple[str, str]:
        row = self.connection.execute(
            "SELECT document_id, page_id FROM recognition_jobs WHERE id=?", (job_id,)
        ).fetchone()
        return (str(row[0]), str(row[1])) if row else ("", "")

    def retry(self, job_id: int) -> bool:
        """Queue a failed job again with a fresh set of attempts; False if not failed."""
        with self.lock:
            document_id, page_id = self._page_of(job_id)
            waiting = self.connection.execute(
                "SELECT 1 FROM recognition_jobs WHERE document_id=? AND page_id=? "
                "AND state IN ('queued', 'running')",
                (document_id, page_id),
            ).fetchone()
            if waiting is not None:
                # The page is already waiting: the failed record is simply done.
                cursor = self.connection.execute(
                    "DELETE FROM recognition_jobs WHERE id=? AND state='failed'", (job_id,)
                )
            else:
                cursor = self.connection.execute(
                    "UPDATE recognition_jobs SET state='queued', attempts=0, error='', "
                    "failed_at='' WHERE id=? AND state='failed'",
                    (job_id,),
                )
            self.connection.commit()
            changed = cursor.rowcount == 1
        if changed:
            self.wake.set()
        return changed

    def remove(self, job_id: int) -> bool:
        """Forget a failed job; the page itself is not changed. False if not failed."""
        with self.lock:
            cursor = self.connection.execute(
                "DELETE FROM recognition_jobs WHERE id=? AND state='failed'", (job_id,)
            )
            self.connection.commit()
            return cursor.rowcount == 1

    def failed_jobs(self) -> tuple[RecognitionJob, ...]:
        with self.lock:
            rows = self.connection.execute(
                "SELECT id, document_id, page_id, options, priority, attempts, error, "
                "failed_at FROM recognition_jobs WHERE state='failed' ORDER BY id"
            ).fetchall()
        jobs = []
        for row in rows:
            job_id, document_id, page_id, options_text, priority, attempts = row[:6]
            error, failed_at = row[6:]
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
                    str(error),
                    str(failed_at),
                )
            )
        return tuple(jobs)
