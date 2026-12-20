"""RTF safety: whitespace forms of dangerous groups and ``\\binN`` payloads (#4711 B17, B18)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.io.rtf import read_rtf_document
from quill.io.rtf_safety import scan_rtf_safety

BS = "\\"


def _rtf(body: str) -> str:
    return "{" + BS + "rtf1" + BS + "ansi " + body + "}"


@pytest.mark.parametrize(
    "opening",
    [
        "{" + BS + "object",
        "{\r\n" + BS + "object",
        "{\n" + BS + "object",
        "{\r" + BS + "object",
        "{ " + BS + "object",
        "{\t" + BS + "object",
        "{" + BS + "*" + BS + "objdata",
        "{\r\n" + BS + "*\r\n" + BS + "objdata",
        "{\n" + BS + "*" + BS + "objdata",
    ],
)
def test_whitespace_forms_of_dangerous_destinations_are_treated_alike(opening: str) -> None:
    # B17: RTF ignores CR/LF, so '{<CR/LF>\object' is the same group as
    # '{\object' and is stripped and reported the same way.
    report = scan_rtf_safety(_rtf(opening + " secretpayload} kept"))
    assert report.safe is False
    assert report.blocked
    assert "secretpayload" not in report.sanitized_rtf
    assert "kept" in report.sanitized_rtf


def test_binary_payload_bytes_are_dropped_with_the_length() -> None:
    # B18: the N payload characters go, not just the count, and the text on
    # either side survives.
    report = scan_rtf_safety(_rtf("before" + BS + "bin5 PAYLDafter" + BS + "par"))
    assert "PAYLD" not in report.sanitized_rtf
    assert "before" in report.sanitized_rtf
    assert "after" + BS + "par" in report.sanitized_rtf
    assert report.blocked == ["binary data"]
    assert report.safe is False


def test_removed_payload_keeps_preceding_control_word_delimited() -> None:
    sanitized = scan_rtf_safety(_rtf(BS + "par" + BS + "bin2 XYtext")).sanitized_rtf
    assert "XY" not in sanitized
    assert BS + "partext" not in sanitized
    assert sanitized.endswith("text}")


def test_closing_brace_in_object_payload_does_not_end_the_group_early() -> None:
    rtf = _rtf("{" + BS + "object" + BS + "bin3 }}}leak} after")
    sanitized = scan_rtf_safety(rtf).sanitized_rtf
    assert "leak" not in sanitized
    assert "after" in sanitized


def test_opening_brace_in_object_payload_does_not_swallow_what_follows() -> None:
    rtf = _rtf("{" + BS + "object" + BS + "bin1 {} after")
    sanitized = scan_rtf_safety(rtf).sanitized_rtf
    assert "after" in sanitized


def test_braces_in_a_picture_payload_leave_adjacent_groups_intact() -> None:
    report = scan_rtf_safety(_rtf("{" + BS + "pict" + BS + "bin4 {}}{}{ more} tail"))
    assert report.sanitized_rtf == _rtf("{" + BS + "pict{}}{ more} tail")
    assert report.blocked == ["binary data"]


def test_escaped_backslash_before_bin_is_text_not_binary() -> None:
    rtf = _rtf("a" + BS + BS + "bin5 hello")
    report = scan_rtf_safety(rtf)
    assert report.sanitized_rtf == rtf
    assert report.safe is True


def test_zero_length_bin_is_not_reported() -> None:
    report = scan_rtf_safety(_rtf("a" + BS + "bin0 b"))
    assert report.blocked == []
    assert report.safe is True


def test_open_reports_binary_removal_and_keeps_text(tmp_path: Path) -> None:
    # The editor's RTF open path records the removal for its status sentence.
    path = tmp_path / "bin.rtf"
    path.write_bytes(
        ("{" + BS + "rtf1" + BS + "ansi Hello " + BS + "bin6 SECRET world" + BS + "par}").encode(
            "latin-1"
        )
    )
    document = read_rtf_document(path)
    assert document.source_metadata["rtf_safe"] is False
    assert document.source_metadata["rtf_blocked"] == ["binary data"]
    assert "SECRET" not in document.text
    assert "Hello" in document.text
    assert "world" in document.text
