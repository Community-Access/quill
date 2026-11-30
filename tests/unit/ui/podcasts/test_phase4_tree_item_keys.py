"""#3802: pinned views and playlists were keyed by the raw GetID() wrapper.

``wx.TreeItemId.GetID()`` returns a *new* sip.voidptr each call, and two wrappers
for the same item never compare equal, so every lookup missed and the Inbox,
Favorites and Playlists views listed nothing.  The fake below reproduces that.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.podcasts.manager_phase4 import ManagerPhase4Mixin


class _Pointer:
    """A voidptr stand-in: int()-able, but never equal to another wrapper."""

    def __init__(self, value: int) -> None:
        self._value = value

    def __int__(self) -> int:
        return self._value

    def __eq__(self, other: object) -> bool:
        return self is other

    def __hash__(self) -> int:
        return id(self)


class _Item:
    def __init__(self, value: int) -> None:
        self.value = value

    def GetID(self) -> _Pointer:  # noqa: N802 - wx name
        return _Pointer(self.value)

    def IsOk(self) -> bool:  # noqa: N802
        return True


class _Tree:
    def __init__(self) -> None:
        self._next = 1
        self.selection: _Item | None = None

    def AppendItem(self, parent: object, text: str) -> _Item:  # noqa: N802
        item = _Item(self._next)
        self._next += 1
        return item

    def GetSelection(self) -> _Item:  # noqa: N802
        assert self.selection is not None
        return self.selection


def test_selecting_a_playlist_finds_it_despite_fresh_id_wrappers() -> None:
    playlist = SimpleNamespace(id="p1", name="Road trip", kind="manual")
    library = SimpleNamespace(
        playlists=[playlist], find_playlist=lambda pid: playlist if pid == "p1" else None
    )
    host = ManagerPhase4Mixin.__new__(ManagerPhase4Mixin)
    host._tree = _Tree()
    host._library = library
    import quill.core.podcasts.playlists as playlists

    original = playlists.resolve_playlist
    playlists.resolve_playlist = lambda lib, pl: []
    try:
        root = host._tree.AppendItem(None, "root")
        host._add_playlist_nodes(root)
    finally:
        playlists.resolve_playlist = original
    parent_item = _Item(1 + 1)  # "Playlists" was the second item appended
    host._tree.selection = parent_item
    assert host._selected_playlists_root() is True
    host._tree.selection = _Item(3)  # the playlist node
    assert host._selected_playlist() is playlist
