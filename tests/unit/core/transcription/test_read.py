"""Three short, invented caption samples and a lossless cache round trip."""

from pathlib import Path

import pytest

from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cues_to_podcast_json,
    cues_to_srt,
    cues_to_vtt,
)
from quill.core.transcription import Section, TranscriptFormatError, from_cues, read_transcript

VTT = "\ufeffWEBVTT\r\n\r\n00:01.500 --> 00:04.000 align:start\r\n<v Nia>Rain again.</v>\r\n"
SRT = "1\n00:00:01,500 --> 00:00:04,000\nNia: Rain again.\n"
JSON = '{"segments":[{"speaker":"Nia","body":"Rain again.","startTime":1.5,"endTime":4}]}'


@pytest.mark.parametrize(("fmt", "body"), [("vtt", VTT), ("srt", SRT), ("json", JSON)])
def test_open(tmp_path: Path, fmt: str, body: str) -> None:
    path = tmp_path / f"rain.{fmt}"
    path.write_bytes(body.encode())
    doc = read_transcript(body)
    assert (
        doc
        == read_transcript(path)
        == read_transcript(str(path))
        == read_transcript(body.encode(), kind=fmt)
    )
    (t,) = doc.turns
    assert (doc.display_name(t.speaker_id), t.start_ms, t.end_ms, t.text) == (
        "Nia",
        1500,
        4000,
        "Rain again.",
    )
    named = read_transcript(body, title="Weather", language="en", chapters=[Section("Spring", 0)])
    assert named.sections[0].title == "Spring"
    assert read_transcript(named.to_json()) == named
    assert read_transcript(named.to_json(), title="New").meta.language == "en"


@pytest.mark.parametrize("writer", [cues_to_vtt, cues_to_srt, cues_to_podcast_json])
def test_roundtrip(writer):
    cues = [
        TranscriptCue(40, 1200, "Look up.", "Nia"),
        TranscriptCue(1550, 2600, "A rainbow!", "Jo"),
    ]
    assert read_transcript(writer(cues)) == from_cues(cues)


def test_late_labels_must_be_distinct() -> None:
    text = (
        "00:00,100 --> 00:01,400\nHere we are.\n"
        + SRT
        + SRT.replace("01,500", "05,500").replace("04,000", "07,000")
    )
    assert "Nia: Rain" in read_transcript(text).turns[-1].text
    assert read_transcript(text.replace("Nia", "Jo", 1)).turns[-1].text == "Rain again."


@pytest.mark.parametrize(
    "bad", ["", "WEBVTT\n", "{", JSON.replace("segments", "other"), b"\xff", Path("not-here.srt")]
)
def test_invalid(bad) -> None:
    with pytest.raises(TranscriptFormatError):
        read_transcript(bad)
