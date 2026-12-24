"""The words and rules behind the family's listening keys (Winamp parity, part 2).

wx-free: the sentences Alt+Shift+1 to 5 say, the relative jump a listener
types, the end review's start (by chapter and by track), balance and mono as a
filter and as words, the file's audio facts, Play History, and the key map
itself -- the shared keys, the Player-only JAWS keys, and the chapter keys
nothing may take.
"""

from __future__ import annotations

import pytest

from quill.core.media import readouts
from quill.core.media.audio_facts import AudioFacts, channels_words, fact_lines
from quill.core.media.dsp import DspSettings, build_audio_filters
from quill.core.media.play_history import LIMIT, dumps, loads, record, remove
from quill.ui.radio import winamp_keys as wk

# -- the readouts ----------------------------------------------------------------


def test_the_time_readouts_are_durations_in_words() -> None:
    assert readouts.elapsed_text(725_000) == "Elapsed 12 minutes 5 seconds"
    assert readouts.remaining_text(60_000, 600_000) == "9 minutes left"
    assert readouts.length_text(3_480_000) == "Total length 58 minutes"


def test_an_unknown_length_is_said_rather_than_guessed() -> None:
    assert "not known" in readouts.remaining_text(5_000, 0)
    assert "not known" in readouts.length_text(0)


def test_track_of_is_one_based_and_silent_for_a_single_track() -> None:
    assert readouts.track_of(2, 12) == "Track 3 of 12"
    assert readouts.track_of(0, 1) == ""
    assert readouts.with_track_of("Bravo", 1, 3) == "Bravo, track 2 of 3"
    assert readouts.with_track_of("Solo", 0, 1) == "Solo"


def test_the_play_order_reads_every_part_and_changes_nothing() -> None:
    order = readouts.PlayOrder(
        shuffle=False,
        repeat="all",
        stop_after_current=False,
        stop_marker="after track 3, Charlie",
        sleep_left_ms=1_200_000,
        volume=60,
        has_sleep=True,
    )
    assert readouts.play_order_text(order) == (
        "Shuffle off, repeat all, stop after this track off, stop marker after "
        "track 3, Charlie, sleep in 20 minutes, volume 60."
    )


def test_the_play_order_leaves_out_what_a_player_does_not_have() -> None:
    assert readouts.play_order_text(readouts.PlayOrder(volume=40)) == "Volume 40."
    with_sleep = readouts.play_order_text(readouts.PlayOrder(volume=40, has_sleep=True))
    assert with_sleep == "Sleep timer off, volume 40."
    eoc = readouts.play_order_text(readouts.PlayOrder(sleep_at_end_of="this chapter"))
    assert eoc == "Sleep at the end of this chapter."


# -- relative jumps --------------------------------------------------------------


@pytest.mark.parametrize(
    ("typed", "ms"),
    [
        ("+5:00", 300_000),
        ("-30", -30_000),
        ("back 2:30", -150_000),
        ("forward 1:00:00", 3_600_000),
        ("minus 90", -90_000),
        ("plus 1:30", 90_000),
        ("45", 45_000),
    ],
)
def test_a_relative_jump_is_what_a_listener_types(typed: str, ms: int) -> None:
    assert readouts.parse_relative_jump(typed) == ms


@pytest.mark.parametrize("typed", ["", "soon", "+", "-0", "back"])
def test_anything_else_is_not_a_jump(typed: str) -> None:
    assert readouts.parse_relative_jump(typed) is None


def test_jump_words_say_the_way_and_the_amount() -> None:
    assert readouts.jump_words(-150_000) == "back 2 minutes 30 seconds"
    assert readouts.jump_words(300_000) == "forward 5 minutes"


# -- review the end --------------------------------------------------------------


def test_the_review_starts_its_seconds_before_the_end_of_the_track() -> None:
    assert readouts.review_start(600_000, 10) == 590_000


def test_the_review_of_a_chapter_ends_at_the_chapter_not_the_book() -> None:
    assert readouts.review_start(3_600_000, 10, end_ms=1_200_000) == 1_190_000


def test_the_review_never_starts_before_the_beginning() -> None:
    assert readouts.review_start(4_000, 10) == 0


# -- balance and mono -------------------------------------------------------------


@pytest.mark.parametrize(
    ("balance", "words"),
    [(0, "centre"), (-20, "20 percent left"), (30, "30 percent right"), (100, "full right")],
)
def test_balance_reads_as_words(balance: int, words: str) -> None:
    assert readouts.balance_text(balance) == words


def test_balance_turns_the_far_side_down_never_the_near_side_up() -> None:
    assert readouts.balance_gains(-20) == (1.0, 0.8)
    assert readouts.balance_gains(50) == (0.5, 1.0)
    assert readouts.balance_gains(0) == (1.0, 1.0)


def test_a_centred_balance_and_mono_off_add_no_filter() -> None:
    assert build_audio_filters(DspSettings()) == []


def test_balance_is_one_pan_filter() -> None:
    (only,) = build_audio_filters(DspSettings(balance=-20))
    assert only == "pan=stereo|c0=1*c0|c1=0.8*c1"


def test_mono_puts_both_channels_in_each_ear() -> None:
    (only,) = build_audio_filters(DspSettings(mono=True))
    assert only == "pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1"


def test_mono_and_balance_together_are_still_one_filter() -> None:
    (only,) = build_audio_filters(DspSettings(mono=True, balance=50))
    assert only == "pan=stereo|c0=0.25*c0+0.25*c1|c1=0.5*c0+0.5*c1"


def test_balance_is_clamped_to_full_left_and_right() -> None:
    assert DspSettings(balance=-400).balance == -100


# -- the file's audio facts -------------------------------------------------------


def test_file_info_gives_the_audio_facts_in_words() -> None:
    facts = AudioFacts(bitrate_bps=128_000, sample_rate_hz=44_100, channels=2)
    assert fact_lines(facts) == [
        "Bit rate: 128 kilobits per second",
        "Sample rate: 44.1 kilohertz",
        "Channels: Stereo",
    ]


def test_a_mono_file_says_so_and_unknown_facts_are_left_out() -> None:
    assert AudioFacts(channels=1).is_mono
    assert channels_words(6) == "6 channels"
    assert fact_lines(AudioFacts()) == []


# -- Play History -------------------------------------------------------------------


def test_history_puts_the_newest_on_top_once() -> None:
    rows = record([], "Alpha", "a.mp3", "2026-12-23T09:00")
    rows = record(rows, "Bravo", "b.mp3", "2026-12-23T09:10")
    rows = record(rows, "Alpha", "a.mp3", "2026-12-23T09:20")
    assert [row.title for row in rows] == ["Alpha", "Bravo"]
    assert rows[0].when == "2026-12-23T09:20"


def test_history_keeps_the_last_fifty() -> None:
    rows: list = []
    for number in range(LIMIT + 5):
        rows = record(rows, f"T{number}", f"{number}.mp3", "2026-12-23T09:00")
    assert len(rows) == LIMIT
    assert rows[0].title == f"T{LIMIT + 4}"


def test_history_survives_saving_and_reading_and_a_bad_string_is_empty() -> None:
    rows = record([], "Alpha", "https://example.org/a.mp3", "2026-12-23T09:00")
    assert loads(dumps(rows)) == rows
    assert loads("not json") == []
    assert remove(rows, 0) == []


# -- the keys -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "shift", "alt", "action"),
    [
        ("1", True, True, wk.ACTION_SAY_ELAPSED),
        ("2", True, True, wk.ACTION_SAY_REMAINING),
        ("3", True, True, wk.ACTION_SAY_LENGTH),
        ("5", True, True, wk.ACTION_SAY_PLAY_ORDER),
        ("T", True, False, wk.ACTION_SAY_LENGTH),
        ("R", True, False, wk.ACTION_REVIEW_END),
        ("J", True, True, wk.ACTION_JUMP_BY),
        ("J", False, True, wk.ACTION_REPEAT_JUMP),
        ("7", True, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}33"),
        ("8", True, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}66"),
        ("9", True, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}100"),
    ],
)
def test_the_family_keys_mean_the_same_in_radio_and_cast(
    key: str, shift: bool, alt: bool, action: str
) -> None:
    assert wk.resolve_winamp_action(key, shift=shift, alt=alt) == action
    # ... and in QUILL Player, except Shift+T, which is its own Total length.
    expected = wk.ACTION_TOTAL_LENGTH if (key, shift, alt) == ("T", True, False) else action
    assert wk.resolve_player_action(key, shift=shift, alt=alt) == expected


@pytest.mark.parametrize(
    ("key", "ctrl", "shift", "alt", "action"),
    [
        ("T", False, True, True, wk.ACTION_SAY_ELAPSED),
        ("R", False, True, True, wk.ACTION_SAY_REMAINING),
        ("S", False, True, True, wk.ACTION_SAY_PLAY_ORDER),
        ("COMMA", True, False, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}33"),
        ("PERIOD", True, False, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}66"),
        ("SLASH", True, False, True, f"{wk.ACTION_VOLUME_PRESET_PREFIX}100"),
        ("DOWN", True, False, True, wk.ACTION_GO_TO_PLAYING),
        ("F12", False, False, False, wk.ACTION_CONTINUE),
        ("Z", False, True, True, wk.ACTION_SLEEP),
        ("E", True, True, False, wk.ACTION_EQ_SUMMARY),
    ],
)
def test_the_jaws_keys_and_the_players_own_answer_in_the_player_only(
    key: str, ctrl: bool, shift: bool, alt: bool, action: str
) -> None:
    """QUILL Cast gives Alt+Shift+T, R and S to its transcripts and Ctrl+Alt+comma
    to Settings for This Podcast (rule 2), so the shared map leaves them alone."""
    assert wk.resolve_player_action(key, ctrl=ctrl, shift=shift, alt=alt) == action
    assert wk.resolve_winamp_action(key, ctrl=ctrl, shift=shift, alt=alt) is None


def test_no_new_key_takes_a_chapter_key() -> None:
    """Ctrl+Alt+Left and Right stay the chapters', on the Deck and everywhere."""
    for key in ("LEFT", "RIGHT"):
        on_deck = wk.resolve_player_action(key, ctrl=True, alt=True, on_deck=True)
        assert on_deck in (wk.ACTION_PREVIOUS_CHAPTER, wk.ACTION_NEXT_CHAPTER)
        assert wk.resolve_winamp_action(key, ctrl=True, alt=True) is None
    assert wk.resolve_player_action("C", alt=True) is None  # Alt+C, Alt+X: the buttons'
    assert wk.resolve_player_action("X", alt=True) is None


def test_a_bare_number_still_passes_through_in_radio_and_cast() -> None:
    assert wk.resolve_winamp_action("1") is None
    assert wk.resolve_winamp_action("1", shift=True) is None


def test_the_number_keys_normalize_for_every_player() -> None:
    import types

    fake_wx = types.SimpleNamespace(WXK_LEFT=314, WXK_RIGHT=316, WXK_UP=315, WXK_DOWN=317)
    assert wk.normalize_key_code(ord("5"), fake_wx) == "5"
    assert wk.normalize_key_code(ord("/"), fake_wx) == "SLASH"


def test_every_new_key_is_in_the_documented_rows() -> None:
    shared = dict(wk.keymap_rows())
    for chord in ("Alt+Shift+1", "Alt+Shift+2", "Alt+Shift+3", "Alt+Shift+5", "Shift+R"):
        assert chord in shared
    player = dict(wk.player_keymap_rows())
    for chord in ("Ctrl+Alt+Down", "F12", "Alt+Shift+Z", "Ctrl+Shift+E", "Ctrl+H", "Alt+J"):
        assert chord in player


def test_bookmarks_come_back_from_an_export_or_copied_lines() -> None:
    from quill.core.media.bookmarks import bookmarks_from_text

    text = (
        "# Bookmarks — Book\n\n"
        "- **0:00:05** — Opening\n"
        "- **1:02:03**\n"
        "[0:10:00] Pasted note — The Book\n"
        "no time here\n"
    )
    assert bookmarks_from_text(text) == [
        (5_000, "Opening"),
        (3_723_000, ""),
        (600_000, "Pasted note"),
    ]


def test_alt_shift_6_is_the_title_everywhere() -> None:
    assert wk.resolve_winamp_action("6", shift=True, alt=True) == wk.ACTION_SAY_TITLE
    assert wk.resolve_player_action("6", shift=True, alt=True) == wk.ACTION_SAY_TITLE
    assert "Alt+Shift+6" in dict(wk.keymap_rows())
