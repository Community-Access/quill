"""Radio UI commands with delayed, synthetic results. No network or player."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui.radio import media_keys, video_commands, youtube_account_ui
from quill.ui.radio.captions_window import CaptionsWindow
from quill.ui.radio.youtube_video_window import YouTubeVideoWindow


def test_follow_off_holds_the_reading_position_across_many_cues():
    window = CaptionsWindow.__new__(CaptionsWindow)
    window._current = -1
    window._cues = [SimpleNamespace(start_ms=i * 1000, text=f"Line {i}") for i in range(81)]
    window._position_ms = Mock(return_value=3000)
    window._text = Mock()
    window._follow = Mock()
    window._follow.GetValue.return_value = True
    assert window.tick()
    window._text.reset_mock()
    window._follow.GetValue.return_value = False
    for position in (4000, 80000, 1000):
        window._position_ms.return_value = position
        assert not window.tick()
    # No writes, selection, caret or scrolling calls while the reader is browsing.
    assert not window._text.mock_calls
    window._follow.GetValue.return_value = True
    assert window.tick()
    window._text.SetValue.assert_called_once_with("Line 0\n> Line 1")
    window._text.SetInsertionPointEnd.assert_called_once()


@pytest.fixture
def host(monkeypatch):
    controller = SimpleNamespace(
        _youtube_stream=object(),
        _engine=Mock(),
        caption_track=Mock(return_value=("synthetic-track", False)),
        position_ms=lambda: 0,
    )
    opened = []
    jobs = []

    def submit(_name, _work, **options):
        jobs.append(options)

    def window(*_args, **kwargs):
        instance = Mock(options=kwargs)
        opened.append(instance)
        return instance

    monkeypatch.setattr("quill.ui.radio.captions_window.CaptionsWindow", window)
    return SimpleNamespace(
        frame=SimpleNamespace(IsBeingDeleted=lambda: False),
        _radio_controller=controller,
        _task_manager=SimpleNamespace(submit=submit),
        _announce=Mock(),
        jobs=jobs,
        opened=opened,
    )


def test_second_toggle_while_loading_turns_captions_off_and_ignores_late_success(host):
    media_keys.perform(host, "captions")
    video_commands._window_verb(host, "captions")
    assert len(host.jobs) == 1
    host._radio_controller._engine.set_subtitles_visible.assert_called_with(False)
    host._announce.assert_called_with("Captions off.")
    host.jobs[0]["on_success"]("first", [object()])
    assert not host.opened


def test_only_latest_request_can_open_or_close_the_readable_window(host):
    for _ in range(3):
        media_keys.perform(host, "captions")
    assert len(host.jobs) == 2
    host.jobs[-1]["on_success"]("latest", [object()])
    host.jobs[0]["on_success"]("first", [object()])
    assert len(host.opened) == 1
    first = host.opened[0]
    first.options["on_closed"]()
    first.close.assert_not_called()
    media_keys.perform(host, "captions")
    host.jobs[-1]["on_success"]("new", [object()])
    first.options["on_closed"]()
    assert host._captions_window is host.opened[1]


@pytest.mark.parametrize("change", ["stop", "track", "frame"])
@pytest.mark.parametrize("success", [False, True])
def test_late_fetch_after_stop_track_switch_or_destruction_is_silent(host, change, success):
    media_keys.perform(host, "captions")
    if change == "stop":
        video_commands.close_for_stop(host)
    elif change == "frame":
        host.frame.IsBeingDeleted = lambda: True
    else:
        host._radio_controller._youtube_stream = object()
    host._announce.reset_mock()
    if success:
        host.jobs[0]["on_success"]("late", [object()])
    else:
        host.jobs[0]["on_failure"]("late", RuntimeError("synthetic"))
    host._announce.assert_not_called()
    assert not host.opened


@pytest.fixture
def video(monkeypatch):
    window = YouTubeVideoWindow.__new__(YouTubeVideoWindow)
    window._alive = True
    window._host = SimpleNamespace()
    window._wx = SimpleNamespace(WXK_ESCAPE=27)
    window._rating = Mock()
    window._announce = Mock()
    window._return_focus = None
    window._video_id = lambda: "test-video"
    window._choose = Mock(return_value=0)
    window.frame = SimpleNamespace(
        IsBeingDeleted=lambda: False, Close=lambda: window._on_close(Mock())
    )
    window.replies = []
    monkeypatch.setattr(
        youtube_account_ui,
        "run_write",
        lambda _host, _label, _work, done: window.replies.append(done),
    )
    return window


def _escape(window):
    event = Mock()
    event.GetKeyCode.return_value = 27
    window._on_char_hook(event)


@pytest.mark.parametrize("dismiss", ["escape", "destroy"])
def test_rating_and_playlist_results_do_not_touch_a_closed_video_window(video, dismiss):
    video.like()
    video.add_to_playlist()
    if dismiss == "escape":
        _escape(video)
    else:
        video.frame.IsBeingDeleted = lambda: True
    video.replies[0](None)
    video.replies[1]([("test", "Later")])
    video._rating.SetLabel.assert_not_called()
    video._choose.assert_not_called()
    video._announce.assert_not_called()
    assert len(video.replies) == 2


def test_closing_during_playlist_selection_does_not_submit_a_second_action(video):
    video.add_to_playlist()
    video._choose.side_effect = lambda *_args: _escape(video) or 0
    video.replies[0]([("test", "Later")])
    assert len(video.replies) == 1


def test_open_video_still_updates_its_rating_and_playlist(video):
    video.like()
    video.replies[0](None)
    video._rating.SetLabel.assert_called_once_with("Liked.")
    video.add_to_playlist()
    video.replies[1]([("test", "Later")])
    video.replies[2](None)
    video._announce.assert_called_with("Added to Later.")


def test_failed_caption_fetch_releases_request_and_allows_retry(host):
    media_keys.perform(host, "captions")
    host.jobs[0]["on_failure"]("first", RuntimeError("offline"))
    media_keys.perform(host, "captions")
    assert len(host.jobs) == 2
    host.jobs[1]["on_success"]("retry", [object()])
    assert len(host.opened) == 1
    video_commands.close_for_stop(host)
    host.opened[0].close.assert_called_once()
    assert host._captions_window is None


def test_closing_during_new_playlist_prompt_does_not_open_a_second_dialog(video, monkeypatch):
    monkeypatch.setattr(youtube_account_ui, "ask_text", lambda *a, **kw: _escape(video) or "Later")
    video.new_playlist()
    video._choose.assert_not_called()
    assert not video.replies
