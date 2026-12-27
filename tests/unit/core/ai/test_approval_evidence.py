"""Broker evidence follows only a real pending approval, never a new grant."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from queue import Queue
from threading import Thread

import pytest

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.approvals import (
    ApprovalBoundary,
    ApprovalChoice,
    ApprovalGate,
    UiApprovalBridge,
)
from quill.core.ai.family_tools import FamilyTool, FamilyToolRegistry
from quill.core.ai.permission_rules import Effect, parse_strict
from quill.core.ai.permissions import (
    Decision,
    PermissionBroker,
    PermissionCategory,
    PermissionRequest,
    PermissionResult,
    RiskLevel,
    SafetyProfile,
)
from quill.core.ai.tool_gateway import AgentIdentity


class _ObservedBroker(PermissionBroker):
    def __init__(self, profile=SafetyProfile.BALANCED):
        super().__init__(profile)
        self.results = []

    def resolve(self, request):
        result = super().resolve(request)
        self.results.append(result)
        return result


def _tool(category=PermissionCategory.WEB, *, app="fixture", handler=None):
    return FamilyTool(
        name=app + ".tool",
        description="Synthetic read review.",
        handler=handler or (lambda _args: "fixture"),
        category=category,
        app=app,
    )


def _registry(tmp_path, broker, tool):
    registry = FamilyToolRegistry(
        broker, ActivityLog(tmp_path / "activity.json"), AgentIdentity("fixture", RiskLevel.LOW)
    )
    registry.register(tool)
    return registry


def test_real_registry_authorize_and_call_preserve_exact_verdict_without_duplicate_ask(tmp_path):
    broker = _ObservedBroker()
    called, requests = [], []
    tool = _tool(handler=lambda _args: called.append("fixture") or "fixture")
    registry = _registry(tmp_path, broker, tool)

    def present(request):
        requests.append(request)
        request.answer(ApprovalChoice.ONCE)

    bridge = UiApprovalBridge(lambda callback: callback(), present)
    registry.gate.begin_task(bridge)
    registry.gate.rules = lambda: parse_strict("tool fixture.tool ask")
    # Neither the engine identity nor raw call values belong in metadata.
    args = {"arbitrary": "PRIVATE_ARGUMENT_FIXTURE"}
    call_id = "PRIVATE_ENGINE_ID_FIXTURE"
    allowed, _reason = registry.authorize(tool.name, args, call_id)
    assert allowed and len(requests) == 1 and called == []
    first = requests[0].evidence
    assert first.broker_result is broker.results[-1]
    assert first.broker_result.decision is Decision.ASK
    assert first.rule_checked and first.rule_effect is Effect.ASK
    assert first.boundary is ApprovalBoundary.MANUAL_REVIEW
    assert "PRIVATE_" not in repr(first)
    with pytest.raises(FrozenInstanceError):
        first.identity = object()
    with pytest.raises(AttributeError):
        requests[0].evidence = first
    assert registry.call(tool.name, args, call_id).ok
    assert len(requests) == 1 and called == ["fixture"]
    # A distinct call asks again. Metadata does not create any reusable pass.
    assert registry.call(tool.name, args, "different").ok
    assert len(requests) == 2 and called == ["fixture", "fixture"]
    second = requests[-1].evidence
    assert second.broker_result is broker.results[-1]
    assert second.identity is not first.identity
    assert "PRIVATE_" not in (tmp_path / "activity.json").read_text()


def test_read_category_is_unknown_even_with_real_broker_verdict_and_no_rules(tmp_path):
    broker = _ObservedBroker()
    tool = _tool(PermissionCategory.READ_DOCUMENT)
    registry = _registry(tmp_path, broker, tool)
    requests = []

    def present(request):
        requests.append(request)
        request.answer(ApprovalChoice.DENY)

    registry.gate.begin_task(UiApprovalBridge(lambda callback: callback(), present))
    assert not registry.call(tool.name).ok
    evidence = requests[0].evidence
    assert evidence.broker_result is broker.results[-1]
    assert evidence.rule_checked and evidence.rule_effect is None
    assert evidence.boundary is ApprovalBoundary.UNKNOWN
    assert set(ApprovalBoundary) == {ApprovalBoundary.UNKNOWN, ApprovalBoundary.MANUAL_REVIEW}


def test_allowed_and_denied_calls_do_not_create_new_approval_requests(tmp_path):
    requests = []

    def unexpected(request):
        requests.append(request)
        request.answer(ApprovalChoice.DENY)

    bridge = UiApprovalBridge(lambda callback: callback(), unexpected)
    allowed_broker = _ObservedBroker()
    read = _tool(PermissionCategory.READ_SELECTION, app="doc")
    allowed = _registry(tmp_path, allowed_broker, read)
    allowed.gate.begin_task(bridge)
    assert allowed.authorize(read.name, {})[0]
    assert allowed.call(read.name).ok
    denied = _registry(tmp_path, _ObservedBroker(SafetyProfile.LOCKED_DOWN), read)
    denied.gate.begin_task(bridge)
    assert not denied.authorize(read.name, {})[0]
    assert not denied.call(read.name).ok
    assert requests == []


def test_direct_bridge_and_legacy_approvers_keep_original_contract():
    tool = _tool(PermissionCategory.READ_DOCUMENT)
    requests = []

    def present(request):
        requests.append(request)
        request.answer(ApprovalChoice.ONCE)

    bridge = UiApprovalBridge(lambda callback: callback(), present)
    assert bridge.ask(tool, "Direct request") is ApprovalChoice.ONCE
    evidence = requests[0].evidence
    assert evidence.broker_result is None
    assert not evidence.rule_checked
    assert evidence.boundary is ApprovalBoundary.UNKNOWN

    class Legacy:
        def __init__(self):
            self.calls = []

        def ask(self, asked_tool, summary):
            self.calls.append((asked_tool, summary))
            return ApprovalChoice.ONCE

    class CustomBridge(UiApprovalBridge):
        def ask(self, asked_tool, summary):
            legacy.calls.append((asked_tool, summary))
            return ApprovalChoice.ONCE

    legacy = Legacy()
    gate = ApprovalGate(legacy, app_scope="doc")
    assert gate.check(tool, "Legacy")
    gate.begin_task(CustomBridge(lambda callback: callback(), present))
    assert gate.check(tool, "Override")
    assert legacy.calls == [(tool, "Legacy"), (tool, "Override")]
    assert len(requests) == 1


def test_concurrent_same_tool_requests_have_distinct_futures_and_stop_withdraws():
    pending_callbacks, answers = Queue(), Queue()
    requests = []
    bridge = UiApprovalBridge(pending_callbacks.put, requests.append)
    gate = ApprovalGate(bridge)
    tool = _tool()
    verdict = PermissionBroker().resolve(PermissionRequest(tool.category, "fixture", RiskLevel.LOW))

    def ask():
        answers.put(gate.check(tool, "Same review", broker_result=verdict))

    workers = [Thread(target=ask) for _ in range(2)]
    for worker in workers:
        worker.start()
    try:
        for _ in workers:
            pending_callbacks.get(timeout=5)()
        first, second = requests
        assert first.evidence.broker_result is second.evidence.broker_result is verdict
        assert first.evidence.identity is not second.evidence.identity
        assert not first.answered and not second.answered
        first.answer(ApprovalChoice.ONCE)
        assert answers.get(timeout=5)
        assert first.answered and not second.answered
        bridge.cancel()
        assert not answers.get(timeout=5)
        assert second.answered
        second.answer(ApprovalChoice.ONCE)  # a late answer cannot resurrect Stop
    finally:
        bridge.cancel()
        for worker in workers:
            worker.join(timeout=5)
    assert all(not worker.is_alive() for worker in workers)


def test_inconsistent_or_denied_evidence_cannot_supply_a_classification():
    tool = _tool(PermissionCategory.READ_DOCUMENT)
    requests = []

    def present(request):
        requests.append(request)
        request.answer(ApprovalChoice.DENY)

    bridge = UiApprovalBridge(lambda callback: callback(), present)
    unknown_deny = PermissionResult(
        Decision.DENY, PermissionCategory.READ_DOCUMENT, "PRIVATE_REASON"
    )
    assert bridge.ask_with_evidence(tool, "Review", unknown_deny, None) is ApprovalChoice.DENY
    wrong_category = PermissionResult(Decision.ASK, PermissionCategory.WEB, "PRIVATE_REASON")
    assert bridge.ask_with_evidence(tool, "Review", wrong_category, None) is ApprovalChoice.DENY
    for request in requests:
        assert request.evidence.broker_result is None
        assert request.evidence.boundary is ApprovalBoundary.MANUAL_REVIEW
        assert "PRIVATE_REASON" not in repr(request.evidence)


def test_stop_before_queued_ui_callback_does_not_create_evidence_or_approval():
    queued, results = Queue(), Queue()
    requests = []
    bridge = UiApprovalBridge(queued.put, requests.append)
    gate = ApprovalGate(bridge)
    tool = _tool()
    thread = Thread(target=lambda: results.put(gate.check(tool, "Queued review")))
    thread.start()
    try:
        callback = queued.get(timeout=5)
        bridge.cancel()
        callback()
        assert not results.get(timeout=5)
        assert requests == []
    finally:
        bridge.cancel()
        thread.join(timeout=5)
    assert not thread.is_alive()


@pytest.mark.parametrize(
    ("category", "ask_rule", "boundary", "decision"),
    [
        (PermissionCategory.READ_DOCUMENT, False, ApprovalBoundary.UNKNOWN, Decision.ASK),
        (PermissionCategory.READ_DOCUMENT, True, ApprovalBoundary.MANUAL_REVIEW, Decision.ASK),
        (PermissionCategory.WEB, False, ApprovalBoundary.MANUAL_REVIEW, Decision.ASK),
        (PermissionCategory.GITHUB, False, ApprovalBoundary.MANUAL_REVIEW, Decision.ASK),
        (
            PermissionCategory.MODIFY_DOCUMENT,
            False,
            ApprovalBoundary.MANUAL_REVIEW,
            Decision.PREVIEW_REQUIRED,
        ),
    ],
)
def test_live_registry_request_never_gains_voice_eligibility(
    tmp_path, category, ask_rule, boundary, decision
):
    from quill.core.ai.conversation_model import ConversationModel, RecordKind
    from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget, VoiceCapture
    from quill.core.ai.voice_commands import (
        PendingVoiceApproval,
        VoiceApproval,
        parse_voice_command,
        voice_approval,
    )

    called, requests = [], []
    broker = _ObservedBroker()
    tool = _tool(category, handler=lambda _args: called.append(True) or "fixture")
    registry = _registry(tmp_path, broker, tool)

    def present(request):
        requests.append(request)
        evidence = request.evidence
        assert evidence.boundary is boundary
        assert not request.answered
        verdict = evidence.broker_result
        assert verdict is broker.results[-1] and verdict.decision is decision
        # Even an artificially optimistic caller cannot turn these display
        # fields into a broker-minted local effect or a Future response.
        claimed = PendingVoiceApproval("current", verdict.category, verdict.decision, RiskLevel.LOW)
        model = ConversationModel()
        row = model.open_request(RecordKind.APPROVAL, request.summary)
        target = ComposerTarget(object(), 1, row)
        for phrase in ("yes, allow that once", "yes, do it", "yes", "no"):
            intent = parse_voice_command(phrase, voice_mode=True)
            assert (
                voice_approval(
                    intent, claimed, captured_request_id="current", readback_request_id="current"
                )
                is not VoiceApproval.ALLOW_ONCE
            )
            capture = VoiceCapture()
            generation = capture.start(target, voice_mode=True, send_on_release=True)
            assert generation is not None and capture.finish(generation, released=True)
            result = capture.final(generation, phrase, target=target)
            assert result is not None and result.route is CaptureRoute.REVIEW
            assert not request.answered
        # The real existing native answer remains the only settlement.
        request.answer(ApprovalChoice.DENY)

    registry.gate.begin_task(UiApprovalBridge(lambda callback: callback(), present))
    if ask_rule:
        registry.gate.rules = lambda: parse_strict("tool fixture.tool ask")
    assert not registry.call(tool.name).ok
    assert len(requests) == 1 and requests[0].answered and not called


def test_incomplete_direct_bridge_evidence_cannot_become_voice_approval():
    from quill.core.ai.voice_commands import (
        PendingVoiceApproval,
        VoiceApproval,
        parse_voice_command,
        voice_approval,
    )

    tool = _tool(PermissionCategory.READ_DOCUMENT)

    def present(request):
        assert request.evidence.broker_result is None
        assert request.evidence.boundary is ApprovalBoundary.UNKNOWN
        claimed = PendingVoiceApproval(
            "display", PermissionCategory.READ_DOCUMENT, Decision.ALLOW, RiskLevel.LOW
        )
        intent = parse_voice_command("yes, do it", voice_mode=True)
        assert (
            voice_approval(
                intent, claimed, captured_request_id="display", readback_request_id="display"
            )
            is VoiceApproval.REVIEW
        )
        assert not request.answered
        request.answer(ApprovalChoice.DENY)

    bridge = UiApprovalBridge(lambda callback: callback(), present)
    assert bridge.ask(tool, "Direct gateway question") is ApprovalChoice.DENY
