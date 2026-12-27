"""Offline grammar, exact pending identity, and cancel/review lifecycle."""

import pytest

from quill.core.ai.permissions import Decision, PermissionCategory, RiskLevel
from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget, VoiceCapture
from quill.core.ai.voice_commands import (
    PendingVoiceApproval,
    VoiceApproval,
    VoiceCommand,
    parse_voice_command,
    voice_approval,
)


@pytest.mark.parametrize(
    ("words", "command"),
    [
        ("Send.", VoiceCommand.SEND),
        ("Please send this", VoiceCommand.DICTATE),
        ("stop writing more words", VoiceCommand.DICTATE),
        ("Steer: use only the current file", VoiceCommand.STEER),
        ("yes, allow that once", VoiceCommand.APPROVE_ONCE),
        ("yes", VoiceCommand.DICTATE),
        ("yes, do it", VoiceCommand.CONFIRM_REVIEWED),
        ("Switch to terminal look", VoiceCommand.SWITCH_LOOK),
        ("read the last answer", VoiceCommand.READ_LAST),
        ("what changed?", VoiceCommand.CHANGES),
        ("what is it doing?", VoiceCommand.STATUS),
        ("next question", VoiceCommand.NEXT_QUESTION),
        ("undo that turn", VoiceCommand.UNDO_TURN),
        ("change 'heading' to 'header'", VoiceCommand.CHANGE_WORDS),
        ("scratch that", VoiceCommand.SCRATCH),
        ("read it back", VoiceCommand.READ_BACK),
        ("hold on", VoiceCommand.HOLD),
        ("go on", VoiceCommand.RESUME),
        ("that's all", VoiceCommand.END),
    ],
)
def test_recognition_is_exact_and_only_in_voice_mode(words, command):
    assert parse_voice_command(words).command is VoiceCommand.DICTATE
    assert parse_voice_command(words, voice_mode=True).command is command


def test_alias_does_not_create_an_approval_or_send():
    assert (
        parse_voice_command(
            "sure", voice_mode=True, aliases={"sure": VoiceCommand.APPROVE_ONCE}
        ).command
        is VoiceCommand.DICTATE
    )
    assert (
        parse_voice_command(
            "report", voice_mode=True, aliases={"report": VoiceCommand.STATUS}
        ).command
        is VoiceCommand.STATUS
    )


@pytest.mark.parametrize(
    ("category", "decision", "risk", "outward", "expected"),
    [
        (
            PermissionCategory.READ_WORKSPACE,
            Decision.ASK,
            RiskLevel.LOW,
            False,
            VoiceApproval.REVIEW,
        ),
        (
            PermissionCategory.READ_WORKSPACE,
            Decision.DENY,
            RiskLevel.LOW,
            False,
            VoiceApproval.DENY,
        ),
        (
            PermissionCategory.MODIFY_DOCUMENT,
            Decision.PREVIEW_REQUIRED,
            RiskLevel.LOW,
            False,
            VoiceApproval.REVIEW,
        ),
        (PermissionCategory.GITHUB, Decision.ASK, RiskLevel.LOW, True, VoiceApproval.REVIEW),
        (
            PermissionCategory.TERMINAL,
            Decision.ALLOW,
            RiskLevel.CRITICAL,
            True,
            VoiceApproval.REVIEW,
        ),
    ],
)
def test_voice_approval_never_overrides_broker(category, decision, risk, outward, expected):
    pending = PendingVoiceApproval("request", category, decision, risk, outward)
    intent = parse_voice_command("yes, allow that once", voice_mode=True)
    assert voice_approval(intent, pending) is VoiceApproval.NO_ACTION
    assert voice_approval(intent, pending, captured_request_id="other") is VoiceApproval.NO_ACTION
    assert voice_approval(intent, pending, captured_request_id="request") is expected


@pytest.mark.parametrize("phrase", ["yes, allow that once", "yes, do it"])
@pytest.mark.parametrize("outward", [None, False, True])
def test_low_risk_claim_and_readback_never_supply_authority(phrase, outward):
    fields = {} if outward is None else {"outward_or_destructive": outward}
    pending = PendingVoiceApproval(
        "display", PermissionCategory.READ_DOCUMENT, Decision.ASK, RiskLevel.LOW, **fields
    )
    intent = parse_voice_command(phrase, voice_mode=True)
    assert (
        voice_approval(
            intent, pending, captured_request_id="display", readback_request_id="display"
        )
        is VoiceApproval.REVIEW
    )
    assert (
        voice_approval(intent, pending, captured_request_id="stale", readback_request_id="display")
        is VoiceApproval.NO_ACTION
    )


def test_capture_requires_stop_and_review_for_changed_draft_and_commands():
    capture = VoiceCapture()
    identity = object()
    initial = ComposerTarget(identity, 4)
    gen = capture.start(initial, voice_mode=True)
    assert gen is not None
    assert capture.preview(gen, "send", target=initial) == "send"
    assert capture.final(gen, "send", target=initial) is None
    assert capture.finish(gen)
    result = capture.final(gen, "send", target=initial)
    assert result and result.route is CaptureRoute.REVIEW
    assert capture.final(gen, "again", target=initial) is None
    gen = capture.start(initial)
    assert gen is not None
    capture.finish(gen)
    result = capture.final(gen, "text", target=ComposerTarget(identity, 5))
    assert result and result.route is CaptureRoute.REVIEW
    gen = capture.start(initial)
    assert gen is not None
    capture.finish(gen)
    result = capture.final(gen, "ordinary speech", target=initial)
    assert result and result.route is CaptureRoute.DRAFT


def test_release_opt_in_never_submits_approval_or_stale_text():
    capture = VoiceCapture()
    target = ComposerTarget(object(), 0)
    gen = capture.start(target, send_on_release=True)
    assert gen is not None
    capture.finish(gen, released=True)
    result = capture.final(gen, "ordinary text", target=target)
    assert result and result.route is CaptureRoute.SEND
    gen = capture.start(target, voice_mode=True, send_on_release=True)
    assert gen is not None
    capture.finish(gen, released=True)
    result = capture.final(gen, "yes, do it", target=target)
    assert result and result.route is CaptureRoute.REVIEW


def test_cancel_makes_old_callback_inert():
    capture = VoiceCapture()
    target = ComposerTarget(object(), 0)
    gen = capture.start(target)
    assert gen is not None
    capture.finish(gen)
    capture.cancel()
    new = capture.start(target)
    assert new != gen
    assert capture.preview(gen, "old audio", target=target) is None
    assert capture.final(gen, "old result", target=target) is None


def test_pending_capture_permits_only_exact_read_only_next_question():
    pending = object()
    identity = object()
    target = ComposerTarget(identity, 1, pending)
    for phrase, same, route in (
        ("next question", True, CaptureRoute.COMMAND),
        ("next question", False, CaptureRoute.REVIEW),
        ("yes allow that once", True, CaptureRoute.REVIEW),
        ("stop", True, CaptureRoute.REVIEW),
        ("send", True, CaptureRoute.REVIEW),
        ("ordinary speech", True, CaptureRoute.REVIEW),
    ):
        capture = VoiceCapture()
        generation = capture.start(target, voice_mode=True)
        assert generation is not None and capture.finish(generation)
        actual = target if same else ComposerTarget(identity, 1, object())
        result = capture.final(generation, phrase, target=actual)
        assert result and result.route is route
