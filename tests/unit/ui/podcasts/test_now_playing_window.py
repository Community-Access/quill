"""Now Playing (qc.md section 5) and the Notes reader (5c), driven with a fake host.

A real ``wx.App`` and real controls, because the promises are about controls:
the slider's keys seek and speak a time, the playing chapter is marked without
moving the cursor, Tab in the notes lands on a link and says its title, the
Copy Notes button copies in the remembered format.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.ui.podcasts.player_controller import PodcastPlaybackState, PodcastPlayerState
from tests.wx_session import shared_wx_app

NOTES = (
    "<h2>This week</h2>"
    '<p>We talk to <a href="https://example.com/guest">Jane &amp; Co</a> at 0:40.</p>'
    "<h3>Later</h3><p>Nothing more.</p>"
)


class _Controller:
    def __init__(self) -> None:
        self.state = PodcastPlaybackState(
            PodcastPlayerState.PLAYING, "show", "ep", "Thursday's episode"
        )
        self._position = 30_000
        self._length = 1_800_000
        self.volume_percent = 70
        self.muted = False
        self.seeks: list[int] = []

    def position_ms(self) -> int:
        return self._position

    def length_ms(self) -> int:
        return self._length

    def seek(self, ms: int) -> None:
        self.seeks.append(ms)
        self._position = ms

    def set_volume(self, percent: int) -> None:
        self.volume_percent = percent


def _library() -> SimpleNamespace:
    episode = SimpleNamespace(
        guid="ep", title="Thursday's episode", description=NOTES, audio_url=""
    )
    show = SimpleNamespace(
        title="The Daily",
        is_favorite=False,
        find_episode=lambda guid: episode if guid == "ep" else None,
        tags=None,
        feed_url="https://daily.example/feed",
    )
    return SimpleNamespace(
        find_show=lambda show_id: show if show_id == "show" else None,
        queue=[],
        settings=SimpleNamespace(speed=1.0),
        effective_settings=lambda _show: SimpleNamespace(speed=1.0),
    )


@pytest.fixture
def host(wx_app, tmp_path, monkeypatch):
    from quill.core.podcasts import episode_notes as notes

    monkeypatch.setattr(notes, "episode_notes_path", lambda: tmp_path / "notes.json")
    frame = wx.Frame(None, title="QUILL Cast")
    calls: list[str] = []
    said: list[str] = []
    chapters = [
        SimpleNamespace(title="Introduction", start_ms=0),
        SimpleNamespace(title="The main story", start_ms=20_000),
        SimpleNamespace(title="Credits", start_ms=1_700_000),
    ]
    host = SimpleNamespace(
        frame=frame,
        _wx=wx,
        _windows=None,
        _announce=said.append,
        announcements=said,
        calls=calls,
        _podcast_controller=_Controller(),
        _podcast_library=_library(),
        _podcast_current_chapters=chapters,
        _podcast_history=SimpleNamespace(notes_copy_format="plain", switch_to_now_playing=False),
        _save_podcast_history=lambda: calls.append("save_history"),
        _sleep_timer_controller=SimpleNamespace(
            is_active=False, is_end_of_episode=False, remaining_seconds=0
        ),
        _show_modal_dialog=None,
        _keep_menu_ids=lambda *ids: None,
        podcast_toggle_play_pause=lambda: calls.append("play_pause"),
        podcast_stop=lambda: calls.append("stop"),
        podcast_next_chapter=lambda: calls.append("next_chapter"),
        podcast_previous_chapter=lambda: calls.append("previous_chapter"),
        podcast_mute_toggle=lambda: calls.append("mute"),
        open_sleep_timer_dialog=lambda: calls.append("sleep_dialog"),
        sleep_timer_end_of_episode=lambda: calls.append("sleep_end"),
        extend_sleep_timer_command=lambda: calls.append("sleep_extend"),
        _on_favorite_toggle=lambda: calls.append("favorite"),
        podcast_mark_played_and_next=lambda: calls.append("mark_played"),
        open_podcast_episode_extras=lambda: calls.append("about"),
        _refresh_statusbar=lambda: calls.append("statusbar"),
    )
    yield host
    window = getattr(host, "_now_playing_window", None)
    if window is not None:
        window.destroy()
    frame.Destroy()


@pytest.fixture
def wx_app():
    app = wx.GetApp() or shared_wx_app()
    yield app


def _open(host: Any):
    from quill.ui.podcasts.now_playing_window import open_now_playing

    return open_now_playing(host, focus=False)


def test_playback_letter_is_dispatched_from_now_playing(host) -> None:
    window = _open(host)
    routed: list[int] = []
    host._on_winamp_char_hook = lambda event: routed.append(event.GetKeyCode())
    event = SimpleNamespace(GetKeyCode=lambda: ord("C"))
    window._on_player_key(event)
    assert routed == [ord("C")]


def test_the_window_loads_the_playing_episode_its_chapters_and_its_notes(host) -> None:
    window = _open(host)

    assert window._podcast.GetLabel() == "The Daily"
    assert window._episode.GetLabel() == "Thursday's episode"
    assert window._time.GetLabel() == "0:30 of 30:00"
    assert window._chapters.GetItemCount() == 3
    assert window._chapters_caption.GetLabel() == "&Chapters (3):"
    assert window._chapters.GetItemText(1, 3) == "playing"  # 30 s is in "The main story"
    assert window._chapters.GetFirstSelected() == -1  # the cursor was not moved
    assert window.notes.document.headings[0].text == "This week"
    assert window.notes.links_btn.GetName() == "Links, 1 in these notes"
    assert window._play.GetLabel() == "Pa&use"
    assert window.frame.GetTitle() == "Now Playing"
    assert host.announcements == []  # nothing announced on open (GATE-13)


def test_the_window_is_made_once_and_hidden_on_close_so_its_number_holds(host) -> None:
    first = _open(host)
    first.frame.Close()
    assert not first.frame.IsShown()
    assert first._tick.IsRunning() is False

    second = _open(host)

    assert second is first
    assert second.frame.IsShown()


def test_the_slider_keys_seek_and_say_the_time(host) -> None:
    window = _open(host)
    window._slider.SetFocus()
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_RIGHT)

    window._on_slider_key(event)

    assert host._podcast_controller.seeks == [35_000]
    assert host.announcements[-1] == "35 seconds"
    event.SetKeyCode(wx.WXK_PAGEUP)
    window._on_slider_key(event)
    assert host._podcast_controller.seeks[-1] == 65_000
    event.SetKeyCode(wx.WXK_END)
    window._on_slider_key(event)
    assert host._podcast_controller.seeks[-1] == 1_799_000


def test_the_slider_reads_as_a_time_not_a_percentage(host) -> None:
    """Jeff, 2026-11-27: "Position reads as a percentage"."""
    window = _open(host)
    window._slider.SetValue(754)

    accessible = getattr(window._slider, "_quill_time_accessible", None)
    if accessible is None:
        pytest.skip("this wx build has no accessibility support")
    assert accessible.GetName(0) == (wx.ACC_OK, "Position")
    assert accessible.GetValue(0) == (wx.ACC_OK, "12 minutes 34 of 30 minutes")


def test_the_now_playing_menu_has_where_am_i_and_time_remaining(host) -> None:
    host._menu_label = lambda title, command: (
        f"{title}	"
        + {
            "podcasts.where_am_i": "Ctrl+Shift+W",
            "podcasts.time_remaining": "Ctrl+Shift+T",
        }[command]
    )
    host.say_where_am_i = lambda: host.calls.append("where")
    host.say_time_remaining = lambda: host.calls.append("left")
    window = _open(host)
    menu = window.frame.GetMenuBar().GetMenu(0)
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
    assert "&Where Am I?	Ctrl+Shift+W" in labels
    assert "Time &Remaining	Ctrl+Shift+T" in labels


def test_the_transport_buttons_call_the_hosts_verbs(host) -> None:
    window = _open(host)
    for button, verb in (
        (window._play, "play_pause"),
        (window._stop, "stop"),
        (window._prev_chapter, "previous_chapter"),
        (window._next_chapter, "next_chapter"),
        (window._mute, "mute"),
        (window._sleep_set, "sleep_dialog"),
        (window._sleep_end, "sleep_end"),
        (window._sleep_extend, "sleep_extend"),
        (window._played, "mark_played"),
        (window._about, "about"),
    ):
        host.calls.clear()
        event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
        button.ProcessEvent(event)
        assert verb in host.calls, verb


def test_forward_and_back_skip_thirty_seconds_and_say_where_you_are(host) -> None:
    window = _open(host)

    window._skip(30_000)
    assert host._podcast_controller.seeks[-1] == 60_000
    assert host.announcements[-1] == "1 minute"
    window._skip(-30_000)
    assert host._podcast_controller.seeks[-1] == 30_000


def test_the_playing_chapter_follows_playback_without_moving_the_cursor(host) -> None:
    window = _open(host)
    window._chapters.Select(0)
    host._podcast_controller._position = 1_750_000

    window.refresh()

    assert window._chapters.GetItemText(2, 3) == "playing"
    assert window._chapters.GetItemText(1, 3) == ""
    assert window._chapters.GetFirstSelected() == 0


def test_enter_on_a_chapter_jumps_there_and_says_it(host) -> None:
    window = _open(host)
    window._chapters.Select(2)

    window._jump_to_chapter()

    assert host._podcast_controller.seeks[-1] == 1_700_000
    assert host.announcements[-1] == "Chapter: Credits"


def test_the_paused_state_relabels_the_button_and_the_mute_toggles_its_label(host) -> None:
    window = _open(host)
    host._podcast_controller.state = PodcastPlaybackState(
        PodcastPlayerState.PAUSED, "show", "ep", "Thursday's episode"
    )
    host._podcast_controller.muted = True

    window.refresh()

    assert window._play.GetLabel() == "Res&ume"
    assert window._mute.GetLabel() == "Un&mute"


def test_nothing_playing_says_so_and_dims_the_episode_buttons(host) -> None:
    host._podcast_controller.state = PodcastPlaybackState(
        PodcastPlayerState.STOPPED, None, None, ""
    )
    window = _open(host)

    assert window._podcast.GetLabel() == "Nothing is playing."
    assert not window._played.IsEnabled()
    assert not window._slider.IsEnabled()
    assert window.notes.field.GetValue() == "This episode has no show notes."


def test_the_timestamp_in_the_notes_seeks_the_episode(host) -> None:
    window = _open(host)
    span = window.notes.document.timestamps[0]
    window.notes.field.SetSelection(span.start, span.end)

    assert window.notes._activate_span() is True
    assert host._podcast_controller.seeks[-1] == 40_000
    assert host.announcements[-1] == "At 40 seconds."


def test_your_note_is_saved_on_blur_and_read_back(host, monkeypatch) -> None:
    from queue import Queue

    from quill.core.podcasts import episode_notes as notes

    window = _open(host)
    window._note.SetValue("Second half is the good half.")
    event = wx.FocusEvent(wx.wxEVT_KILL_FOCUS)

    ready = Queue()
    monkeypatch.setattr("quill.stability.task_manager.call_ui_safely", ready.put)
    window._on_note_blur(event)
    try:
        ready.get(timeout=5)()
    finally:
        host._podcast_record_tasks.shutdown()

    assert host.announcements[-1] == "Note saved."
    kept = notes.episode_level_note(notes.load_episode_notes(), "show", "ep")
    assert kept is not None and kept.text == "Second half is the good half."
    window._on_note_blur(event)  # unchanged: nothing said
    assert host.announcements[-1] == "Note saved."
    window.refresh(full=True)
    assert window._note.GetValue() == "Second half is the good half."


@pytest.fixture
def deliveries(monkeypatch, host):
    """Wait for the ordered worker's result, delivered to the UI thread, without sleeping."""
    from queue import Queue

    ready = Queue()
    monkeypatch.setattr("quill.stability.task_manager.call_ui_safely", ready.put)
    yield lambda: ready.get(timeout=5)()
    pool = getattr(host, "_podcast_record_tasks", None)
    if pool is not None:
        pool.shutdown()


def test_episode_change_saves_the_current_draft_before_loading_the_next_note(
    host, deliveries
) -> None:
    from quill.core.podcasts import episode_notes as notes

    window = _open(host)
    window._note.SetValue("Keep this draft.")
    next_episode = SimpleNamespace(
        guid="next", title="Friday's episode", description="<p>Next notes.</p>", audio_url=""
    )
    next_show = SimpleNamespace(
        title="The Daily",
        is_favorite=False,
        find_episode=lambda guid: next_episode if guid == "next" else None,
        tags=None,
        feed_url="https://daily.example/feed",
    )
    original_find_show = host._podcast_library.find_show
    host._podcast_library.find_show = lambda show_id: (
        next_show if show_id == "next-show" else original_find_show(show_id)
    )
    host._podcast_controller.state = PodcastPlaybackState(
        PodcastPlayerState.PLAYING, "next-show", "next", "Friday's episode"
    )

    window.refresh()
    assert window._note_key == ("show", "ep")  # held until the write lands
    deliveries()
    window.refresh()

    kept = notes.episode_level_note(notes.load_episode_notes(), "show", "ep")
    assert kept is not None and kept.text == "Keep this draft."
    assert window._note_key == ("next-show", "next")
    assert window._note.GetValue() == ""
    assert window._episode.GetLabel() == "Friday's episode"


def test_failed_save_keeps_the_current_draft_and_episode_during_refresh(
    host, monkeypatch, deliveries
) -> None:
    from quill.core.podcasts import episode_notes as notes

    window = _open(host)
    window._note.SetValue("Unsaved draft.")
    monkeypatch.setattr(
        notes,
        "set_episode_level_note",
        lambda *_args: (_ for _ in ()).throw(OSError("disk full")),
    )
    host._podcast_controller.state = PodcastPlaybackState(
        PodcastPlayerState.PLAYING, "other-show", "other-episode", "Other episode"
    )

    window.refresh()
    deliveries()  # the failure arrives from the worker

    assert window._loaded_key == ("show", "ep")
    assert window._note_key == ("show", "ep")
    assert window._note.GetValue() == "Unsaved draft."
    assert window._episode.GetLabel() == "Thursday's episode"
    assert host.announcements[-1] == "Your note could not be saved."


def test_the_copy_format_chosen_from_the_button_menu_is_remembered(host, monkeypatch) -> None:
    from tests.real_output_guard import FakeClipboard

    clipboard = FakeClipboard()  # never the machine's: another worker may be reading it
    monkeypatch.setattr(wx, "TheClipboard", clipboard)
    window = _open(host)

    window.notes._copy_as("markdown")

    assert clipboard.text

    assert host._podcast_history.notes_copy_format == "markdown"
    assert "save_history" in host.calls
    assert host.announcements[-1].startswith("Copied the show notes as markdown")


def test_the_sleep_timer_readout_follows_the_controller(host) -> None:
    window = _open(host)
    host._sleep_timer_controller.is_active = True
    host._sleep_timer_controller.remaining_seconds = 125

    window.refresh()

    assert window._sleep.GetLabel() == "Sleep timer: 2:05 left"
    assert window._sleep_extend.IsEnabled()


def test_the_speed_choice_applies_the_speed_through_the_shared_verb(host, monkeypatch) -> None:
    import quill.ui.podcasts.speed as speed

    applied: list[float] = []
    monkeypatch.setattr(speed, "apply_speed", lambda h, value: applied.append(value))
    monkeypatch.setattr(speed, "current_speed", lambda h: 1.0)
    window = _open(host)
    window._speed.SetSelection(window._speeds.index(1.5))

    window._on_speed()

    assert applied == [1.5]


def test_the_volume_slider_sets_the_volume_and_leaves_speech_to_the_slider(host) -> None:
    window = _open(host)
    window._volume.SetValue(40)
    before = list(host.announcements)

    window._on_volume()

    assert host._podcast_controller.volume_percent == 40
    assert host.announcements == before, "the slider already speaks its own value"


def test_the_favorite_button_names_its_object_and_toggles(host) -> None:
    window = _open(host)
    assert window._favorite.GetLabel() == "Add to F&avorites"
    show = host._podcast_library.find_show("show")

    def toggle() -> None:
        show.is_favorite = not show.is_favorite

    host._on_favorite_toggle = toggle
    window._on_favorite()

    assert window._favorite.GetLabel() == "Remove from F&avorites"


# -- the Notes reader on its own ------------------------------------------------------


@pytest.fixture
def reader(wx_app):
    from quill.ui.notes_reader import NotesReader

    frame = wx.Frame(None)
    panel = wx.Panel(frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    said: list[str] = []
    seeks: list[int] = []
    reader = NotesReader(panel, sizer, announce=said.append, on_seek=seeks.append)
    reader.said = said  # type: ignore[attr-defined]
    reader.seeks = seeks  # type: ignore[attr-defined]
    reader.set_notes(NOTES, title="Thursday's episode", podcast="The Daily")
    yield reader
    frame.Destroy()


class _Key:
    def __init__(self, code: int, *, alt: bool = False, shift: bool = False) -> None:
        self.code, self.alt, self.shift = code, alt, shift
        self.skipped = False

    def GetKeyCode(self) -> int:
        return self.code

    def ShiftDown(self) -> bool:
        return self.shift

    def ControlDown(self) -> bool:
        return False

    def AltDown(self) -> bool:
        return self.alt

    def Skip(self) -> None:
        self.skipped = True


def test_links_and_times_are_not_tab_stops_so_one_tab_leaves_the_notes(reader) -> None:
    """Podcast PR 4: the notes are ordinary text; Tab is never consumed."""
    assert not hasattr(reader, "_move_span")
    span = reader._spans[0]
    reader.field.SetSelection(span.start, span.start)
    for shift in (False, True):
        key = _Key(wx.WXK_TAB, shift=shift)
        reader._on_key(key)
        assert key.skipped
        assert reader.field.GetInsertionPoint() == span.start


def test_enter_on_a_link_or_a_time_still_acts_with_the_caret_on_it(reader) -> None:
    time_span = reader.document.timestamps[0]
    reader.field.SetInsertionPoint(time_span.start)
    reader._on_key(_Key(wx.WXK_RETURN))
    assert reader.seeks == [time_span.ms]


def test_alt_c_opens_the_chapter_list_only_when_the_host_gave_one(reader) -> None:
    key = _Key(ord("C"), alt=True)
    reader._on_key(key)
    assert key.skipped
    opened: list[int] = []
    reader._on_chapters = lambda: opened.append(1)
    key = _Key(ord("C"), alt=True)
    reader._on_key(key)
    assert opened == [1] and not key.skipped


def test_chapters_turn_matching_rows_into_title_first_headers(reader) -> None:
    html = (
        "<p>Intro text.</p><p>0:40 Listener mail</p><p>5:00 The interview - with Jane</p>"
        "<p>9:00 Not a chapter</p>"
    )
    chapters = [
        SimpleNamespace(start_ms=40_000, title="Listener mail"),
        SimpleNamespace(start_ms=300_000, title="The interview"),
    ]
    reader.set_notes(html, title="t", podcast="p")
    reader.set_chapters(chapters)
    text = reader.document.text
    assert "Listener mail, 0:40" in text and "The interview, 5:00" in text
    assert "0:40 Listener mail" not in text
    assert "9:00 Not a chapter" in text
    assert [h.text for h in reader.document.headings] == [
        "Listener mail, 0:40",
        "The interview, 5:00",
    ]
    assert reader.field.GetValue() == text


def test_headers_off_leaves_the_notes_as_written(reader) -> None:
    reader._chapter_headers = lambda: False
    reader.set_notes("<p>0:40 Listener mail</p>", title="t2", podcast="p")
    reader.set_chapters([SimpleNamespace(start_ms=40_000, title="Listener mail")])
    assert reader.document.text == "0:40 Listener mail"


def test_h_and_shift_h_move_between_headings_and_say_the_level(reader) -> None:
    reader.field.SetInsertionPoint(0)
    reader._move_heading(backwards=False)
    assert reader.said[-1] == "Heading level 3, Later"
    reader._move_heading(backwards=True)
    assert reader.said[-1] == "Heading level 2, This week"
    reader._move_heading(backwards=True)
    assert reader.said[-1] == "No previous heading."


def test_find_counts_the_matches_and_f3_moves_on(reader) -> None:
    reader._find_text = "jane"
    reader._find_at = -1
    reader.find_next(say_count=1)
    assert reader.said[-1] == "1 match. Line 2"
    reader.find_next()
    assert reader.said[-1] == "Wrapped to the top. Line 2"


def test_enter_on_a_timestamp_hands_the_milliseconds_to_the_host(reader) -> None:
    span = reader.document.timestamps[0]
    reader.field.SetSelection(span.start, span.end)
    assert reader._activate_span() is True
    assert reader.seeks == [40_000]


def test_the_links_list_is_the_unique_links_with_their_titles(reader) -> None:
    links = reader.links()
    assert [(link.text, link.url) for link in links] == [("Jane & Co", "https://example.com/guest")]
    assert reader.links_btn.IsEnabled()


def test_empty_notes_disable_the_buttons_and_say_so(reader) -> None:
    reader.set_notes("", title="x")
    assert reader.field.GetValue() == "This episode has no show notes."
    assert not reader.links_btn.IsEnabled()
    assert not reader.copy_btn.IsEnabled()
    assert reader._spans == []


def test_ctrl_2_brings_back_the_episode_that_started_while_it_was_hidden(host) -> None:
    """Chris, 2026-11-19: Enter on a podcast or a Queue row played it, and Ctrl+2
    showed Now Playing without it. Ctrl+2, Ctrl+Tab and the Window menu show a
    hidden window through the shared window list, which never ran the window's
    own show() -- the only thing that loads what is playing and starts the clock."""
    from quill.ui.window_menu import WindowManager

    host._windows = WindowManager(wx)
    host._windows.register(host.frame, "QUILL Cast")  # window 1, as in the app
    window = _open(host)
    window.hide()  # hidden, as after any visit
    assert not window.frame.IsShown()

    # A different episode starts while the window is hidden.
    later = SimpleNamespace(guid="ep2", title="Friday's episode", description="", audio_url="")
    show = host._podcast_library.find_show("show")
    first = show.find_episode
    show.find_episode = lambda guid: later if guid == "ep2" else first(guid)
    host._podcast_controller.state = PodcastPlaybackState(
        PodcastPlayerState.PLAYING, "show", "ep2", "Friday's episode"
    )

    host._windows.activate(host._windows.key_for(window.frame))  # Ctrl+2

    assert window.frame.IsShown()
    assert window._episode.GetLabel() == "Friday's episode"
    assert window._podcast.GetLabel() == "The Daily"
    assert window._tick.IsRunning()
    window.hide()


def test_a_window_already_showing_is_not_reloaded_by_ctrl_number(host) -> None:
    from quill.ui.window_menu import WindowManager

    host._windows = WindowManager(wx)
    window = _open(host)
    loads: list[bool] = []
    window.show = lambda *, focus=True: loads.append(focus)  # type: ignore[method-assign]

    host._windows.activate(host._windows.key_for(window.frame))

    assert loads == []  # only a hidden window is brought up to date


def test_the_now_playing_field_says_what_is_playing_line_by_line(host) -> None:
    """Plan Phase 2: one read-only field, the same lines as Quill Radio's."""
    window = _open(host)
    lines = window._info.GetValue().splitlines()
    assert lines[0] == "Thursday's episode, from The Daily"
    assert lines[1] == "Chapter: The main story, 0:20, 2 of 3"
    assert lines[2] == "Position: 0:30 of 30:00, 29:30 left, 1 percent"
    assert lines[3] == "Volume 70 percent"
    assert lines[4] == "Streaming"


def test_the_now_playing_field_is_not_rewritten_under_the_caret(host, monkeypatch) -> None:
    """A value rewritten while focused is read again from the top, every second."""
    from quill.ui.podcasts import now_playing_info

    window = _open(host)
    before = window._info.GetValue()
    host._podcast_controller._position = 600_000
    monkeypatch.setattr(window._info, "HasFocus", lambda: True)
    now_playing_info.refresh_info_field(window)
    assert window._info.GetValue() == before
    now_playing_info.refresh_info_field(window, force=True)  # leaving the field
    assert "10:00 of 30:00" in window._info.GetValue()


def test_custom_speed_prompt_starts_at_the_current_speed(monkeypatch: pytest.MonkeyPatch) -> None:
    """The Custom row is already selected when the prompt opens (#3806)."""
    from quill.ui.podcasts import now_playing_window as module
    from quill.ui.podcasts import speed as speed_module

    seen: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, _msg: str, _title: str, value: str = "") -> None:
            seen["value"] = value

        def GetValue(self) -> str:
            return ""

        def Destroy(self) -> None:
            pass

    monkeypatch.setattr(module.wx, "TextEntryDialog", _Dialog)
    monkeypatch.setattr(speed_module, "current_speed", lambda _host: 1.25)
    host = SimpleNamespace(
        _announce=lambda _t: None, _show_modal_dialog=lambda _d, _t: wx.ID_CANCEL
    )
    fake = SimpleNamespace(
        frame=None,
        _host=host,
        _speeds=[0.75, 1.0, 1.25, 1.5, 3.0],
        _speed=SimpleNamespace(GetSelection=lambda: 5),
        _refresh_speed=lambda: None,
    )
    module.NowPlayingWindow._custom_speed(fake)
    assert seen["value"] == "1.25"
