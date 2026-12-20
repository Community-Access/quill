"""Behaviour of the verbosity library, history and chord-override dialogs.

#4705 rows 30 and 31, #4712 row 21: the template library does not speak the
row the reader already speaks, Clear History asks first, and the chord editor's
Save keeps a template that was typed but never applied.
"""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.verbosity.library import TemplateLibrary  # noqa: E402
from quill.core.verbosity.registry import default_registry  # noqa: E402
from quill.ui import verbosity_history  # noqa: E402
from quill.ui.verbosity_chord_editor import VerbosityChordEditorDialog  # noqa: E402
from quill.ui.verbosity_history import VerbosityHistoryDialog  # noqa: E402
from quill.ui.verbosity_library import VerbosityLibraryDialog  # noqa: E402


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


# -- Row 30: the template library ------------------------------------------ #


def test_moving_through_templates_says_nothing(frame) -> None:
    spoken: list[str] = []
    library = TemplateLibrary()
    library.save("Mine one", "one {x}")
    library.save("Mine two", "two")
    dlg = VerbosityLibraryDialog(frame, library, announce_cb=spoken.append)
    try:
        spoken.clear()
        names = [dlg._list.GetString(i) for i in range(dlg._list.GetCount())]
        dlg._list.SetSelection(names.index("Mine two"))
        dlg._on_select()
        # The status line still shows it; the reader already said the row.
        assert spoken == []
        assert dlg._status.GetLabel() == "Mine two: editable"
        assert dlg._body.GetValue() == "two"
    finally:
        dlg.dialog.Destroy()


def test_library_actions_still_speak_their_outcome(frame) -> None:
    spoken: list[str] = []
    dlg = VerbosityLibraryDialog(frame, TemplateLibrary(), announce_cb=spoken.append)
    try:
        dlg._name.SetValue("Fresh")
        dlg._body.SetValue("hello")
        spoken.clear()
        dlg._on_save()
        assert spoken == ["Saved template Fresh."]
    finally:
        dlg.dialog.Destroy()


# -- Row 31: announcement history ------------------------------------------ #


class _History:
    def __init__(self, count: int) -> None:
        self.entries = [
            SimpleNamespace(
                timestamp=datetime(2026, 12, 19, 9, 0, i),
                verb_id="save",
                visual=f"Saved {i}",
                trace=SimpleNamespace(to_text=lambda i=i: f"trace {i}"),
            )
            for i in range(count)
        ]
        self.cleared = 0

    def all(self):
        return tuple(self.entries)

    def clear(self) -> None:
        self.cleared += 1
        self.entries = []


def _history_dialog(frame, history, monkeypatch, answer):
    asked: list[str] = []

    def fake_box(message, caption, style, parent=None, **_kw):
        asked.append(message)
        assert style & wx.NO_DEFAULT
        return answer

    monkeypatch.setattr(verbosity_history, "show_message_box", fake_box)
    spoken: list[str] = []
    dlg = VerbosityHistoryDialog(frame, history, announce_cb=spoken.append)
    return dlg, asked, spoken


def test_clear_history_declined_keeps_everything(frame, monkeypatch) -> None:
    history = _History(3)
    dlg, asked, spoken = _history_dialog(frame, history, monkeypatch, wx.NO)
    try:
        dlg._on_clear()
        assert asked and "3 announcements" in asked[0]
        assert history.cleared == 0
        assert dlg._list.GetCount() == 3
        assert spoken == []
    finally:
        dlg.dialog.Destroy()


def test_clear_history_confirmed_clears(frame, monkeypatch) -> None:
    history = _History(2)
    dlg, asked, spoken = _history_dialog(frame, history, monkeypatch, wx.YES)
    try:
        dlg._on_clear()
        assert len(asked) == 1
        assert history.cleared == 1
        assert dlg._list.GetCount() == 0
        assert spoken == ["History cleared."]
    finally:
        dlg.dialog.Destroy()


def test_clear_empty_history_does_not_ask(frame, monkeypatch) -> None:
    history = _History(0)
    dlg, asked, spoken = _history_dialog(frame, history, monkeypatch, wx.YES)
    try:
        dlg._on_clear()
        assert asked == []
        assert history.cleared == 0
        assert spoken == ["History is already empty."]
    finally:
        dlg.dialog.Destroy()


# -- 4712 row 21: chord overrides ------------------------------------------ #


def _chord_dialog(frame, overrides=None):
    verb = default_registry().all()[0].id
    spoken: list[str] = []
    dlg = VerbosityChordEditorDialog(
        frame,
        {"Ctrl+A": verb, "Ctrl+B": verb},
        overrides=overrides or {},
        announce_cb=spoken.append,
    )
    ended: list[int] = []
    dlg.dialog.EndModal = ended.append  # type: ignore[method-assign]
    return dlg, spoken, ended


def test_save_keeps_a_typed_but_unapplied_template(frame) -> None:
    dlg, _spoken, ended = _chord_dialog(frame)
    try:
        dlg._template.SetValue("Selected everything")
        dlg._on_save()
        assert ended == [wx.ID_SAVE]
        assert dlg.overrides == {"Ctrl+A": "Selected everything"}
    finally:
        dlg.dialog.Destroy()


def test_changing_chord_keeps_the_typed_template(frame) -> None:
    dlg, _spoken, ended = _chord_dialog(frame, {"Ctrl+B": "old b"})
    try:
        dlg._template.SetValue("typed for a")
        dlg._list.SetSelection(1)
        dlg._on_select()
        assert dlg._template.GetValue() == "old b"
        dlg._list.SetSelection(0)
        dlg._on_select()
        assert dlg._template.GetValue() == "typed for a"
        dlg._list.SetSelection(1)
        dlg._on_select()
        dlg._on_save()
        assert ended == [wx.ID_SAVE]
        assert dlg.overrides == {"Ctrl+A": "typed for a", "Ctrl+B": "old b"}
    finally:
        dlg.dialog.Destroy()


def test_save_refuses_an_invalid_draft_and_shows_it(frame) -> None:
    dlg, spoken, ended = _chord_dialog(frame)
    try:
        dlg._template.SetValue("{bogus_token_xyz}")
        dlg._list.SetSelection(1)
        dlg._on_select()
        dlg._on_save()
        assert ended == []
        assert dlg.overrides is None
        assert dlg._list.GetSelection() == 0
        assert dlg._template.GetValue() == "{bogus_token_xyz}"
        assert spoken and spoken[-1].startswith("Cannot save. The template for Ctrl+A")
    finally:
        dlg.dialog.Destroy()


def test_clearing_a_typed_override_saves_it_cleared(frame) -> None:
    dlg, _spoken, ended = _chord_dialog(frame, {"Ctrl+A": "keep me"})
    try:
        dlg._template.SetValue("")
        dlg._on_save()
        assert ended == [wx.ID_SAVE]
        assert dlg.overrides == {}
    finally:
        dlg.dialog.Destroy()
