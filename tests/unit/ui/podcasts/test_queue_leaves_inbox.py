"""Preferences > The Inbox: an episode I queue leaves the Inbox, when I ask for that."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import acquisition, settings_catalog
from quill.core.podcasts import queue as queue_ops
from quill.core.podcasts.inbox import inbox_pairs
from quill.core.podcasts.inbox_queue import CLEAR_OPENS_QUEUE, LEAVE_WHEN_QUEUED
from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import LEVEL_GLOBAL
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui import undo_last_ui
from quill.ui.podcasts import manager_actions, manager_verbs, places_host
from quill.ui.podcasts.preferences_window import section_of


@pytest.fixture
def library() -> PodcastLibrary:
    episodes = [
        PodcastEpisode(
            guid=f"e{n}",
            title=f"Episode {n}",
            audio_url=f"https://a.test/{n}.mp3",
            downloaded_path=f"C:/{n}.mp3",
        )
        for n in range(3)
    ]
    made = PodcastLibrary(
        shows=[PodcastShow(id="s", title="Daily", feed_url="https://a.test/f", episodes=episodes)]
    )
    made.settings = PodcastSettings(inbox_mode="exclude")
    made.extra_settings[LEAVE_WHEN_QUEUED] = True
    return made


@pytest.fixture
def host(library: PodcastLibrary, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    made = SimpleNamespace(
        _podcast_library=library,
        _library=library,
        _current_place="inbox",
        said=[],
        refills=0,
        undo=[],
        chosen=[0],
    )
    show = library.shows[0]
    made._announce = made.said.append
    made._save_podcast_library = lambda: None
    made._on_library_changed = lambda: None
    made._refresh_place_counts = lambda: None
    made._refresh_place = lambda **k: setattr(made, "refills", made.refills + bool(k["keep"]))
    made._selected_episode = lambda: (show, show.episodes[made.chosen[0]])
    made._selected_rows = lambda: [(n, show, show.episodes[n]) for n in made.chosen]
    monkeypatch.setattr(
        places_host, "say_outcome", lambda _host, text, **_k: made.said.append(text)
    )
    monkeypatch.setattr("quill.ui.podcasts.feature_rows.feature_on", lambda *_a: True)
    monkeypatch.setattr(undo_last_ui, "remember", lambda *a, **_k: made.undo.append(a))
    return made


def _mixin(module: Any, method: str) -> Any:
    return next(
        getattr(value, method)
        for value in vars(module).values()
        if isinstance(value, type) and method in vars(value)
    )


def _waiting(library: PodcastLibrary) -> list[str]:
    return [episode.guid for _show, episode in inbox_pairs(library)]


def test_both_settings_ship_off_and_can_be_found() -> None:
    for ident in (LEAVE_WHEN_QUEUED, CLEAR_OPENS_QUEUE):
        found = settings_catalog.definition(ident)
        assert found is not None
        assert found.default is False
        assert section_of(found) == "inbox"
        assert "queue" in found.aliases and "inbox" in found.aliases
        assert found.help


def test_they_survive_saving(tmp_path) -> None:
    library = PodcastLibrary()
    for ident in (LEAVE_WHEN_QUEUED, CLEAR_OPENS_QUEUE):
        found = settings_catalog.definition(ident)
        assert found is not None
        set_value(library, found, True, level=LEVEL_GLOBAL)
    save_library(tmp_path, library)
    again = load_library(tmp_path)
    assert again.extra_settings[LEAVE_WHEN_QUEUED] is True
    assert again.extra_settings[CLEAR_OPENS_QUEUE] is True


def test_space_queues_it_takes_it_out_and_speaks_once(host, library) -> None:
    _mixin(places_host, "_queue_selected_episode")(host)
    assert _waiting(library) == ["e1", "e2"]
    episode = library.shows[0].episodes[0]
    assert not episode.played and episode.downloaded_path
    assert host.said == ["Added Episode 0 to the Play Queue."]
    assert host.refills == 1  # the refill puts the cursor on the next episode


def test_with_the_setting_off_it_stays(host, library) -> None:
    library.extra_settings.clear()
    _mixin(places_host, "_queue_selected_episode")(host)
    assert len(_waiting(library)) == 3
    assert host.undo == [] and host.refills == 0


def test_one_undo_takes_back_both(host, library) -> None:
    _mixin(places_host, "_queue_selected_episode")(host)
    assert len(host.undo) == 1
    host.undo[0][3]()
    assert library.queue == []
    assert _waiting(library) == ["e0", "e1", "e2"]


def test_several_selected_are_one_step(host, library) -> None:
    host.chosen = [0, 2]
    _mixin(manager_actions, "_on_bulk_queue")(host)
    assert _waiting(library) == ["e1"]
    assert len(host.undo) == 1
    host.undo[0][3]()
    assert library.queue == [] and len(_waiting(library)) == 3


@pytest.mark.parametrize("verb", ["add_to_queue", "play_next"])
def test_the_menu_verbs_do_the_same(host, library, verb: str) -> None:
    _mixin(manager_verbs, "_queue_and_announce")(
        host, lambda: getattr(queue_ops, verb)(library, "s", "e1"), "said"
    )
    assert _waiting(library) == ["e0", "e2"]
    assert host.said == ["said"]


def test_taking_it_out_of_the_queue_does_not_put_it_back(host, library) -> None:
    _mixin(places_host, "_queue_selected_episode")(host)
    queue_ops.remove_at(library, 0)
    assert _waiting(library) == ["e1", "e2"]


def test_auto_queue_leaves_new_episodes_in_the_inbox(library) -> None:
    show = library.shows[0]
    show.auto_queue = True
    assert acquisition.route_new_episodes(library, show, show.episodes) == 3
    assert len(_waiting(library)) == 3
