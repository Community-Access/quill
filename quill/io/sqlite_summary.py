"""The table summary File > Open shows for a SQLite database (``.db``, ``.sqlite``).

Moved out of :mod:`quill.io.structured`, which sits at its GATE-11 ceiling, when
#4697 row 75 made two changes to it:

* The database is opened **read-only** through a SQLite URI (``mode=ro``).
  ``sqlite3.connect(path)`` opens for writing: it creates a file that is not
  there, and may roll back a hot journal or checkpoint a WAL, so merely looking
  at a database could change it.
* A file that is not a database SQLite can read (a ``.db`` that is a thumbnail
  cache, a truncated download, an encrypted store) is reported through the open
  funnel's coded :class:`~quill.io.open_read.DocumentUnavailableError` with one
  sentence, instead of a raw ``sqlite3.DatabaseError`` reaching the crash
  handler.
"""

from __future__ import annotations

import contextlib
import sqlite3
from pathlib import Path

from quill.io.open_read import DocumentUnavailableError


def format_sqlite(path: Path) -> str:
    """A Markdown list of the database's user tables and their row counts."""

    lines = [f"# SQLite Database: {path.name}", ""]
    uri = f"{path.resolve().as_uri()}?mode=ro"
    try:
        # contextlib.closing: sqlite3's own context manager commits, it never
        # closes, and an open handle keeps the file locked on Windows.
        with contextlib.closing(sqlite3.connect(uri, uri=True)) as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            )
            table_names = [str(row[0]) for row in cursor.fetchall()]
            if not table_names:
                lines.append("(no user tables)")
                return "\n".join(lines) + "\n"
            for table in table_names:
                quoted = table.replace('"', '""')
                try:
                    cursor.execute(f'SELECT COUNT(*) FROM "{quoted}"')
                    count = f"{cursor.fetchone()[0]} row(s)"
                except sqlite3.Error:
                    # A virtual table whose module is not loaded, for one.
                    count = "row count unavailable"
                lines.append(f"- {table}: {count}")
    except sqlite3.Error as exc:
        raise DocumentUnavailableError(
            f"{path.name} is not a SQLite database QUILL can read ({exc})."
        ) from exc
    lines.append("")
    return "\n".join(lines)
