"""Saving a rich .rtf never damages the previous good file when a step fails (#3793)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.ui import richedit_rtf_io
from quill.ui.richedit_rtf_io import RtfIoMixin
from quill.ui.richedit_rtf_surface import RichEditRtfError


class _Wrapper(RtfIoMixin):
    def __init__(self, payload: bytes, fail_after_write: bool = False) -> None:
        self.payload = payload
        self.fail_after_write = fail_after_write

    def _save_tom(self, path: str) -> None:  # TOM truncates, writes, may then fail
        Path(path).write_bytes(self.payload[: len(self.payload) // 2])
        if self.fail_after_write:
            raise RichEditRtfError("COM error mid-write")
        Path(path).write_bytes(self.payload)


def test_failed_save_leaves_previous_file_untouched(tmp_path: Path) -> None:
    target = tmp_path / "doc.rtf"
    target.write_bytes(b"{\\rtf1 good}")
    with pytest.raises(RichEditRtfError):
        _Wrapper(b"{\\rtf1 new}", fail_after_write=True).save_rtf(str(target))
    assert target.read_bytes() == b"{\\rtf1 good}"
    assert [p.name for p in tmp_path.iterdir()] == ["doc.rtf"]


def test_post_processing_failure_keeps_old_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.io.rtf_tables as tables

    def boom(path: str) -> None:
        raise OSError("locked")

    monkeypatch.setattr(tables, "mark_header_rows_in_file", boom)
    target = tmp_path / "doc.rtf"
    target.write_bytes(b"{\\rtf1 good}")
    with pytest.raises(RichEditRtfError):
        _Wrapper(b"{\\rtf1 new}").save_rtf(str(target))
    assert target.read_bytes() == b"{\\rtf1 good}"
    assert richedit_rtf_io  # module under test imported


def test_successful_save_replaces_and_leaves_no_temp(tmp_path: Path) -> None:
    target = tmp_path / "doc.rtf"
    target.write_bytes(b"{\\rtf1 good}")
    _Wrapper(b"{\\rtf1 new}").save_rtf(str(target))
    assert target.read_bytes() == b"{\\rtf1 new}"
    assert [p.name for p in tmp_path.iterdir()] == ["doc.rtf"]
