"""Resolving a conflict rewrites only what was resolved (#3789)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.conflict_file import read_conflict_file, write_conflict_file
from quill.core.local_git import LocalGitError, parse_conflict_hunks, resolve_conflict_hunks

BODY = "a\n<<<<<<< HEAD\nmine\n=======\ntheirs\n>>>>>>> b\nz\n"


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_line_endings_survive(tmp_path: Path, newline: str) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(BODY.replace("\n", newline).encode())
    original = read_conflict_file(path)
    resolved = resolve_conflict_hunks(original.text, ["theirs"])
    write_conflict_file(path, resolved, original)
    assert path.read_bytes() == "a\ntheirs\nz\n".replace("\n", newline).encode()


def test_bom_survives(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(b"\xef\xbb\xbf" + BODY.encode())
    original = read_conflict_file(path)
    write_conflict_file(path, resolve_conflict_hunks(original.text, ["ours"]), original)
    assert path.read_bytes() == b"\xef\xbb\xbfa\nmine\nz\n"


def test_non_utf8_is_refused_and_left_untouched(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    data = BODY.encode() + b"caf\xe9\n"
    path.write_bytes(data)
    with pytest.raises(LocalGitError, match="not valid UTF-8"):
        read_conflict_file(path)
    assert path.read_bytes() == data
    assert parse_conflict_hunks(BODY)  # sanity: the body itself is a conflict
