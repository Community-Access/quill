"""A saved podcast setting reaches the episode already playing (Chris, 2026-11-19).

Quill Cast's Settings for This Podcast set to 1.5x saved and said so, and the
episode went on at its old speed; only Speed Up or Speed Down changed it. The
player is told a podcast's speed and sound when an episode starts, and nothing
told it again. Now every save of the library pushes what changed, and only that.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.settings_catalog import definition
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import LEVEL_GLOBAL, LEVEL_SHOW
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts.live_settings import reapply_saved_settings, remember_applied


class _State:
    def __init__(self) -> None:
        self.show_id: str | None = None
        self.episode_guid: str | None = None


class _Controller:
    def __init__(self) -> None:
        self.state = _State()
        self.rates: list[float] = []
        self.enhancements: list[dict[str, Any]] = []
        self.boosts: list[float] = []
        self.played: list[dict[str, Any]] = []

    def play_episode(self, **kwargs: Any) -> None:
        self.played.append(kwargs)
        self.state.show_id = kwargs["show_id"]
        self.state.episode_guid = kwargs["episode_guid"]

    def set_rate(self, rate: float) -> None:
        self.rates.append(rate)

    def set_enhancement(self, **kwargs: Any) -> None:
        self.enhancements.append(kwargs)

    def set_volume_boost(self, multiplier: float) -> None:
        self.boosts.append(multiplier)


class _Host:
    def __init__(self, library: PodcastLibrary, controller: _Controller) -> None:
        self._podcast_library = library
        self._podcast_controller = controller


def _playing(*, local: bool = False) -> tuple[_Host, PodcastLibrary, PodcastShow, _Controller]:
    from quill.ui.podcasts.show_actions import start_episode_playback

    library = PodcastLibrary()
    show = PodcastShow(id="s1", title="Hard Fork", feed_url="https://example.invalid/hf")
    if local:
        show.is_local = True
    episode = PodcastEpisode(guid="e1", title="One", audio_url="https://example.invalid/1.mp3")
    show.episodes.append(episode)
    library.add_show(show)
    controller = _Controller()
    assert start_episode_playback(controller, library, show, episode)
    return _Host(library, controller), library, show, controller


def test_chris_a_podcast_set_to_one_and_a_half_plays_at_one_and_a_half() -> None:
    host, library, show, controller = _playing()
    assert controller.played[0]["rate"] == 1.0
    # Settings for This Podcast: Playback speed 1.5, OK.
    assert set_value(library, definition("speed"), 1.5, level=LEVEL_SHOW, scope_id=show.id)
    assert reapply_saved_settings(host) == ["speed"]
    assert controller.rates == [1.5]


def test_a_shared_default_reaches_a_podcast_that_follows_it() -> None:
    host, library, _show, controller = _playing()
    set_value(library, definition("speed"), 1.25, level=LEVEL_GLOBAL)
    assert reapply_saved_settings(host) == ["speed"]
    assert controller.rates == [1.25]


def test_a_save_that_changed_nothing_touches_nothing() -> None:
    host, _library, _show, controller = _playing()
    boosts = list(controller.boosts)  # the start of the episode sets its boost once
    assert reapply_saved_settings(host) == []
    assert reapply_saved_settings(host) == []
    assert (controller.rates, controller.enhancements, controller.boosts) == ([], [], boosts)


def test_a_new_speed_is_pushed_once_not_on_every_later_save() -> None:
    host, library, show, controller = _playing()
    set_value(library, definition("speed"), 2.0, level=LEVEL_SHOW, scope_id=show.id)
    reapply_saved_settings(host)
    reapply_saved_settings(host)  # a feed refresh saves too
    assert controller.rates == [2.0]


def test_sound_changes_reload_through_the_relay_and_boost_is_set() -> None:
    host, library, show, controller = _playing()
    library.apply_show_override(show, eq_bass_db=4.0, volume_boost="high")
    pushed = reapply_saved_settings(host)
    assert "eq_bass_db" in pushed and "volume_boost" in pushed
    assert controller.enhancements[-1]["bass_db"] == 4.0
    assert controller.boosts


def test_another_podcast_s_setting_does_not_touch_this_episode() -> None:
    host, library, _show, controller = _playing()
    other = PodcastShow(id="s2", title="Other", feed_url="https://example.invalid/o")
    library.add_show(other)
    set_value(library, definition("speed"), 3.0, level=LEVEL_SHOW, scope_id=other.id)
    assert reapply_saved_settings(host) == []
    assert controller.rates == []


def test_a_file_with_its_own_speed_keeps_it() -> None:
    host, library, show, controller = _playing(local=True)
    show.episodes[0].speed_override = 0.8
    set_value(library, definition("speed"), 1.5, level=LEVEL_SHOW, scope_id=show.id)
    assert reapply_saved_settings(host) == []
    assert controller.rates == []


def test_a_scan_in_progress_is_left_alone_and_the_speed_follows_later() -> None:
    host, library, show, controller = _playing()

    class Scan:
        is_scanning = True

    host._scan_hold = Scan()  # type: ignore[attr-defined]
    set_value(library, definition("speed"), 1.5, level=LEVEL_SHOW, scope_id=show.id)
    assert reapply_saved_settings(host) == []
    host._scan_hold.is_scanning = False  # type: ignore[attr-defined]
    assert reapply_saved_settings(host) == ["speed"]
    assert controller.rates == [1.5]


def test_something_this_module_never_started_is_never_handed_settings() -> None:
    host, library, show, controller = _playing()
    controller.play_episode(show_id="spotify", episode_guid="spotify:episode:x", title="x")
    set_value(library, definition("speed"), 1.5, level=LEVEL_GLOBAL)
    assert reapply_saved_settings(host) == []
    remember_applied(controller, library.settings)
    assert controller.rates == []


def test_every_save_carries_it(monkeypatch) -> None:
    """The hook is in the one save path QUILL and Quill Cast share."""
    from quill.ui import main_frame_podcast_save as save

    host, library, show, controller = _playing()

    class Saver(save.PodcastLibrarySaveMixin):
        _podcast_library_loading = False
        _check_run = None

        class _podcast_download_queue:  # noqa: N801 - the attribute it stands in for
            @staticmethod
            def set_reconnect_settings(*_a: Any, **_k: Any) -> None:
                pass

        def __init__(self) -> None:
            self._podcast_library = library
            self._podcast_controller = controller

        def _podcast_library_is_large(self) -> bool:
            return False

        def _flush_podcast_library(self) -> None:
            pass

    saver = Saver()
    set_value(library, definition("speed"), 1.5, level=LEVEL_SHOW, scope_id=show.id)
    saver._save_podcast_library()
    assert controller.rates == [1.5]


def test_the_podcast_speed_box_steps_like_speed_up() -> None:
    speed = definition("speed")
    assert (speed.step, speed.digits) == (0.05, 2)


def test_failed_equaliser_retries_through_the_next_library_save(monkeypatch):
    from unittest.mock import Mock

    from quill.ui.main_frame_podcast_save import PodcastLibrarySaveMixin

    host, library, show, controller = _playing()
    host._podcast_library_is_large = lambda: False
    host._flush_podcast_library = Mock()
    host._podcast_download_queue = Mock()
    save = PodcastLibrarySaveMixin._save_podcast_library
    apply = Mock(side_effect=[RuntimeError("busy"), None])
    monkeypatch.setattr(controller, "set_enhancement", apply)
    assert set_value(library, definition("speed"), 1.5, level=LEVEL_SHOW, scope_id=show.id)
    assert set_value(library, definition("eq_bass_db"), 4.0, level=LEVEL_SHOW, scope_id=show.id)
    save(host)
    save(host)
    save(host)
    assert apply.call_count == 2
    assert apply.call_args.kwargs["bass_db"] == 4.0
    assert controller.rates == [1.5]
    assert host._flush_podcast_library.call_count == 3


def test_missing_setter_retries_only_the_latest_audio_for_this_episode(monkeypatch):
    host, library, show, controller = _playing()
    with monkeypatch.context() as patch:
        patch.setattr(controller, "set_enhancement", None)
        library.apply_show_override(show, compressor_enabled=True)
        assert reapply_saved_settings(host) == []
    library.apply_show_override(show, compression_level="strong")
    assert "compressor_enabled" in reapply_saved_settings(host)
    assert controller.enhancements[-1]["compressor_enabled"] == "strong"
    assert reapply_saved_settings(host) == []


def test_reverted_audio_does_not_reload_after_failed_push(monkeypatch):
    host, library, show, controller = _playing()
    with monkeypatch.context() as patch:
        patch.setattr(controller, "set_enhancement", None)
        library.apply_show_override(show, eq_mid_db=4.0)
        assert reapply_saved_settings(host) == []
    library.apply_show_override(show, eq_mid_db=0.0)
    assert reapply_saved_settings(host) == []
    assert controller.enhancements == []


def test_failed_compressor_level_change_retries_only_while_enabled(monkeypatch):
    host, library, show, controller = _playing()
    library.apply_show_override(show, compression_level="balanced")
    assert reapply_saved_settings(host) == []
    library.apply_show_override(show, compressor_enabled=True)
    assert "compressor_enabled" in reapply_saved_settings(host)
    with monkeypatch.context() as patch:
        patch.setattr(controller, "set_enhancement", None)
        library.apply_show_override(show, compression_level="strong")
        assert reapply_saved_settings(host) == []
    assert reapply_saved_settings(host) == ["compression_level"]
    assert controller.enhancements[-1]["compressor_enabled"] == "strong"


def test_explicit_refusal_does_not_clear_a_pending_sound_change(monkeypatch):
    host, library, show, controller = _playing()
    library.apply_show_override(show, eq_treble_db=3.0)
    with monkeypatch.context() as patch:
        patch.setattr(controller, "set_enhancement", lambda **kwargs: False)
        assert reapply_saved_settings(host) == []
    assert reapply_saved_settings(host) == ["eq_treble_db"]
    assert reapply_saved_settings(host) == []
    assert len(controller.enhancements) == 1


def test_an_episode_switch_during_audio_update_keeps_the_new_episode_settings(monkeypatch):
    host, library, show, controller = _playing()
    library.apply_show_override(show, eq_mid_db=4.0)
    other = PodcastShow(id="s2", title="Other", feed_url="https://example.invalid/other")
    library.add_show(other)

    def switch_episode(**kwargs):
        controller.play_episode(show_id=other.id, episode_guid="e2")
        remember_applied(controller, library.effective_settings(other))

    with monkeypatch.context() as patch:
        patch.setattr(controller, "set_enhancement", switch_episode)
        reapply_saved_settings(host)
    assert reapply_saved_settings(host) == []
    assert controller.enhancements == []
