"""QUILL's reload after a project task keeps the document's encoding (#3233).

The same fix QUILL Lite got, through the same shared decoder
(``quill.core.text_decoding.decode_keeping``): the reload read UTF-8 and
nothing else, so a byte order mark came back as a character in the text and a
legacy code page was never reloaded at all.
"""

from __future__ import annotations

import codecs
from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame_project_rows import ProjectRowsMixin


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.caret = 0

    def GetInsertionPoint(self) -> int:  # noqa: N802 - wx API shape
        return self.caret

    def SetInsertionPoint(self, position: int) -> None:  # noqa: N802 - wx API shape
        self.caret = position

    def GetLastPosition(self) -> int:  # noqa: N802 - wx API shape
        return len(self.text)

    def ChangeValue(self, text: str) -> None:  # noqa: N802 - wx API shape
        self.text = text


class _Document:
    def __init__(self, path: Path, text: str, encoding: str) -> None:
        self.path, self.text, self.encoding = path, text, encoding
        self.line_ending = "\r\n"
        self.modified = False

    def set_text(self, text: str) -> None:
        self.text = text


class _Frame(ProjectRowsMixin):
    def __init__(self, path: Path, text: str, encoding: str) -> None:
        self.tab = SimpleNamespace(editor=_Editor(text), document=_Document(path, text, encoding))
        self._document_tabs = [self.tab]
        self.said: list[str] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)


def test_a_byte_order_mark_does_not_become_a_character(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    frame = _Frame(path, "one\n", "utf-8-sig")
    path.write_bytes(codecs.BOM_UTF8 + b"one\r\ntwo\r\n")

    frame._reload_agent_changed([path])  # noqa: SLF001

    assert frame.tab.editor.text == "one\ntwo\n"
    assert frame.tab.document.text == "one\ntwo\n"
    assert frame.tab.document.encoding == "utf-8-sig"
    assert frame.tab.document.line_ending == "\r\n"
    assert "was updated by the task" in frame.said[-1]


def test_a_windows_1252_file_is_reloaded_instead_of_left_stale(tmp_path: Path) -> None:
    path = tmp_path / "menu.txt"
    frame = _Frame(path, "cafe\n", "cp1252")
    path.write_bytes("café\n".encode("cp1252"))

    frame._reload_agent_changed([path])  # noqa: SLF001

    assert frame.tab.editor.text == "café\n"
    assert frame.tab.document.encoding == "cp1252"
    assert "was updated by the task" in frame.said[-1]
