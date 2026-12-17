"""The small transcript every transcription test and golden file is built from.

Three speakers (two named, one numbered by the diarizer), three sections, a
turn long enough to break into a continuation paragraph at a pause, and a
back-channel ("Mm-hmm.") from Dana while Sam has the floor.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from quill.core.podcasts.chapters import PodcastChapter
from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import (
    TranscriptDocument,
    TranscriptExtras,
    TranscriptMeta,
    from_cues,
    with_sections_from_chapters,
)

GOLDEN = Path(__file__).parent / "golden"

META = TranscriptMeta(
    title="Episode 212: Screen Readers at Work",
    show="The Accessible Desk",
    source_url="https://example.com/212",
    audio_url="https://example.com/212.mp3",
    duration_ms=58 * 60_000,
    language="en-GB",
    automatic=True,
    engine="Parakeet",
    created="2026-12-10T09:30:00Z",
)

CUES = (
    TranscriptCue(0, 4_000, "Welcome back to The Accessible Desk.", "Dana Lee"),
    TranscriptCue(4_000, 9_000, "Today I'm joined by Sam Ortiz.", "Dana Lee"),
    TranscriptCue(9_500, 12_000, "Thanks, Dana. Glad to be here. [laughter]", "Sam Ortiz"),
    TranscriptCue(222_000, 230_000, "Let's start with the thing everybody asks about.", "Dana Lee"),
    TranscriptCue(250_000, 262_000, "Headings, every time.", "Sam Ortiz"),
    TranscriptCue(262_000, 262_600, "Mm-hmm.", "Dana Lee"),
    TranscriptCue(
        262_600, 275_000, "If the author used real headings, H takes you through.", "Sam Ortiz"
    ),
    TranscriptCue(278_000, 290_000, "The second thing is paragraphs.", "Sam Ortiz"),
    TranscriptCue(291_000, 294_000, "Can I jump in there?", "SPEAKER_2"),
    TranscriptCue(1_865_000, 1_870_000, "Our first listener question.", "Dana Lee"),
)

CHAPTERS = (
    PodcastChapter(start_ms=0, title="Welcome"),
    PodcastChapter(start_ms=222_000, title="Long documents"),
    PodcastChapter(start_ms=1_865_000, title="Listener questions"),
)

SUMMARY = (
    "Dana and Sam compare how NVDA and JAWS handle long documents, then answer\n"
    "listener questions about braille displays at work."
)


def sample() -> TranscriptDocument:
    """The fixture as a document: chapters as sections, roles and a summary."""
    doc = with_sections_from_chapters(from_cues(CUES, META), CHAPTERS)
    doc = doc.rename_speaker("s1", "Dana Lee", role="host")
    doc = doc.rename_speaker("s2", "Sam Ortiz", role="guest")
    return replace(
        doc,
        extras=TranscriptExtras(summary=SUMMARY, actions=("Send Sam the slides.",)),
    )
