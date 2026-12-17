"""Deepgram's one credential and the opt-in move from the former AI Hub page."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.windows_dictation import cloud_files
from quill.core.windows_dictation.cloud import credentials, deepgram_key
from quill.core.windows_dictation.cloud.errors import CloudFieldError
from quill.core.windows_dictation.cloud.streaming_providers import Deepgram


@pytest.fixture
def vault(monkeypatch, tmp_path):
    previous = ["earlier-placeholder"]
    secrets = {}
    backend = credentials.Backend(
        lambda target: secrets.get(target, ""),
        lambda target, value: secrets.update({target: value}),
        lambda target: secrets.pop(target, None),
        lambda _: pytest.fail("no files"),
        lambda _: pytest.fail("no files"),
        lambda: tmp_path,
    )
    monkeypatch.setattr(credentials, "backend", backend)
    monkeypatch.setattr(deepgram_key, "_previous", lambda: previous[0] if previous else "")
    monkeypatch.setattr(deepgram_key, "_forget_previous", lambda: bool(previous.pop()))
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    return previous, secrets, credentials.secret_target("deepgram", "key")


def _move(yes=lambda: True):
    return deepgram_key.save_deepgram(Deepgram(), {"key": "", "model": "nova-3"}, {}, yes)


def test_no_read_through_or_transfer_on_an_unrelated_save(vault, monkeypatch):
    old, shared, target = vault
    provider = Deepgram()
    assert not credentials.values_for(provider, {})["key"]
    assert old and not shared
    monkeypatch.setattr(deepgram_key, "_previous", lambda: pytest.fail("unrequested read"))
    current = {"key": "new-placeholder", "model": "nova-3"}
    plain, message = deepgram_key.save_deepgram(
        provider, current, current, lambda: pytest.fail("prompt")
    )
    assert shared[target] == current["key"] and old
    assert "key" not in plain and not message
    plain, message = deepgram_key.save_deepgram(
        provider, {"key": ""}, current, lambda: pytest.fail("prompt")
    )
    assert shared[target] == current["key"] and old and not message
    credentials.remove(provider)
    assert not shared and not credentials.values_for(provider, plain)["key"]


@pytest.mark.parametrize(
    "reason", ["no", "safe", "changed", "conflict", "locked", "readback", "absent"]
)
def test_move_fails_without_losing_either_key(vault, monkeypatch, reason):
    old, shared, target = vault
    if reason == "safe":
        monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: True)
    if reason == "absent":
        old.clear()
    if reason == "locked":

        def fail(*_args):
            raise OSError("PRIVATE")

        monkeypatch.setattr(credentials.backend, "save", fail)
    if reason == "readback":
        monkeypatch.setattr(credentials.backend, "save", lambda *_: None)

    def confirm():
        assert reason not in ("safe", "absent")
        if reason == "changed":
            old[0] = "replacement"
        if reason == "conflict":
            shared[target] = "other"
        return reason != "no"

    with pytest.raises(CloudFieldError) as problem:
        _move(confirm)
    assert "PRIVATE" not in str(problem.value)
    assert old == (
        []
        if reason == "absent"
        else ["replacement" if reason == "changed" else "earlier-placeholder"]
    )
    assert shared == ({target: "other"} if reason == "conflict" else {})


@pytest.mark.parametrize("deleted", [False, True])
def test_readback_before_cleanup_and_no_secret_in_plain_settings(vault, monkeypatch, deleted):
    old, shared, target = vault
    secret = old[0]

    def forget():
        assert shared[target] == secret
        if not deleted:
            raise OSError("PRIVATE")
        old.clear()
        return True

    monkeypatch.setattr(deepgram_key, "_forget_previous", forget)
    plain, message = _move()
    assert plain == {"saved": "yes", "model": "nova-3"}
    assert "PRIVATE" not in message and secret not in message
    assert ("moved" in message) is deleted
    assert bool(old) is not deleted
    assert credentials.values_for(Deepgram(), plain)["key"] == secret


@pytest.mark.parametrize("allow", [True, False])
def test_speech_providers_save_is_the_only_move_command(monkeypatch, vault, allow):
    wx = pytest.importorskip("wx")
    from quill.ui import speech_providers_dialog as page

    old, shared, target = vault
    provider = Deepgram()
    entries = {}
    announcements = []
    prompts = []

    def answer(text, title, style, parent):
        assert style & wx.NO_DEFAULT
        assert old[0] not in text
        prompts.append(text)
        return wx.YES if allow else wx.NO

    monkeypatch.setattr(page, "show_message_box", answer)
    dialog = SimpleNamespace(
        _provider=lambda: provider,
        _stored=entries,
        _entered=lambda: {"key": "", "model": "nova-3"},
        _row=0,
        _label=lambda provider: provider.id,
        _say=announcements.append,
        _focus_field=lambda _: None,
        _show_saved=lambda _: None,
        providers=SimpleNamespace(SetString=lambda *_: None),
    )
    for name in ("_on_save", "_confirm_move", "_values_to_use", "_save_now"):
        setattr(dialog, name, getattr(page.SpeechProvidersDialog, name).__get__(dialog))
    assert "Alt+S" in page.about_provider(provider)
    assert not dialog._values_to_use()["key"] and not prompts
    dialog._on_save(None)
    assert len(prompts) == 1 and len(announcements) == 1
    assert "earlier-placeholder" not in repr((entries, announcements))
    assert ("deepgram" in entries) is allow
    assert (target in shared) is allow
    assert bool(old) is not allow
