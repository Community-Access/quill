"""Quill Studio's Your Books tree: group rows open on Enter, folders rename and
delete, and the context menu shows once whichever route asks for it."""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.apps import studio_library_window as window_mod  # noqa: E402
from quill.apps.studio import StudioAppFrame  # noqa: E402
from quill.core.audio_studio.library import BookEntry, LibraryState  # noqa: E402
from quill.ui.audio_studio import library_tree  # noqa: E402
from quill.ui.audio_studio.library_tree import (  # noqa: E402
    LibraryTreeActions,
    build_library_tree,
    remove_folder_paths,
    rename_folder_paths,
)


class _Key:
    def __init__(self, code: int) -> None:
        self.code = code
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self.code

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx's name
        self.skipped = skip


def _state() -> LibraryState:
    return LibraryState(
        books=[
            BookEntry(path="C:/b/one.m4b", title="One", folder="Fiction"),
            BookEntry(path="C:/b/two.m4b", title="Two", folder="Fiction/Old"),
            BookEntry(path="C:/b/three.m4b", title="Three"),
        ],
        folders=["Fiction", "Fiction/Old", "Empty"],
    )


# -- the folder model ---------------------------------------------------------------


def test_rename_folder_carries_subfolders_and_books() -> None:
    state = _state()
    rename_folder_paths(state, "Fiction", "Novels")
    assert state.folders == ["Novels", "Novels/Old", "Empty"]
    assert [b.folder for b in state.books] == ["Novels", "Novels/Old", ""]


def test_delete_folder_moves_its_books_up_and_removes_none() -> None:
    state = _state()
    assert remove_folder_paths(state, "Fiction") == 2
    assert state.folders == ["Empty"]
    assert [b.folder for b in state.books] == ["", "", ""]
    assert len(state.books) == 3


def test_delete_a_subfolder_moves_its_books_to_the_parent() -> None:
    state = _state()
    assert remove_folder_paths(state, "Fiction/Old") == 1
    assert state.books[1].folder == "Fiction"
    assert "Fiction/Old" not in state.folders


class _TextDialog:
    answer = "Novels"

    def __init__(self, *_a, **_k) -> None:
        pass

    def ShowModal(self) -> int:  # noqa: N802 - wx's name
        return wx.ID_OK

    def GetValue(self) -> str:  # noqa: N802 - wx's name
        return self.answer

    def Destroy(self) -> None:  # noqa: N802 - wx's name
        pass


class _YesDialog(_TextDialog):
    def ShowModal(self) -> int:  # noqa: N802 - wx's name
        return wx.ID_YES


def test_rename_folder_action_asks_then_renames(monkeypatch) -> None:
    monkeypatch.setattr(library_tree.wx, "TextEntryDialog", _TextDialog)
    state, said = _state(), []
    assert LibraryTreeActions.rename_folder(None, state, "Fiction", announce=said.append)
    assert "Novels" in state.folders
    assert said == ["Renamed folder Fiction to Novels"]


def test_rename_folder_refuses_a_name_already_taken(monkeypatch) -> None:
    monkeypatch.setattr(library_tree.wx, "TextEntryDialog", _TextDialog)
    monkeypatch.setattr(_TextDialog, "answer", "Empty")
    state, said = _state(), []
    assert not LibraryTreeActions.rename_folder(None, state, "Fiction", announce=said.append)
    assert "Fiction" in state.folders
    assert said == ["There is already a folder called Empty; nothing was renamed."]


def test_delete_folder_action_asks_then_deletes(monkeypatch) -> None:
    monkeypatch.setattr(library_tree.wx, "MessageDialog", _YesDialog)
    state, said = _state(), []
    assert LibraryTreeActions.delete_folder(None, state, "Fiction", announce=said.append)
    assert said == ["Deleted folder Fiction; 2 books moved to the top level"]


# -- the tree: Enter, F2 and Delete on group rows -------------------------------------


@pytest.fixture
def host():
    shared_wx_app()
    frame = wx.Frame(None)
    tree = wx.TreeCtrl(frame, style=wx.TR_DEFAULT_STYLE | wx.TR_HIDE_ROOT)
    state = _state()
    build_library_tree(tree, state)
    said: list[str] = []
    calls: list[str] = []
    h = SimpleNamespace(
        frame=frame,
        _library_tree=tree,
        _library_state=state,
        _announce=said.append,
        _persist_library=lambda: calls.append("persist"),
        _open_selected_book=lambda: calls.append("open"),
        _remove_selected_book=lambda: calls.append("remove"),
        said=said,
        calls=calls,
    )
    yield h
    frame.Destroy()


def _select(tree, tag) -> object:
    def walk(parent):
        child, cookie = tree.GetFirstChild(parent)
        while child.IsOk():
            if tree.GetItemData(child) == tag:
                return child
            found = walk(child)
            if found is not None:
                return found
            child, cookie = tree.GetNextChild(parent, cookie)
        return None

    item = walk(tree.GetRootItem())
    assert item is not None, tag
    tree.SelectItem(item)
    return item


def test_enter_on_a_collapsed_group_opens_it_and_again_closes_it(host) -> None:
    tree = host._library_tree
    item = _select(tree, ("folder", "Fiction"))
    tree.Collapse(item)
    event = _Key(wx.WXK_RETURN)
    StudioAppFrame._on_tree_key(host, event)
    assert tree.IsExpanded(item)
    assert not event.skipped
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_NUMPAD_ENTER))
    assert not tree.IsExpanded(item)
    assert host.calls == [] and host.said == []  # the reader says expanded/collapsed


def test_enter_on_an_empty_group_says_it_is_empty(host) -> None:
    _select(host._library_tree, ("folder", "Empty"))
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_RETURN))
    assert host.said == ["This group is empty; it has no books yet."]


def test_enter_on_a_book_still_opens_it(host) -> None:
    _select(host._library_tree, ("book", "C:/b/three.m4b"))
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_RETURN))
    assert host.calls == ["open"]


def test_f2_and_delete_on_a_folder(host, monkeypatch) -> None:
    monkeypatch.setattr(library_tree.wx, "TextEntryDialog", _TextDialog)
    monkeypatch.setattr(library_tree.wx, "MessageDialog", _YesDialog)
    _select(host._library_tree, ("folder", "Empty"))
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_F2))
    assert "Novels" in host._library_state.folders and host.calls == ["persist"]
    build_library_tree(host._library_tree, host._library_state)
    _select(host._library_tree, ("folder", "Novels"))
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_DELETE))
    assert "Novels" not in host._library_state.folders
    assert host.calls == ["persist", "persist"]


def test_delete_on_a_book_still_removes_the_book(host) -> None:
    _select(host._library_tree, ("book", "C:/b/three.m4b"))
    StudioAppFrame._on_tree_key(host, _Key(wx.WXK_DELETE))
    assert host.calls == ["remove"]


def test_double_click_on_a_group_is_left_to_the_tree(host) -> None:
    _select(host._library_tree, ("view", "Favorites"))
    event = _Key(0)
    StudioAppFrame._on_tree_activate(host, event)
    assert event.skipped and host.calls == []


# -- the menus ----------------------------------------------------------------------------


def _access_keys(labels) -> list[str]:
    return [re.search(r"&(\w)", label).group(1).lower() for label in labels]


def test_folder_menu_offers_rename_and_delete_with_their_keys(host) -> None:
    item = _select(host._library_tree, ("folder", "Fiction"))
    host._library_tree.Expand(item)
    labels = [label for label, _ in window_mod.group_menu_rows(host)]
    assert labels == [
        "&Collapse\tEnter",
        "&New Folder...",
        "&Rename Folder...\tF2",
        "&Delete Folder\tDelete",
    ]
    assert len(set(_access_keys(labels))) == len(labels)


def test_a_view_row_offers_only_open_or_close_and_new_folder(host) -> None:
    item = _select(host._library_tree, ("view", "Inbox"))
    labels = [label for label, _ in window_mod.group_menu_rows(host)]
    assert "&New Folder..." in labels
    assert not any("Rename" in label or "Delete" in label for label in labels)
    assert host._library_tree.ItemHasChildren(item) == (len(labels) == 2)


def test_one_menu_ignores_the_same_request_by_another_route() -> None:
    now = [10.0]
    tree = SimpleNamespace()
    shown: list[int] = []
    assert window_mod.one_menu(tree, lambda: shown.append(1), clock=lambda: now[0])
    now[0] += 0.1  # EVT_CONTEXT_MENU after EVT_TREE_ITEM_MENU for one key press
    assert not window_mod.one_menu(tree, lambda: shown.append(2), clock=lambda: now[0])
    now[0] += 1.0  # the user asks again
    assert window_mod.one_menu(tree, lambda: shown.append(3), clock=lambda: now[0])
    assert shown == [1, 3]


def test_one_menu_never_stacks_a_menu_on_an_open_one() -> None:
    tree = SimpleNamespace()
    inner: list[bool] = []
    window_mod.one_menu(tree, lambda: inner.append(window_mod.one_menu(tree, lambda: None)))
    assert inner == [False]


def test_studio_context_menu_on_a_group_row_shows_the_group_menu_once(host, monkeypatch) -> None:
    from quill.apps import studio

    shown: list[str] = []
    monkeypatch.setattr(studio, "show_group_menu", lambda h: shown.append("group"))
    host._selected_book_entry = lambda: None
    host._show_tree_context_menu = lambda: StudioAppFrame._show_tree_context_menu(host)
    _select(host._library_tree, ("folder", "Fiction"))
    StudioAppFrame._on_tree_context_menu(host, None)  # the tree's item-menu event
    StudioAppFrame._on_tree_context_menu(host, None)  # the same key as a context-menu event
    assert shown == ["group"]


def test_library_window_answers_the_context_menu_event() -> None:
    shared_wx_app()
    asked: list[object] = []
    frame, tree = window_mod.ensure_library_window(
        parent=None,
        title="Quill Studio Library",
        existing=None,
        reload_tree=lambda t: None,
        on_activate=lambda _e: None,
        on_context_menu=asked.append,
        on_key=lambda e: e.Skip(),
        on_destroy=lambda: None,
    )
    try:
        event = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
        event.SetEventObject(tree)
        tree.ProcessEvent(event)  # the Applications key or Shift+F10
        assert len(asked) == 1
    finally:
        frame.Destroy()
