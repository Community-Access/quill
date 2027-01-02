"""What each kind of library-tree row offers on its context menu.

The entries builder was split from the wx popup (podcasts_library_actions)
exactly so this is answerable without a frame: an episode row used to fall
into the anything-else branch and offer only "Open Manager..." -- no way to
download the one episode under the cursor (reported 2026-08-17).
"""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace

import pytest

from tests.wx_session import shared_wx_app

pytest.importorskip("wx")

from quill.apps.podcasts_library_actions import CastLibraryActionsMixin
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary


class _Host(CastLibraryActionsMixin):
    """The mixin with just the state the entries builder reads."""

    def __init__(
        self,
        library: PodcastLibrary,
        selected: tuple[str, str] | None,
        *,
        safe_mode: bool = False,
    ) -> None:
        self._podcast_library = library
        self._selected = selected
        self._safe_mode = safe_mode
        self.opened: list[str] = []
        self.said: list[str] = []
        self.refresh_requests: list[str] = []
        self.changed = 0
        self.frame = SimpleNamespace()
        self._podcast_download_queue = None
        stopped = SimpleNamespace(name="STOPPED")
        self._podcast_controller = SimpleNamespace(
            state=SimpleNamespace(state=stopped, show_id=None, episode_guid=None)
        )

    def _selected_tree_data(self):
        return self._selected

    def _selected_episode(self):
        if self._selected is None or self._selected[0] != "episode":
            return None
        show_id, _, guid = self._selected[1].partition("\x00")
        show = self._podcast_library.find_show(show_id)
        episode = show.find_episode(guid) if show is not None else None
        return None if show is None or episode is None else (show, episode)

    def _selected_show(self):
        if self._selected is None or self._selected[0] != "show":
            return None
        return self._podcast_library.find_show(self._selected[1])

    def refresh_podcast_feed(self, show_id: str) -> None:
        self.refresh_requests.append(show_id)

    def _on_refresh_feed(self, show: PodcastShow) -> None:
        self._announce(f"Checking {show.title}...")
        self.refresh_podcast_feed(show.id)

    def _keep_menu_ids(self, *_ids: object) -> None:
        pass

    # -- the Manager-shaped names folder_commands reads (CastEpisodeListMixin) --

    @property
    def _library(self) -> PodcastLibrary:
        return self._podcast_library

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _on_library_changed(self) -> None:
        self.changed += 1

    def refresh_tree(self) -> None:
        pass

    def _podcast_open_add_dialog(self, land: str = "") -> None:
        self.opened.append(f"add:{land}" if land else "add")

    def _podcast_open_import_opml(self) -> None:
        self.opened.append("import")


def _library() -> PodcastLibrary:
    library = PodcastLibrary()
    show = PodcastShow(
        id="s1",
        title="Show",
        is_local=True,
        episodes=[PodcastEpisode(guid="e1", title="Pilot", audio_url="https://x/1.mp3")],
    )
    library.add_show(show)
    return library


def _feed_library() -> PodcastLibrary:
    library = _library()
    show = library.find_show("s1")
    show.is_local = False
    show.feed_url = "https://example.com/feed.xml"
    return library


def _labels(host: _Host) -> list[str]:
    return [label for label, _handler in host._library_context_entries()]


def test_an_episode_row_offers_play_and_download() -> None:
    labels = _labels(_Host(_library(), ("episode", "s1\x00e1")))
    assert "&Play Episode" in labels
    assert "&Download Episode" in labels


def test_a_show_row_offers_custom_order_moves() -> None:
    from quill.ui.podcasts.arrange import COMMANDS

    labels = _labels(_Host(_library(), ("show", "s1")))
    assert all("Custom Order" not in label for label in labels)
    assert ("up", "Move &Up", "Alt+Up") in COMMANDS
    assert ("down", "Move &Down", "Alt+Down") in COMMANDS


def test_a_feed_backed_show_row_puts_refresh_feed_first() -> None:
    host = _Host(_feed_library(), ("show", "s1"))
    entries = host._library_context_entries()
    labels = [label for label, _handler in entries]

    assert labels[0] == "Refres&h Feed\tF5"
    keys = [label.split("&", 1)[1][0].lower() for label in labels if "&" in label]
    assert len(keys) == len(set(keys)), labels

    dict(entries)["Refres&h Feed\tF5"]()

    assert host.said[-1] == "Checking Show..."
    assert host.refresh_requests == ["s1"]


def test_refresh_feed_is_not_offered_for_local_shows_or_in_safe_mode() -> None:
    local = _Host(_library(), ("show", "s1"))
    safe = _Host(_feed_library(), ("show", "s1"), safe_mode=True)

    assert not any(label.startswith("Refres&h Feed") for label in _labels(local))
    assert not any(label.startswith("Refres&h Feed") for label in _labels(safe))


def test_refresh_feed_is_an_everyday_row_in_the_real_popup_menu() -> None:
    import wx

    from quill.core.podcasts.quick_actions import QuickActionOrders

    app = wx.GetApp() or shared_wx_app()
    assert app is not None
    host = _Host(_feed_library(), ("show", "s1"))
    popup_labels: list[str] = []

    def capture_menu(menu: wx.Menu) -> None:
        popup_labels.extend(item.GetItemLabelText() for item in menu.GetMenuItems())

    host._shows_tree = SimpleNamespace(PopupMenu=capture_menu)
    host._library_find_active = lambda: False
    host._wx = wx
    host._quick_actions = QuickActionOrders()

    host._on_library_context_menu(None)

    everyday = popup_labels[: popup_labels.index("More Actions")]
    assert everyday.count("Refresh Feed") == 1, everyday
    assert everyday[-2].startswith("Unfollow"), everyday


class _TreeNode:
    def __init__(
        self,
        data: tuple[str, str] | None,
        *,
        expanded: bool = False,
        children: list[_TreeNode] | None = None,
        valid: bool = True,
    ) -> None:
        self.data = data
        self.expanded = expanded
        self.children = children or []
        self.valid = valid

    def IsOk(self) -> bool:
        return self.valid


class _VisibleTree:
    def __init__(self, children: list[_TreeNode]) -> None:
        self.root = _TreeNode(None, expanded=True, children=children)
        self.invalid = _TreeNode(None, valid=False)

    def GetRootItem(self) -> _TreeNode:
        return self.root

    def GetFirstChild(self, parent: _TreeNode) -> tuple[_TreeNode, int]:
        if not parent.children:
            return self.invalid, 0
        return parent.children[0], 1

    def GetNextChild(self, parent: _TreeNode, cookie: int) -> tuple[_TreeNode, int]:
        if cookie >= len(parent.children):
            return self.invalid, cookie
        return parent.children[cookie], cookie + 1

    def GetItemData(self, item: _TreeNode) -> tuple[str, str] | None:
        return item.data

    def IsExpanded(self, item: _TreeNode) -> bool:
        return item.expanded


def test_unfollow_selects_the_next_visible_show_and_undo_restores_the_removed_show(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import quill.ui.podcasts.show_actions as show_actions

    library = _feed_library()
    second = PodcastShow(id="s2", title="Second")
    library.add_show(second)
    host = _Host(library, ("show", "s1"))
    hidden_folder = _TreeNode(
        ("folder", "closed"),
        expanded=False,
        children=[_TreeNode(("show", "hidden"))],
    )
    host._shows_tree = _VisibleTree([
        _TreeNode(("show", "s1")),
        hidden_folder,
        _TreeNode(("show", "s2")),
    ])
    saved_calls: list[tuple[tuple[str, str] | None, bool]] = []

    def save_podcast_library(
        *, keep_key: tuple[str, str] | None = None, refresh_now: bool = False
    ) -> None:
        saved_calls.append((keep_key, refresh_now))

    host._save_podcast_library = save_podcast_library

    def unsubscribe(
        _parent: object,
        current_library: PodcastLibrary,
        show: PodcastShow,
        *,
        announce: Callable[[str], None],
        on_change: Callable[[], None],
        download_queue: object | None = None,
    ) -> bool:
        assert download_queue is host._podcast_download_queue
        current_library.remove_show(show.id)
        on_change()
        current_library.shows.insert(0, show)
        on_change()
        return True

    monkeypatch.setattr(show_actions, "unsubscribe_show_prompt", unsubscribe)

    host._on_library_remove()

    assert saved_calls == [(("show", "s2"), True), (("show", "s1"), True)]


def test_no_row_offers_open_manager_or_the_view_renames() -> None:
    """Open Manager only led back to the Podcasts place the tree is in, and
    Rename / Reset Name applied to pinned-view rows the tree no longer has."""
    library = _library()
    folder = library.add_folder("News")
    rows = [
        ("show", "s1"),
        ("episode", "s1\x00e1"),
        ("folder", folder.id),
        ("group", ""),
        ("view", "inbox"),
    ]
    for selected in rows:
        labels = _labels(_Host(library, selected))
        assert "Open &Manager..." not in labels, selected
        assert "Reset &Name" not in labels, selected
        assert "&Rename...\tF2" not in labels, selected


def test_a_folder_row_offers_the_folder_verbs_the_guide_teaches() -> None:
    library = _library()
    folder = library.add_folder("News")
    labels = _labels(_Host(library, ("folder", folder.id)))
    assert labels[:3] == [
        "&Play All Unplayed",
        "Add All to &Queue",
        "&Export This Folder as OPML...",
    ]
    assert "Move &Up" not in labels and "Move &Down" not in labels  # grouped under Arrange
    assert "Folder &Settings..." not in labels, "QUILL's Manager only"
    # GATE-14 inside one popup: every access key is claimed once.
    keys = [label.split("&", 1)[1][0].lower() for label in labels if "&" in label]
    assert len(keys) == len(set(keys)), labels


def test_the_folder_verbs_act_on_the_folder() -> None:
    library = _library()
    news = library.add_folder("News")
    library.add_folder("Sport")
    library.find_show("s1").folder_id = news.id
    host = _Host(library, ("folder", news.id))
    entries = dict(host._library_context_entries())

    entries["Add All to &Queue"]()
    assert [item.episode_guid for item in library.queue] == ["e1"]
    assert host.said[-1] == "Added 1 episode to the queue."

    from quill.core.podcasts.library_view import library_nodes
    from quill.ui.podcasts.arrange import run
    from quill.ui.podcasts.library_tree_updates import _shape

    def refresh(**kwargs):
        assert kwargs == {"keep_key": ("folder", news.id), "refresh_now": True}
        host._on_library_changed()
        host._cast_tree_shape = _shape(library_nodes(library, library.shows))

    host._library_find_active = host._content_is_list = lambda: False
    host._shows_tree = SimpleNamespace(
        GetSelection=lambda: news.id,
        GetItemParent=lambda _row: SimpleNamespace(IsOk=lambda: False),
        SetFocus=lambda: None,
    )
    host._cast_tree_shape = _shape(library_nodes(library, library.shows))
    host._refresh_sort_mode_menu = lambda: None
    host._save_podcast_library = refresh
    run(host, "down", "tree")
    assert host.said[-1] == "News, 2 of 2."
    run(host, "up", "tree")
    assert host.said[-1] == "News, 1 of 2."
    assert host.changed == 3


def test_a_folder_row_advertises_f2_on_rename() -> None:
    library = _library()
    folder = library.add_folder("News")
    labels = _labels(_Host(library, ("folder", folder.id)))
    assert "Rena&me Folder...\tF2" in labels


@pytest.mark.parametrize(
    ("row", "first", "opens"),
    [
        ("add", "Add a Podcast by &URL...", "add:address"),
        ("import", "&Import Podcasts from OPML...", "import"),
        ("search", "&Find a Podcast...", "add"),
    ],
)
def test_an_empty_library_row_menu_leads_with_that_rows_own_action(row, first, opens) -> None:
    """Each filler row's menu starts with what Enter on it does, and the address
    row lands in the address field rather than the search box."""
    host = _Host(PodcastLibrary(), ("action", row))
    entries = host._library_context_entries()

    labels = [label for label, _ in entries]
    assert labels[0] == first
    assert sorted(labels) == sorted([
        "Add a Podcast by &URL...",
        "&Import Podcasts from OPML...",
        "&Find a Podcast...",
    ])
    entries[0][1]()
    assert host.opened == [opens]


def test_a_downloaded_episode_offers_file_verbs_not_download(tmp_path) -> None:
    """A saved episode is a file: Play/Pause, its own Stop, and Remove Download.

    Offering "Download Episode" on a file already on disk is an offer to do
    nothing, and until this there was no way to take one episode back off the
    disk -- only Remove All Downloads, which empties the whole show.
    """
    library = _library()
    episode = library.find_show("s1").find_episode("e1")
    saved = tmp_path / "Pilot.mp3"
    saved.write_bytes(b"audio")
    episode.downloaded_path = str(saved)

    labels = _labels(_Host(library, ("episode", "s1\x00e1")))

    assert "&Play Episode" in labels
    assert "&Stop" in labels
    assert "Remo&ve Download" in labels
    assert "&Download Episode" not in labels


def test_a_recorded_download_whose_file_is_gone_is_downloadable_again(tmp_path) -> None:
    # Deleted in Explorer: the disk decides, not the record, or the menu would
    # offer to remove a file that is not there and refuse to fetch it again.
    library = _library()
    episode = library.find_show("s1").find_episode("e1")
    episode.downloaded_path = str(tmp_path / "never-written.mp3")

    labels = _labels(_Host(library, ("episode", "s1\x00e1")))

    assert "&Download Episode" in labels
    assert "Remo&ve Download" not in labels


# -- the rows whose Enter used to do nothing, and whose menu said nothing ------ #


class _PlacesHost(_Host):
    """The host with the place-opening verbs Enter and the row menu reach."""

    def __init__(self, library: PodcastLibrary, selected: tuple[str, str] | None) -> None:
        super().__init__(library, selected)
        self.places: list[str] = []
        self.opened_shows: list[str] = []
        self.find_focused = 0

    def show_place(self, place_id: str, **_kwargs: object) -> bool:
        self.places.append(place_id)
        return True

    def _open_show_in_place(self, show: PodcastShow) -> None:
        self.opened_shows.append(show.id)

    def _focus_library_find_box(self) -> None:
        self.find_focused += 1


class _TreeEvent:
    def __init__(self) -> None:
        self.skipped = False

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx's name
        self.skipped = skip


def _press_enter(host: _Host) -> _TreeEvent:
    from quill.apps.podcasts import PodcastsAppFrame

    event = _TreeEvent()
    PodcastsAppFrame._on_library_activated(host, event)
    return event


def _access_keys_are_unique(labels: list[str]) -> None:
    keys = [label.split("&", 1)[1][0].lower() for label in labels if "&" in label]
    assert len(keys) == len(set(keys)), labels


def test_enter_on_a_view_more_row_opens_that_views_episode_list() -> None:
    from quill.ui.podcasts.library_tree import MORE_IN_VIEW

    host = _PlacesHost(_library(), ("more", MORE_IN_VIEW + "new_episodes"))
    event = _press_enter(host)
    assert host.places == ["new_episodes"] and not event.skipped

    labels = _labels(host)
    assert labels == ["&Open the Episode List", "&Add Podcast..."]
    _access_keys_are_unique(labels)
    dict(host._library_context_entries())["&Open the Episode List"]()
    assert host.places == ["new_episodes", "new_episodes"]


def test_enter_on_a_find_more_row_goes_back_to_the_find_box() -> None:
    from quill.ui.podcasts.library_tree import MORE_IN_FIND

    host = _PlacesHost(_library(), ("more", MORE_IN_FIND))
    _press_enter(host)
    assert host.find_focused == 1
    assert _labels(host)[0] == "&Type More of the Name"


def test_enter_on_a_podcasts_older_episodes_row_opens_that_podcast() -> None:
    host = _PlacesHost(_library(), ("more", "s1"))
    _press_enter(host)
    assert host.opened_shows == ["s1"]
    assert _labels(host)[0] == "&Open the Episode List"


def test_a_view_row_leads_with_open_and_enter_opens_it() -> None:
    host = _PlacesHost(_library(), ("view", "inbox"))
    event = _press_enter(host)
    assert host.places == ["inbox"] and not event.skipped
    labels = _labels(host)
    assert labels == ["&Open", "&Add Podcast..."]
    _access_keys_are_unique(labels)


def test_a_placeholder_row_leads_with_load_episodes(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.podcasts import library_tree

    reloaded: list[object] = []
    monkeypatch.setattr(library_tree, "reload_placeholder", reloaded.append)
    for kind in ("placeholder", library_tree.PLACEHOLDER_VIEW):
        host = _PlacesHost(_library(), (kind, "s1"))
        host._shows_tree = object()
        labels = _labels(host)
        assert labels == ["&Load Episodes", "&Add Podcast..."]
        _press_enter(host)
        assert reloaded[-1] is host._shows_tree


def test_the_import_action_row_leads_with_import_as_enter_does() -> None:
    host = _PlacesHost(PodcastLibrary(), ("action", "import"))
    assert _labels(host)[0] == "&Import Podcasts from OPML..."
    _press_enter(host)
    assert host.opened == ["import"]


def test_a_folder_row_is_still_left_to_the_tree_on_enter() -> None:
    library = _library()
    folder = library.add_folder("News")
    event = _press_enter(_PlacesHost(library, ("folder", folder.id)))
    assert event.skipped
