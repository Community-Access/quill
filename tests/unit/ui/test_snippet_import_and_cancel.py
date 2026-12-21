"""Snippet picker cancel and library import (#4690 row 17).

Cancelling the picker is not "No snippets available", and importing a library
must not silently overwrite a snippet that has the same id.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core import snippets as core
from quill.core.snippets import Snippet, SnippetLibrary
from quill.ui.main_frame import MainFrame


def _snip(sid: str, body: str) -> Snippet:
    return Snippet(id=sid, name=sid, trigger=f";{sid}", body=body)


class _Choice:
    def __init__(self, *a, **k) -> None:  # noqa: ANN002, ANN003
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):  # noqa: ANN002
        return False

    def GetSelection(self) -> int:
        return 3

    def GetPath(self) -> str:
        return "incoming.json"


def _frame(monkeypatch: pytest.MonkeyPatch, answer: int, incoming: SnippetLibrary):
    status: list[str] = []
    asked: list[str] = []
    wx = SimpleNamespace(
        SingleChoiceDialog=_Choice,
        FileDialog=_Choice,
        MessageDialog=lambda *a, **k: _Choice(),
        ID_OK=1,
        ID_YES=2,
        ID_NO=3,
        ID_CANCEL=4,
        NOT_FOUND=-1,
        FD_OPEN=1,
        FD_FILE_MUST_EXIST=2,
        FD_SAVE=4,
        FD_OVERWRITE_PROMPT=8,
        YES_NO=16,
        CANCEL=32,
        NO_DEFAULT=64,
        ICON_QUESTION=128,
    )

    def modal(dialog, title):  # noqa: ANN001
        asked.append(title)
        return answer if "conflicts" in title else wx.ID_OK

    frame = SimpleNamespace(
        _wx=wx,
        frame=object(),
        _show_modal_dialog=modal,
        _set_status=status.append,
        _snippet_library=SnippetLibrary(version=1, snippets=[_snip("a", "mine")]),
        _save_snippets=lambda: None,
    )
    monkeypatch.setattr("quill.ui.main_frame.load_snippet_library", lambda path: incoming)
    return frame, status, asked


def _import(frame) -> None:  # noqa: ANN001
    MainFrame.manage_snippets(frame)


def test_conflicting_import_asks_and_cancel_changes_nothing(monkeypatch) -> None:
    incoming = SnippetLibrary(version=1, snippets=[_snip("a", "theirs"), _snip("b", "new")])
    frame, status, asked = _frame(monkeypatch, 4, incoming)
    _import(frame)
    assert any("conflicts" in t for t in asked)
    assert [s.body for s in frame._snippet_library.snippets] == ["mine"]
    assert status[-1] == "Snippet import cancelled"


def test_no_keeps_existing_and_adds_new(monkeypatch) -> None:
    incoming = SnippetLibrary(version=1, snippets=[_snip("a", "theirs"), _snip("b", "new")])
    frame, status, _ = _frame(monkeypatch, 3, incoming)
    _import(frame)
    bodies = {s.id: s.body for s in frame._snippet_library.snippets}
    assert bodies == {"a": "mine", "b": "new"}
    assert "1 existing kept" in status[-1]


def test_yes_replaces(monkeypatch) -> None:
    incoming = SnippetLibrary(version=1, snippets=[_snip("a", "theirs")])
    frame, _status, _ = _frame(monkeypatch, 2, incoming)
    _import(frame)
    assert frame._snippet_library.snippets[0].body == "theirs"


def test_identical_import_does_not_prompt(monkeypatch) -> None:
    incoming = SnippetLibrary(version=1, snippets=[_snip("a", "mine")])
    frame, _status, asked = _frame(monkeypatch, 4, incoming)
    _import(frame)
    assert not any("conflicts" in t for t in asked)


def test_core_helpers() -> None:
    lib = SnippetLibrary(version=1, snippets=[_snip("a", "mine")])
    inc = SnippetLibrary(version=1, snippets=[_snip("a", "x"), _snip("b", "y")])
    assert [s.id for s in core.snippet_import_conflicts(lib, inc)] == ["a"]
    kept = core.merge_imported_snippets(lib, inc, replace_existing=False)
    assert {s.id: s.body for s in kept.snippets} == {"a": "mine", "b": "y"}


@pytest.mark.parametrize(
    ("snips", "expected"),
    [
        ([_snip("a", "x")], "Insert snippet cancelled"),
        ([], "No snippets available. Open Manage Snippets to add one."),
    ],
)
def test_picker_cancel_vs_empty(snips: list[Snippet], expected: str) -> None:
    status: list[str] = []
    frame = SimpleNamespace(
        _prompt_for_snippet=lambda: None,
        _snippet_library=SnippetLibrary(version=1, snippets=snips),
        _set_status=status.append,
    )
    MainFrame.insert_snippet(frame)
    assert status == [expected]
