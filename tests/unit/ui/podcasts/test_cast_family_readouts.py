"""QUILL Cast answers the family's listening keys as QUILL Player does (2026-12-23).

Alt+Shift+1, 2 and 3 for the times, Shift+T for the length, Shift+R for the end
of the chapter (or of the episode, with no chapters), Alt+J to repeat a jump and
Alt+Shift+7, 8 and 9 for the volume -- through Cast's real key hook, with a fake
controller and the episode's chapters where Cast keeps them.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.speech.chapters import Chapter
from quill.ui.podcasts.player_controller import PodcastPlayerState
from quill.ui.podcasts.winamp_mixin import CastWinampKeysMixin


class _Window:
    def FindFocus(self) -> None:  # noqa: N802 - wx API shape
        return None


class _Wx:
    WXK_LEFT = 314
    WXK_RIGHT = 316
    WXK_UP = 315
    WXK_DOWN = 317
    Window = _Window()


class _Controller:
    def __init__(self) -> None:
        self.state = SimpleNamespace(show_id="show", state=PodcastPlayerState.PLAYING)
        self.position = 70_000
        self.length = 600_000
        self.volume_percent = 100
        self.toggled = 0

    def position_ms(self) -> int:
        return self.position

    def length_ms(self) -> int:
        return self.length

    def seek(self, ms: int) -> None:
        self.position = ms

    def set_volume(self, percent: int) -> None:
        self.volume_percent = percent

    def toggle_play_pause(self) -> None:
        self.toggled += 1


class _Host(CastWinampKeysMixin):
    def __init__(self) -> None:
        self._wx = _Wx()
        self._controller = _Controller()
        self.said: list[str] = []
        self._announce = self.said.append
        self._podcast_current_chapters: list[Any] = []


class _Event:
    def __init__(self, code: int, **modifiers: bool) -> None:
        self._code = code
        self._modifiers = modifiers
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx API shape
        return self._code

    def ControlDown(self) -> bool:  # noqa: N802 - wx API shape
        return self._modifiers.get("ctrl", False)

    def ShiftDown(self) -> bool:  # noqa: N802 - wx API shape
        return self._modifiers.get("shift", False)

    def AltDown(self) -> bool:  # noqa: N802 - wx API shape
        return self._modifiers.get("alt", False)

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx API shape
        self.skipped = skip


def _press(host: _Host, key: str, **modifiers: bool) -> None:
    host._on_winamp_char_hook(_Event(ord(key), **modifiers))


def test_alt_shift_1_2_and_3_say_the_times() -> None:
    host = _Host()
    for digit in "123":
        _press(host, digit, shift=True, alt=True)
    assert host.said == [
        "Elapsed 1 minute 10 seconds",
        "8 minutes 50 seconds left",
        "Total length 10 minutes",
    ]


def test_shift_t_says_the_length() -> None:
    host = _Host()
    _press(host, "T", shift=True)
    assert host.said == ["Total length 10 minutes"]


def test_alt_shift_t_stays_the_transcripts_in_cast() -> None:
    """Rule 2: Cast had Alt+Shift+T first, so the readout does not take it."""
    host = _Host()
    event = _Event(ord("T"), shift=True, alt=True)
    host._on_winamp_char_hook(event)
    assert host.said == [] and event.skipped


def test_shift_r_reviews_the_end_of_the_episode_without_chapters() -> None:
    host = _Host()
    _press(host, "R", shift=True)
    assert host._controller.position == 590_000
    assert host.said == ["The last 10 seconds of the track"]


def test_shift_r_reviews_the_end_of_this_chapter_and_plays_on_from_a_pause() -> None:
    host = _Host()
    host._podcast_current_chapters = [
        Chapter(index=0, title="Intro", start_ms=0, end_ms=60_000),
        Chapter(index=1, title="News", start_ms=60_000, end_ms=300_000),
        Chapter(index=2, title="Outro", start_ms=300_000, end_ms=600_000),
    ]
    host._controller.state.state = PodcastPlayerState.PAUSED
    _press(host, "R", shift=True)
    assert host._controller.position == 290_000
    assert host.said == ["The last 10 seconds of chapter 2"]
    assert host._controller.toggled == 1


def test_alt_j_repeats_the_last_jump() -> None:
    host = _Host()
    host._last_jump_ms = 30_000
    _press(host, "J", alt=True)
    assert host._controller.position == 100_000
    assert host.said[-1].startswith("Forward 30 seconds")


def test_the_presets_set_the_volume() -> None:
    host = _Host()
    _press(host, "7", shift=True, alt=True)
    assert host._controller.volume_percent == 33
    _press(host, "9", shift=True, alt=True)
    assert host._controller.volume_percent == 100


def test_nothing_playing_is_said() -> None:
    host = _Host()
    host._controller.state.show_id = None
    _press(host, "1", shift=True, alt=True)
    assert host.said == ["Nothing is playing."]


def test_alt_shift_6_says_the_episode_title() -> None:
    host = _Host()
    host._controller.state.title = "Episode 12: Winter"
    _press(host, "6", shift=True, alt=True)
    assert host.said == ["Episode 12: Winter"]


def test_alt_shift_5_says_only_what_now_playing_knows() -> None:
    """Cast's sleep timer and queue live elsewhere, so no claim is made about them."""
    host = _Host()
    host._controller.volume_percent = 70
    _press(host, "5", shift=True, alt=True)
    assert host.said == ["Volume 70."]
