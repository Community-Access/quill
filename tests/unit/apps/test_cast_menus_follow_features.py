"""Switching a feature off shortens every Cast menu; switching it on puts it back.

Built from the real frame: its real menu bar and its real context menus, for
everything on, for each single feature off, and for each profile. What each
feature takes away is written here as a table of rows, apart from the code that
takes them, and the menus must match it exactly -- so a row that outlives its
feature fails, and so does a row that goes with somebody else's.
"""

from __future__ import annotations

import collections
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import cast_features
from tests.unit.apps import cast_menu_rows as cast_rows

pytest.importorskip("wx")

_SHIPPED = Path(__file__).parent / "fixtures" / "cast_everything_menus.json"

#: Menu bar rows, as "Menu > Row" (or a whole menu), and the areas each needs.
#: A parent's area takes its submenu with it.
_BAR: dict[str, tuple[str, ...]] = {
    "directory": (
        "Podcasts > Add Podcast...",
        "Podcasts > Browse Podcasts...",
        "Podcasts > Open Episode Link...",
        "Podcasts > Add From > Add an Audiobook Collection...",
        "Podcasts > Add From > Follow Podcast Collection...",
    ),
    "backups": (
        "Podcasts > Backup and Transfer > Import OPML...",
        "Podcasts > Backup and Transfer > Export OPML...",
        "Podcasts > Backup and Transfer > Back Up My Podcasts...",
        "Podcasts > Backup and Transfer > Restore from a Backup...",
        "Podcasts > Backup and Transfer > Back Up Family Settings...",
        "Podcasts > Backup and Transfer > Restore Family Settings...",
        "Podcasts > Backup and Transfer > Export My Setup...",
        "Podcasts > Backup and Transfer > Import My Setup...",
    ),
    "folders": (
        "Folder > New Folder...",
        "Folder > Move to Folder...",
        "Folder > Copy to Folder...",
        "Folder > Rearrange Library and Inbox...",
        "View > Sort Podcasts > Custom Order",
    ),
    "personal_audio": ("Podcasts > Add From > Add Personal Audio...", "Go > Personal Audio"),
    "acb_media": ("Podcasts > Add From > Follow ACB Media Podcasts",),
    "credentials": ("Podcasts > Feed Tools > Podcast Index Credentials...",),
    "feed_check": (
        "Podcasts > Feed Tools > Feed Check...",
        "Podcasts > Feed Tools > Review Feed Repairs...",
    ),
    "customizing": (
        "Tools > Quick Actions...",
        "View > Layout > Choose Columns...",
        "Tools > Edit My Commands...",
    ),
    "export_data": (
        "Podcasts > Backup and Transfer > Export My Data...",
        "Podcasts > Backup and Transfer > Clear All Podcast Data from This Computer...",
        "Edit > Export Listening Queue...",
        "Edit > Export Listening Notes...",
    ),
    "spotify": (
        "Podcasts > Add From > Connect to Spotify...",
        "Podcasts > Add From > Browse Spotify Podcasts...",
    ),
    "tray": ("Podcasts > Send to Tray",),
    "downloads": (
        "Edit > Copy Files",
        "Edit > Copy All Files",
        "Edit > Copy Files to a Drive or Folder...",
        "Go > Downloads",
        "Tools > Downloads > Pause All Downloads",
        "Tools > Downloads > Resume All Downloads",
        "Tools > Downloads > Download Queue Order...",
    ),
    "retention": ("Tools > Downloads > Free Up Space", "Tools > Downloads > Run Housekeeping Now"),
    "find": ("Go > Find",),
    "inbox": (
        "Go > Inbox",
        "Folder > Inbox Folder Mode",
        "Folder > Inbox Folder...",
    ),
    "recently_played": ("Go > Continue Listening",),
    "playlists": ("Go > Playlists",),
    "queue": (
        "Go > Play Queue",
        "Go > Recently Expired",
        "Folder > Add All to Queue",
        "Playback > Play Queue Run",
        "Edit > Export Listening Queue...",
    ),
    "notifications": ("Go > Notifications", "Help > Messages and Progress > Notifications..."),
    "caught_up": ("View > Hide Caught-Up Podcasts",),
    "lineups": ("Go > Lineups...",),
    "status_bar": ("View > Show Status Bar",),
    "transcripts": (
        "Episode > Chapter List...",
        "Episode > Play Checked Chapters...",
        "Episode > Clips > Make Clip...",
        "Episode > Clips > Clips...",
        "Playback > Next Chapter",
        "Playback > Previous Chapter",
        "Transcript",
    ),
    "notes": (
        "Edit > Export Listening Notes...",
        "Episode > Bookmarks > Bookmark This Moment",
        "Episode > Bookmarks > Bookmark with a Note...",
        "Episode > Bookmarks > Bookmarks in This Episode...",
        "Episode > Add Episode Note...",
        "Episode > About This Episode...",
    ),
    "now_playing": ("Episode > Now Playing...",),
    "keep_episode": ("Episode > Keep This Episode",),
    "share": (
        "Episode > Share and Send > Post This Episode to WordPress...",
        "Episode > Share and Send > Post What's Playing to Mastodon...",
        "Episode > Share and Send > Process with Auphonic in Quill Converter...",
    ),
    "scribe": (
        "Episode > Share and Send > Convert Linked Document with Scribe for Documents...",
        "Tools > Scribe for Documents",
    ),
    "skipping": (
        "Playback > Skip Forward",
        "Playback > Skip Back",
        "Playback > Skip Silence",
    ),
    "speed": ("Playback > Speed",),
    "sleep_timer": ("Playback > Sleep",),
    "sound": (
        "Playback > Sound > Sound Enhancements...",
        "Playback > Sound > Audio Output Mode",
        "Playback > Sound > Audio Output Device...",
    ),
    "watched_folders": ("Tools > Watched Folders...",),
    "sync": ("Tools > Carry My Place Between Machines...",),
    "statistics": ("Tools > Listening Statistics...",),
    "global_hotkeys": ("Tools > Global Hotkeys...",),
    "ai_features": ("AI",),
    "quillins": ("Tools > Quillins", "Tools > Manage Quillins..."),
    "palette": ("Help > Command Palette...", "Help > Go To..."),
    "tutorials": ("Help > Tutorials...",),
}

#: How places look and read: View > Layout on the bar, Arrange on a row's menu.
_LAYOUT = (
    "Place View Details...",
    "Place Columns...",
    "Place Row Speech...",
    "Speak in Column Order",
    "Save Layout...",
    "Switch Layout...",
    "Export Layout...",
    "Import Layout...",
    "What Have I Changed?...",
    "Pin Context Command...",
    "Clear Context Command Pins",
)
_BAR["customizing"] += tuple(f"View > Layout > {row}" for row in _LAYOUT)

#: The Arrange submenu's rows, wherever it appears.
_ARRANGE: dict[str, tuple[str, ...]] = {
    "folders": (
        "Move Up",
        "Move Down",
        "Move to Top",
        "Move to Bottom",
        "Move to Position...",
        "Pick Up",
        "Drop After",
        "Drop Before",
        "Cancel Pick Up",
        "Pin to Top",
    ),
    "customizing": _LAYOUT,
}

#: Context-menu rows, wherever they appear.
_CONTEXT: dict[str, tuple[str, ...]] = {
    "queue": (
        "Play Next",
        "Add to Queue",
        "Add 2 Episodes to Queue",
        "Remove from Play Queue",
        "Move to Top",
        "Move to Bottom",
        "Arrange in the Play Queue Window...",
        "Auto-Queue New Episodes",
        "Queue Expiry...",
        "Add All to Queue",
    ),
    "downloads": (
        "Download Episode",
        "Download 2 Episodes",
        "Download All Episodes",
        "Pause Download",
        "Copy Files",
        "Copy 2 Episode Files",
        "Copy Files to a Drive or Folder...",
        "Copy All Files",
        "Copy File Path",
        "Show in File Explorer",
        "Remove Downloaded Copy",
    ),
    "notes": ("View Show Notes...", "Episode Notes..."),
    "transcripts": (
        "Previous Chapter",
        "Next Chapter",
        "Chapter List...",
        "Transcribe Episode...",
        "Read Transcript...",
        "Save Transcript As...",
        "Open Transcript in Editor",
    ),
    "playlists": ("Add to Playlist...", "Add 2 Episodes to Playlist..."),
    "lineups": ("Add to Lineup...", "Save Lineup...", "Apply Lineup..."),
    "share": (
        "Copy Episode Link",
        "Share This Moment",
        "Save Episode Audio As...",
        "Copy Podcast Link",
    ),
    "filters": (
        "Filter Episodes Like This...",
        "Always Keep This Episode (Ignore the Filter)",
        "Episode Filters...",
        "New Smart Playlist...",
        "Add Starter Playlists",
    ),
    "inbox": ("File to Inbox Folder...", "Stop Routing to Inbox"),
    "keep_episode": ("Refresh Episode Audio...",),
    "feed_timer": ("Change Schedule...",),
    "feed_check": ("Find New Address...",),
    "credentials": ("Feed Credentials...",),
    "retention": ("Episodes to Keep...", "Free Up Space"),
    "speed": ("Playback Speed...",),
    "folders": ("Move to Folder...", "Copy to Folder...", "New Folder..."),
    "directory": ("Add Podcast...",),
    "backups": ("Export This Folder as OPML...",),
    "customizing": ("Choose Columns...",),
}

#: Rows that stay with Downloads off because the menu is for something already
#: downloaded: the files can still be copied out, found and removed.
_ALREADY_HERE = {
    "Copy Files",
    "Copy Files to a Drive or Folder...",
    "Show in File Explorer",
    "Remove Downloaded Copy",
}

#: What the AI menu leaves on Tools when it goes.
_AI_LEAVES = [
    "Tools > AI Accounts and Privacy",
    "Tools > AI Accounts and Privacy > Connect or Sign Out...",
    "Tools > AI Accounts and Privacy > Privacy Agreement...",
]


def _plain(row: str) -> str:
    """A row without its key, its access letter and its dimmed mark."""
    row = row.removesuffix(" [dimmed]").split("\t")[0].replace("&", "")
    return re.sub(r" \((Alt|Ctrl|Escape)[^)]*\)$", "", row)


def _plain_rows(rows: list[str]) -> list[str]:
    return [_plain(row) for row in rows if not row.endswith(cast_rows.SEPARATOR)]


def _gone(scene: str, row: str, off: frozenset[str]) -> bool:
    """Whether the tables say *row* of *scene* goes when *off* is off."""
    parent, arrange, rest = row.rpartition("Arrange > ")
    if arrange:
        return any(
            rest in rows
            for area, rows in _ARRANGE.items()
            # Places are put in order by the Places list, not by Folders.
            if area in off and not (area == "folders" and scene.endswith(", place"))
        )
    if scene == "bar":
        return any(
            row == owned or row.startswith(f"{owned} > ")
            for area in off
            for owned in _BAR.get(area, ())
        )
    if row.rpartition(" > ")[2] in _ALREADY_HERE and scene.startswith(("kept", "podcast", "show")):
        return False
    return any(row.rpartition(" > ")[2] in _CONTEXT.get(area, ()) for area in off)


def _without_empty_menus(everything: list[str], left: list[str]) -> list[str]:
    """*left* without the submenus and menus whose every row has gone."""
    parents = {row.rpartition(" > ")[0] for row in everything}
    while True:
        holding = {row.rpartition(" > ")[0] for row in left}
        kept = [row for row in left if row not in parents or row in holding]
        if kept == left:
            return kept
        left = kept


def _expected(everything: dict[str, list[str]], off: frozenset[str]) -> dict[str, list[str]]:
    expected = {
        scene: [row for row in _plain_rows(rows) if not _gone(scene, row, off)]
        for scene, rows in everything.items()
    }
    expected = {
        scene: _without_empty_menus(_plain_rows(everything[scene]), rows)
        for scene, rows in expected.items()
    }
    if "queue" in off:  # this one is the player's, so it moves up instead of going
        after = ("Playback > Sleep", "Playback > Sound")
        place = min(expected["bar"].index(row) for row in after if row in expected["bar"])
        expected["bar"].insert(place, "Playback > Stop After This Episode")
    if "ai_features" in off:
        end = max(i for i, row in enumerate(expected["bar"]) if row.startswith("Tools"))
        expected["bar"][end + 1 : end + 1] = _AI_LEAVES
    return expected


class _Cast:
    """The frame, its switches, and its menus as rows."""

    def __init__(self, frame: Any) -> None:
        self.frame = frame

    def rows(self, off: frozenset[str] = frozenset(), *, mode: str = "advanced") -> Any:
        disabled = self.frame._cast_app_features().disabled
        disabled.clear()
        disabled.update(off)
        self.frame._podcast_history.menu_mode = mode
        self.frame._build_menu_bar()
        bar = self.frame.frame.GetMenuBar()
        return {"bar": cast_rows.bar_rows(bar), **cast_rows.context_rows_of(self.frame)}


@pytest.fixture
def cast(quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    with cast_rows.real_cast_frame(monkeypatch) as frame:
        cast_rows.add_library(frame, tmp_path)
        yield _Cast(frame)


def _problems(menus: dict[str, list[str]]) -> list[str]:
    """Stray separators, empty submenus and access letters used twice."""
    found = []
    for scene, rows in menus.items():
        groups: dict[str, list[str]] = collections.defaultdict(list)
        for row in rows:
            parent, _, text = row.rpartition(" > ")
            groups[parent].append(text)
        for parent, texts in groups.items():
            if scene == "bar" and not parent:
                continue
            lines = [text == cast_rows.SEPARATOR for text in texts]
            doubled = any(a and b for a, b in zip(lines, lines[1:], strict=False))
            if lines[0] or lines[-1] or doubled:
                found.append(f"{scene} {parent}: a stray separator")
            letters = collections.Counter(
                match.group(1).lower()
                for text in texts
                if (match := re.search(r"&([^&\s])", text.split("\t")[0].replace("&&", "")))
            )
            found += [f"{scene} {parent}: {key!r} twice" for key, n in letters.items() if n > 1]
    return found


def test_everything_on_has_every_row_it_always_had(cast: _Cast) -> None:
    """The rows, letters and keys recorded before the switches reached them all.

    In order and complete; a row added since is allowed, a lost or reworded one
    is not. Recorded again when 2.1.0 grouped the menus; what was on the bar before
    that is checked in test_cast_menu_layout.py. Rows that depend on the computer
    are not in the record.
    """
    shipped = json.loads(_SHIPPED.read_text(encoding="utf-8"))
    now = cast.rows()
    assert set(shipped) == set(now)
    for scene, rows in shipped.items():
        left = iter(now[scene])
        missing = [row for row in rows if row not in left]
        assert missing == [], scene
    assert not [row for rows in now.values() for row in rows if "Pinned" in row]


@pytest.mark.timeout(120)  # every menu, once for each of some forty switches
def test_each_feature_takes_exactly_its_own_rows_and_gives_them_back(cast: _Cast) -> None:
    everything = cast.rows()
    wrong = {}
    for area in sorted(cast_features.area_ids()):
        off = frozenset({area})
        now = cast.rows(off)
        plain = {scene: _plain_rows(rows) for scene, rows in now.items()}
        expected = _expected(everything, off)
        for scene, rows in expected.items():
            if scene == f"{area}, place":
                continue  # the place itself is gone, so nothing opens its menu
            if plain[scene] != rows:
                wrong[area, scene] = sorted(set(plain[scene]) ^ set(rows))
        if problems := _problems(now):
            wrong[area, "shape"] = problems
    assert wrong == {}
    assert cast.rows() == everything


@pytest.mark.parametrize("mode", ["simple", "advanced"])
@pytest.mark.parametrize("profile", cast_features.PROFILES, ids=lambda profile: profile.id)
def test_no_row_of_a_switched_off_feature_survives_a_profile(
    cast: _Cast, profile: Any, mode: str
) -> None:
    everything = cast.rows(mode=mode)
    now = cast.rows(profile.disabled, mode=mode)
    assert {scene: _plain_rows(rows) for scene, rows in now.items()} == _expected(
        everything, profile.disabled
    )
    assert _problems(now) == []
    assert cast.rows(mode=mode) == everything


def test_all_off_keeps_the_way_back_and_what_you_already_have(cast: _Cast) -> None:
    rows = _plain_rows(cast.rows(cast_features.area_ids())["bar"])
    for row in (
        "Podcasts > Preferences...",
        "Podcasts > Exit",
        "Edit > Undo Last Action",
        "View > Customize Features...",
        "View > Interface Profiles...",
        "Episode > Bookmarks > Bookmarks...",
        "Playback > Play/Pause",
        "Playback > Stop",
        "Help > User Guide",
        *_AI_LEAVES,
    ):
        assert row in rows, row


def test_a_row_in_use_outlives_its_switch(cast: _Cast) -> None:
    """Hiding podcasts, custom order, a saved sign-in and a made clip."""
    show = cast.frame._podcast_library.find_show(cast_rows.SHOW_ID)
    cast.frame._podcast_history.hide_caught_up = True
    cast.frame._podcast_library.settings.show_sort_mode = "custom"
    show.feed_username = "me"
    cast.frame._clip_store = SimpleNamespace(clips=["one"])
    try:
        now = cast.rows(frozenset({"caught_up", "folders", "credentials", "transcripts"}))
    finally:
        del cast.frame._clip_store
    bar = _plain_rows(now["bar"])
    assert "View > Hide Caught-Up Podcasts" in bar
    assert "View > Sort Podcasts > Custom Order" in bar
    assert any(row.startswith("Episode > ") and row.endswith("> Clips...") for row in bar)
    feed = "More Actions > Feed > Feed Credentials..."
    assert feed in _plain_rows(now["podcast, list"])
    assert feed in _plain_rows(now["show, tree"])


def test_every_command_has_a_switch_or_is_the_apps_own(cast: _Cast) -> None:
    frame = cast.frame
    ids = [command.id for command in frame.commands.list(frame.features)]
    unknown = [one for one in ids if cast_features.area_for_command(one) is None]
    assert unknown == []
    assert set(cast_features.COMMAND_AREAS.values()) - {""} <= cast_features.area_ids()
    assert "podcasts.pinned_playback" not in ids


def test_the_palette_says_where_a_switched_off_row_went(cast: _Cast) -> None:
    cast.rows(cast_features.area_ids())
    off = "off in Customize Features"
    for command_id in (
        "podcasts.back_up",
        "podcasts.post_playing",
        "podcasts.copy_files",
        "podcasts.new_folder",
        "podcasts.make_clip",
        "podcasts.ai_summary",
        "tools.hosted_ai_choose",
    ):
        assert cast.frame.commands.unavailable_reason(command_id) == off, command_id
    for command_id in ("app.bookmarks", "podcasts.clips", "tools.hosted_ai_sign_in"):
        assert cast.frame.commands.unavailable_reason(command_id) != off, command_id


def test_the_saved_quick_actions_order_survives_a_switch(cast: _Cast) -> None:
    order = cast.frame.podcast_quick_actions().order("episode")
    cast.rows(cast_features.area_ids())
    assert cast.frame.podcast_quick_actions().order("episode") == order


def test_statistics_off_counts_nothing_and_on_counts_again(
    cast: _Cast, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.podcasts import stats
    from quill.ui.podcasts.player_controller import PodcastPlayerState

    frame = cast.frame
    written: list[float] = []
    monkeypatch.setattr("quill.ui.podcasts.record_tasks.submit", lambda _host, _name, work: work())
    monkeypatch.setattr(
        stats, "append_session", lambda _dir, session, **_k: written.append(session.seconds)
    )
    playing = SimpleNamespace(
        state=SimpleNamespace(
            state=PodcastPlayerState.PLAYING, show_id=cast_rows.SHOW_ID, episode_guid="plain"
        ),
        rate=1.0,
    )
    disabled = frame._cast_app_features().disabled
    real = frame._podcast_controller
    frame._podcast_controller = playing
    try:
        for off in (False, True, False):
            disabled.clear()
            disabled.update({"statistics"} if off else ())
            for _second in range(3):
                frame._podcast_second_tick()
            frame._podcast_flush_stats()
    finally:
        frame._podcast_controller = real
    assert written == [3.0, 3.0]
