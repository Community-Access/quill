"""Snippet expansion and the shared "apply this text" path keep native Undo (#4691 row 1).

Both replaced the whole buffer with ``ChangeValue``. That throws away the
control's own Undo history -- so the typing before a snippet could no longer
be taken back -- and, on the rich surface, the formatting of every run outside
the part that changed. They now rewrite only what differs, as one undo step.

Live wx on Windows: the claims are about a real Rich Edit control's Undo.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.read_only_guards import DocumentReadOnlyError  # noqa: E402
from quill.core.snippets import Snippet, SnippetLibrary  # noqa: E402
from quill.ui.main_frame import MainFrame  # noqa: E402

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit undo")


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    yield ctrl
    frame.Destroy()


def _host(editor, *, read_only: bool = False) -> SimpleNamespace:
    status: list[str] = []
    mirror: list[str] = []

    def refuse() -> None:
        if read_only:
            raise DocumentReadOnlyError()

    return SimpleNamespace(
        editor=editor,
        document=SimpleNamespace(set_text=mirror.append),
        mirror=mirror,
        status=status,
        _snippet_library=SnippetLibrary(
            version=1,
            snippets=[Snippet(id="s1", name="Sig", trigger=";sig", body="Kind regards, Jeff")],
        ),
        _render_snippet_with_prompts=lambda snippet: SimpleNamespace(
            text=snippet.body, cursor=len(snippet.body)
        ),
        _snippet_expansion_guard=False,
        _abbreviation_expansion_guard=False,
        _suspend_persistent_undo=True,
        _record_persistent_undo_state=lambda _text: None,
        _maybe_autosave=lambda: None,
        _refresh_title=lambda: None,
        _refresh_contextual_menu_items=lambda: None,
        _refresh_sessions_menu=lambda: None,
        _set_status=status.append,
        _fire_quillin_event=lambda *_a: None,
        _refuse_edit_if_read_only=refuse,
    )


def _type(ctrl, text: str) -> None:
    ctrl.SetInsertionPointEnd()
    ctrl.WriteText(text)


def test_snippet_expansion_is_one_undo_step_and_keeps_earlier_undo(editor) -> None:
    host = _host(editor)
    editor.ChangeValue("Smile \U0001f600 first line\n")
    _type(editor, "typed ")
    _type(editor, ";sig ")
    before = editor.GetValue()

    assert MainFrame._expand_snippet_trigger_if_match(host, before) is True

    assert editor.GetValue() == "Smile \U0001f600 first line\ntyped Kind regards, Jeff "
    assert host.mirror[-1] == editor.GetValue()
    assert editor.GetInsertionPoint() == editor.GetLastPosition()
    editor.Undo()
    assert editor.GetValue() == before, "one Undo takes back exactly the expansion"
    assert editor.CanUndo(), "the typing before the snippet can still be undone"
    editor.Undo()
    assert ";sig" not in editor.GetValue()


def test_a_trigger_after_an_emoji_is_found_where_the_caret_really_is(editor) -> None:
    """The control counts an emoji as two positions; the text does not."""
    host = _host(editor)
    editor.ChangeValue("")
    _type(editor, "\U0001f600\U0001f600 ;sig ")

    assert MainFrame._expand_snippet_trigger_if_match(host) is True
    assert editor.GetValue() == "\U0001f600\U0001f600 Kind regards, Jeff "


def test_shared_text_apply_is_one_narrow_undo_step(editor) -> None:
    host = _host(editor)
    editor.ChangeValue("# One\n")
    _type(editor, "body\n# Two\n")
    before = editor.GetValue()

    MainFrame._apply_editor_text(host, "# One\nbody\n## Two\n", "Applied")

    assert editor.GetValue() == "# One\nbody\n## Two\n"
    assert host.mirror[-1] == "# One\nbody\n## Two\n"
    assert host.status[-1] == "Applied"
    editor.Undo()
    assert editor.GetValue() == before, "one Undo restores the text before the command"
    assert editor.CanUndo(), "and the edits made before it are still there to undo"


def test_shared_text_apply_refuses_a_read_only_document_untouched(editor) -> None:
    host = _host(editor, read_only=True)
    editor.ChangeValue("keep me")

    with pytest.raises(DocumentReadOnlyError):
        MainFrame._apply_editor_text(host, "changed", "Applied")

    assert editor.GetValue() == "keep me"
    assert host.mirror == [] and host.status == []
