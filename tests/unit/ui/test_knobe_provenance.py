"""Document Provenance: one command and one window for both editors (#4155)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from quill.core.knobe.reader import (
    COPY_OPENED,
    NOT_A_KNOBE,
    ORIGINAL_OPENED,
    PROVENANCE_TITLE,
)
from quill.ui import knobe_provenance
from quill.ui.knobe_provenance import run_provenance
from quill.ui.main_frame_knobe import KnobeProvenanceMixin

FIXTURES = Path(__file__).parents[1] / "core" / "fixtures" / "knobe"
SUMMARY = FIXTURES / "knobe-v1-plain-language-summary.knobe.md"


class _Run:
    """Runs the command with a stand-in for the window that answers *action*."""

    def __init__(self, action: str = "", url: str = "") -> None:
        self.answer = (action, url)
        self.said: list[str] = []
        self.opened: list[tuple[str, str]] = []
        self.urls: list[str] = []
        self.shown: list[tuple[str, list[tuple[str, str]]]] = []

    def choose(self, _parent: Any, text: str, links: Any, *, show: Any = None) -> tuple[str, str]:
        self.shown.append((text, list(links)))
        return self.answer

    def __call__(self, path: Path | None, *, url_ok: bool = True) -> str:
        return run_provenance(
            None,
            path,
            say=self.said.append,
            open_text=lambda text, sentence: self.opened.append((text, sentence)),
            choose=self.choose,
            open_url=lambda url: self.urls.append(url) or url_ok,
        )


@pytest.mark.parametrize("path", [None, Path("notes.md"), Path("knobe.md.txt")])
def test_any_other_document_gets_a_sentence_and_no_window(path: Path | None) -> None:
    run = _Run("copy")
    assert run(path) == ""
    assert run.said == [NOT_A_KNOBE] and not run.shown and not run.opened


def test_the_window_holds_the_record_and_closing_it_does_nothing() -> None:
    run = _Run()
    assert run(SUMMARY) == ""
    [(text, links)] = run.shown
    assert "INTEGRITY" in text and "License: CC BY 4.0" in text
    assert ("https://knobe.org/white-paper") in [url for _label, url in links]
    assert not run.said and not run.opened and not run.urls


def test_editable_copy_is_the_text_alone_and_says_it_is_unverified() -> None:
    run = _Run("copy")
    assert run(SUMMARY) == "copy"
    [(text, sentence)] = run.opened
    assert sentence == COPY_OPENED and "nothing about it is verified" in sentence
    assert "BEGIN KNOBE B64" not in text and text.strip()


def test_view_original_is_the_file_exactly_as_stored() -> None:
    run = _Run("original")
    assert run(SUMMARY) == "original"
    [(text, sentence)] = run.opened
    assert sentence == ORIGINAL_OPENED
    assert text.encode("utf-8") == SUMMARY.read_bytes().removeprefix(b"\xef\xbb\xbf")


def test_a_link_is_opened_only_when_chosen_and_a_refusal_is_said() -> None:
    run = _Run("link", "https://knobe.org/white-paper")
    assert run(SUMMARY) == "link"
    assert run.urls == ["https://knobe.org/white-paper"]
    assert run.said == ["Opened the source link in your browser."]
    refused = _Run("link", "https://knobe.org/white-paper")
    assert refused(SUMMARY, url_ok=False) == ""
    assert refused.said == ["That link could not be opened."]


def test_a_file_that_vanished_is_said_not_raised(tmp_path: Path) -> None:
    run = _Run("copy")
    assert run(tmp_path / "gone.knobe.md") == ""
    assert run.said and run.said[0].startswith("Could not read gone.knobe.md")


# -- the window itself ----------------------------------------------------------


def _press(label: str):
    """A modal stand-in that presses the button called *label* and records the window."""
    seen: dict[str, Any] = {}

    def show(dialog: Any, title: str) -> int:
        import wx

        seen["title"] = title
        seen["labels"] = [
            child.GetLabel() for child in dialog.GetChildren() if isinstance(child, wx.Button)
        ]
        seen["record"] = next(
            child for child in dialog.GetChildren() if isinstance(child, wx.TextCtrl)
        )
        seen["editable"] = seen["record"].IsEditable()
        seen["value"] = seen["record"].GetValue()
        dialog.EndModal = lambda _code: None  # not modal here
        for child in dialog.GetChildren():
            if isinstance(child, wx.Button) and child.GetLabel() == label:
                child.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, child.GetId()))
        return 0

    return show, seen


def test_the_window_is_a_read_only_record_with_its_actions(wx_session_app) -> None:
    from quill.ui.knobe_provenance_dialog import choose_provenance_action

    links = [("Source", "https://example.org/a"), ("Canonical", "https://example.org/b")]
    show, seen = _press("Open Text as &Editable Copy")
    assert choose_provenance_action(None, "INTEGRITY\nline two", links, show=show) == ("copy", "")
    assert seen["title"] == PROVENANCE_TITLE
    assert seen["editable"] is False
    assert seen["value"].splitlines() == ["INTEGRITY", "line two"]
    assert seen["labels"] == [
        "Open Link in &Browser",
        "View &Original File",
        "Open Text as &Editable Copy",
        "Close",  # no access key: Escape serves it (GATE-14)
    ]


def test_the_link_button_returns_the_chosen_address(wx_session_app) -> None:
    from quill.ui.knobe_provenance_dialog import choose_provenance_action

    show, _seen = _press("Open Link in &Browser")
    links = [("Source", "https://example.org/a")]
    assert choose_provenance_action(None, "x", links, show=show) == (
        "link",
        "https://example.org/a",
    )


def test_a_file_with_no_links_offers_no_link_button(wx_session_app) -> None:
    from quill.ui.knobe_provenance_dialog import choose_provenance_action

    show, seen = _press("View &Original File")
    assert choose_provenance_action(None, "x", [], show=show) == ("original", "")
    assert "Open Link in &Browser" not in seen["labels"]


# -- QUILL's half ---------------------------------------------------------------


class _Wx:
    ICON_INFORMATION = 1
    OK = 2


class _Frame(KnobeProvenanceMixin):
    def __init__(self, path: Path | None) -> None:
        self._wx = _Wx
        self.frame = object()
        self.document = type("D", (), {"path": path})()
        self.boxes: list[tuple[str, str]] = []
        self.status: list[str] = []
        self.buffers: list[tuple[str, str]] = []
        self.save_as_calls = 0

    def _show_message_box(self, message: str, title: str, _style: int) -> int:
        self.boxes.append((message, title))
        return 0

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _power_tools_open_text_in_new_buffer(self, text: str, status: str) -> None:
        self.buffers.append((text, status))

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        return 0

    def save_file_as(self) -> None:
        self.save_as_calls += 1


def test_quill_save_on_a_knobe_explains_and_goes_to_save_as(tmp_path: Path) -> None:
    path = tmp_path / "lesson.knobe.md"
    shutil.copyfile(SUMMARY, path)
    before = path.read_bytes()
    frame = _Frame(path)
    assert frame._refuse_knobe_save(path) is True
    [(message, _title)] = frame.boxes
    assert message.startswith("lesson.knobe.md is a KNOBE file")
    assert frame.save_as_calls == 1
    assert path.read_bytes() == before


def test_quill_leaves_every_other_save_alone(tmp_path: Path) -> None:
    frame = _Frame(tmp_path / "notes.md")
    assert frame._refuse_knobe_save(tmp_path / "notes.md") is False
    assert frame._refuse_knobe_target(tmp_path / "notes.md") is False
    assert not frame.boxes and frame.save_as_calls == 0


def test_quill_refuses_a_save_as_name_that_claims_to_be_a_knobe(tmp_path: Path) -> None:
    frame = _Frame(None)
    assert frame._refuse_knobe_target(tmp_path / "mine.knobe.md") is True
    assert "does not save ordinary text under a .knobe.md name" in frame.boxes[0][0]


def test_quill_command_opens_the_copy_in_a_new_buffer(monkeypatch) -> None:
    monkeypatch.setattr(
        knobe_provenance, "choose_provenance_action", lambda *_a, **_k: ("copy", "")
    )
    frame = _Frame(SUMMARY)
    frame.document_provenance()
    [(text, status)] = frame.buffers
    assert status == COPY_OPENED and "BEGIN KNOBE B64" not in text


def test_quill_command_on_an_ordinary_document_says_why() -> None:
    frame = _Frame(Path("notes.md"))
    frame.document_provenance()
    assert frame.status == [NOT_A_KNOBE] and not frame.buffers
