"""Reviewed dictation remains local and bound to its original conversation context."""

import pytest

from quill.core.ai.agent_voice_review_buffer import PriorVoiceReview
from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget, VoiceCapture


def recognized(target, words, *, mode=True):
    capture = VoiceCapture()
    generation = capture.start(target, voice_mode=mode)
    assert generation is not None
    assert capture.finish(generation)
    result = capture.final(generation, words, target=target)
    assert result is not None
    return result


@pytest.mark.parametrize(
    ("words", "expected", "read"),
    [
        ("change heading to header", "A header is ready.", ""),
        ("change 'heading' to 'header'", "A header is ready.", ""),
        ("scratch that", "", ""),
        ("read it back", "A heading is ready.", "A heading is ready."),
    ],
)
def test_actual_explicit_followup_corrects_only_review(words, expected, read):
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    previous = recognized(target, "A heading is ready.", mode=False)
    review.begin(target, target, previous, enabled=True)
    update = review.finish(target, recognized(target, words))
    assert update is not None
    assert (update.result.text if update.result else "") == expected
    assert update.read_text == read
    assert update.command is None
    assert previous.text == "A heading is ready."
    assert review.finish(target, recognized(target, words)) is None


@pytest.mark.parametrize("words", ["scratch that", "change heading to header", "read it back"])
@pytest.mark.parametrize(("before", "during"), [(False, True), (True, False), (False, False)])
def test_changed_turn_or_owner_keeps_both_passages_copy_only(words, before, during):
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    initial = recognized(target, "A heading is ready.", mode=False)
    review.begin(target, target, initial, enabled=True, context_current=before)
    update = review.finish(target, recognized(target, words), context_current=during)
    assert update is not None
    assert update.result is not None and update.result.route is CaptureRoute.REVIEW
    assert initial.text in update.result.text and words in update.result.text
    assert update.expected is None and update.command is None and not update.read_text


@pytest.mark.parametrize("before", [True, False])
def test_stale_context_cancel_preserves_review_for_copy(before):
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    original = recognized(target, "Keep this.", mode=False)
    review.begin(target, target, original, enabled=True, context_current=before)
    canceled = review.cancel(target, context_current=not before)
    assert canceled is not None and canceled.result is not None
    assert canceled.result.route is CaptureRoute.REVIEW
    assert canceled.result.text == original.text and canceled.expected is None
    assert review.cancel(target) is None


def test_literal_dictation_and_ambiguous_word_change():
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    original = recognized(target, "Two headings: heading and heading.", mode=False)
    for words in ("scratch that", "change heading to header", "read it back"):
        assert recognized(target, words, mode=False).route is CaptureRoute.DRAFT
        assert recognized(target, words, mode=False).text == words
    review.begin(target, target, original, enabled=True)
    update = review.finish(target, recognized(target, "change heading to header"))
    assert update is not None and update.result is not None
    assert update.result.text == original.text


@pytest.mark.parametrize("pending", [False, True])
def test_revision_or_pending_identity_change_rejects_correction(pending):
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    original = recognized(target, "Keep this.", mode=False)
    review.begin(target, target, original, enabled=True)
    changed = ComposerTarget(target.identity, 1 if pending else 2, object() if pending else None)
    update = review.finish(changed, recognized(target, "scratch that"))
    assert update is not None and update.result is not None
    assert update.result.route is CaptureRoute.REVIEW and update.expected is None
    assert original.text in update.result.text


def test_no_command_or_approval_from_correction_review():
    target = ComposerTarget(object(), 1)
    review = PriorVoiceReview()
    original = recognized(target, "Keep this.", mode=False)
    for words in ("Send", "Yes, allow that once.", "Undo that turn"):
        review.begin(target, target, original, enabled=True)
        update = review.finish(target, recognized(target, words))
        assert update is not None and update.result is not None
        assert update.result.route is CaptureRoute.REVIEW
        assert update.command is None and update.expected is None
