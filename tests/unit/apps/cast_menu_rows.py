"""QUILL Cast's real frame, and every row of its menus as plain text.

Shared by the gates that read Cast's menus as a listener would meet them: the
real ``PodcastsAppFrame``, with everything that would reach outside the process
patched out, its real menu bar, and its real context menus caught at the moment
they would pop up.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

#: How a separator is written in a row list.
SEPARATOR = "---"


class _SilentEngine:
    """Stands in for the announcement engine, which probes the live reader."""

    def __init__(self, *_a: Any, **_k: Any) -> None:
        pass

    def __getattr__(self, _name: str) -> Any:
        return lambda *_a, **_k: None


@contextmanager
def real_cast_frame(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Cast's real frame on the test data folder, closed again afterwards."""
    import wx

    from tests.unit.apps.conftest import _close_cast_frame

    app = wx.GetApp() or shared_wx_app()  # held: an unreferenced App is collected
    from quill.apps.podcasts import PodcastsAppFrame

    for name in (
        "_check_at_launch",
        "_start_folder_watching",
        "_maybe_resume_last_episode",
        "_maybe_check_updates_on_startup",
        "_cast_launch_notices",
        "_reload_global_hotkeys",
        "_say_launch_digest",
        "_register_media_keys",
        "_ensure_tray_icon",
        "_announce",
    ):
        monkeypatch.setattr(PodcastsAppFrame, name, lambda self, *a, **kw: None)
    monkeypatch.setattr(PodcastsAppFrame, "_register_tray_hotkey", lambda self, _chord: True)
    monkeypatch.setattr("quill.ui.app_shell.AnnouncementEngine", _SilentEngine)
    monkeypatch.setattr("quill.ui.app_shell.init_app_sound", lambda *_a, **_k: None)
    monkeypatch.setattr("quill.ui.app_sounds.apply", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "quill.platform.windows.launch_heal.heal_in_background", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.podcasts.first_run_dialog.maybe_run_first_run", lambda h: False)
    monkeypatch.setattr("quill.ui.podcasts.interface_profiles.offer_once", lambda _host: None)
    monkeypatch.setattr("quill.ui.sync_places_command.sync_at_launch", lambda h: False)
    monkeypatch.setattr(
        "quill.ui.data_folder_dialog.surface_data_folder_startup", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.updates.started.confirm_for_shell", lambda *_a, **_k: None)

    previous_loop = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    frame = PodcastsAppFrame()
    try:
        yield frame
    finally:
        assert app is not None
        from quill.ui.dialog_contract import set_transition_announcement_policy

        set_transition_announcement_policy(None)
        try:
            _close_cast_frame(frame, loop=loop)
        finally:
            wx.EventLoop.SetActive(previous_loop)


def menu_rows(menu: Any, path: str = "") -> list[str]:
    """*menu*'s rows in order, submenus opened out, separators included."""
    rows: list[str] = []
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            rows.append(f"{path}{SEPARATOR}")
            continue
        text = item.GetItemLabel()
        dimmed = "" if item.IsEnabled() else " [dimmed]"
        rows.append(f"{path}{text}{dimmed}")
        sub = item.GetSubMenu()
        if sub is not None:
            plain = text.split("\t")[0].replace("&", "")
            rows += menu_rows(sub, f"{path}{plain} > ")
    return rows


def bar_rows(bar: Any) -> list[str]:
    """Every row of the whole menu bar, each menu's own title first."""
    rows: list[str] = []
    for index in range(bar.GetMenuCount()):
        title = bar.GetMenuLabel(index)
        rows.append(title)
        rows += menu_rows(bar.GetMenu(index), f"{title.replace('&', '')} > ")
    return rows


def every_menu(menu: Any) -> list[Any]:
    """*menu* and each submenu under it."""
    found = [menu]
    for item in menu.GetMenuItems():
        if item.GetSubMenu() is not None:
            found += every_menu(item.GetSubMenu())
    return found


#: The podcast and the folder the context menus are opened on.
SHOW_ID = "menus-show"
FOLDER_ID = "menus-folder"

#: Every place whose own menu is read.
PLACE_IDS = (
    "inbox",
    "new_episodes",
    "continue_listening",
    "favorites",
    "playlists",
    "personal_audio",
    "queue",
    "recently_expired",
    "downloads",
    "notifications",
    "podcasts",
)


def add_library(frame: Any, folder: Any) -> None:
    """One podcast in a folder: a plain episode, and one downloaded, queued and
    with a published transcript, so the rows that come with a state are there."""
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.queue import add_to_queue

    library = frame._podcast_library
    audio = folder / "kept.mp3"
    audio.write_bytes(b"x")
    library.folders.append(_folder())
    library.shows.append(
        PodcastShow(
            id=SHOW_ID,
            title="Menus",
            feed_url="https://example.invalid/feed.xml",
            folder_id=FOLDER_ID,
            route_to_inbox=True,
            episodes=[
                PodcastEpisode(
                    guid="plain",
                    title="Plain",
                    audio_url="https://example.invalid/plain.mp3",
                    description="Notes.",
                ),
                PodcastEpisode(
                    guid="kept",
                    title="Kept",
                    audio_url="https://example.invalid/kept.mp3",
                    description="Notes.",
                    downloaded_path=str(audio),
                    transcript_url="https://example.invalid/kept.vtt",
                ),
            ],
        )
    )
    add_to_queue(library, SHOW_ID, "kept")


def _folder() -> Any:
    from quill.core.podcasts.subscriptions import PodcastFolder

    return PodcastFolder(id=FOLDER_ID, name="Menus Folder")


def _caught(control: Any, build: Any) -> list[str]:
    """The rows of the menu *build* pops up on *control*, without showing it."""
    caught: list[str] = []
    control.PopupMenu = lambda menu, *_a: caught.extend(menu_rows(menu)) or True
    try:
        build()
    finally:
        del control.PopupMenu
    return caught


def context_rows_of(frame: Any) -> dict[str, list[str]]:
    """Every context menu's rows: episodes, podcasts, the tree and the places."""
    from quill.ui.podcasts import context_menus

    library = frame._podcast_library
    show = library.find_show(SHOW_ID)
    found: dict[str, list[str]] = {}
    patched = ("_selected_episode", "_selected_tree_data", "_selected_show", "_current_place")
    saved = {name: frame.__dict__[name] for name in patched if name in frame.__dict__}
    listed = frame._content.control
    try:
        for guid in ("plain", "kept"):
            pair = (show, show.find_episode(guid))
            frame._selected_episode = lambda pair=pair: pair
            frame._selected_tree_data = lambda guid=guid: ("episode", f"{SHOW_ID}\x00{guid}")
            for place in ("new_episodes", "queue"):
                frame._current_place = place
                for count in (1, 2):
                    frame._episodes.GetSelectedItemCount = lambda count=count: count
                    frame._episodes.GetItemCount = lambda: 3
                    try:
                        found[f"{guid} episode, {place}, {count} selected"] = _caught(
                            listed, lambda: context_menus.episode_row_menu(frame)
                        )
                    finally:
                        del frame._episodes.GetSelectedItemCount
                        del frame._episodes.GetItemCount
            found[f"{guid} episode, tree"] = _caught(
                frame._shows_tree, lambda: frame._on_library_context_menu(None)
            )
        frame._selected_show = lambda: show
        found["podcast, list"] = _caught(listed, lambda: context_menus.podcast_row_menu(frame))
        for kind, key in (("show", SHOW_ID), ("folder", FOLDER_ID), ("action", "add")):
            frame._selected_tree_data = lambda kind=kind, key=key: (kind, key)
            found[f"{kind}, tree"] = _caught(
                frame._shows_tree, lambda: frame._on_library_context_menu(None)
            )
        for place in PLACE_IDS:
            found[f"{place}, place"] = _caught(
                frame._places.box, lambda place=place: context_menus.place_menu(frame, place)
            )
    finally:
        for name in patched:
            frame.__dict__.pop(name, None)
        frame.__dict__.update(saved)
    return found
