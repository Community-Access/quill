"""A SQLite database as a short Markdown summary, read strictly read-only.

Split out of :mod:`quill.io.structured` (GATE-11) when the reader was made
read-only and its SQL quoted (#4699 D123). wx-free.

A file that is not a database SQLite can read (a ``.db`` that is a thumbnail
cache, a truncated download, an encrypted store) is reported through the open
funnel's coded :class:`~quill.io.open_read.DocumentUnavailableError` with one
sentence, instead of a raw ``sqlite3.DatabaseError`` reaching the crash
handler (#4697 row 75).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from quill.io.open_read import DocumentUnavailableError

__all__ = ["format_sqlite"]


def _sqlite_read_only(path: Path) -> sqlite3.Connection:
    """Open *path* strictly read-only (#4699 D123).

    A plain ``sqlite3.connect`` opened the database read-write: it created an
    empty database where none existed, and could roll back a hot journal or
    write ``-wal``/``-shm`` files beside the user's file just by being read.
    ``mode=ro`` refuses to create or write; ``immutable=1`` stops SQLite
    touching journals or locks at all.
    """
    if not path.is_file():
        raise FileNotFoundError(f"{path.name} was not found.")
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


def _sqlite_identifier(name: str) -> str:
    """*name* quoted as an SQLite identifier (a quote inside is doubled)."""
    return '"' + str(name).replace('"', '""') + '"'


def format_sqlite(path: Path) -> str:
    """A Markdown list of the database's user tables and their row counts."""
    lines = [f"# SQLite Database: {path.name}", ""]
    try:
        connection = _sqlite_read_only(path)
        try:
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
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {_sqlite_identifier(table)}")
                    count = f"{cursor.fetchone()[0]} row(s)"
                except sqlite3.Error:
                    # A virtual table whose module is not loaded, for one.
                    count = "row count unavailable"
                lines.append(f"- {table}: {count}")
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise DocumentUnavailableError(
            f"{path.name} is not a SQLite database QUILL can read ({exc})."
        ) from exc
    lines.append("")
    return "\n".join(lines)
