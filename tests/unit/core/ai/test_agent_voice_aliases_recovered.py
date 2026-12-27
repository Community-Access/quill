import pytest

from quill.core import settings as full
from quill.core.ai.agent_voice_aliases import (
    CorrectionAction,
    add_alias,
    correct_review,
    read_voice_aliases,
    write_voice_aliases,
)
from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget, VoiceCapture
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent, parse_voice_command
from quill.core.lite import settings as lite


@pytest.mark.parametrize(
    "phrase",
    [
        "send",
        "yes",
        "okay",
        "delete files",
        "push now",
        "undo that turn",
        "switch to terminal look",
        "change 'one' to 'two'",
        "brief me",
        "\n",
    ],
)
def test_reserved_or_builtin_aliasophones_refused(phrase):
    with pytest.raises(ValueError):
        add_alias({}, phrase, VoiceCommand.STATUS)


def test_aliases_are_exact_safe_snapshotted_and_never_create_approval():
    aliases = add_alias({}, "Tell me the status", VoiceCommand.STATUS)
    assert (
        parse_voice_command("Tell me the status.", voice_mode=True, aliases=aliases).command
        is VoiceCommand.STATUS
    )
    assert (
        parse_voice_command("Tell me the status later", voice_mode=True, aliases=aliases).command
        is VoiceCommand.DICTATE
    )
    assert (
        parse_voice_command("Tell me the status", aliases=aliases).command is VoiceCommand.DICTATE
    )
    with pytest.raises(ValueError):
        add_alias(aliases, "tell me the status!", VoiceCommand.BRIEF_ME)
    with pytest.raises(ValueError):
        add_alias(aliases, "execute me", VoiceCommand.SEND)
    with pytest.raises(ValueError):
        add_alias(aliases, "peculiar utterance", VoiceCommand.APPROVE_ONCE)
    assert read_voice_aliases('{"safe":"send","yes":"status","status please":"status"}') == {
        "status please": VoiceCommand.STATUS,
    }
    target = ComposerTarget(object(), 1)
    capture = VoiceCapture()
    token = capture.start(target, voice_mode=True, aliases=aliases)
    aliases.clear()
    assert token is not None and capture.finish(token)
    result = capture.final(token, "Tell me the status", target=target)
    assert result is not None and result.route is CaptureRoute.COMMAND
    assert result.intent.command is VoiceCommand.STATUS


def test_review_correction_only_unique_literal_and_discard_prior_review():
    old = "Fix the heading and add a paragraph."
    result = correct_review(old, VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "header"))
    assert (
        result.action is CorrectionAction.REPLACED
        and result.text == "Fix the header and add a paragraph."
    )
    unchanged = correct_review(
        "heading heading", VoiceIntent(VoiceCommand.CHANGE_WORDS, "heading", "header")
    )
    assert unchanged.action is CorrectionAction.UNCHANGED and unchanged.text == "heading heading"
    assert correct_review(old, VoiceIntent(VoiceCommand.READ_BACK)).text == old
    discarded = correct_review(old, VoiceIntent(VoiceCommand.SCRATCH))
    assert discarded.action is CorrectionAction.DISCARDED and discarded.text == ""
    assert correct_review(old, VoiceIntent(VoiceCommand.SEND)).text == old


@pytest.mark.parametrize("store", [full, lite])
def test_real_editor_settings_roundtrip_and_no_voice_optin(store, tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    if store is full:
        monkeypatch.setattr(store, "settings_path", lambda: path)
        save, load = store.save_settings, store.load_settings
    else:
        save, load = lambda v: store.save(v, path), lambda: store.load(path)
    settings = store.Settings()
    assert settings.agent_voice_aliases == "{}" and not settings.agent_voice_review_corrections
    settings.agent_voice_aliases = write_voice_aliases(
        add_alias({}, "what's new here", VoiceCommand.BRIEF_ME)
    )
    settings.agent_voice_review_corrections = True
    save(settings)
    restored = load()
    assert restored.agent_voice_review_corrections
    assert read_voice_aliases(restored.agent_voice_aliases) == {
        "what's new here": VoiceCommand.BRIEF_ME
    }
    assert not restored.agent_voice_input_enabled and not restored.agent_voice_output_enabled
