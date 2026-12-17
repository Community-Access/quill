"""The keyboard path on long, sectioned transcripts (GATE-PERF, plan §12).

Use synthetic text with surrogate pairs. Exercise the reader's Windows
position arithmetic without claiming a Windows desktop test. The CPU budget
is deliberately loose. The deterministic counts catch repeated full scans.
"""

from __future__ import annotations

from time import process_time
from unittest.mock import Mock

import pytest

from quill.core.transcription.document import Paragraph, Section, Speaker, TranscriptDocument, Turn
from quill.core.transcription.options import TranscriptRenderOptions
from quill.core.transcription.reader_session import ReaderSession
from quill.core.transcription.reader_view import ReaderView
from quill.ui import transcript_reader as ui


class _Control:
    position = 0

    def SetInsertionPoint(self, pos: int) -> None:
        self.position = pos

    def GetInsertionPoint(self) -> int:
        return self.position

    def ShowPosition(self, pos: int) -> None:
        assert pos == self.position


def _reader(turns: int, every: int) -> ui.TranscriptReader:
    def turn(n: int) -> Turn:
        start = n * 2500
        para = Paragraph(start, start + 2500, "In a long discussion, find the next speaker. 🎧")
        return Turn(str(n % 2), start, start + 2500, (para,))

    doc = TranscriptDocument(
        speakers={str(i): Speaker(str(i), name=name) for i, name in enumerate(("Ada", "Bert"))},
        turns=tuple(turn(i) for i in range(turns)),
        sections=tuple(Section(f"Topic {i}", i * 2500) for i in range(0, turns, every)),
    )
    reader = ui.TranscriptReader.__new__(ui.TranscriptReader)
    reader._platform = "win32"
    reader._session = ReaderSession.open(doc, options=TranscriptRenderOptions(timestamps="turn"))
    reader._text = _Control()
    return reader


def test_arrows_and_repeated_speaker_jumps_index_each_visible_text_once(monkeypatch) -> None:
    scan = Mock(wraps=ui._TWO_UNITS)
    monkeypatch.setattr(ui, "_TWO_UNITS", scan)
    reader = _reader(64, 4)
    for count, speaker in enumerate((None, "0", None), start=1):
        if count > 1:
            reader._session.filter_to(speaker)
        view = reader._session.view
        for index in reversed(view.starts):
            reader._go(index)
            assert (
                reader._text.position
                == len(view.text[:index].replace("\n", "\r\n").encode("utf-16-le")) // 2
            )
            assert reader._current() == index
        assert scan.finditer.call_count == count


def test_repeat_heading_keys_do_not_scan_every_heading_each_time(monkeypatch) -> None:
    session = _reader(200, 4)._session
    count = 0
    original = ReaderView.position_at

    def counted(self, line):
        nonlocal count
        count += 1
        return original(self, line)

    monkeypatch.setattr(ReaderView, "position_at", counted)
    pos = session.view.starts[-1]
    for _ in range(30):
        pos = session.move(pos, "previous_section")
        assert pos is not None
    assert session.view.text.startswith("Section: Topic 80,", pos)
    assert count <= len(session.doc.sections)


@pytest.mark.perf
def test_eight_hour_recording_can_be_navigated_by_speaker_and_section() -> None:
    # 11,520 turns of 2.5 seconds. A new heading every two minutes.
    start = process_time()
    reader = _reader(11_520, 48)
    session = reader._session
    assert len(session.view.text) > 700_000
    assert len(session.view.heading_lines()) == 240
    end = session.view.starts[-1]
    reader._go(end)
    assert reader._current() == end
    assert process_time() - start < 8.0
    start = process_time()
    for _ in range(120):
        current = reader._current()
        previous = session.move(current, "previous_speaker_change")
        assert previous is not None
        reader._go(previous)
        assert reader._current() == previous
        section = session.move(reader._current(), "previous_section")
        assert section is not None and session.view.text.startswith("Section: Topic", section)
        reader._go(section)
    assert session.view.text.startswith("Section: Topic 5760,", reader._current())
    assert process_time() - start < 3.0


@pytest.mark.parametrize("text", ["", "a\n🎧🌲", "\n\n", "🕊️️e\u0301\n🌳🪴", "אבג"])
def test_every_native_offset_including_the_middle_of_a_pair(text: str) -> None:
    # The middle of a CRLF pair or surrogate pair maps to the next character.
    native = [
        len(text[:i].replace("\n", "\r\n").encode("utf-16-le")) // 2 for i in range(len(text) + 1)
    ]
    for units in range(-1, native[-1] + 3):
        expected = next((i for i, value in enumerate(native) if value >= units), len(text))
        assert ui.text_offset(text, units, platform="win32") == expected
        assert ui.control_offset(text, expected, platform="win32") == native[expected]


def test_reader_preserves_empty_headings_and_the_source_of_each_paragraph() -> None:
    # Two headings start together. Only the last contains speech. A continuation
    # in an earlier turn stays under that heading even if the next section starts.
    doc = TranscriptDocument(
        sections=(
            Section("First", 100),
            Section("Empty", 300),
            Section("Next", 300),
            Section("Trailing", 500),
        ),
        turns=(
            Turn("a", 0, 100, (Paragraph(0, 100, "Intro"),)),
            Turn(
                "b",
                100,
                380,
                (
                    Paragraph(100, 250, "One"),
                    Paragraph(310, 380, "Still in the same turn"),
                ),
            ),
            Turn("a", 300, 470, (Paragraph(300, 470, "Overlap"),)),
        ),
    )
    session = ReaderSession.open(doc, options=TranscriptRenderOptions(timestamps="turn"))
    view = session.view
    assert [line.section for line in view.lines if line.section is not None] == [0, 1, 2, 3]
    assert [view.lines[i].section for i in view.heading_lines()] == [0, 2]
    assert [line.position for line in view.lines if line.position is not None] == [
        (0, 0),
        (1, 0),
        (1, 1),
        (2, 0),
    ]
    assert session.position(view.text.index("Still in the same turn")) == (1, 1)
    assert session.position(view.text.index("Overlap")) == (2, 0)
    assert session.move(view.text.index("Section: First"), "next_section") == view.text.index(
        "Section: Next"
    )
    assert session.move(view.text.index("Section: First"), "previous_section") is None
    assert session.move(view.text.index("Section: Next"), "next_section") is None
    assert session.move(view.text.index("Section: Next"), "previous_section") == view.text.index(
        "Section: First"
    )
    view.heading_lines().clear()
    assert len(view.heading_lines()) == 2
