"""atomic_output / atomic_copy: a failed write leaves the old file alone (#3844)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.atomic_io import atomic_copy, atomic_output


def test_success_replaces_the_destination(tmp_path: Path) -> None:
    dest = tmp_path / "out.wav"
    dest.write_bytes(b"old")
    with atomic_output(dest) as temp:
        temp.write_bytes(b"new")
        assert dest.read_bytes() == b"old"  # not touched until the end
    assert dest.read_bytes() == b"new"
    assert [p.name for p in tmp_path.iterdir()] == ["out.wav"]


def test_exception_keeps_the_old_file_and_removes_the_temp(tmp_path: Path) -> None:
    dest = tmp_path / "out.wav"
    dest.write_bytes(b"old")
    with pytest.raises(RuntimeError), atomic_output(dest) as temp:
        temp.write_bytes(b"half")
        raise RuntimeError("tool failed")
    assert dest.read_bytes() == b"old"
    assert [p.name for p in tmp_path.iterdir()] == ["out.wav"]


def test_a_tool_that_wrote_nothing_is_an_error(tmp_path: Path) -> None:
    dest = tmp_path / "out.wav"
    dest.write_bytes(b"old")
    with pytest.raises(OSError), atomic_output(dest):
        pass
    assert dest.read_bytes() == b"old"


def test_empty_output_can_be_refused(tmp_path: Path) -> None:
    dest = tmp_path / "out.wav"
    dest.write_bytes(b"old")
    with pytest.raises(OSError), atomic_output(dest, require_nonempty=True) as temp:
        temp.write_bytes(b"")
    assert dest.read_bytes() == b"old"


def test_temp_keeps_the_extension_for_tools_that_pick_a_format(tmp_path: Path) -> None:
    with atomic_output(tmp_path / "book.m4b") as temp:
        assert temp.suffix == ".m4b"
        temp.write_bytes(b"x")


def test_atomic_copy_failure_leaves_destination(tmp_path: Path) -> None:
    dest = tmp_path / "cache.wav"
    dest.write_bytes(b"good")
    with pytest.raises(OSError):
        atomic_copy(tmp_path / "missing.wav", dest)
    assert dest.read_bytes() == b"good"
    assert [p.name for p in tmp_path.iterdir()] == ["cache.wav"]
    src = tmp_path / "src.wav"
    src.write_bytes(b"fresh")
    atomic_copy(src, dest)
    assert dest.read_bytes() == b"fresh"
