"""The clipboard collector skips copies marked private (#2647).

A password manager flags what it copies as do-not-record. The collector used to
read past the flag, append the secret to the document and (with saving on) write
it to disk.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import main_frame_clipboard_collector as collector
from quill.ui.main_frame_clipboard_collector import ClipboardCollectorMixin


class _Editor:
    def __init__(self) -> None:
        self.value = ""

    def GetValue(self) -> str:
        return self.value

    def SetInsertionPoint(self, _pos: int) -> None:
        pass

    def SetSelection(self, _start: int, _end: int) -> None:
        pass


class _Document:
    path = None
    text = ""

    def set_text(self, text: str) -> None:
        self.text = text


class _Host(ClipboardCollectorMixin):
    def __init__(self) -> None:
        self.settings = SimpleNamespace(clipboard_collector_saves=True)
        self.document = _Document()
        self.editor = _Editor()
        self.said: list[str] = []
        self.reads = 0

    def _document_is_read_only(self) -> bool:
        return False

    def _power_tools_clipboard_text(self) -> str:
        self.reads += 1
        return "hunter2"

    def _replace_document_text(self, text: str) -> None:
        self.editor.value = text

    def _announce(self, message: str) -> None:
        self.said.append(message)


def test_a_private_copy_is_neither_read_nor_collected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(collector, "_clipboard_is_private", lambda: True)
    host = _Host()

    host.collect_clipboard_now(announce_refusals=False)

    assert host.reads == 0  # the secret was never read
    assert host.editor.value == ""
    assert host.said == []  # a poll tick stays quiet


def test_a_person_who_asked_hears_why_nothing_was_collected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(collector, "_clipboard_is_private", lambda: True)
    host = _Host()

    host.collect_clipboard_now(announce_refusals=True)

    assert host.editor.value == ""
    assert host.said == ["That copy is marked private, so it was not collected."]


def test_an_ordinary_copy_is_still_collected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(collector, "_clipboard_is_private", lambda: False)
    host = _Host()

    host.collect_clipboard_now(announce_refusals=False)

    assert "hunter2" in host.editor.value
