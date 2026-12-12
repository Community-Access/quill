"""The Browse Stations row commands, with synthetic directories and a private library."""

from concurrent.futures import ThreadPoolExecutor
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import paths
from quill.core.podcasts import apple_podcasts as apple
from quill.core.podcasts import podcast_index_catalog as index
from quill.core.podcasts import subscriptions as subs
from quill.core.podcasts.models import PodcastShow, QueueItem
from quill.core.radio import row_actions as actions
from quill.core.undo_last import UndoSlot
from quill.ui import undo_last_ui
from quill.ui.radio import browse_reveal, browse_row_state, browse_tree_menu
from quill.ui.surface_lifetime import lifetime_for

FEED = "https://example.invalid/show"


class Tasks:
    def __init__(self):
        self.jobs = []

    def submit(self, name, work, *, on_success, on_failure):
        self.jobs.append((name, work, on_success, on_failure))

    def drain(self):
        while self.jobs:
            name, work, ok, failed = self.jobs.pop(0)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(work)
                if error := future.exception(timeout=5):
                    failed(name, error)
                else:
                    ok(name, future.result())


@pytest.fixture
def browse(monkeypatch, tmp_path):
    h = SimpleNamespace(
        _surface=SimpleNamespace(),
        _safe_mode=False,
        _tree=Mock(),
        _announce=Mock(),
        _task_manager=Tasks(),
        _apple_feed_cache={},
        _copy_text=Mock(),
        _play_selected=Mock(),
        _refresh_selected=Mock(),
        _toggle_favorite=Mock(),
    )
    h._tree.GetItemText.return_value = "Original  (3 episodes)"
    h.undo = UndoSlot()
    monkeypatch.setattr(undo_last_ui, "_slot", h.undo)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(browse_reveal, "refetch_subscriptions", Mock(return_value=True))
    h.lookup = Mock(return_value=apple.ShowDetails(FEED, "art", "home"))
    h.resolve = Mock(return_value=FEED)
    h.index = Mock(return_value=SimpleNamespace(artwork_url="art", homepage="home"))
    monkeypatch.setattr(apple, "resolve_show_details", h.lookup)
    monkeypatch.setattr(apple, "resolve_feed_url", h.resolve)
    monkeypatch.setattr(index, "show_facts", h.index)
    h.load = lambda: subs.load_library(tmp_path, strict=True)
    h.save = lambda library: subs.save_library(tmp_path, library)
    h.path = subs.library_path(tmp_path)

    def invoke(action, kind="mypodcastshow"):
        value = "42" if kind == "appleshow" else FEED
        browse_tree_menu._handlers(h, object(), {}, kind, [value])[action]()

    h.invoke = invoke
    return h


def _seed(h):
    library = h.load()
    library.shows = [
        PodcastShow("other", "Other", "https://example.invalid/other"),
        PodcastShow("a", "Original", FEED),
    ]
    library.queue = [QueueItem("a", "intro")]
    library.show_labels = {"a": ["favorites"]}
    h.save(library)


@pytest.mark.parametrize("kind", ["appleshow", "pishow"])
def test_subscribe_uses_worker_keeps_original_row_and_updates_offline_menu(browse, kind):
    h = browse
    lookup = h.lookup if kind == "appleshow" else h.index
    threads = []

    def details(*args, **kwargs):
        threads.append(get_ident())
        return lookup.return_value

    lookup.side_effect = details
    h.invoke(actions.SUBSCRIBE_PODCAST, kind)
    lookup.assert_not_called()
    h._tree.GetSelection.return_value = object()
    h._tree.GetItemText.return_value = "Unrelated next selection"
    h._task_manager.drain()
    assert len(threads) == 1 and threads[0] != get_ident()
    browse_reveal.refetch_subscriptions.assert_not_called()
    show = h.load().shows[0]
    assert (show.title, show.artwork_url, show.homepage) == ("Original", "art", "home")
    assert browse_row_state.known_subscribed(h, kind, ["42" if kind == "appleshow" else FEED])
    assert "Subscribed" in h._announce.call_args.args[0]


def test_apple_copy_and_unsubscribe_do_not_resolve_inline(browse):
    h = browse
    _seed(h)
    h.invoke(actions.COPY_FEED, "appleshow")
    h.resolve.assert_not_called()
    h._task_manager.drain()
    h._copy_text.assert_called_once_with(FEED)
    h._apple_feed_cache.clear()
    h.resolve.reset_mock()
    h.invoke(actions.UNSUBSCRIBE_PODCAST, "appleshow")
    h.resolve.assert_not_called()
    h._task_manager.drain()
    assert h.load().find_show("a") is None
    assert h.undo.peek()


def test_failed_lookup_can_be_retried_without_leaking_private_details(browse):
    h = browse
    h.resolve.side_effect = [OSError("private query"), FEED]
    h.invoke(actions.COPY_FEED, "appleshow")
    h._task_manager.drain()
    assert "private query" not in str(h._announce.call_args_list)
    h._copy_text.assert_not_called()
    h.invoke(actions.COPY_FEED, "appleshow")
    h._task_manager.drain()
    h._copy_text.assert_called_once_with(FEED)


def test_close_during_lookup_does_not_follow_or_reveal_a_show(browse):
    h = browse
    token = lifetime_for(h._surface)

    def closing(*args, **kwargs):
        token.invalidate()
        return h.lookup.return_value

    h.lookup.side_effect = closing
    h.invoke(actions.SUBSCRIBE_PODCAST, "appleshow")
    h._task_manager.drain()
    assert not h.load().shows
    browse_reveal.refetch_subscriptions.assert_not_called()


@pytest.mark.parametrize(
    "new_id,new_url",
    [("new", FEED), ("new", "http://EXAMPLE.invalid/show/"), ("a", "https://example.invalid/new")],
)
def test_undo_keeps_replacement_subscription_unchanged(browse, new_id, new_url):
    h = browse
    _seed(h)
    h.invoke(actions.UNSUBSCRIBE_PODCAST)
    h._task_manager.drain()
    current = h.load()
    current.shows.append(PodcastShow(new_id, "New choice", new_url))
    h.save(current)
    before = h.path.read_bytes()
    undo_last_ui.UndoLastMixin.undo_last_action(h)
    assert h.path.read_bytes() == before
    assert "already" in h._announce.call_args.args[0].lower()


def test_undo_restores_show_order_and_curation_without_reverting_cast_edits(browse):
    h = browse
    _seed(h)
    h.invoke(actions.UNSUBSCRIBE_PODCAST)
    h._task_manager.drain()
    library = h.load()
    assert not library.queue
    library.shows[0].title = "Edited in Cast"
    library.shows.append(PodcastShow("extra", "Later", "https://example.invalid/later"))
    h.save(library)
    undo_last_ui.UndoLastMixin.undo_last_action(h)
    after = h.load()
    assert [s.title for s in after.shows] == ["Edited in Cast", "Original", "Later"]
    assert [q.episode_guid for q in after.queue] == ["intro"]
    assert after.show_labels["a"] == ["favorites"]


@pytest.mark.parametrize("action", [actions.SUBSCRIBE_PODCAST, actions.UNSUBSCRIBE_PODCAST])
def test_damaged_library_survives_and_no_undo_is_offered(browse, action):
    h = browse
    _seed(h)
    h.path.write_bytes(b'{"shows": [')
    h.invoke(action, "appleshow")
    h._task_manager.drain()
    assert h.path.read_bytes() == b'{"shows": ['
    assert not h.undo.peek()
    assert "library" in h._announce.call_args.args[0].lower()


def test_cast_change_during_apple_unsubscribe_wins(browse):
    h = browse
    _seed(h)

    def change(*args, **kwargs):
        library = h.load()
        library.shows[-1] = PodcastShow("replacement", "New choice", FEED)
        h.save(library)
        return FEED

    h.resolve.side_effect = change
    h.invoke(actions.UNSUBSCRIBE_PODCAST, "appleshow")
    h._task_manager.drain()
    assert h.load().find_show_by_feed_url(FEED).id == "replacement"
    assert not h.undo.peek()


def test_unsubscribe_resubscribe_and_undo_via_tree_commands(browse):
    h = browse
    _seed(h)
    h.invoke(actions.UNSUBSCRIBE_PODCAST)
    h._task_manager.drain()
    h.invoke(actions.SUBSCRIBE_PODCAST, "pishow")
    h._task_manager.drain()
    assert h.load().find_show_by_feed_url(FEED).id != "a"
    before = h.path.read_bytes()
    undo_last_ui.UndoLastMixin.undo_last_action(h)
    assert h.path.read_bytes() == before
    assert "already" in h._announce.call_args.args[0].lower()


def test_undo_preserves_damaged_library(browse):
    h = browse
    _seed(h)
    h.invoke(actions.UNSUBSCRIBE_PODCAST)
    h._task_manager.drain()
    h.path.write_bytes(b'{"shows": [')
    undo_last_ui.UndoLastMixin.undo_last_action(h)
    assert h.path.read_bytes() == b'{"shows": ['
    assert "could not undo" in h._announce.call_args.args[0].lower()


def test_unsubscribe_cannot_remove_two_shows_with_identical_ids(browse):
    h = browse
    _seed(h)
    library = h.load()
    library.shows[0].id = "a"
    h.save(library)
    before = h.path.read_bytes()
    h.invoke(actions.UNSUBSCRIBE_PODCAST)
    h._task_manager.drain()
    assert h.path.read_bytes() == before
    assert not h.undo.peek()


def test_repeated_action_is_queued_once_and_close_before_start_skips_lookup(browse):
    h = browse
    h.invoke(actions.SUBSCRIBE_PODCAST, "appleshow")
    h.invoke(actions.SUBSCRIBE_PODCAST, "appleshow")
    assert len(h._task_manager.jobs) == 1
    lifetime_for(h._surface).invalidate()
    h._task_manager.drain()
    h.lookup.assert_not_called()
    assert not h.load().shows
