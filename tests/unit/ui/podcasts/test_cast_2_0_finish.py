"""QUILL Cast 2.0's last items: hiding, Copy Files, Start from the Beginning,
refreshing after an import, and the context-menu rows every menu shares.

Each test drives the handler a menu row, a key or Preferences calls, through
a host carrying only the names that handler touches -- the same contract the
one window and the Podcast Manager both honour.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastShow, QueueItem
from quill.core.podcasts.sorting import unheard_count
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import (
    context_rows,
    copy_files,
    hide_episode,
    manager_menus,
    new_feed_check,
    start_over,
)


def _episode(guid: str, **fields: Any) -> PodcastEpisode:
    return PodcastEpisode(
        guid=guid, title=guid.title(), audio_url=f"https://example.test/{guid}.mp3", **fields
    )


class _Downloads:
    def __init__(self, status: str = "") -> None:
        self.status = status
        self.cancelled: list[str] = []

    def get(self, item_id: str) -> Any:
        return SimpleNamespace(status=self.status) if self.status and item_id else None

    def cancel_item(self, item_id: str) -> bool:
        self.cancelled.append(item_id)
        return True


class _Host:
    """The Manager-shaped names the shared verbs use."""

    def __init__(self, show: PodcastShow, downloads: _Downloads | None = None) -> None:
        self._library = PodcastLibrary()
        self._library.add_show(show)
        self._current_show = show
        self._download_queue = downloads or _Downloads()
        self._safe_mode = False
        self.said: list[str] = []
        self.saved = 0
        self.selected: tuple[PodcastShow, PodcastEpisode] | None = None

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _on_library_changed(self) -> None:
        self.saved += 1

    def _fill_episodes(self, _show: object) -> None:
        pass

    def _selected_episode(self) -> tuple[PodcastShow, PodcastEpisode] | None:
        return self.selected

    def _download_item_id(self, episode: PodcastEpisode) -> str:
        return episode.guid


def _show(*episodes: PodcastEpisode) -> PodcastShow:
    return PodcastShow(
        id="s1", title="A Show", feed_url="https://example.test/feed.xml", episodes=list(episodes)
    )


# -- Hide Episode: counts, the queue, the downloads, Ctrl+Z ---------------------------


def test_a_hidden_episode_stops_counting_as_unplayed() -> None:
    show = _show(_episode("a"), _episode("b"))
    assert unheard_count(show) == 2
    host = _Host(show)
    hide_episode.hide(host, show, show.episodes[0])
    assert unheard_count(show) == 1
    assert not show.episodes[0].played  # its own state is untouched


def test_hiding_takes_it_out_of_the_queue_and_cancels_its_download() -> None:
    show = _show(_episode("a"), _episode("b"))
    downloads = _Downloads("downloading")
    host = _Host(show, downloads)
    host._library.queue.append(QueueItem(show_id="s1", episode_guid="a"))
    hide_episode.hide(host, show, show.episodes[0])
    assert host._library.queue == []
    assert len(downloads.cancelled) == 1
    assert host.said[-1].startswith(
        "A is hidden, out of the Play Queue, its download cancelled. Show Hidden Episodes"
    )


def test_ctrl_z_brings_a_hidden_episode_back_to_its_queue_slot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui import undo_last_ui

    held: list[Any] = []
    monkeypatch.setattr(undo_last_ui, "remember", lambda *a, **k: held.append(a) or True)
    show = _show(_episode("a"), _episode("b"))
    host = _Host(show)
    host._library.queue[:] = [
        QueueItem(show_id="s1", episode_guid="b"),
        QueueItem(show_id="s1", episode_guid="a"),
    ]
    hide_episode.hide(host, show, show.episodes[0])
    assert [item.episode_guid for item in host._library.queue] == ["b"]
    verb, _subject, _restores, undo = held[0]
    assert verb == "Hide Episode"
    undo()
    assert not show.episodes[0].hidden
    assert [item.episode_guid for item in host._library.queue] == ["b", "a"]
    assert host.said[-1] == "A is back in the list."


def test_show_hidden_with_one_hidden_brings_it_straight_back() -> None:
    show = _show(_episode("a"), _episode("b", hidden=True))
    host = _Host(show)
    assert hide_episode.show_hidden(host, show) == 1
    assert host.said == ["B is back in A Show's list."]


def test_show_hidden_cancelled_brings_nothing_back(monkeypatch: pytest.MonkeyPatch) -> None:
    show = _show(_episode("a", hidden=True), _episode("b", hidden=True))
    host = _Host(show)
    monkeypatch.setattr(hide_episode, "_choose_hidden", lambda *_a: None)
    assert hide_episode.show_hidden(host, show) == 0
    assert all(episode.hidden for episode in show.episodes)


# -- Start from the Beginning -----------------------------------------------------------


def test_start_over_forgets_the_place_and_ctrl_z_puts_it_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui import undo_last_ui

    held: list[Any] = []
    monkeypatch.setattr(undo_last_ui, "remember", lambda *a, **k: held.append(a) or True)
    show = _show(_episode("a", position_ms=23 * 60_000, duration_seconds=3600))
    host = _Host(show)
    assert start_over.start_over(host, show, show.episodes[0])
    assert show.episodes[0].position_ms == 0 and not show.episodes[0].played
    assert host.said[-1].startswith("A will start from the beginning; the place at ")
    held[0][3]()
    assert show.episodes[0].position_ms == 23 * 60_000


def test_start_over_is_dimmed_with_a_reason_when_there_is_no_place() -> None:
    show = _show(_episode("a"))
    host = _Host(show)
    resolved = manager_menus.episode_actions(host, show, show.episodes[0])["start_over"]
    assert not resolved.enabled and resolved.reason == start_over.NO_PLACE
    assert start_over.start_over_many(host, [show.episodes[0]]) == 0
    assert host.said == [f"A: {start_over.NO_PLACE}"]


# -- Copy Files: only files on the clipboard ------------------------------------------


class _FakeClipboard:
    def __init__(self) -> None:
        self.data: Any = None
        self.flushed = False

    def Open(self) -> bool:  # noqa: N802 - wx API shape
        return True

    def SetData(self, data: Any) -> bool:  # noqa: N802
        self.data = data
        return True

    def Flush(self) -> None:  # noqa: N802
        self.flushed = True

    def Close(self) -> None:  # noqa: N802
        pass


class _FileData:
    def __init__(self) -> None:
        self.files: list[str] = []

    def AddFile(self, name: str) -> None:  # noqa: N802
        self.files.append(name)


def _fake_wx() -> Any:
    return SimpleNamespace(FileDataObject=_FileData, TheClipboard=_FakeClipboard())


def test_copy_files_puts_only_the_files_on_the_clipboard(tmp_path: Path) -> None:
    one = tmp_path / "one.mp3"
    one.write_bytes(b"x" * 2048)
    fake = _fake_wx()
    assert copy_files.put_files_on_clipboard([one], wx=fake)
    assert isinstance(fake.TheClipboard.data, _FileData)  # no text, no composite
    assert fake.TheClipboard.data.files == [str(one)] and fake.TheClipboard.flushed


def test_copy_all_files_on_a_list_counts_what_it_could_not_copy(tmp_path: Path) -> None:
    one = tmp_path / "one.mp3"
    one.write_bytes(b"x" * 2048)
    show = _show(_episode("a", downloaded_path=str(one)), _episode("b"))
    host = _Host(show)
    host._podcast_library = host._library
    host._wx = _fake_wx()
    host._list_rows = [("episode", "a"), ("episode", "b")]
    host._current_episodes = list(show.episodes)
    host._show_for_selected_episode = lambda _index: show
    host._content_is_list = lambda: True
    assert copy_files.copy_all(host) == 1
    assert host.said == ["1 episode file copied, 2.0 KB."]


def test_copy_files_with_nothing_downloaded_says_so_plainly() -> None:
    show = _show(_episode("a"))
    host = _Host(show)
    host._podcast_library = host._library
    host._wx = _fake_wx()
    host._list_rows = [("show", "s1")]
    host._current_episodes = []
    host._content_is_list = lambda: True
    host._episodes = SimpleNamespace(GetFirstSelected=lambda: 0, GetNextSelected=lambda _i: -1)
    host._places = None
    assert copy_files.copy_selection(host) == 0
    assert host.said == ["Nothing to copy: A Show has no downloaded episodes."]


@pytest.mark.machine_global
def test_the_real_clipboard_carries_the_files(tmp_path: Path, wx_session_app: Any) -> None:
    import wx

    one = tmp_path / "one.mp3"
    one.write_bytes(b"x")
    assert copy_files.put_files_on_clipboard([one])
    received = wx.FileDataObject()
    assert wx.TheClipboard.Open()
    try:
        assert wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_FILENAME))
        assert not wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_UNICODETEXT))
        assert wx.TheClipboard.GetData(received)
    finally:
        wx.TheClipboard.Close()
    assert [Path(name).name for name in received.GetFilenames()] == ["one.mp3"]


def test_copy_files_to_a_folder_runs_off_the_ui_thread_and_says_once(tmp_path: Path) -> None:
    one = tmp_path / "one.mp3"
    one.write_bytes(b"x" * 10)
    show = _show(_episode("a", downloaded_path=str(one)))
    host = _Host(show)
    host._podcast_library = host._library
    host._list_rows = [("episode", "a")]
    host._current_episodes = list(show.episodes)
    host._show_for_selected_episode = lambda _index: show
    host._content_is_list = lambda: True
    host._episodes = SimpleNamespace(GetFirstSelected=lambda: 0, GetNextSelected=lambda _i: -1)
    submitted: list[str] = []

    class _Tasks:
        def submit(self, name: str, work: Any, on_success: Any, on_failure: Any) -> None:
            submitted.append(name)
            on_success("op", work())

    host._task_manager = _Tasks()
    target = tmp_path / "stick"
    assert copy_files.copy_files_to_folder(host, choose=lambda _h, _n: target)
    assert submitted == ["cast-copy-files-to-folder"]
    assert (target / "one.mp3").is_file()
    assert host.said[-1] == "1 episode file copied to stick, 10 bytes."


# -- Refresh after an import ------------------------------------------------------------


class _Monitor:
    def __init__(self, checking: bool = False) -> None:
        self.is_checking = checking
        self.asked: list[set[str]] = []
        self.last_started_ids: list[str] = []
        self.started = 0

    def check_now(self, *, force: bool, defer_start: bool, show_ids: set[str]) -> int:
        self.asked.append(show_ids)
        self.last_started_ids = sorted(show_ids)
        return len(show_ids)

    def start_queued(self) -> None:
        self.started += 1


def _import_host(monitor: _Monitor, *, after_import: bool = True) -> Any:
    host = SimpleNamespace(
        _podcast_check_monitor=monitor,
        _podcast_history=SimpleNamespace(
            refresh_after_import=after_import, podcast_check_enabled=False
        ),
        said=[],
    )
    host._announce = host.said.append
    return host


def test_an_import_refreshes_its_feeds_even_with_the_schedule_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.podcasts import check_run

    runs: list[tuple[list[str], bool]] = []
    monkeypatch.setattr(
        check_run, "start", lambda _h, ids, *, action, quiet=False: runs.append((ids, quiet))
    )
    monitor = _Monitor()
    host = _import_host(monitor)
    started = new_feed_check.start_new_feed_check(
        host, ["a", "b"], action="Refresh Imported Feeds", after_import=True
    )
    assert started == 2 and runs == [(["a", "b"], False)] and monitor.started == 1
    assert host.said == ["Refresh Imported Feeds: checking 2 feeds..."]


def test_turning_the_after_import_refresh_off_is_honoured() -> None:
    monitor = _Monitor()
    host = _import_host(monitor, after_import=False)
    assert (
        new_feed_check.start_new_feed_check(host, ["a"], action="Refresh", after_import=True) == 0
    )
    assert monitor.asked == []


def test_an_import_during_another_check_waits_and_starts_after_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.podcasts import check_run

    runs: list[list[str]] = []
    monkeypatch.setattr(
        check_run, "start", lambda _h, ids, *, action, quiet=False: runs.append(ids)
    )
    monitor = _Monitor(checking=True)
    host = _import_host(monitor)
    assert (
        new_feed_check.start_new_feed_check(host, ["a"], action="Refresh", after_import=True) == 0
    )
    assert host.said == [
        "Refresh: another feed check is running; these feeds are checked when it ends."
    ]
    monitor.is_checking = False
    new_feed_check.start_waiting(host)
    assert runs == [["a"]]
    new_feed_check.start_waiting(host)  # nothing left waiting
    assert runs == [["a"]]


def test_the_launch_check_is_quiet_until_its_one_sentence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.podcasts import check_run

    runs: list[bool] = []
    monkeypatch.setattr(
        check_run, "start", lambda _h, _ids, *, action, quiet=False: runs.append(quiet)
    )
    host = _import_host(_Monitor())
    new_feed_check.start_new_feed_check(host, ["a"], action="Check When Cast Opens", quiet=True)
    assert runs == [True] and host.said == []


# -- Preferences: the derived choice --------------------------------------------------


def test_the_preferences_choice_writes_the_schedule_and_the_apps_switch() -> None:
    from quill.ui.podcasts.auto_refresh_rows import (
        AUTO_REFRESH_ROW,
        apply_auto_refresh,
        refresh_rows,
    )

    library = PodcastLibrary()
    history = SimpleNamespace(
        podcast_check_enabled=False, podcast_check_interval_minutes=60, refresh_after_import=True
    )
    host = SimpleNamespace(_podcast_library=library, _podcast_history=history)
    rows = refresh_rows(host)
    assert [row.key for row in rows] == [AUTO_REFRESH_ROW, "refresh_after_import"]
    assert rows[0].value == "off" and rows[0].label.endswith(":")
    changes: dict[str, object] = {AUTO_REFRESH_ROW: "240"}
    said = apply_auto_refresh(host, changes)
    assert changes == {"podcast_check_enabled": True, "podcast_check_interval_minutes": 60}
    assert said == "Every podcast is refreshed every 4 hours, in the background."
    assert apply_auto_refresh(host, {"other": 1}) == ""


# -- the shared context-menu rows -------------------------------------------------------


def test_an_episode_menu_dims_copy_until_downloaded_and_says_why() -> None:
    show = _show(_episode("a"))
    host = _Host(show)
    rows = dict(context_rows.episode_rows(host, show, show.episodes[0], cross_show=True))
    copy = rows["&Copy Files\tAlt+Shift+F"]
    assert not copy.enabled and "not downloaded" in copy.reason.lower()
    assert "&Go to Podcast" in rows


def test_a_cancel_row_appears_only_while_it_downloads() -> None:
    show = _show(_episode("a"))
    host = _Host(show, _Downloads("downloading"))
    labels = [
        label
        for label, _row in context_rows.episode_rows(host, show, show.episodes[0], cross_show=False)
    ]
    assert "Cance&l Download" in labels
    idle = _Host(show)
    labels = [
        label
        for label, _row in context_rows.episode_rows(idle, show, show.episodes[0], cross_show=False)
    ]
    assert "Cance&l Download" not in labels


def test_the_tree_episode_menu_offers_the_lists_verbs_with_their_keys() -> None:
    show = _show(_episode("a", position_ms=60_000, duration_seconds=3600))
    host = _Host(show)
    labels = [label for label, _row in context_rows.tree_episode_rows(host, show, show.episodes[0])]
    assert "Start from the &Beginning\tAlt+Shift+B" in labels
    assert any(label.startswith("Hide &Episode\tCtrl+Delete") for label in labels)


def test_a_dimmed_row_says_why_instead_of_running() -> None:
    show = _show(_episode("a"))
    host = _Host(show)
    context_rows.run_action(host, "episode", show, show.episodes[0], "start_over")
    assert host.said == [f"Start from the Beginning: {start_over.NO_PLACE}"]


def test_the_podcasts_place_menu_refresh_all_reaches_a_real_handler() -> None:
    from quill.ui.podcasts.context_menus import place_menu_rows

    calls: list[str] = []
    host = SimpleNamespace(
        _on_check_all_feeds=lambda: calls.append("check"),
        podcast_copy_all_files=lambda: calls.append("copy"),
        _podcast_open_add_dialog=lambda: None,
        _new_library_folder=lambda: None,
        open_places_chooser=lambda: None,
        _safe_mode=False,
    )
    rows = place_menu_rows(host, "podcasts")
    refresh = [run for label, run in rows if label.startswith("&Refresh All Now")]
    assert refresh, [label for label, _run in rows]
    refresh[0]()
    assert calls == ["check"]
