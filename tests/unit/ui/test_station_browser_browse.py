"""Browse-a-source-without-searching in the station browser (Kelly's request).

Drives the new category/genre logic against fakes (the dialog needs a live
wx.App to fully construct), verifying the routing and genre-picker population
headlessly. The source catalogs themselves (NFB, Community M3U) are unit-tested
in their own core modules.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.radio.station_browser_dialog import (
    _CATEGORIES,
    _M3U_GENRES,
    _POPULAR,
    BROWSE_MENU_CATEGORIES,
    StationBrowserDialog,
)


def test_browse_menu_categories_are_real_browsable_sources() -> None:
    # The Station menu's Browse submenu opens the dialog to each of these; every
    # one must be a real category, and Favorites/Search Results are not "browse
    # a source" choices, so they must be excluded.
    for category in BROWSE_MENU_CATEGORIES:
        assert category in _CATEGORIES, category
    assert "Favorites" not in BROWSE_MENU_CATEGORIES
    assert "Search Results" not in BROWSE_MENU_CATEGORIES
    assert _POPULAR in BROWSE_MENU_CATEGORIES
    assert "SomaFM" not in BROWSE_MENU_CATEGORIES


class _FakeChoice:
    def __init__(self) -> None:
        self.items: list[str] = []
        self.enabled = False
        self.selection = -1

    def Set(self, items: list[str]) -> None:  # noqa: N802 - wx shape
        self.items = list(items)

    def Enable(self, value: bool) -> None:  # noqa: N802
        self.enabled = value

    def GetSelection(self) -> int:  # noqa: N802
        return self.selection

    def GetCount(self) -> int:  # noqa: N802
        return len(self.items)


class _FakeStatus:
    def __init__(self) -> None:
        self.label = ""

    def SetLabel(self, text: str) -> None:  # noqa: N802
        self.label = text


def _dialog() -> Any:
    d = StationBrowserDialog.__new__(StationBrowserDialog)
    d._safe_mode = False
    d._genre_ctrl = _FakeChoice()
    d._genre_slugs = []
    d._status = _FakeStatus()
    d._announced: list[str] = []
    d._announce = d._announced.append
    d._filled: list[tuple[list, str]] = []
    d._fill_results = lambda stations, *, status: d._filled.append((stations, status))
    d._category_list = SimpleNamespace(
        GetSelection=lambda: _CATEGORIES.index(_M3U_GENRES),
        SetSelection=lambda i: None,
    )
    d._wx = SimpleNamespace(NOT_FOUND=-1)
    d._set_tunein_view = lambda show: None  # tree/list swap tested separately
    return d
    assert d._genre_ctrl.enabled is False  # genre picker only for Music Genres


def test_popular_stations_browse_async() -> None:
    d = _dialog()
    captured: dict = {}
    d._browse_async = lambda fetch, *, loading, done, error: captured.update(
        loading=loading, error=error
    )
    d._show_category(_POPULAR)
    assert "popular" in (captured["loading"] + captured["error"]).lower()
    assert d._genre_ctrl.enabled is False  # genre picker only for Music Genres


def test_apply_genres_m3u_populates_and_credits_junguler() -> None:
    from quill.core.radio import m3u_catalog

    d = _dialog()
    d._genre_source = m3u_catalog
    d._apply_genres(["acid_jazz", "rock"])
    assert d._genre_slugs == ["acid_jazz", "rock"]
    assert d._genre_ctrl.items == ["Acid Jazz", "Rock"]  # humanized labels
    assert d._genre_ctrl.enabled is True
    assert "junguler" in d._status.label  # attribution to the catalog author


def test_apply_genres_xiph_credits_the_directory() -> None:
    from quill.core.radio import xiph

    d = _dialog()
    d._genre_source = xiph
    d._apply_genres(["Jazz"])
    assert d._genre_ctrl.items == ["Jazz"]
    assert "Xiph" in d._status.label or "Icecast" in d._status.label


def test_apply_genres_empty_reports_and_disables() -> None:
    from quill.core.radio import m3u_catalog

    d = _dialog()
    d._genre_source = m3u_catalog
    d._apply_genres([])
    assert d._genre_ctrl.enabled is False
    assert "Refresh" in d._status.label


def test_on_genre_selected_browses_that_genre(monkeypatch) -> None:
    from quill.core.radio import m3u_catalog

    d = _dialog()
    d._genre_source = m3u_catalog
    d._genre_slugs = ["jazz", "rock"]
    d._genre_ctrl.selection = 1  # "rock"
    captured: dict = {}
    d._browse_async = lambda fetch, *, loading, done, error: captured.update(
        loading=loading, done1=done(1), error=error
    )
    d._on_genre_selected(None)
    assert "Rock" in captured["loading"]
    assert "Rock station" in captured["done1"]
    assert "Rock" in captured["error"]


def test_on_genre_selected_ignores_no_selection() -> None:
    from quill.core.radio import m3u_catalog

    d = _dialog()
    d._genre_source = m3u_catalog
    d._genre_slugs = ["jazz"]
    d._genre_ctrl.selection = -1
    d._browse_async = lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not browse"))
    d._on_genre_selected(None)  # no-op, no exception


# --- TuneIn tree (folders lazily expand; a station resolves and plays) -------


class _TNode:
    def __init__(self, ok: bool = True) -> None:
        self._ok = ok

    def IsOk(self) -> bool:  # noqa: N802 - wx shape
        return self._ok


class _FakeTree:
    def __init__(self) -> None:
        self._data: dict = {}
        self.children: dict = {}
        self._shown = True
        self._selection = _TNode(False)

    def IsShown(self):  # noqa: N802
        return self._shown

    def AddRoot(self, _label):  # noqa: N802
        return _TNode()

    def AppendItem(self, parent, label):  # noqa: N802
        node = _TNode()
        self.children.setdefault(parent, []).append((node, label))
        return node

    def SetItemData(self, node, data):  # noqa: N802
        self._data[node] = data

    def GetItemData(self, node):  # noqa: N802
        return self._data.get(node)

    def DeleteChildren(self, node):  # noqa: N802
        self.children[node] = []

    def GetSelection(self):  # noqa: N802
        return self._selection

    def GetFirstChild(self, node):  # noqa: N802
        kids = self.children.get(node, [])
        return (kids[0][0] if kids else _TNode(False), None)

    def SelectItem(self, node):  # noqa: N802
        self._selection = node

    def SetFocus(self):  # noqa: N802
        pass


def _tree_dialog() -> Any:
    d = StationBrowserDialog.__new__(StationBrowserDialog)
    d._tunein_tree = _FakeTree()
    d._status = _FakeStatus()
    d._announced = []
    d._announce = d._announced.append
    d._details = SimpleNamespace(SetValue=lambda _v: None)
    d._play_btn = SimpleNamespace(Enable=lambda _v: None)
    d._favorite_btn = SimpleNamespace(Enable=lambda _v: None)
    return d


def test_add_tunein_children_builds_folders_and_station_leaves() -> None:
    from quill.core.radio.tunein import TuneInResult

    d = _tree_dialog()
    root = d._tunein_tree.AddRoot("TuneIn")
    d._tunein_root = root
    d._add_tunein_children(
        root,
        [
            TuneInResult(guide_id="c2", title="Jazz", is_station=False),
            TuneInResult(guide_id="s9", title="Jazz FM", is_station=True),
        ],
    )
    labels = [label for _node, label in d._tunein_tree.children[root]]
    assert any("[folder]" in label for label in labels)  # folder marked
    assert "Jazz FM" in labels  # station leaf
    assert "1 folder" in d._status.label and "1 station" in d._status.label


def test_tunein_activate_station_plays_folder_expands() -> None:
    d = _tree_dialog()
    played: list = []
    d._play_tunein_station = lambda gid, title: played.append((gid, title))
    skipped: list = []

    station_node = _TNode()
    d._tunein_tree._data[station_node] = {"kind": "station", "guide_id": "s1", "title": "Jazz FM"}
    d._on_tunein_activated(SimpleNamespace(GetItem=lambda: station_node, Skip=lambda: None))
    assert played == [("s1", "Jazz FM")]

    folder_node = _TNode()
    d._tunein_tree._data[folder_node] = {"kind": "category", "guide_id": "c1", "title": "Music"}
    d._on_tunein_activated(
        SimpleNamespace(GetItem=lambda: folder_node, Skip=lambda: skipped.append(True))
    )
    assert skipped == [True]  # a folder toggles open via the default handler


def test_tunein_folder_lazy_loads_once() -> None:
    d = _tree_dialog()
    fetched: list = []
    d._fetch_tunein_children = lambda node, gid: fetched.append(gid)
    node = _TNode()
    data = {"kind": "category", "guide_id": "c5", "loaded": False, "title": "Music"}
    d._tunein_tree._data[node] = data

    d._on_tunein_expanding(SimpleNamespace(GetItem=lambda: node))
    assert fetched == ["c5"] and data["loaded"] is True
    d._on_tunein_expanding(SimpleNamespace(GetItem=lambda: node))  # again -> no refetch
    assert fetched == ["c5"]


def test_play_button_on_tree_plays_selected_station() -> None:
    d = _tree_dialog()
    played: list = []
    d._play_tunein_station = lambda gid, title: played.append((gid, title))
    node = _TNode()
    d._tunein_tree._data[node] = {"kind": "station", "guide_id": "s7", "title": "WJAZZ"}
    d._tunein_tree._selection = node
    d._on_play(None)
    assert played == [("s7", "WJAZZ")]


def test_play_button_on_tree_folder_does_nothing() -> None:
    d = _tree_dialog()
    played: list = []
    d._play_tunein_station = lambda gid, title: played.append((gid, title))
    node = _TNode()
    d._tunein_tree._data[node] = {"kind": "category", "guide_id": "c1", "title": "Music"}
    d._tunein_tree._selection = node
    d._on_play(None)
    assert played == []


def test_on_refresh_routes_to_genres_when_music_genres_active() -> None:
    d = _dialog()  # category_list reports Music Genres
    calls: list[str] = []
    d._load_genres = lambda: calls.append("genres")
    d._on_refresh_directory = lambda _e: calls.append("iheart")
    d._on_refresh(None)
    assert calls == ["genres"]
    assert d._genre_source.CATEGORY_LABEL == "Community M3U"  # source set for the refresh


def test_on_refresh_routes_to_iheart_for_other_categories() -> None:
    d = _dialog()
    d._category_list = SimpleNamespace(GetSelection=lambda: _CATEGORIES.index("Search Results"))
    calls: list[str] = []
    d._load_genres = lambda: calls.append("genres")
    d._on_refresh_directory = lambda _e: calls.append("iheart")
    d._on_refresh(None)
    assert calls == ["iheart"]


def _queued_dialog() -> Any:
    """Leave task replies and wx callbacks independently controllable. Never run a fetch."""
    d = _dialog()
    d._favorites = SimpleNamespace(favorites=[])
    d._search_btn = _FakeChoice()
    d._more_btn = _FakeChoice()
    d._query = "https://radio.example/page"
    d._search_query = ""
    d._search_results = []
    d._current_results = []
    d._name_ctrl = SimpleNamespace(GetValue=lambda: d._query)
    d._tag_ctrl = SimpleNamespace(GetValue=lambda: "")
    d._country_ctrl = SimpleNamespace(GetStringSelection=lambda: "")
    d._remember_search = lambda *args: None
    d._wx.EVT_CHOICE = SimpleNamespace(typeId=1)
    d._wx.EVT_COMBOBOX = SimpleNamespace(typeId=2)
    tree = _tree_dialog()
    d._tunein_tree = tree._tunein_tree
    d._tunein_tree.DeleteAllItems = d._tunein_tree.children.clear
    d._details = tree._details
    d._play_btn, d._favorite_btn = tree._play_btn, tree._favorite_btn
    d.tasks = []
    d.after = []
    d._task_manager = SimpleNamespace(submit=lambda name, work, **kw: d.tasks.append(kw))
    d._wx.CallAfter = lambda fn, *args: d.after.append(lambda: fn(*args))
    d.deliver = lambda: d.after.pop(0)()
    return d


def test_genre_reply_after_a_source_switch_cannot_mix_up_catalogs() -> None:
    from quill.ui.radio.station_browser_dialog import _XIPH_DIR

    d = _queued_dialog()
    d._show_category(_M3U_GENRES)
    d.tasks[0]["on_success"]("first", ["old"])
    d._show_category(_XIPH_DIR)
    d.tasks[1]["on_success"]("second", ["Jazz"])
    d.deliver()
    assert not d._genre_slugs and not d._genre_ctrl.enabled
    d.deliver()
    assert d._genre_slugs == ["Jazz"] and d._genre_ctrl.enabled
    d._show_category(_M3U_GENRES)
    assert not d._genre_slugs and not d._genre_ctrl.items


def test_refresh_and_favorites_invalidate_prior_genre_loads() -> None:
    d = _queued_dialog()
    d._show_category(_M3U_GENRES)
    d._on_refresh(None)
    d.tasks[1]["on_success"]("new", ["rock"])
    d.tasks[0]["on_success"]("old", ["folk"])
    d.deliver()
    d.deliver()
    assert d._genre_slugs == ["rock"]
    d._on_refresh(None)
    d._show_category("Favorites")
    d.tasks[2]["on_success"]("late", ["old"])
    d.deliver()
    assert not d._genre_ctrl.enabled
    assert len(d._announced) == 1


def test_reopened_tunein_ignores_previous_children_and_accepts_concurrent_siblings() -> None:
    from quill.core.radio.tunein import TuneInResult

    d = _queued_dialog()
    d._show_category("TuneIn")
    tree = d._tunein_tree
    folders = [TuneInResult(guide_id=key, title=key, is_station=False) for key in ("a", "b")]
    d.tasks[0]["on_success"]("root", folders)
    d.deliver()
    old = tree.children[d._tunein_root][0][0]
    d._on_tunein_expanding(SimpleNamespace(GetItem=lambda: old))
    d.tasks[1]["on_success"]("old", [])
    d._show_category("Favorites")
    d._show_category("TuneIn")
    d.deliver()
    assert old not in tree.children
    assert d._status.label == "Loading TuneIn..."
    d.tasks[2]["on_success"]("new", folders)
    d.deliver()
    nodes = [item[0] for item in tree.children[d._tunein_root]]
    for node in nodes:
        d._on_tunein_expanding(SimpleNamespace(GetItem=lambda node=node: node))
    for index in (1, 0):
        d.tasks[3 + index]["on_success"](
            "child", [TuneInResult(guide_id="s", title=str(index), is_station=True)]
        )
        d.deliver()
    assert [tree.children[node][0][1] for node in nodes] == ["0", "1"]


def test_late_website_scan_cannot_overwrite_newer_search_or_enable_go(monkeypatch) -> None:
    from quill.core.radio.models import RadioStation
    from quill.ui.radio import library_search

    monkeypatch.setattr(library_search, "begin", lambda *_args: None)
    d = _queued_dialog()
    d._on_search(None)
    d.tasks[0]["on_success"]("website", [RadioStation("Old", "https://old.example")])
    d._query = "New"
    d._on_search(None)
    d.deliver()
    assert not d._search_btn.enabled and not d._search_results
    d.tasks[1]["on_success"]("new", ([RadioStation("New", "https://new.example")], []))
    assert [s.name for s in d._search_results] == ["New"]
    assert d._search_btn.enabled and len(d._announced) == 1


def test_scan_supersedes_directory_search_then_clear_cancels_pending_scan() -> None:
    d = _queued_dialog()
    d._query = "Older"
    d._on_search(None)
    d._query = "https://radio.example/page"
    d._on_search(None)
    d.tasks[0]["on_failure"]("old", RuntimeError("old"))
    assert not d._search_btn.enabled and "Scanning" in d._status.label
    d._query = ""
    d._on_query_cleared()
    assert d._search_btn.enabled
    d.tasks[1]["on_success"]("late", [])
    d.deliver()
    assert not d._announced


def test_disposal_after_posting_suppresses_all_three_callbacks() -> None:
    for category in (_M3U_GENRES, "TuneIn", "website"):
        d = _queued_dialog()
        if category == "website":
            d._on_search(None)
        else:
            d._show_category(category)
        prior = d._status.label
        d.tasks[0]["on_success"]("closed", [])
        d._surface = SimpleNamespace(IsBeingDeleted=lambda: True)
        d.deliver()
        assert d._status.label == prior and not d._announced


def test_newer_scan_keeps_its_own_rows_when_earlier_scan_fails() -> None:
    from quill.core.radio.models import RadioStation

    d = _queued_dialog()
    d._on_search(None)
    d._query = "https://other.example/radio"
    d._on_search(None)
    d.tasks[1]["on_success"]("new", [RadioStation("Current", "https://other.example/audio")])
    d.deliver()
    assert d._search_query == d._query and d._search_btn.enabled
    assert [s.name for s in d._search_results] == ["Current"]
    status = d._status.label
    d.tasks[0]["on_failure"]("old", RuntimeError("late"))
    d.deliver()
    assert d._status.label == status and len(d._announced) == 1


def test_switch_to_favorites_during_scan_leaves_go_usable() -> None:
    d = _queued_dialog()
    d._on_search(None)
    d._show_category("Favorites")
    d.tasks[0]["on_success"]("late", [])
    d.deliver()
    assert d._search_btn.enabled and not d._announced
    assert "favorite" in d._filled[-1][1].lower()


def test_tunein_interrupted_folder_can_be_reopened(monkeypatch):
    from http.client import IncompleteRead
    from unittest.mock import MagicMock

    from quill.core.radio import tunein

    d = _queued_dialog()
    d._show_category("TuneIn")
    d.tasks[0]["on_success"](
        "root", [tunein.TuneInResult(guide_id="music", title="Music", is_station=False)]
    )
    d.deliver()
    tree = d._tunein_tree
    node = tree.children[d._tunein_root][0][0]
    event = SimpleNamespace(GetItem=lambda: node)
    opened = MagicMock()
    reply = opened.return_value.__enter__.return_value
    reply.read.side_effect = IncompleteRead(b"partial")
    monkeypatch.setattr(tunein, "no_downgrade_urlopen", opened)
    d._task_manager.submit = lambda name, work, **kw: kw["on_success"](name, work())
    d._on_tunein_expanding(event)
    d.deliver()
    assert not tree.GetItemData(node)["loaded"]
    assert "reopen" in d._status.label.lower()
    assert d._announced[-1] == d._status.label
    reply.read.side_effect = None
    reply.read.return_value = b'{"body":[{"type":"audio","guide_id":"s42","text":"Music Live"}]}'
    d._on_tunein_expanding(event)
    d.deliver()
    assert tree.GetItemData(node)["loaded"]
    assert tree.children[node][0][1] == "Music Live"
    assert opened.call_count == 2


def test_tunein_failed_root_differs_from_an_empty_result_and_stale_error():
    d = _queued_dialog()
    d._show_category("TuneIn")
    d.tasks[0]["on_success"]("root", None)
    d.deliver()
    assert "Could not load TuneIn" in d._status.label
    assert d._announced[-1] == d._status.label
    d._show_category("TuneIn")
    d.tasks[-1]["on_success"]("new", [])
    d.deliver()
    assert d._status.label == "Nothing to browse here."
    d._show_category("TuneIn")
    d.tasks[-1]["on_success"]("late", None)
    d._show_category("Favorites")
    messages = list(d._announced)
    d.deliver()
    assert d._announced == messages
