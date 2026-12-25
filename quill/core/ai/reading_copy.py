"""Read in QUILL: an AI conversation as a document the editor opens (#2530).

A long answer read in a transcript field is read from the top, in one voice,
with no way to move by heading or to find a word. The editor already has all
of that -- heading navigation, Find, bookmarks, braille, read aloud -- so the
conversation is written out as a Markdown file and opened like any other:

* one level-1 heading, the conversation's title;
* one level-2 heading per message, "Message 3 of 12, AI", the same words the
  message list and Alt+1 use (:mod:`quill.core.ai.chat_navigation`);
* each reply's own headings moved under its message's, so a heading list
  shows the conversation and then each reply's sections, in the order they
  nest.

The file is a **copy for reading**, marked read-only on disk, which both
editors honour by opening it guarded: typing does nothing, and nothing in it
can be saved over. It lives in the app's own data folder (``ai-reading``),
never beside the user's documents, and only the newest :data:`KEEP` copies are
kept. Nothing is sent anywhere.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from quill.core.ai.chat_navigation import nest_reply_headings, number_messages
from quill.core.storage import write_text_atomic

__all__ = [
    "KEEP",
    "READING_FOLDER",
    "conversation_markdown",
    "is_reading_copy",
    "newest_reply_offset",
    "write_reading_copy",
]

#: The folder, inside the app's data folder, the copies are written to.
READING_FOLDER = "ai-reading"

#: How many copies are kept; older ones are removed when a new one is written.
KEEP = 20

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def conversation_markdown(pairs: Iterable[tuple[str, str]], title: str = "AI conversation") -> str:
    """The conversation as Markdown: a heading per message, replies nested."""
    messages = number_messages(pairs)
    parts = [f"# {_one_line(title) or 'AI conversation'}"]
    for message in messages:
        parts.append(f"## {message.position}")
        body = nest_reply_headings(message.text.strip(), 3)
        parts.append(body or "(empty)")
    return "\n\n".join(parts) + "\n"


def newest_reply_offset(markdown: str) -> int:
    """Where the last message's heading starts in *markdown*, or 0.

    The reader pressed Read in QUILL to read the answer that just arrived, so
    that is where the caret is put; everything before it is one heading away.
    """
    at = markdown.rfind("\n## Message ")
    return at + 1 if at >= 0 else 0


def write_reading_copy(
    directory: Path, title: str, markdown: str, *, now: datetime | None = None
) -> Path:
    """Write *markdown* into *directory* as a read-only file and return it.

    Named for the conversation and the moment, so pressing the button twice
    gives two files rather than changing one that is open. Older copies beyond
    :data:`KEEP` are removed first; one that cannot be removed is left.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    _prune(directory, KEEP - 1)
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H%M%S")
    name = _one_line(_UNSAFE.sub(" ", str(title or ""))).strip(" .")[:60].strip(" .")
    name = name or "AI conversation"
    target = directory / f"{name} {stamp}.md"
    if target.exists():
        _make_writable(target)
    write_text_atomic(target, markdown)
    try:
        os.chmod(target, stat.S_IREAD)
    except OSError:
        pass  # a copy that can be typed in is still a copy; nothing of the user's is at risk
    return target


def is_reading_copy(path: Path | str | None, directory: Path) -> bool:
    """Whether *path* is one of the copies written into *directory*."""
    if not path:
        return False
    try:
        return Path(path).resolve().parent == Path(directory).resolve()
    except OSError:
        return False


def _one_line(text: str) -> str:
    return " ".join(str(text or "").split())


def _make_writable(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass


def _prune(directory: Path, keep: int) -> None:
    """Remove all but the newest *keep* copies. Never raises."""
    try:
        copies = sorted(
            (p for p in directory.glob("*.md") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return
    for old in copies[max(0, keep) :]:
        _make_writable(old)
        try:
            old.unlink()
        except OSError:
            continue
