"""Exercise Cast's Edit Rules command through synthetic controls and queued tasks."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import playlists
from quill.core.podcasts.models import Playlist, PlaylistRules, PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.stability.task_manager import CancellationToken
from quill.ui.podcasts import peer_window, playlist_rules_dialog
from quill.ui.podcasts.manager_verbs import ManagerVerbsMixin


class _Control(Mock):
    def __init__(self, *args, label="", value="", initial=None, **kwargs):
        super().__init__()
        self.label = label
        self.value = initial if initial is not None else value
        self.handlers = {}

    def Bind(self, kind, callback):
        self.handlers[kind] = callback

    def SetValue(self, value):
        self.value = value

    SetSelection = SetValue

    def GetValue(self):
        return self.value

    GetSelection = GetValue

    def GetTextValue(self):
        return str(self.value)

    def SetLabel(self, text):
        self.label = text

    def _get_child_mock(self, **kwargs):
        return Mock(**kwargs)


class _Host(ManagerVerbsMixin):
    def __init__(self):
        self.frame = Mock()
        self._announce = Mock()
        self._on_library_changed = Mock()
        self.refresh_tree = Mock()
        self._task_manager = Mock()
        self._task_manager.submit.side_effect = self.submit
        self.timers = []
        self.tasks = []
        self.labels = []
        episodes = [
            PodcastEpisode(
                guid=str(i), title=name, audio_url="", played=bool(i), duration_seconds=60 + 60 * i
            )
            for i, name in enumerate(("Morning", "Evening"))
        ]
        self._library = PodcastLibrary(
            shows=[
                PodcastShow(id=str(i), title=str(i), episodes=[e]) for i, e in enumerate(episodes)
            ]
        )

    def control(self, *args, **kwargs):
        item = _Control(*args, **kwargs)
        self.labels.append(item.label)
        return item

    def later(self, delay, work, *args):
        assert delay > 0
        timer = Mock()
        timer.fire = lambda: work(*args)
        self.timers.append(timer)
        return timer

    def submit(self, name, work, **kwargs):
        task = SimpleNamespace(operation_id=str(len(self.tasks)), work=work, **kwargs)
        self.tasks.append(task)
        return task

    def run(self):
        self.timers[-1].fire()
        task = self.tasks[-1]
        with ThreadPoolExecutor(max_workers=1) as pool:
            count = pool.submit(task.work, cancellation_token=CancellationToken()).result()
        task.on_success(task.operation_id, count)

    def edit(self, key="one", **fields):
        self.playlist = Playlist(id=key, name="Test", kind="smart", rules=PlaylistRules(**fields))
        self._on_edit_playlist_rules(self.playlist)
        return self._playlist_rules_window


@pytest.fixture
def host(monkeypatch):
    host = _Host()
    wx = SimpleNamespace(
        CallLater=host.later,
        GetApp=lambda: None,
        Frame=host.control,
        Panel=host.control,
        StaticText=host.control,
        Choice=host.control,
        Button=host.control,
        CheckBox=host.control,
        SpinCtrl=host.control,
        TextCtrl=host.control,
        ScrolledWindow=host.control,
        BoxSizer=_Control,
        FlexGridSizer=_Control,
        StaticBoxSizer=_Control,
    )
    styles = (
        "TAB_TRAVERSAL VERTICAL HORIZONTAL EXPAND ALL LEFT RIGHT TOP BOTTOM "
        "VSCROLL BORDER_SUNKEN ALIGN_CENTER_VERTICAL"
    )
    for key in styles.split():
        setattr(wx, key, 0)
    for kind in "CHECKBOX TEXT SPINCTRL CHOICE BUTTON WINDOW_DESTROY SHOW".split():
        setattr(wx, f"EVT_{kind}", kind)

    def open_peer(owner, attr, factory, **kwargs):
        if not hasattr(owner, attr):
            window = factory(owner)
            window.frame.IsBeingDeleted.return_value = False
            window.frame.IsShown.return_value = True
            setattr(owner, attr, window)
        return getattr(owner, attr)

    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(playlist_rules_dialog, "dip_size", lambda *a: (10, 10))
    monkeypatch.setattr(peer_window, "open_peer", open_peer)
    return host


def test_every_filter_queues_a_fresh_count_and_speaks_it(host):
    window = host.edit()
    host.run()
    host._announce.assert_called_with("Matches 2 episodes right now.")
    for control, event, value in [
        (window._show_checks[0], "CHECKBOX", True),
        (window._status_choice, "CHOICE", 1),
        (window._days_ctrl, "TEXT", 7),
        (window._min_minutes_ctrl, "SPINCTRL", 1),
        (window._max_minutes_ctrl, "TEXT", 2),
        (window._sort_choice, "CHOICE", 2),
        (window._extra._match, "CHOICE", 1),
        (window._extra._download, "CHOICE", 2),
        (window._extra._progress, "CHOICE", 1),
        (window._extra._limit, "TEXT", 1),
        (window._extra._text, "TEXT", "Morning"),
    ]:
        before = len(host.timers)
        control.SetValue(value)
        control.handlers[event](Mock())
        assert len(host.timers) == before + 1
        assert window._extra._preview.label == "Counting matches..."
        host.run()
        host._announce.assert_called_with(window._extra._preview.label)
        window._on_save(None)
        expected = len(playlists.resolve_playlist(host._library, host.playlist))
        assert window._extra._preview.label.startswith(f"Matches {expected} episode")
    assert window._extra._preview.label == "Matches 1 episode right now."


def test_rapid_typing_counts_once_off_thread_without_sorting(host, monkeypatch):
    ui = get_ident()
    threads = []
    original = playlists._predicates

    def predicates(rules, library=None):
        threads.append(get_ident())
        return original(rules, library)

    monkeypatch.setattr(playlists, "_predicates", predicates)
    window = host.edit()
    text = window._extra._text
    for word in ("E", "Ev", "Eve"):
        text.SetValue(word)
        text.handlers["TEXT"](Mock())
    assert threads == []
    assert not host.tasks
    for timer in host.timers[:-1]:
        timer.Stop.assert_called_once()
    monkeypatch.setattr(playlists, "_episode_sort_key", lambda *_: pytest.fail("unneeded sort"))
    host.run()
    assert len(threads) == 1 and threads[0] != ui
    host._announce.assert_called_once_with("Matches 1 episode right now.")


def test_rule_mnemonics_are_unique_even_with_ampersands_in_show_names(host):
    host._library.shows[0].title = "News &More"
    host.edit()
    keys = [
        label.split("&", 1)[1][0].lower() for label in host.labels if "&" in label.replace("&&", "")
    ]
    assert len(keys) == len(set(keys))
    assert "News &&More" in host.labels


def test_preview_and_save_preserve_unedited_scopes(host):
    host._library.show_labels = {"0": ["Morning"]}
    window = host.edit(labels=["Morning"], folder_ids=["elsewhere"], show_ids=["0"])
    window._on_save(None)
    assert host.playlist.rules.labels == ["Morning"]
    assert host.playlist.rules.folder_ids == ["elsewhere"]
    host._announce.reset_mock()
    host.run()
    host._announce.assert_called_once_with("Matches 1 episode right now.")


def test_replaced_draft_and_late_failure_cannot_change_new_count(host):
    window = host.edit()
    host.timers[-1].fire()
    old = host.tasks[-1]
    host.edit(key="two", item_limit=1)
    host._task_manager.cancel.assert_called_once_with(old.operation_id)
    host.run()
    old.on_success(old.operation_id, 92)
    old.on_failure(old.operation_id, ValueError("past"))
    assert window._extra._preview.label == "Matches 1 episode right now."
    host._announce.assert_called_once_with(window._extra._preview.label)


def test_edit_invalidates_work_before_next_timer_and_hide_silences_results(host):
    window = host.edit()
    host.timers[-1].fire()
    old = host.tasks[-1]
    window._extra._note.handlers["CHOICE"](Mock())
    old.on_success(old.operation_id, 92)
    host._announce.assert_not_called()
    host.timers[-1].fire()
    pending = host.tasks[-1]
    window.frame.handlers["SHOW"](SimpleNamespace(IsShown=lambda: False, Skip=Mock()))
    host._task_manager.cancel.assert_called_with(pending.operation_id)
    pending.on_success(pending.operation_id, 7)
    host._announce.assert_not_called()
    window.frame.handlers["SHOW"](SimpleNamespace(IsShown=lambda: True, Skip=Mock()))
    host.run()
    host._announce.assert_called_once_with("Matches 2 episodes right now.")


def test_destroying_frame_drops_callback_and_failed_preview_is_recoverable(host):
    window = host.edit()
    host.timers[-1].fire()
    task = host.tasks[-1]
    task.on_failure(task.operation_id, ValueError("fixture"))
    host._announce.assert_called_once_with("Preview unavailable.")
    window._extra._text.handlers["TEXT"](Mock())
    host.timers[-1].fire()
    task = host.tasks[-1]
    window.frame.IsBeingDeleted.return_value = True
    task.on_success(task.operation_id, 1)
    host._announce.assert_called_once_with("Preview unavailable.")


def test_limit_does_not_visit_remaining_episodes_and_old_counts_are_cancellable(host):
    def episodes():
        yield PodcastEpisode(guid="a", title="First", audio_url="")
        pytest.fail("count should stop at the configured limit")

    host._library.shows[0].episodes = episodes()
    assert playlists.count_smart_matches(host._library, PlaylistRules(item_limit=1)) == 1
    token = CancellationToken()
    token.cancel()
    from quill.stability.task_manager import CancelledError

    with pytest.raises(CancelledError):
        playlists.count_smart_matches(
            host._library, PlaylistRules(), check_cancelled=token.raise_if_cancelled
        )


def test_notes_are_read_on_worker_and_result_reports_zero(host, monkeypatch):
    from quill.core.podcasts import episode_notes

    ui = get_ident()
    reads = []

    def notes():
        reads.append(get_ident())
        return []

    monkeypatch.setattr(episode_notes, "load_episode_notes", notes)
    window = host.edit()
    window._extra._note.SetSelection(1)
    window._extra._note.handlers["CHOICE"](Mock())
    host.run()
    assert len(reads) == 1 and reads[0] != ui
    host._announce.assert_called_once_with("Matches 0 episodes right now.")


def test_live_count_of_large_show_never_visits_the_library_while_typing(host):
    ui = get_ident()

    class Episodes(list):
        def __iter__(self):
            assert get_ident() != ui
            return super().__iter__()

    show = host._library.shows[0]
    show.episodes = Episodes(show.episodes * 50_000)
    window = host.edit()
    for query in ("Mo", "Mor", "Morning"):
        window._extra._text.SetValue(query)
        window._extra._text.handlers["TEXT"](Mock())
    assert not host.tasks
    host.run()
    assert len(host.tasks) == 1
    host._announce.assert_called_once_with("Matches 50000 episodes right now.")
