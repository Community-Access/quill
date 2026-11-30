"""The in-place RTF rewrites never truncate the just-saved file (#2884)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.io import rtf_heading_promotion, rtf_tables

BS = chr(92).encode()


def test_a_failed_promotion_write_leaves_the_saved_file_intact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "doc.rtf"
    original = (
        b"{"
        + BS
        + b"rtf1"
        + BS
        + b"ansi {"
        + BS
        + b"fs36"
        + BS
        + b"b Title}"
        + BS
        + b"par body"
        + BS
        + b"par}"
    )
    path.write_bytes(original)

    def boom(target: Path, data: bytes, **kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(rtf_heading_promotion, "write_bytes_atomic", boom)
    monkeypatch.setattr(rtf_heading_promotion, "promote_heading_styles", lambda text: text + "X")
    rtf_heading_promotion.promote_heading_styles_in_file(str(path))
    assert path.read_bytes() == original


def test_a_failed_table_write_leaves_the_saved_file_intact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "t.rtf"
    original = (
        b"{" + BS + b"rtf1 " + BS + b"trowd" + BS + b"cellx1000 a" + BS + b"cell" + BS + b"row}"
    )
    path.write_bytes(original)

    def boom(target: Path, data: bytes, **kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(rtf_tables, "write_bytes_atomic", boom)
    monkeypatch.setattr(rtf_tables, "mark_header_rows", lambda text: text + " ")
    with pytest.raises(OSError):
        rtf_tables.mark_header_rows_in_file(str(path))
    assert path.read_bytes() == original
