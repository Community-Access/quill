"""A SQLite database as a short Markdown summary, read strictly read-only.

Split out of :mod:`quill.io.structured` (GATE-11) when the reader was made
read-only and its SQL quoted (#4699 D123). wx-free.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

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
    lines = [f"# SQLite Database: {path.name}", ""]
    connection = _sqlite_read_only(path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        )
        table_names = [row[0] for row in cursor.fetchall()]
        if not table_names:
            lines.append("(no user tables)")
            return "\n".join(lines) + "\n"
        for table in table_names:
            cursor.execute(f"SELECT COUNT(*) FROM {_sqlite_identifier(table)}")
            count = cursor.fetchone()[0]
            lines.append(f"- {table}: {count} row(s)")
    finally:
        connection.close()
    lines.append("")
    return "\n".join(lines)
