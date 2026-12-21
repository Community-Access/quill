"""Run the Now Playing timer and blur handlers with synthetic controls."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import episode_notes
from quill.ui.podcasts.now_playing_window import SPEEDS, NowPlayingWindow
from quill.ui.podcasts.player_controller import PodcastPlaybackState, PodcastPlayerState


def _control():
    control = Mock()
    control.HasFocus.return_value = False
    for field in ("Value", "Selection", "Label"):
        getter = getattr(control, "Get" + field)
        getter.return_value = "" if field == "Label" else 0
        getattr(control, "Set" + field).side_effect = lambda value, g=getter: setattr(
            g, "return_value", value
        )
    control.GetMax.return_value = 0
    control.SetRange.side_effect = lambda low, high: setattr(control.GetMax, "return_value", high)
    return control


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.setattr(episode_notes, "episode_notes_path", lambda: tmp_path / "notes.json")
    shows = {}
    for key in ("one", "two"):
        episode = SimpleNamespace(title=key, guid="same", description=key)
        shows[key] = SimpleNamespace(title=key, find_episode=lambda guid, ep=episode: ep)
    controller = SimpleNamespace(
        state=PodcastPlaybackState(PodcastPlayerState.PLAYING, "one", "same", "one"),
        position_ms=Mock(return_value=3000),
        length_ms=lambda: 100000,
        volume_percent=75,
        rate=1.0,
        muted=False,
    )
    win = NowPlayingWindow.__new__(NowPlayingWindow)
    win._host = SimpleNamespace(
        _podcast_controller=controller,
        _podcast_library=SimpleNamespace(
            find_show=shows.get, effective_settings=lambda show: SimpleNamespace(speed=1.0)
        ),
        _announce=Mock(),
    )
    win._loaded_key = win._note_key = None
    win._slider_dragging = False
    win._speeds = list(SPEEDS)
    win._playing_from = Mock(return_value="test")
    for name in (
        "frame notes _podcast _episode _source _chapters _chapters_caption _note _note_caption "
        "_favorite _played _share _about _play _stop _back _forward _slider _prev_chapter "
        "_next_chapter _mute _time _speed _volume"
    ).split():
        setattr(win, name, _control())
    win.refresh(full=True)
    return win


def test_same_episode_tracks_external_controls_without_churn(window):
    controller = window._controller()
    controller.volume_percent = 40
    controller.rate = 1.5
    controller.muted = True
    window.refresh()
    assert window._volume.GetValue() == 40
    assert window._speed.GetSelection() == SPEEDS.index(1.5)
    assert window._mute.GetLabel() == "Un&mute"
    for widget in (window._speed, window._volume, window._slider, window._time):
        widget.reset_mock()
    window.refresh()
    window._speed.SetSelection.assert_not_called()
    window._volume.SetValue.assert_not_called()
    window._slider.SetValue.assert_not_called()
    window._time.SetLabel.assert_not_called()
    window._host._announce.assert_not_called()


def test_focused_controls_are_left_alone_until_focus_moves(window):
    controller = window._controller()
    window._volume.HasFocus.return_value = window._speed.HasFocus.return_value = True
    controller.volume_percent, controller.rate = 0, 1.25
    window.refresh()
    assert window._volume.GetValue() == 75 and window._speed.GetSelection() == SPEEDS.index(1.0)
    window._volume.HasFocus.return_value = window._speed.HasFocus.return_value = False
    window.refresh()
    assert window._volume.GetValue() == 0 and window._speed.GetSelection() == SPEEDS.index(1.25)


def test_live_custom_speed_is_exact_and_does_not_accumulate_rows(window):
    for rate in (1.15, 1.35, 1.35, 1.0):
        window._controller().rate = rate
        window.refresh()
        assert window._speeds[window._speed.GetSelection()] == rate
        assert len(window._speeds) <= len(SPEEDS) + 1


def test_failed_save_keeps_original_draft_while_transport_advances(window, monkeypatch, deliveries):
    episode_notes.set_episode_level_note("two", "same", "second note")
    window._note.SetValue("first draft")
    controller = window._controller()
    controller.state = PodcastPlaybackState(PodcastPlayerState.PLAYING, "two", "same", "two")
    with monkeypatch.context() as patch:
        locked = Mock(side_effect=OSError("busy"))
        patch.setattr(episode_notes, "set_episode_level_note", locked)
        for second in range(4, 11):
            controller.position_ms.return_value = second * 1000
            controller.volume_percent = second
            window.refresh()
        deliveries()  # the save ran off the UI thread; its failure arrives here
        locked.assert_called_once_with("one", "same", "first draft")
        window._host._announce.assert_called_once_with("Your note could not be saved.")
        assert window._slider.GetValue() == 10 and window._volume.GetValue() == 10
        assert window._episode.GetLabel() == "two"
        assert window._note_key == ("one", "same")
        assert window._note.GetValue() == "first draft"
        assert "one" in window._note_caption.GetLabel()
        window.refresh(full=True)
        assert window._note.GetValue() == "first draft"
        window._host._announce.assert_called_once()
    window._on_note_blur(Mock())
    deliveries()
    window.refresh()
    saved = episode_notes.load_episode_notes()
    assert episode_notes.episode_level_note(saved, "one", "same").text == "first draft"
    assert episode_notes.episode_level_note(saved, "two", "same").text == "second note"
    assert window._note_key == ("two", "same")
    assert window._note.GetValue() == "second note"


def test_full_refresh_cannot_replace_unsaved_text_in_same_episode(window):
    window._note.SetValue("not yet saved")
    window.refresh(full=True)
    assert window._note.GetValue() == "not yet saved"


def test_no_repeated_error_or_stale_progress_while_new_metadata_is_missing(
    window, monkeypatch, deliveries
):
    window._note.SetValue("unfinished")
    controller = window._controller()
    controller.state = PodcastPlaybackState(PodcastPlayerState.PLAYING, "missing", "ep", "Next")
    monkeypatch.setattr(episode_notes, "set_episode_level_note", Mock(side_effect=OSError("busy")))
    for second in (8, 9, 10):
        controller.position_ms.return_value = second * 1000
        window.refresh()
    deliveries()
    assert window._slider.GetValue() == 10
    assert window._loaded_key == window._note_key == ("one", "same")
    assert window._episode.GetLabel() == "one"
    assert window._note.GetValue() == "unfinished"
    window._host._announce.assert_called_once_with("Your note could not be saved.")


def test_failed_deletion_retries_on_reopen_and_never_deletes_another_note(
    window, monkeypatch, deliveries
):
    episode_notes.set_episode_level_note("one", "same", "old")
    episode_notes.set_episode_level_note("two", "same", "other")
    window.refresh(full=True)
    assert window._note.GetValue() == "old"
    window._note.SetValue("")
    with monkeypatch.context() as patch:
        locked = Mock(side_effect=OSError("full"))
        patch.setattr(episode_notes, "set_episode_level_note", locked)
        window._on_note_blur(Mock())
        deliveries()
        window._controller().state = PodcastPlaybackState(
            PodcastPlayerState.PLAYING, "two", "same", "two"
        )
        window.refresh()
        window.refresh()
        locked.assert_called_once_with("one", "same", "")
    window.refresh(full=True)
    saved = episode_notes.load_episode_notes()
    assert episode_notes.episode_level_note(saved, "one", "same") is None
    assert episode_notes.episode_level_note(saved, "two", "same").text == "other"
    assert window._note.GetValue() == "other"
    assert window._note_caption.GetLabel() == "&Your note:"


def test_unchanged_draft_does_not_overwrite_another_windows_newer_note(window):
    episode_notes.set_episode_level_note("one", "same", "added elsewhere")
    window._on_note_blur(Mock())
    window._controller().state = PodcastPlaybackState(
        PodcastPlayerState.PLAYING, "two", "same", "two"
    )
    window.refresh()
    saved = episode_notes.load_episode_notes()
    assert episode_notes.episode_level_note(saved, "one", "same").text == "added elsewhere"
    window._host._announce.assert_not_called()


@pytest.fixture
def deliveries(monkeypatch, window):
    from queue import Queue

    ready = Queue()
    monkeypatch.setattr("quill.stability.task_manager.call_ui_safely", ready.put)
    yield lambda: ready.get(timeout=5)()
    pool = getattr(window._host, "_podcast_record_tasks", None)
    if pool is not None:
        pool.shutdown()


def test_tab_keeps_playback_responsive_during_a_note_write(window, monkeypatch, deliveries):
    from threading import Event, get_ident

    caller = get_ident()
    entered, release = Event(), Event()
    original = episode_notes.set_episode_level_note

    def slow(*args):
        assert get_ident() != caller
        entered.set()
        assert release.wait(5)
        return original(*args)

    monkeypatch.setattr(episode_notes, "set_episode_level_note", slow)
    window._note.SetValue("first")
    event = Mock()
    try:
        window._on_note_blur(event)
        event.Skip.assert_called_once()
        assert entered.wait(1)
        window._controller().state = PodcastPlaybackState(
            PodcastPlayerState.PLAYING, "two", "same", "two"
        )
        window._controller().volume_percent = 81
        window.refresh()
        assert window._volume.GetValue() == 81
        assert "one" in window._note_caption.GetLabel()
        assert window._episode.GetLabel() == "two"
        assert window._note_key == ("one", "same")
        window._host._announce.assert_not_called()
    finally:
        release.set()
    deliveries()
    assert window._note_key == ("two", "same")
    assert window._note.GetValue() == ""
    assert window._note_caption.GetLabel() == "&Your note:"
    saved = episode_notes.load_episode_notes()
    assert episode_notes.episode_level_note(saved, "one", "same").text == "first"
    assert episode_notes.episode_level_note(saved, "two", "same") is None


def test_tab_twice_reverting_while_first_save_is_in_flight(window, deliveries):
    window._note.SetValue("first")
    window._on_note_blur(Mock())
    window._on_note_blur(Mock())
    window._note.SetValue("")
    window._on_note_blur(Mock())
    deliveries()
    window._host._announce.assert_not_called()
    deliveries()
    window._host._announce.assert_called_once_with("Note removed.")
    assert not episode_notes.load_episode_notes()


def test_tab_save_completion_does_not_overwrite_new_typing(window, deliveries):
    window._note.SetValue("first")
    window._on_note_blur(Mock())
    window._note.SetValue("new draft")
    deliveries()
    window.refresh(full=True)
    assert window._note.GetValue() == "new draft"
    window._host._announce.assert_not_called()
    window._on_note_blur(Mock())
    deliveries()
    assert episode_notes.load_episode_notes()[0].text == "new draft"


def test_tab_reply_after_close_keeps_the_write_without_touching_the_window(window, deliveries):
    window._note.SetValue("last")
    window._on_note_blur(Mock())
    window._host._cast_closed = True
    window._note.reset_mock()
    deliveries()
    window._host._announce.assert_not_called()
    window._note.GetValue.assert_not_called()
    assert episode_notes.load_episode_notes()[0].text == "last"


def test_failed_queued_revert_can_retry_even_when_it_matches_the_old_text(
    window, deliveries, monkeypatch
):
    original = episode_notes.set_episode_level_note

    def save(show, episode, text):
        if not text:
            raise OSError("busy")
        return original(show, episode, text)

    with monkeypatch.context() as patch:
        patch.setattr(episode_notes, "set_episode_level_note", save)
        window._note.SetValue("first")
        window._on_note_blur(Mock())
        window._note.SetValue("")
        window._on_note_blur(Mock())
        deliveries()
        deliveries()
        assert episode_notes.load_episode_notes()[0].text == "first"
        window._host._announce.assert_called_once_with("Your note could not be saved.")
    window._on_note_blur(Mock())
    deliveries()
    assert not episode_notes.load_episode_notes()
    assert window._note_caption.GetLabel() == "&Your note:"


def test_episode_change_without_blur_saves_to_the_previous_episode_off_the_ui_thread(
    window, monkeypatch, deliveries
):
    """#4692 (#2438): the draft is written to its own episode, never blocking the UI."""
    from threading import get_ident

    caller = get_ident()
    seen = []
    original = episode_notes.set_episode_level_note

    def record(*args):
        seen.append((get_ident() != caller, args))
        return original(*args)

    monkeypatch.setattr(episode_notes, "set_episode_level_note", record)
    window._note.SetValue("typed, then the episode changed")
    window._controller().state = PodcastPlaybackState(
        PodcastPlayerState.PLAYING, "two", "same", "two"
    )
    window.refresh()
    assert seen == [] or seen[0][0]  # never on the calling (UI) thread
    deliveries()
    window.refresh()
    assert seen == [(True, ("one", "same", "typed, then the episode changed"))]
    saved = episode_notes.load_episode_notes()
    assert (
        episode_notes.episode_level_note(saved, "one", "same").text
        == "typed, then the episode changed"
    )
    assert episode_notes.episode_level_note(saved, "two", "same") is None
    assert window._note_key == ("two", "same")
    assert window._note.GetValue() == ""
    window._note.SetFocus.assert_not_called()
    window._host._announce.assert_called_once_with("Note saved.")
