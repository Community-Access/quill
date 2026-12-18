"""The transcript reader: the timings are the point.

Transcripts have been fetchable and readable-as-a-document for a while; what was
missing was everything that needs to know *when* a line is spoken. These pin the
pure half of that -- the bridge between character offsets, which is what a text
control understands, and milliseconds, which is what a player understands -- plus
the writers that let Save As keep the timings instead of flattening them away.

No wx here on purpose: the mapping is where the bugs would be, and it is pure.
"""

from __future__ import annotations

import pytest

from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cue_at,
    cues_to_srt,
    cues_to_text,
    cues_to_vtt,
    parse_transcript_cues,
)
from quill.ui.transcript_reader import (
    cue_index_for_offset,
    describe_position,
    line_starts,
)

_CUES = [
    TranscriptCue(0, 4_000, "Hello there"),
    TranscriptCue(4_000, 8_500, "Second line", speaker="Ann"),
    TranscriptCue(8_500, 12_000, "Third line"),
]


def test_line_starts_match_the_text_the_reader_shows() -> None:
    text = cues_to_text(_CUES)
    offsets = line_starts(_CUES)
    for cue, offset in zip(_CUES, offsets, strict=True):
        assert text[offset:].startswith(cue.spoken_label)


def test_a_blank_cue_occupies_no_line() -> None:
    # cues_to_text drops empty cues, so the offsets must not pretend they have
    # a line -- otherwise every offset after one is wrong and Enter seeks to
    # the wrong moment.
    cues = [_CUES[0], TranscriptCue(4_000, 4_500, "   "), _CUES[2]]
    text = cues_to_text(cues)
    offsets = line_starts(cues)
    assert text[offsets[2] :].startswith("Third line")


def test_the_caret_maps_back_to_the_cue_it_is_in() -> None:
    offsets = line_starts(_CUES)
    assert cue_index_for_offset(offsets, _CUES, 0) == 0
    assert cue_index_for_offset(offsets, _CUES, 5) == 0
    assert cue_index_for_offset(offsets, _CUES, offsets[1]) == 1
    assert cue_index_for_offset(offsets, _CUES, offsets[1] + 3) == 1
    assert cue_index_for_offset(offsets, _CUES, offsets[2]) == 2


def test_an_offset_past_the_end_still_lands_on_the_last_cue() -> None:
    # A caret at the very end of the control is an ordinary place to be, and
    # "no cue" there would make Enter refuse for no reason.
    offsets = line_starts(_CUES)
    assert cue_index_for_offset(offsets, _CUES, 10_000) == 2


def test_an_empty_transcript_maps_to_nothing_rather_than_crashing() -> None:
    assert line_starts([]) == []
    assert cue_index_for_offset([], [], 0) == -1


def test_positions_are_spoken_as_words_never_as_a_timecode() -> None:
    # "4:12" read aloud is an ambiguous pair of numbers unless you already know
    # it is a time. This is the rule the whole player stack follows.
    assert describe_position(TranscriptCue(252_000, 256_000, "x")) == "4 minutes 12 seconds"
    assert describe_position(TranscriptCue(0, 1, "x")) == "0 seconds"
    assert describe_position(TranscriptCue(3_661_000, 3_662_000, "x")) == "1 hour 1 minute 1 second"


def test_a_moment_maps_to_the_line_that_was_being_spoken() -> None:
    # cue_at is what turns "where the audio is" into "which line" -- it backs
    # Find's spoken position and the chapter/resume machinery. (It also backed
    # the Follow the Audio checkbox, which was removed in 2026-08: a caret that
    # moves while you are reading is a caret you are fighting.)
    assert cue_at(_CUES, 0) == 0
    assert cue_at(_CUES, 3_999) == 0
    assert cue_at(_CUES, 4_000) == 1
    # Between cues, the caret rests on the line just spoken rather than jumping
    # back to nothing.
    assert cue_at(_CUES, 12_500) == 2
    assert cue_at([], 500) == -1


@pytest.mark.parametrize(
    ("writer", "mime"),
    [(cues_to_vtt, "text/vtt"), (cues_to_srt, "application/x-subrip")],
)
def test_saving_keeps_the_timings_and_reads_back(writer, mime: str) -> None:
    # A writer that only looks right is worth nothing: the assertion is that the
    # file we hand somebody parses back into the cues we started with.
    round_tripped = parse_transcript_cues(writer(_CUES).encode("utf-8"), mime)
    assert [(c.start_ms, c.end_ms) for c in round_tripped] == [
        (c.start_ms, c.end_ms) for c in _CUES
    ]
    # Every line reads as it did, speaker first. WebVTT keeps the speaker as a
    # voice span, so it comes back as the speaker itself; a lone SubRip label is
    # not believed (transcript_speakers rule 3) and stays in the words.
    assert [c.spoken_label for c in round_tripped] == [c.spoken_label for c in _CUES]
    if writer is cues_to_vtt:
        assert round_tripped == _CUES


def test_webvtt_is_written_with_its_header_and_srt_without_one() -> None:
    assert cues_to_vtt(_CUES).startswith("WEBVTT")
    assert cues_to_srt(_CUES).startswith("1\n")
    # SubRip uses a comma before the milliseconds; WebVTT uses a point.
    assert "00:00:04,000 --> 00:00:08,500" in cues_to_srt(_CUES)
    assert "00:00:04.000 --> 00:00:08.500" in cues_to_vtt(_CUES)


def test_writing_an_empty_transcript_is_not_an_error() -> None:
    assert cues_to_srt([]) == ""
    assert cues_to_vtt([]).strip() == "WEBVTT"


# -- control positions (#3819, "transcript caret and Find") -------------------
#
# A plain multi-line wx.TextCtrl on Windows counts positions in UTF-16 code
# units and counts each line break as two (it holds CR LF; GetValue returns
# "\n"). The reader used Python string indices as control positions, so an
# emoji early in a transcript -- or simply every line above the caret -- moved
# Find's selection, the cue the caret is in, and the moment Enter seeks to.

from quill.ui.transcript_reader import (  # noqa: E402
    TranscriptReader,
    control_offset,
    text_offset,
)

_EMOJI = "\U0001f600"


def _plain_units(char: str) -> int:
    """What a plain Windows edit control charges for *char*."""
    return 2 if char == "\n" or ord(char) > 0xFFFF else 1


class _FakePlainEdit:
    """A plain multi-line Windows edit control, modelled in its own units."""

    def __init__(self, value: str) -> None:
        self.value = value
        self.selection = (0, 0)

    def _index(self, position: int) -> int:
        units = 0
        for index, char in enumerate(self.value):
            if units >= position:
                return index
            units += _plain_units(char)
        return len(self.value)

    def GetValue(self) -> str:  # noqa: N802 - wx API
        return self.value

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.selection[0]

    def SetInsertionPoint(self, position: int) -> None:  # noqa: N802
        self.selection = (position, position)

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def ShowPosition(self, position: int) -> None:  # noqa: N802
        pass

    def GetStringSelection(self) -> str:  # noqa: N802
        start, end = self.selection
        return self.value[self._index(start) : self._index(end)]


def _reader_over(cues: list[TranscriptCue], platform: str) -> tuple[TranscriptReader, list]:
    """A reader wired to a fake control, without building its window."""
    said: list[str] = []
    seeks: list[int] = []
    reader = TranscriptReader.__new__(TranscriptReader)
    reader._cues = list(cues)
    reader._offsets = line_starts(cues)
    reader._text = _FakePlainEdit(cues_to_text(cues))
    reader._announce = said.append
    reader._seek_to_ms = lambda ms: seeks.append(ms) or True
    reader._platform = platform
    return reader, seeks


_ASCII_CUES = [
    TranscriptCue(0, 4_000, "Hello there"),
    TranscriptCue(4_000, 8_000, "Second line"),
    TranscriptCue(8_000, 12_000, "the needle is here"),
]

_EMOJI_CUES = [
    TranscriptCue(0, 4_000, f"Welcome {_EMOJI} to the show {_EMOJI}{_EMOJI}"),
    TranscriptCue(4_000, 8_000, "Second line"),
    TranscriptCue(8_000, 12_000, "the needle is here"),
]


def test_off_windows_positions_are_plain_indices() -> None:
    text = f"a{_EMOJI}b\nc"
    for index in range(len(text) + 1):
        assert control_offset(text, index, platform="linux") == index
        assert text_offset(text, index, platform="linux") == index


def test_on_windows_an_emoji_and_a_line_break_each_cost_two_units() -> None:
    text = f"a{_EMOJI}b\nc"
    assert [control_offset(text, i, platform="win32") for i in range(len(text) + 1)] == [
        0,
        1,
        3,
        4,
        6,
        7,
    ]


def test_on_windows_every_index_round_trips() -> None:
    text = f"{_EMOJI}{_EMOJI}x\n\n{_EMOJI} y\nz"
    for index in range(len(text) + 1):
        position = control_offset(text, index, platform="win32")
        assert text_offset(text, position, platform="win32") == index


def test_a_position_past_the_end_clamps_to_the_text() -> None:
    assert text_offset("ab\nc", 99, platform="win32") == 4
    assert control_offset("ab\nc", 99, platform="win32") == 5


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_an_ascii_transcript_finds_and_seeks_as_before(platform: str) -> None:
    reader, seeks = _reader_over(_ASCII_CUES, platform)
    if platform != "win32":
        # The fake is a Windows control; off Windows, positions are indices.
        reader._text._index = lambda position: position  # type: ignore[method-assign]
    assert reader.find("needle") == 2
    assert reader._text.GetStringSelection() == "needle"
    assert reader.caret_cue_index() == 2
    assert reader.jump_to_caret() is True
    assert seeks == [8_000]


def test_an_emoji_before_the_match_still_selects_the_match() -> None:
    reader, seeks = _reader_over(_EMOJI_CUES, "win32")
    assert reader.find("needle") == 2
    assert reader._text.GetStringSelection() == "needle"
    assert reader.caret_cue_index() == 2
    assert reader.jump_to_caret() is True
    assert seeks == [8_000]


def test_an_emoji_inside_the_match_is_selected_whole() -> None:
    reader, _seeks = _reader_over(_EMOJI_CUES, "win32")
    assert reader.find(f"show {_EMOJI}{_EMOJI}") == 0
    assert reader._text.GetStringSelection() == f"show {_EMOJI}{_EMOJI}"


def test_find_again_moves_past_the_hit_rather_than_finding_it_twice() -> None:
    cues = [
        TranscriptCue(0, 1_000, f"{_EMOJI} needle one"),
        TranscriptCue(1_000, 2_000, "nothing"),
        TranscriptCue(2_000, 3_000, f"{_EMOJI} needle two"),
    ]
    reader, _seeks = _reader_over(cues, "win32")
    assert reader.find("needle") == 0
    assert reader.find("needle") == 2
    assert reader.find("needle") == 0  # wrapped


def test_a_case_change_that_alters_length_does_not_shift_the_match() -> None:
    # "İ".lower() is two code points; searching a lowered copy of the
    # text shifted every later hit by one.
    cues = [TranscriptCue(0, 1_000, "İstanbul"), TranscriptCue(1_000, 2_000, "Needle here")]
    reader, _seeks = _reader_over(cues, "win32")
    assert reader.find("needle") == 1
    assert reader._text.GetStringSelection() == "Needle"


def test_the_real_control_selects_the_match_after_an_emoji(wx_session_app) -> None:
    # The fake above encodes what a plain Windows edit control does; this
    # holds the real one to it, wherever the suite runs.
    wx = pytest.importorskip("wx")
    frame = wx.Frame(None)
    seeks: list[int] = []
    try:
        reader = TranscriptReader(
            frame,
            title="Episode",
            cues=_EMOJI_CUES,
            seek_to_ms=lambda ms: seeks.append(ms) or True,
        )
        assert reader.find("needle") == 2
        assert reader._text.GetStringSelection() == "needle"
        assert reader.caret_cue_index() == 2
        assert reader.jump_to_caret() is True
        assert seeks == [8_000]
        assert reader.find(f"show {_EMOJI}{_EMOJI}") == 0
        assert reader._text.GetStringSelection() == f"show {_EMOJI}{_EMOJI}"
        reader.dialog.Destroy()
    finally:
        frame.Destroy()


class _ReaderText(_FakePlainEdit):
    def Bind(self, event, handler):
        self.handle = handler

    def SetHelpText(self, text):
        self.help = text

    def ChangeValue(self, text):
        self.value = text
        self.selection = (0, 0)

    def GetSelection(self):
        return self.selection


@pytest.fixture
def interactive(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.core.transcription import reader_source, reader_store
    from quill.core.transcription.document import Section

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    rows = [
        TranscriptCue(0, 4000, "Hello 🌳", "Ann"),
        TranscriptCue(5000, 9000, "needle one", "Ann"),
        TranscriptCue(63000, 68000, "needle two", "Bea"),
        TranscriptCue(121000, 124000, "End", "Ann"),
    ]
    session = reader_source.from_recording(
        rows, title="Talk", sections=(Section("Opening", 0), Section("Plan", 60000))
    )
    says = []
    seeks = []
    field = _ReaderText("")
    obj = TranscriptReader.attach(None, field, session, announce=says.append)
    obj._platform = "win32"
    obj._position_ms = lambda: 63000
    obj._seek_to_ms = lambda ms: seeks.append(ms) or True

    def key(code, ctrl=False, alt=False, shift=False):
        skipped = []
        event = SimpleNamespace(
            GetKeyCode=lambda: ord(code) if isinstance(code, str) else code,
            MetaDown=lambda: False,
            ControlDown=lambda: ctrl,
            AltDown=lambda: alt,
            ShiftDown=lambda: shift,
            Skip=lambda: skipped.append(True),
        )
        field.handle(event)
        return bool(skipped)

    return SimpleNamespace(
        obj=obj, field=field, session=session, key=key, says=says, seeks=seeks, wx=wx
    )


def test_reader_controls_stay_in_place_until_explicit_move(interactive):
    a = interactive
    assert "Alt+N" in a.field.help
    assert a.key("C", ctrl=True) and a.key("V", ctrl=True) and a.key("H", alt=True)
    assert a.key(a.wx.WXK_DOWN)
    assert not a.key("S")
    assert a.session.position(a.obj._current()) == (0, 0)
    a.key("S", alt=True)
    assert a.session.position(a.obj._current()) == (2, 0)
    a.key("S", alt=True, shift=True)
    assert a.session.position(a.obj._current()) == (0, 0)
    a.key("H")
    assert a.session.view.text.startswith("Section: Plan", a.obj._current())
    assert a.seeks == [] and not a.says
    a.key(".", ctrl=True)
    assert "Bea" in a.says[-1] and a.seeks == []
    a.key(a.wx.WXK_RETURN)
    assert a.seeks == [63000]
    a.key("D")
    a.key("V")
    assert a.session.options.show_speakers and "Show Speakers" in a.says[-1]
    assert not a.key(a.wx.WXK_ESCAPE) and a.key(a.wx.WXK_ESCAPE)


def test_reader_find_in_both_directions_through_actual_hook(interactive, monkeypatch):
    a = interactive
    monkeypatch.setattr(a.obj, "_ask_for_query", lambda: "needle")
    a.key("F", ctrl=True)
    assert a.field.GetStringSelection() == "needle"
    assert "Ann" in a.says[-1] and "5 seconds" in a.says[-1]
    a.key(a.wx.WXK_F3)
    assert "Bea" in a.says[-1]
    a.key(a.wx.WXK_F3, shift=True)
    assert "Ann" in a.says[-1]
    a.key("V")
    a.key("T", shift=True)
    assert a.session.view.text.startswith("needle one", a.obj._current())
    a.key("W")
    assert "Ann" in a.says[-1] and "5 seconds" in a.says[-1]
    a.key("F")
    assert "needle two" not in a.field.value
    a.key(a.wx.WXK_ESCAPE)
    assert "needle two" in a.field.value and a.obj.caret_cue_index() == 1
    a.key(a.wx.WXK_RETURN)
    assert a.seeks == [5000]


def test_reader_choices_and_merge_require_confirmation(interactive, monkeypatch):
    from quill.ui import transcript_reader_commands as ui

    a = interactive
    monkeypatch.setattr(ui, "choose", lambda *args, **kwargs: 1)
    a.key("H", ctrl=True, shift=True)
    assert a.session.view.text.startswith("Section: Plan", a.obj._current())
    monkeypatch.setattr(ui, "prompt_for_text", lambda *args, **kwargs: "1:03")
    a.key("G", ctrl=True)
    assert a.obj.caret_cue_index() == 2
    monkeypatch.setattr(ui, "prompt_for_text", lambda *args, **kwargs: "Dana")
    a.key(a.wx.WXK_F2)
    assert "Dana" in a.field.value and "Bea" not in a.field.value
    monkeypatch.setattr(ui, "prompt_for_text", lambda *args, **kwargs: "Ann")
    flags = []
    monkeypatch.setattr(ui, "show_message_box", lambda *args: flags.append(args[2]) or a.wx.NO)
    a.key(a.wx.WXK_F2)
    assert flags[0] & a.wx.NO_DEFAULT and "Dana" in a.field.value
    monkeypatch.setattr(ui, "show_message_box", lambda *args: a.wx.YES)
    a.key(a.wx.WXK_F2)
    assert "Dana" not in a.field.value and a.obj.caret_cue_index() == 2


def test_reader_menu_and_live_shortcuts_have_handlers(interactive):
    from quill.core.transcription.reader_keys import READER_KEYS

    for row in READER_KEYS:
        if row.key and not row.native and not row.command.startswith(("next_", "previous_")):
            assert callable(getattr(interactive.obj, row.command))


def test_speakers_list_goes_to_their_next_turn_and_says_only_what_is_new(interactive, monkeypatch):
    from quill.ui import transcript_reader_commands as ui

    a = interactive
    shown: list[list[str]] = []

    def pick_bea(_parent, title, _prompt, labels, current, **_kw):
        shown.append(labels)
        assert title == "Speakers" and labels[current].startswith("Ann")
        return 1

    monkeypatch.setattr(ui, "choose", pick_bea)
    before = list(a.says)
    a.key("F", ctrl=True, shift=True)
    assert shown[0][0].startswith("Ann, ") and shown[0][1].startswith("Bea, 5 seconds, ")
    assert "percent" in shown[0][1] and "first heard at 1 minute 3 seconds" in shown[0][1]
    assert a.obj.caret_cue_index() == 2 and a.says == before  # the line says the name

    monkeypatch.setattr(ui, "choose", lambda *_a, **_k: 1)
    a.key("F", ctrl=True, shift=True)  # Bea has no later turn
    assert a.says[-1] == "Back to Bea's first turn." and a.obj.caret_cue_index() == 2


def test_speakers_list_clears_a_filter_that_hides_the_choice(interactive, monkeypatch):
    from quill.ui import transcript_reader_commands as ui

    a = interactive
    a.field.SetInsertionPoint(a.field.value.index("needle one"))
    a.key("F")  # only Ann
    assert "needle two" not in a.field.value
    monkeypatch.setattr(ui, "choose", lambda *_a, **_k: 1)
    a.key("F", ctrl=True, shift=True)
    assert "needle two" in a.field.value and a.obj.caret_cue_index() == 2
    assert a.says[-1] == "Showing all speakers."
