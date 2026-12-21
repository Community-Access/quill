"""The reviewed list of tests that CI may retry once, and how to read it.

``tests/flaky_allowlist.txt`` names the tests; ``tests/conftest.py`` turns each
into ``flaky(reruns=1)`` (pytest-rerunfailures). This module is only the parser
and the matcher so the guard test and the hook cannot disagree about the format.

One line per entry: ``<node id>  # <why this is a timing race>``. A node id is
``path::test_name`` and also covers that test's parametrized variants. A line
with no reason is a defect, not an entry.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ALLOWLIST_PATH = Path(__file__).with_name("flaky_allowlist.txt")

#: The list may only shrink. The point is a short, visible list of known races,
#: not a way to make red builds green.
MAX_ENTRIES = 15


@dataclass(frozen=True)
class FlakyEntry:
    node_id: str
    reason: str
    line: int


def load_entries(path: Path = ALLOWLIST_PATH) -> list[FlakyEntry]:
    """Read the allowlist. Blank lines and whole-line ``#`` comments are skipped."""
    entries: list[FlakyEntry] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        node_id, _, reason = text.partition(" #")
        entries.append(FlakyEntry(node_id.strip(), reason.strip(), number))
    return entries


def matches(node_id: str, entry: str) -> bool:
    """True when pytest *node_id* is *entry* or one of its parametrized variants."""
    return node_id == entry or node_id.startswith(entry + "[")
