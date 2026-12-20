"""Interaction tests for the Reveal Codes pane's flowed (interactive) surface.

The pure caret math is covered in ``tests/unit/core/test_reveal_nav.py``; here we
lock in the thin wx layer: arrowing speaks the character/code with *no* repeated
"Reveal Codes" prefix (the original complaint), and F2 edits a bounded run back
into the editor buffer.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.reveal_codes_pane import RevealCodesPane
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture
def app():
    application = shared_wx_app()
    yield application
    application.Destroy()


class _FakeEvent:
    def __init__(self, key: int, *, ctrl: bool = False) -> None:
        self._key = key
        self._ctrl = ctrl
        self.skipped = False

    def GetKeyCode(self) -> int:
        return self._key

    def ControlDown(self) -> bool:
        return self._ctrl

    def Skip(self) -> None:
        self.skipped = True


def _make_host(frame, markup: str, *, speak: bool = False):
    editor = wx.TextCtrl(frame, style=wx.TE_MULTILINE)
    editor.SetValue(markup)
    editor.SetInsertionPoint(0)
    spoken: list[str] = []
    status_quiet: list[str] = []
    host = SimpleNamespace(
        editor=editor,
        settings=SimpleNamespace(
            reveal_codes_view="flowed",
            reveal_codes_verbosity="balanced",
            reveal_codes_visible=True,
            reveal_codes_speak=speak,
        ),
        spoken=spoken,
        status_quiet=status_quiet,
    )
    host._announce = lambda msg, **kw: spoken.append(msg)  # type: ignore[attr-defined]
    host._set_status = lambda msg: spoken.append(("status", msg))  # type: ignore[attr-defined]
    host._set_status_quiet = lambda msg: status_quiet.append(msg)  # type: ignore[attr-defined]
    host._reveal_move_editor_caret = lambda off: editor.SetInsertionPoint(max(0, off))  # type: ignore[attr-defined]
    return host, editor, spoken


def test_plain_text_moves_are_silent_so_the_screen_reader_narrates(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "ab")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = 0

    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))
    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))

    # The flowed control is a real text control; the screen reader reads each
    # character move itself. QUILL stays quiet on text so nothing is said twice.
    assert spoken == []
    frame.Destroy()


def test_right_arrow_onto_a_code_is_silent_by_default_and_mirrors_to_status(app) -> None:
    # #1244: arrowing onto a code must not add a second voice — the screen reader
    # narrates the flowed control itself. QUILL stays quiet and mirrors the rich
    # phrase to the status bar so it is still available without double-speak.
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "a**b**c")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = 0  # on 'a'

    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))  # -> [Bold On]
    assert spoken == []  # single voice: the screen reader, not QUILL
    assert host.status_quiet  # phrase mirrored silently to the status bar
    assert "bold on" in host.status_quiet[-1]
    assert host.status_quiet[-1].startswith("Reveal Codes:")

    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))  # -> 'b': text, still silent
    assert spoken == []
    frame.Destroy()


def test_reveal_codes_speak_toggle_restores_the_spoken_phrase(app) -> None:
    # #1245: users who prefer the verbose spoken examination can opt back in.
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "a**b**c", speak=True)
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = 0  # on 'a'

    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))  # -> [Bold On]
    assert "bold on" in spoken[-1]
    assert "Reveal Codes" not in spoken[-1]  # bare phrase, no repeated prefix

    pane._on_flow_key(_FakeEvent(wx.WXK_RIGHT))  # -> 'b': text is still silent
    assert spoken == [spoken[0]]
    frame.Destroy()


def test_f2_edits_a_bounded_run_back_into_the_editor(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "**Hello** world")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    # Land the caret on a character inside the bold run.
    hello_cell = next(i for i, c in enumerate(pane._flow_view.cells) if c.char == "H")
    pane._caret = hello_cell

    pane._on_flow_key(_FakeEvent(wx.WXK_F2))
    assert pane._edit_region is not None
    assert pane._flow.GetValue() == "Hello"  # only the run is editable

    pane._flow.SetValue("Goodbye")
    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))

    assert pane._edit_region is None
    assert editor.GetValue() == "**Goodbye** world"  # codes preserved, run replaced
    frame.Destroy()


def test_f2_on_unbounded_text_declines(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "plain words")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = 0

    pane._on_flow_key(_FakeEvent(wx.WXK_F2))
    assert pane._edit_region is None
    assert any("Not inside a formatting code" in str(s) for s in spoken)
    frame.Destroy()


def test_f2_spans_the_whole_region_including_a_tab(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "**Hello\tworld**")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    # Land the caret on the tab code inside the bold run.
    tab_cell = next(i for i, c in enumerate(pane._flow_view.cells) if c.label == "[Tab]")
    pane._caret = tab_cell

    pane._on_flow_key(_FakeEvent(wx.WXK_F2))
    assert pane._edit_region is not None
    assert pane._flow.GetValue() == "Hello\tworld"  # the whole span, tab included

    pane._flow.SetValue("Hi\tthere")
    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))
    assert editor.GetValue() == "**Hi\tthere**"
    frame.Destroy()


def test_editor_caret_moves_keep_the_pane_in_sync_any_movement(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "**Hello** world")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()

    # Simulate arbitrary editor caret movement (arrow, mouse, jump — the pane only
    # sees the resulting offset): land inside the bold word, then out in " world".
    editor.SetInsertionPoint(4)  # inside "Hello"
    pane.sync_from_editor()
    assert pane._flow_view.cells[pane._caret].char in set("Hello")

    editor.SetInsertionPoint(12)  # inside " world"
    pane.sync_from_editor()
    assert pane._flow_view.cells[pane._caret].char in set(" world")
    frame.Destroy()


def test_f2_commit_is_one_undo_step_not_a_wiped_history(app) -> None:
    frame = wx.Frame(None)
    host, editor, spoken = _make_host(frame, "**Hello** world")
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = next(i for i, c in enumerate(pane._flow_view.cells) if c.char == "H")
    pane._on_flow_key(_FakeEvent(wx.WXK_F2))
    pane._flow.SetValue("Goodbye")
    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))
    assert editor.GetValue() == "**Goodbye** world"

    assert editor.CanUndo()  # SetValue used to leave nothing to undo
    editor.Undo()
    assert editor.GetValue() == "**Hello** world"
    frame.Destroy()


def _editing_hello(frame, markup: str = "**Hello** world"):
    host, editor, spoken = _make_host(frame, markup)
    pane = RevealCodesPane(wx, frame, host)
    pane.rebuild()
    pane._caret = next(i for i, c in enumerate(pane._flow_view.cells) if c.char == "H")
    pane._on_flow_key(_FakeEvent(wx.WXK_F2))
    assert pane._edit_region is not None
    return pane, editor, spoken


def test_leaving_the_pane_mid_edit_does_not_write_and_says_so(app) -> None:
    # #2672 / #4708 row 58: F6 or Alt+Tab is not Enter; the edit is dropped, aloud.
    from quill.ui.reveal_codes_pane import EDIT_NOT_APPLIED

    frame = wx.Frame(None)
    pane, editor, spoken = _editing_hello(frame)
    pane._flow.SetValue("Goodbye")

    pane._on_flow_blur(_FakeEvent(0))

    assert editor.GetValue() == "**Hello** world"
    assert pane._edit_region is None
    assert spoken[-1] == EDIT_NOT_APPLIED
    assert not any("Applied" in str(s) for s in spoken)
    frame.Destroy()


def test_a_commit_the_editor_refuses_is_reported_not_applied(app) -> None:
    # #4705 row 22: a read-only document used to hear "Applied." for nothing.
    from quill.ui.reveal_codes_pane import EDIT_FAILED

    frame = wx.Frame(None)
    pane, editor, spoken = _editing_hello(frame)
    editor.SetEditable(False)
    pane._flow.SetValue("Goodbye")

    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))

    assert editor.GetValue() == "**Hello** world"
    assert str(spoken[-1]).startswith(EDIT_FAILED)
    assert not any(str(s).startswith("Applied") for s in spoken)
    frame.Destroy()


def test_a_commit_that_raises_is_reported_and_keeps_the_document(app, monkeypatch) -> None:
    import quill.ui.atomic_edit as atomic
    from quill.ui.reveal_codes_pane import EDIT_FAILED

    def broken(*_a, **_k):
        raise RuntimeError("the control said no")

    monkeypatch.setattr(atomic, "replace_as_one_undo", broken)
    frame = wx.Frame(None)
    pane, editor, spoken = _editing_hello(frame)
    pane._flow.SetValue("Goodbye")

    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))

    assert editor.GetValue() == "**Hello** world"
    assert spoken[-1] == f"{EDIT_FAILED} the control said no"
    frame.Destroy()


def test_a_commit_with_nothing_changed_does_not_claim_applied(app) -> None:
    frame = wx.Frame(None)
    pane, editor, spoken = _editing_hello(frame)

    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))

    assert editor.GetValue() == "**Hello** world"
    assert spoken[-1] == "No change to apply."
    frame.Destroy()


def test_a_successful_commit_still_says_applied_and_undoes_in_one_step(app) -> None:
    frame = wx.Frame(None)
    pane, editor, spoken = _editing_hello(frame)
    pane._flow.SetValue("Goodbye")

    pane._on_flow_key(_FakeEvent(wx.WXK_RETURN))

    assert editor.GetValue() == "**Goodbye** world"
    assert str(spoken[-1]).startswith("Applied.")
    editor.Undo()
    assert editor.GetValue() == "**Hello** world"
    frame.Destroy()
