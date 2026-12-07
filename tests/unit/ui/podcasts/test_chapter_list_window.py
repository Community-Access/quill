"""The Chapter List window, driven with a fake player (Podcast PR 5)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from tests.wx_session import shared_wx_app


@pytest.fixture
def wx_app():
    yield wx.GetApp() or shared_wx_app()


class _Player:
    def __init__(self) -> None:
        self.position = 0
        self.said: list[str] = []
        self.seeks: list[int] = []
        self.paused = 0

    def play_from(self, ms: int) -> None:
        self.seeks.append(ms)
        self.position = ms


@pytest.fixture
def window(wx_app):
    from quill.ui.podcasts.chapter_list_window import ChapterListSource, ChapterListWindow

    player = _Player()
    chapters = [
        SimpleNamespace(title="Intro", start_ms=0),
        SimpleNamespace(title="Listener mail", start_ms=754_000),
        SimpleNamespace(title="Interview", start_ms=1_144_000),
    ]
    parent = wx.Frame(None)
    source = ChapterListSource(
        episode_title="Thursday",
        chapters=lambda: chapters,
        position_ms=lambda: player.position,
        duration_ms=lambda: 2_000_000,
        play_from=player.play_from,
        announce=player.said.append,
        pause=lambda: setattr(player, "paused", player.paused + 1),
        episode_url="https://e.example/ep",
        skip_state=SimpleNamespace(toggle=lambda i: True),
    )
    win = ChapterListWindow(parent, source=source)
    win.player = player  # type: ignore[attr-defined]
    yield win
    win._timer.Stop()
    win.frame.Destroy()
    parent.Destroy()


def _only(window, index: int) -> None:
    for selected in list(window.list.GetSelections()):
        window.list.Deselect(selected)
    window.list.SetSelection(index)


def test_rows_read_title_first_and_follow_playback_without_moving_the_selection(window) -> None:
    assert window.frame.GetTitle() == "Chapter List -- Thursday"
    assert window.list.GetString(1).startswith("Listener mail, 12:34, 6 minutes 30 seconds, 2 of 3")
    _only(window, 2)
    window.player.position = 800_000
    window.tick()
    assert window.list.GetString(1).endswith("playing")
    assert window.list.GetString(0).endswith("heard")
    assert list(window.list.GetSelections()) == [2]


def test_enter_plays_from_the_start_of_the_selected_chapter(window) -> None:
    _only(window, 1)

    class Key:
        def GetKeyCode(self) -> int:
            return wx.WXK_RETURN

        def HasAnyModifiers(self) -> bool:
            return False

        def Skip(self) -> None:
            raise AssertionError("Enter should be handled")

    window._on_key(Key())
    assert window.player.seeks == [754_000]
    assert window.player.said[-1] == "Playing Listener mail"


def test_play_only_stops_at_the_end_and_loop_returns_to_the_start(window) -> None:
    _only(window, 1)
    window.play_only()
    window.player.position = 1_150_000
    window.tick()
    assert window.player.paused == 1
    window.play_only(loop=True)
    window.player.position = 1_200_000
    window.tick()
    assert window.player.seeks[-1] == 754_000


def test_mark_heard_acts_on_every_selected_chapter(window) -> None:
    window.list.SetSelection(0)
    window.list.SetSelection(1)
    window.mark_heard(True)
    assert window.list.GetString(0).endswith("heard")
    assert window.list.GetString(1).endswith("heard")
    assert window.player.said[-1] == "2 chapters marked heard"
    window.mark_heard(False)
    assert not window.list.GetString(0).endswith("heard")


def test_skip_now_only_skips_the_chapter_that_is_playing(window) -> None:
    window.player.position = 800_000
    _only(window, 0)
    window.skip_now()
    assert "not the chapter playing" in window.player.said[-1]
    _only(window, 1)
    window.skip_now()
    assert window.player.seeks[-1] == 1_144_000


def test_the_context_menu_has_lettered_groups_and_multi_select_disables_single_verbs(
    window,
) -> None:
    window.list.SetSelection(0)
    window.list.SetSelection(1)
    menu = window.build_menu()
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
    assert labels == ["&Play", "&Skip", "S&hare", "&Transcript", "&Audio", "&Details..."]
    assert not menu.FindItemByPosition(5).IsEnabled()
    audio = menu.FindItemByPosition(4).GetSubMenu()
    assert audio.FindItemByPosition(2).IsEnabled()  # Join needs several
    menu.Destroy()


def test_stop_skipping_any_clears_the_marks(window) -> None:
    cleared: list[int] = []
    window._source.skip_state.clear = lambda: cleared.append(1)
    window.clear_skip_marks()
    assert cleared == [1]
    assert window.player.said[-1] == "No chapters are being skipped"


def test_a_chapters_transcript_is_copied_from_the_episodes_own(window) -> None:
    from quill.core.podcasts.transcripts import TranscriptCue
    from quill.ui.podcasts import chapter_list_actions as act

    window._source.cues = lambda: [
        TranscriptCue(754_000, 760_000, "Dear host", "Ann"),
        TranscriptCue(900_000, 905_000, "More mail"),
        TranscriptCue(1_200_000, 1_205_000, "Interview starts"),
    ]
    copied: list[str] = []
    window._copy = lambda text, said: copied.append(text)
    act.copy_transcript(window, window._rows[1])
    assert copied == ["Ann: Dear host" + chr(10) + "More mail"]


def test_making_a_transcript_asks_for_a_downloaded_episode_first(window) -> None:
    from quill.ui.podcasts import chapter_list_actions as act

    act.make_transcript(window, window._rows[1])
    assert window.player.said[-1].startswith("Download this episode first")


def test_escape_cancels_work_in_flight_and_otherwise_falls_through(window) -> None:
    from quill.ui.podcasts.chapter_list_actions import Job

    class Esc:
        skipped = False

        def GetKeyCode(self) -> int:
            return wx.WXK_ESCAPE

        def HasAnyModifiers(self) -> bool:
            return False

        def Skip(self) -> None:
            self.skipped = True

    idle = Esc()
    window._on_key(idle)
    assert idle.skipped
    window.job = Job()
    busy = Esc()
    window._on_key(busy)
    assert not busy.skipped and window.job.cancel.is_set()
    assert window.player.said[-1] == "Cancelling."


def test_the_ai_menu_is_only_offered_when_ai_help_is_on(window) -> None:
    def labels() -> list[str]:
        menu = window.build_menu()
        found = [item.GetItemLabel() for item in menu.GetMenuItems()]
        menu.Destroy()
        return found

    window.list.SetSelection(0)
    assert "A&I" not in labels()
    window._source.ai_on = lambda: True
    assert "A&I" in labels()


def test_summarising_sends_only_the_chapters_words_and_caches_the_answer(
    window, monkeypatch, tmp_path
) -> None:
    from quill.core.podcasts.transcripts import TranscriptCue
    from quill.ui.podcasts import chapter_list_ai as ai

    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    window._source.cues = lambda: [TranscriptCue(760_000, 761_000, "Dear host")]
    window._source.show_id, window._source.episode_guid = "s", "g"
    sent: list[str] = []
    shown: list[tuple[str, str]] = []
    window._source.ai_ask = lambda prompt, done: (
        (sent.append(prompt), done("A summary."))[1] or True
    )
    window._source.show_answer = lambda title, text: shown.append((title, text))
    ai.summarise(window, [window._rows[1]])
    ai.summarise(window, [window._rows[1]])
    assert len(sent) == 1 and "Dear host" in sent[0] and "Listener mail, 12:34" in sent[0]
    assert shown == [("Summary of Listener mail", "A summary.")] * 2


def test_a_cited_time_is_offered_in_minutes_and_seconds(window, monkeypatch) -> None:
    from quill.ui.podcasts import chapter_list_ai as ai

    seen: list[list[str]] = []

    class Choice:
        def __init__(self, _p, _m, _t, labels) -> None:
            seen.append(labels)

        def GetSelection(self) -> int:
            return 0

        def Destroy(self) -> None:
            pass

    monkeypatch.setattr(ai.wx, "SingleChoiceDialog", Choice)
    window._show = lambda _dialog, _name: ai.wx.ID_CANCEL
    ai._offer_jump(window, [61_000])
    assert seen == [["1:01"]]


def test_a_failed_cut_leaves_no_scratch_part_files_behind(window, monkeypatch, tmp_path) -> None:
    """Joining cuts to ``.quill-part-N`` beside the target; a cut that dies part-way
    (or a cancel) must not leave those in the listener's folder."""
    from quill.core.podcasts import chapter_audio as ca
    from quill.ui.podcasts import chapter_list_actions as act

    audio = tmp_path / "ep.mp3"
    audio.write_bytes(b"x")
    target = tmp_path / "out" / "joined.mp3"
    target.parent.mkdir()
    monkeypatch.setattr(act, "_audio_path", lambda _w: audio)
    monkeypatch.setattr(act, "_ask_file", lambda *_a, **_k: target)
    monkeypatch.setattr(act, "_say_later", lambda *_a, **_k: None)
    ran: list[object] = []
    monkeypatch.setattr(act, "_spawn", lambda _w, _n, work, _d: ran.append(work))

    def cut(_src, piece, *_a, **_k):
        piece.write_bytes(b"partial")
        if piece.name.startswith(".quill-part-2"):
            raise ca.ChapterAudioError("ffmpeg failed")
        return piece

    monkeypatch.setattr(ca, "cut_chapter", cut)
    act.save_chapters(window, list(window._rows[:3]), fmt=ca.FORMAT_MP3, join=True)

    with pytest.raises(ca.ChapterAudioError):
        ran[0](act.Job())
    assert list(target.parent.iterdir()) == []
