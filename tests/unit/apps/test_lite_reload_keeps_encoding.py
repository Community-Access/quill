"""Reload after a project task changed an open file (#3233).

The reload read the file as UTF-8 and nothing else, and left the window's
encoding and line endings wherever they were. Three ways that changed a
document nobody had edited:

* a UTF-8 file with a byte order mark came back with the mark as its first
  *character*, and the next save wrote the mark twice;
* a Windows-1252 or UTF-16 file could not be decoded, so it was never reloaded
  and the window went on showing text the task had already replaced;
* a file with bare carriage returns kept them in the text.

Now the bytes are read the way Open reads them, and the document keeps the
codec, the mark and the line endings it was opened with -- so saving the
reloaded document writes the file's own format back.

The agent edit is mocked: a write to the file behind the open window.
"""

from __future__ import annotations

import codecs
from pathlib import Path
from typing import Any

import pytest

from quill.core.lite.textfile import encode_text
from quill.core.text_decoding import decode_keeping


def _open(lite_window: Any, path: Path, text: str, *, encoding: str, newline: str) -> Any:
    win = lite_window(text, cursor=0)
    win.path = path
    win.encoding, win.newline = encoding, newline
    win.modified = False
    return win


def _saved_bytes(win: Any) -> bytes:
    """What Save would write for the window as it stands."""
    return encode_text(win.control.GetValue(), encoding=win.encoding, newline=win.newline)


def test_a_utf8_file_with_a_mark_keeps_one_mark_and_its_crlf(
    lite_window: Any, tmp_path: Path
) -> None:
    path = tmp_path / "notes.txt"
    win = _open(lite_window, path, "one\ntwo\n", encoding="utf-8-sig", newline="\r\n")
    edited = codecs.BOM_UTF8 + b"one\r\ntwo\r\nthree\r\n"
    path.write_bytes(edited)

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "one\ntwo\nthree\n"  # no mark in the text
    assert (win.encoding, win.newline) == ("utf-8-sig", "\r\n")
    assert _saved_bytes(win) == edited  # byte for byte what is on disk
    assert win.modified is False
    assert "notes.txt was updated by the task." in win.announcements[-1]


def test_a_windows_1252_file_is_reloaded_and_stays_windows_1252(
    lite_window: Any, tmp_path: Path
) -> None:
    path = tmp_path / "menu.txt"
    win = _open(lite_window, path, "café\n", encoding="cp1252", newline="\r\n")
    edited = "café crème\r\n".encode("cp1252")
    path.write_bytes(edited)

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "café crème\n"
    assert win.encoding == "cp1252"
    assert _saved_bytes(win) == edited
    assert "was updated by the task" in win.announcements[-1]


def test_a_task_that_wrote_utf8_into_a_1252_document_is_read_right_and_the_codec_kept(
    lite_window: Any, tmp_path: Path
) -> None:
    path = tmp_path / "menu.txt"
    win = _open(lite_window, path, "cafe\n", encoding="cp1252", newline="\n")
    path.write_bytes("café\n".encode())  # the task wrote UTF-8

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "café\n"  # not "cafÃ©"
    assert win.encoding == "cp1252"  # the document's own, and Save writes it back so
    assert _saved_bytes(win) == "café\n".encode("cp1252")


def test_a_utf16_file_is_reloaded_as_utf16(lite_window: Any, tmp_path: Path) -> None:
    path = tmp_path / "wide.txt"
    win = _open(lite_window, path, "old\n", encoding="utf-16", newline="\r\n")
    edited = "new — text\r\n".encode("utf-16")
    path.write_bytes(edited)

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "new — text\n"
    assert win.encoding == "utf-16"
    assert _saved_bytes(win) == edited


def test_lf_line_endings_are_not_turned_into_crlf_or_left_as_carriage_returns(
    lite_window: Any, tmp_path: Path
) -> None:
    path = tmp_path / "build.sh"
    win = _open(lite_window, path, "a\nb\n", encoding="utf-8", newline="\n")
    path.write_bytes(b"a\rb\r\nc\n")  # a stray CR and a CRLF arrived with the edit

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "a\nb\nc\n"
    assert win.newline == "\n"
    assert b"\r" not in _saved_bytes(win)


def test_a_window_with_unsaved_edits_is_still_left_alone(lite_window: Any, tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    win = _open(lite_window, path, "mine\n", encoding="utf-8", newline="\n")
    win.modified = True
    path.write_bytes(b"theirs\n")

    win._reload_agent_changed([path])  # noqa: SLF001

    assert win.control.GetValue() == "mine\n"
    assert "left the open copy alone" in win.announcements[-1]


# -- the shared decoder both editors reload through --------------------------------


@pytest.mark.parametrize(
    ("raw", "codec", "text"),
    [
        (codecs.BOM_UTF8 + b"abc", "utf-8-sig", "abc"),
        (codecs.BOM_UTF8 + b"abc", "cp1252", "abc"),  # the bytes say what they are
        ("naïve".encode(), "cp1252", "naïve"),
        ("naïve".encode("cp1252"), "cp1252", "naïve"),
        ("život".encode("cp1250"), "cp1250", "život"),  # not read as 1252
        ("wide".encode("utf-16-le"), "utf-16-le", "wide"),  # no mark: only the document knows
        ("wide".encode("utf-16"), "utf-8", "wide"),
        (b"\xff\xfe\xfd", "no-such-codec", "ÿþý"),  # never raises
    ],
)
def test_decode_keeping(raw: bytes, codec: str, text: str) -> None:
    assert decode_keeping(raw, codec).text == text
