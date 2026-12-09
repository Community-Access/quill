"""Copy Picture with Description: the chooser, the one sentence, and where it is reached.

The clipboard itself is faked here (``picture_copy._write``); the real one is
driven in ``tests/unit/platform/test_picture_clipboard_windows.py``.
"""

from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx
from PIL import Image

from quill.io import picture_clipboard as pc
from quill.ui import picture_copy


def _png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (20, 10), "navy").save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def written(monkeypatch, tmp_path):
    made: list = []
    monkeypatch.setattr(
        picture_copy, "_write", lambda payload, _parent: made.append(payload) or True
    )
    monkeypatch.setattr(picture_copy, "staging_folder", lambda: tmp_path / "staged")
    monkeypatch.setattr(picture_copy, "_last_choice", [0])
    return made


@pytest.fixture
def parent(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _answer(button: int, index: int | None = None):
    asked: list = []

    def show(dialog, title=None):
        asked.append((dialog.GetTitle(), title))
        if index is not None:
            dialog.SetSelection(index)
        return button

    return show, asked


def _index(key: str) -> int:
    return [f.key for f in pc.FORMATS].index(key)


def test_html_is_offered_first_and_said_once(parent, written) -> None:
    said: list[str] = []
    show, asked = _answer(wx.ID_OK)
    assert picture_copy.copy_picture_with_description(
        parent, said.append, _png(), "A navy bar", show=show
    )
    assert asked == [("Copy Picture with Description", "Copy Picture with Description")]
    assert said == ["Copied the picture with its description as alt text."]
    assert written[0].formats == (pc.HTML, pc.TEXT)


def test_the_chooser_opens_on_the_format_chosen_last(parent, written) -> None:
    show, _ = _answer(wx.ID_OK, _index(pc.PNG))
    picture_copy.copy_picture_with_description(parent, lambda _m: None, _png(), "x", show=show)
    seen: list[int] = []

    def show_again(dialog, _title=None):
        seen.append(dialog.GetSelection())
        return wx.ID_OK

    picture_copy.copy_picture_with_description(
        parent, lambda _m: None, _png(), "x", show=show_again
    )
    assert seen == [_index(pc.PNG)]
    assert [p.formats for p in written] == [(pc.PNG,), (pc.PNG,)]


def test_cancel_copies_nothing_and_says_nothing(parent, written) -> None:
    said: list[str] = []
    show, _ = _answer(wx.ID_CANCEL)
    assert not picture_copy.copy_picture_with_description(
        parent, said.append, _png(), "words", show=show
    )
    assert said == [] and written == []


def test_a_decorative_description_is_not_copied_as_text(parent, written) -> None:
    said: list[str] = []
    assert not picture_copy.copy_picture_with_description(
        parent, said.append, _png(), "kept words", purpose="Decorative", key=pc.TEXT
    )
    assert written == []
    assert said == ["This picture is marked Decorative, so it has no description to copy."]


def test_a_file_copy_is_staged_never_beside_the_original(parent, written, tmp_path) -> None:
    said: list[str] = []
    assert picture_copy.copy_picture_with_description(
        parent, said.append, _png(), "A bar", name="Page 1: bill", key=pc.FILE
    )
    (staged,) = written[0].files
    assert staged.parent.parent == tmp_path / "staged" and staged.name == "Page 1 bill.png"
    assert said == ["Copied the picture as a file."]


def test_a_given_file_is_copied_as_itself(parent, written, tmp_path) -> None:
    original = tmp_path / "photo.png"
    original.write_bytes(_png())
    picture_copy.copy_picture_with_description(
        parent, lambda _m: None, _png(), "A bar", file=original, key=pc.FILE
    )
    assert written[0].files == (original,)
    assert original.read_bytes() == _png()  # read, never written


def test_a_busy_clipboard_is_said(parent, monkeypatch) -> None:
    monkeypatch.setattr(picture_copy, "_write", lambda *_a: False)
    said: list[str] = []
    assert not picture_copy.copy_picture_with_description(
        parent, said.append, _png(), "A bar", key=pc.HTML
    )
    assert said == ["The clipboard is busy or unavailable. Try again in a moment."]


def test_a_picture_that_cannot_be_read_is_said(parent, written) -> None:
    said: list[str] = []
    assert not picture_copy.copy_picture_with_description(
        parent, said.append, b"not a picture", "A bar", key=pc.HTML
    )
    assert said[0].startswith("Could not prepare the picture to copy:") and written == []


# -- the Alternative text window (Scan, Converter, Studio, Picture Maker) ---------------- #


class _Host:
    def __init__(self) -> None:
        self.said: list[str] = []
        self._safe_mode = False

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, _dialog, _title=None) -> int:
        return wx.ID_OK

    def _ai_switched_on(self) -> bool:
        return False


def _alt_dialog(parent, drafts):
    from quill.ui.reviewed_picture_alt import PictureAltDialog

    picture = SimpleNamespace(encoded=_png(), version="abc")
    return PictureAltDialog(parent, _Host(), "page 1 image", picture, drafts)


def _button(window, label: str) -> wx.Button:
    for child in window.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel() == label:
            return child
    raise AssertionError(f"no {label!r} button")


def test_the_alternative_text_window_copies_the_reviewed_words_as_alt(parent, written) -> None:
    dialog = _alt_dialog(parent, {"Short": "A navy bar."})
    try:
        copy = _button(dialog, "Copy picture &with description...")
        assert copy.GetHelpText()
        dialog.text.ChangeValue("A navy bar, edited.")
        copy.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, copy.GetId()))
        html = (written[0].html or b"").decode("utf-8")
        assert 'alt="A navy bar, edited."' in html
        assert dialog.host.said == ["Copied the picture with its description as alt text."]
    finally:
        dialog.Destroy()


def test_a_decorative_picture_in_the_window_copies_with_empty_alt(parent, written) -> None:
    dialog = _alt_dialog(parent, {"Short": "Kept words.", "Purpose": "Decorative"})
    try:
        dialog._copy(None)
        assert ' alt=""' in (written[0].html or b"").decode("utf-8")
        assert dialog.host.said == ["Copied the picture, marked decorative, with empty alt text."]
    finally:
        dialog.Destroy()


def test_the_safe_copy_review_offers_the_copy(monkeypatch, parent, written) -> None:
    """Quill Converter's safe copy: the redacted pixels, with the short alt text."""
    from quill.ui import picture_share_review

    out = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(out, "PNG")
    entered: list = []

    def show(dialog, title=None):
        if isinstance(dialog, wx.TextEntryDialog):
            return wx.ID_OK
        if title == "Review safe picture copy":
            fields = [c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl)]
            fields[0].ChangeValue("A white card.")
            copy = _button(dialog, "&Copy picture with description...")
            entered.append(copy.GetHelpText())
            copy.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, copy.GetId()))
            return wx.ID_CANCEL
        return wx.ID_OK  # the format chooser: HTML

    monkeypatch.setattr(picture_share_review, "show_modal_dialog", show)
    monkeypatch.setattr(picture_copy, "show_modal_dialog", show)
    host = _Host()
    assert not picture_share_review.review_frame_copy(parent, host, "frame", out.getvalue(), {})
    assert entered and entered[0]
    assert 'alt="A white card."' in (written[0].html or b"").decode("utf-8")
    assert host.said == ["Copied the picture with its description as alt text."]


def test_staging_is_under_the_temporary_folder() -> None:
    assert picture_copy.staging_folder().parent == Path(__import__("tempfile").gettempdir())
