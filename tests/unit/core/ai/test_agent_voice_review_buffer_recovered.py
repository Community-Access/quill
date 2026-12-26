from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_voice_review_buffer import PriorVoiceReview
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.core.settings import Settings
from quill.ui import agent_voice_alias_dialog as alias_ui
from quill.ui.agent_voice_controls import AgentVoiceControls


def draft(text):
    return CaptureResult(CaptureRoute.DRAFT, text, VoiceIntent(VoiceCommand.DICTATE, text))


def test_prior_review_extends_uniquely_corrects_reads_and_scratches_without_composer():
    target = ComposerTarget(object(), 1)
    prior = PriorVoiceReview()
    original = draft("Fix heading")
    for command, expected in (
        (VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "header"), "Fix header"),
        (VoiceIntent(VoiceCommand.READ_BACK), "Fix heading"),
    ):
        prior.begin(target, target, original, enabled=True)
        update = prior.finish(target, CaptureResult(CaptureRoute.COMMAND, "recognized", command))
        assert update is not None and update.result.text == expected
        assert update.result.route is CaptureRoute.DRAFT
        assert update.expected is target
    prior.begin(target, target, original, enabled=True)
    update = prior.finish(target, draft("and title"))
    assert update.result.text == "Fix heading and title"
    prior.begin(target, target, original, enabled=True)
    update = prior.finish(
        target,
        CaptureResult(CaptureRoute.COMMAND, "scratch that", VoiceIntent(VoiceCommand.SCRATCH)),
    )
    assert update.result is None and update.expected is None


def test_stale_or_pending_prior_review_never_remains_appendable():
    target = ComposerTarget(object(), 1)
    old = draft("Fix heading")
    changed = ComposerTarget(target.identity, 2)
    pending = ComposerTarget(target.identity, 1, object())
    for current in (changed, pending):
        prior = PriorVoiceReview()
        prior.begin(target, target, old, enabled=True)
        result = prior.finish(
            current,
            CaptureResult(
                CaptureRoute.COMMAND,
                "change heading",
                VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "title"),
            ),
        )
        assert result.result.route is CaptureRoute.REVIEW and result.expected is None
        assert "Fix heading" in result.result.text
    prior = PriorVoiceReview()
    prior.begin(target, target, old, enabled=True)
    result = prior.finish(
        target, CaptureResult(CaptureRoute.REVIEW, "send", VoiceIntent(VoiceCommand.SEND))
    )
    assert result.result.route is CaptureRoute.REVIEW and result.expected is None
    assert "Fix heading" in result.result.text and "send" in result.result.text


def test_actual_native_completed_callback_edits_only_review_widget():
    target = ComposerTarget(object(), 1)
    prior = PriorVoiceReview()
    prior.begin(target, target, draft("Fix heading"), enabled=True)
    notes, shown = [], []
    panel = SimpleNamespace(
        _result=None,
        _expected=target,
        _continuous_capture=False,
        _release_capture=False,
        _prior_review=prior,
        _target=SimpleNamespace(target=lambda: target),
        review=SimpleNamespace(ChangeValue=shown.append),
        _status=notes.append,
        _announce=notes.append,
        _update_buttons=lambda: None,
        command=lambda _: pytest.fail("No command should run"),
    )
    panel._apply_review_update = lambda update, **kw: AgentVoiceControls._apply_review_update(
        panel, update, **kw
    )
    result = CaptureResult(
        CaptureRoute.COMMAND,
        "change heading to header",
        VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "header"),
    )
    AgentVoiceControls._completed(panel, result)
    assert panel._result.route is CaptureRoute.DRAFT and panel._result.text == "Fix header"
    assert panel._expected is target and shown[-1] == "Fix header"
    # The fake target deliberately has no append/write/send methods: correction
    # cannot edit actual draft or submit anything.
    assert "before appending" in notes[-1]


def test_native_alias_transaction_cancel_failure_and_success(monkeypatch):
    settings = Settings()
    reports, saves = [], []
    fake = SimpleNamespace(
        aliases={"new status": VoiceCommand.STATUS},
        corrections=SimpleNamespace(GetValue=lambda: True),
        Destroy=lambda: None,
    )
    monkeypatch.setattr(alias_ui, "AgentVoiceAliasDialog", lambda *a, **k: fake)
    monkeypatch.setattr(alias_ui, "show_modal_dialog", lambda *_: alias_ui.wx.ID_CANCEL)
    assert not alias_ui.edit_voice_commands(
        None, settings, save=lambda: saves.append(True), announce=reports.append
    )
    assert settings.agent_voice_aliases == "{}" and not saves
    monkeypatch.setattr(alias_ui, "show_modal_dialog", lambda *_: alias_ui.wx.ID_OK)
    assert not alias_ui.edit_voice_commands(
        None, settings, save=lambda: (_ for _ in ()).throw(OSError()), announce=reports.append
    )
    assert settings.agent_voice_aliases == "{}" and not settings.agent_voice_review_corrections
    assert alias_ui.edit_voice_commands(
        None, settings, save=lambda: saves.append(True), announce=reports.append
    )
    assert settings.agent_voice_review_corrections and len(saves) == 1
    assert not settings.agent_voice_input_enabled and not settings.agent_voice_output_enabled


def test_native_alias_dialog_input_sites_are_named_inline():
    from quill.tools.accessible_name_audit import scan_module

    sites = scan_module(Path(alias_ui.__file__))
    assert len(sites) >= 3
    assert all(site.named_inline for site in sites)


def test_natural_spoken_correction_requires_command_mode_and_unambiguous_delimiter():
    from quill.core.ai.voice_commands import parse_voice_command

    command = parse_voice_command("change heading to header.", voice_mode=True)
    assert command == VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "header")
    assert parse_voice_command("change heading to header").command is VoiceCommand.DICTATE
    assert (
        parse_voice_command("change go to town to stay home", voice_mode=True).command
        is VoiceCommand.DICTATE
    )


@pytest.mark.skipif(
    __import__("sys").platform != "win32" and not __import__("os").environ.get("DISPLAY"),
    reason="Native wx display required",
)
def test_native_alias_dialog_accessible_controls_and_real_add():
    wx = alias_ui.wx
    app = wx.GetApp() or wx.App(False)
    parent = wx.Frame(None)
    dialog = alias_ui.AgentVoiceAliasDialog(parent, {}, False, announce=lambda _: None)
    try:
        assert dialog.rows.GetName() == "Added local voice phrases"
        assert dialog.phrase.GetName() == "Spoken phrase"
        assert dialog.action.GetName() == "Safe local command action"
        dialog.phrase.SetValue("my answer")
        dialog._add()
        assert dialog.aliases == {"my answer": VoiceCommand.READ_LAST}
    finally:
        dialog.Destroy()
        parent.Destroy()
        app.Yield()
