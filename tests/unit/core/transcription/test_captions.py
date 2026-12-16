from pathlib import Path

import pytest

from quill.core.podcasts.transcripts import TranscriptCue, parse_transcript_cues
from quill.core.transcription import TranscriptRenderOptions, from_cues, read_transcript, render
from quill.core.transcription.export import normalise_format

DOC = from_cues([
    TranscriptCue(150, 1950, "What time?", "Nia"),
    TranscriptCue(2000, 4000, "Half past two.", "Jo"),
])


@pytest.mark.parametrize("fmt", ["vtt", "srt", "json"])
def test_cards(fmt: str) -> None:
    output = render(DOC, fmt)
    assert normalise_format("." + fmt.upper()) == fmt
    assert output == (Path(__file__).parent / "golden" / f"cards.{fmt}").read_bytes().decode()
    assert read_transcript(output) == DOC
    off = render(DOC, fmt, TranscriptRenderOptions(show_speakers=False))
    assert not read_transcript(off).speakers
    assert "Nia" not in off and "Jo" not in off


def test_escape() -> None:
    doc = from_cues([TranscriptCue(0, 2000, "x < y & y --> z", "A & B")])
    text = render(doc, "vtt")
    assert "x &lt; y &amp; y --&gt; z" in text
    assert read_transcript(text) == doc


@pytest.mark.parametrize("fmt", ["srt", "vtt", "json"])
def test_long_cards(fmt: str) -> None:
    body = "Watch the river. " + "The path turns here. " * 12
    doc = from_cues([TranscriptCue(100, 27001, body, "Jo")])
    text = render(doc, fmt)
    cues = parse_transcript_cues(text.encode(), "application/json" if fmt == "json" else "")
    assert cues[0].start_ms == 100 and cues[-1].end_ms == 27001
    assert all(0 < c.end_ms - c.start_ms <= 7000 for c in cues)
    assert all(a.end_ms == b.start_ms for a, b in zip(cues, cues[1:], strict=False))
    assert " ".join(c.text for c in cues) == body.strip()
    if fmt == "srt":
        assert text.count("Jo: ") == 1
        for block in text.strip().split("\n\n"):
            lines = block.splitlines()[2:]
            assert len(lines) <= 2 and all(len(line) <= 42 for line in lines)


def test_long_few_words() -> None:
    doc = from_cues([TranscriptCue(0, 21000, "Three words here.")])
    assert render(doc, "vtt").count("-->") == 3
