"""Find speakers' newer model (Nemotron-3) for real, on real voices.

Skipped unless the model is downloaded and onnxruntime is here (Dictation
Settings, Speech Models; or ``QUILL_DICTATION_DOWNLOADS`` naming a folder that
holds ``speaker-finding-nemotron``). Never downloads anything.

The conversations are the ones ``test_speaker_models_real.py`` builds from
``tests/corpus/dictation`` -- each reader's recording cut in two at its
quietest point, the halves laid end to end with half a second between turns
-- and they are labelled the way the product labels them
(:mod:`quill.core.windows_dictation.speakers_first`): who leads each 10 ms,
then pieces, then ``label_transcript`` without the older model's cleanup.

Measured 2026-12-16 over every pair, triple and quadruple of the ten readers
(115 conversations, the PRD's section 7.2): 94, 93 and 93 percent of turns
right, against 88, 70 and 73 for the older pair. Here: every pair of the six
English readers and a sample of larger sets, in about a minute.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

import pytest

from quill.core.windows_dictation.speakers_nemotron import nemotron_folder, nemotron_ready
from tests.unit.core.test_speaker_models_real import _ENGLISH, _RATE, _accuracy, _conversation

pytestmark = pytest.mark.skipif(
    not nemotron_ready(),
    reason="speaker finding's newer model is not downloaded on this computer",
)


@pytest.fixture(scope="module")
def session() -> Any:
    from quill.core.transcription.sortformer import open_session

    return open_session(nemotron_folder())


def _labelled(session: Any, names: list[str], count: int = 0) -> tuple[list[str], list[str]]:
    from quill.core.transcription import sortformer
    from quill.core.windows_dictation.file_speakers import label_transcript
    from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

    audio, spans, truth = _conversation(names)
    found = sortformer.diarize(audio, session)
    assert found is not None
    leaders = sortformer.merge_to_count(sortformer.dominant(found.probs), found, count)
    voices = [p for p in sortformer.speaker_pieces(0.0, len(audio) / _RATE, leaders) if p[2] >= 0]
    paragraphs = tuple(
        Paragraph(start, f"Turn {n}.", (Phrase(start, end, f"Turn {n}."),))
        for n, (start, end) in enumerate(spans)
    )
    transcript = FileTranscript(paragraphs, len(audio) / _RATE, 0.0)
    labelled = label_transcript(transcript, voices, cleanup=False)
    by_turn = {p.start: p.speaker for p in labelled.paragraphs}
    return truth, [by_turn.get(start, "") for start, _end in spans]


def test_two_real_voices_are_told_apart(session: Any) -> None:
    scores = [_accuracy(*_labelled(session, list(pair))) for pair in combinations(_ENGLISH, 2)]
    assert sum(scores) / len(scores) >= 0.85, scores


def test_three_and_four_real_voices_are_told_apart(session: Any) -> None:
    sets = list(combinations(_ENGLISH, 3))[::4] + list(combinations(_ENGLISH, 4))[::5]
    scores = [_accuracy(*_labelled(session, list(names))) for names in sets]
    assert sum(scores) / len(scores) >= 0.8, scores


def test_a_known_count_never_finds_more(session: Any) -> None:
    names = list(_ENGLISH[:3])
    _truth, labels = _labelled(session, names, count=2)
    assert len({label for label in labels if label}) <= 2
