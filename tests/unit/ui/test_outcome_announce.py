"""announce_result and the clipboard write helper, plus the sites converted to them (#3852)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import outcome_announce
from quill.ui.outcome_announce import announce_result, write_clipboard_text
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


def test_announce_result_speaks_exactly_one_sentence() -> None:
    said: list[str] = []
    assert announce_result(said.append, True, "Saved.", "Not saved.") is True
    assert announce_result(said.append, False, "Saved.", "Not saved.") is False
    assert said == ["Saved.", "Not saved."]


def test_announce_result_skips_empty_text_and_missing_announcer() -> None:
    said: list[str] = []
    announce_result(said.append, True, "", "Failed.")
    announce_result(None, False, "ok", "Failed.")
    assert said == []


class _Clipboard:
    def __init__(self, *, opens: bool = True, sets: bool = True) -> None:
        self.opens, self.sets = opens, sets
        self.data: list[str] = []
        self.closed = 0

    def Open(self) -> bool:  # noqa: N802
        return self.opens

    def SetData(self, obj) -> bool:  # noqa: N802
        self.data.append(obj.GetText())
        return self.sets

    def Close(self) -> None:  # noqa: N802
        self.closed += 1


def _fake_wx(clipboard: _Clipboard):
    return SimpleNamespace(
        TheClipboard=clipboard,
        TextDataObject=lambda text: SimpleNamespace(GetText=lambda: text),
        LogNull=lambda: object(),
    )


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch) -> None:
    monkeypatch.setattr("quill.ui.clipboard_retry.time.sleep", lambda _s: None)


def test_write_clipboard_text_reports_a_locked_clipboard() -> None:
    clip = _Clipboard(opens=False)
    assert write_clipboard_text(_fake_wx(clip), "x") is False
    assert clip.data == []


def test_write_clipboard_text_reports_a_failed_set_and_closes() -> None:
    clip = _Clipboard(sets=False)
    assert write_clipboard_text(_fake_wx(clip), "x") is False
    assert clip.closed >= 1


def test_write_clipboard_text_succeeds() -> None:
    clip = _Clipboard()
    assert write_clipboard_text(_fake_wx(clip), "hello") is True
    assert clip.data == ["hello"]


# -- converted sites ---------------------------------------------------------


def _fail_clipboard(monkeypatch, module) -> None:
    monkeypatch.setattr(module, "write_clipboard_text", lambda _wx, _text: False)


def test_clip_library_copy_does_not_claim_success_on_failure(monkeypatch) -> None:
    from quill.ui import clip_library_dialog as mod

    _fail_clipboard(monkeypatch, mod)
    dlg = mod.ClipLibraryDialog.__new__(mod.ClipLibraryDialog)
    said: list[str] = []
    dlg._set_status = said.append  # type: ignore[method-assign]
    dlg._selected_index = lambda: 0  # type: ignore[method-assign]
    dlg._library = SimpleNamespace(entry=lambda _i: SimpleNamespace(fragment=None))
    dlg._content_format = None
    monkeypatch.setattr(mod, "render_fragment", lambda *_a: "text")
    dlg._on_copy(None)
    assert said == [outcome_announce.CLIPBOARD_FAILED]


def test_thesaurus_copy_says_could_not_copy_on_failure(monkeypatch) -> None:
    from quill.ui import ai_thesaurus_dialog as mod

    _fail_clipboard(monkeypatch, mod)
    dlg = mod.AIThesaurusDialog.__new__(mod.AIThesaurusDialog)
    said: list[str] = []
    labels: list[str] = []
    dlg._wx = SimpleNamespace()
    dlg._announce_status = said.append
    dlg._status_label = SimpleNamespace(SetLabel=labels.append)
    dlg._selected_synonym = lambda: "airy"  # type: ignore[method-assign]
    dlg._on_copy_clicked(None)
    assert said == labels == [outcome_announce.CLIPBOARD_FAILED]


def test_thesaurus_copy_with_nothing_selected_stays_silent(monkeypatch) -> None:
    from quill.ui import ai_thesaurus_dialog as mod

    dlg = mod.AIThesaurusDialog.__new__(mod.AIThesaurusDialog)
    said: list[str] = []
    dlg._wx = SimpleNamespace()
    dlg._announce_status = said.append
    dlg._status_label = SimpleNamespace(SetLabel=said.append)
    dlg._selected_synonym = lambda: ""  # type: ignore[method-assign]
    dlg._on_copy_clicked(None)
    assert said == []


def test_activity_copy_details_reports_clipboard_failure(monkeypatch) -> None:
    from quill.core import activity
    from quill.ui import activity_window

    app = shared_wx_app()
    assert app is not None
    activity.LOG.clear()
    activity.LOG.record(activity.ActionResult("refresh", "feeds", activity.COMPLETED, "Done."))
    monkeypatch.setattr(activity_window, "write_clipboard_text", lambda _wx, _t: False)
    frame = wx.Frame(None)
    said: list[str] = []

    class Host:
        def __init__(self) -> None:
            self.frame = frame

        def _announce(self, message: str) -> None:
            said.append(message)

        def _show_modal_dialog(self, dialog, _title) -> int:
            button = next(
                c
                for c in dialog.GetChildren()
                if isinstance(c, wx.Button) and c.GetLabel() == "&Copy Details"
            )
            button.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId()))
            return wx.ID_CLOSE

    try:
        activity_window.show_activity(Host())
    finally:
        frame.Destroy()
        activity.LOG.clear()
    assert said == ["Could not copy the details."]
