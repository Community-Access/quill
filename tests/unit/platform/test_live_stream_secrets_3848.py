"""The stream password stays out of reports and messages (family #3848, review #2724).

The password is no longer an FFmpeg argument (#4715 E1-8: Studio's own source
client logs in), so these tests cover what is left: the value is registered for
redaction, and no sentence the app builds quotes it. Nothing is spawned and
nothing leaves the machine.
"""

from __future__ import annotations

import pytest

from quill.core.streaming import (
    StreamDestination,
    StreamingError,
    StreamSettings,
    credential_name,
)
from quill.core.streaming_targets import target_for
from quill.platform.windows import live_stream
from quill.stability import redaction

PASSWORD = "mount-pass-7781-zz"


@pytest.fixture(autouse=True)
def _own_secret_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())


def _settings() -> StreamSettings:
    return StreamSettings(host="radio.example", port=8000, mount="/live")


def test_going_live_registers_the_password_for_redaction() -> None:
    line = f"ffmpeg.exe -password {PASSWORD} icecast://source@radio.example:8000/live"
    assert PASSWORD in redaction.redact_known_secrets(line)  # not known yet
    live_stream.LiveStream(
        _settings(), PASSWORD, ffmpeg="ffmpeg", sources=[], on_event=lambda *_a: None
    )
    scrubbed = redaction.redact_known_secrets(line)
    assert PASSWORD not in scrubbed
    assert "radio.example" in scrubbed  # the line itself survives
    assert PASSWORD not in redaction.redact_text_for_bundle(line)


def test_going_live_registers_every_servers_password() -> None:
    backup = StreamDestination(label="Backup", host="b.example", mount="/b")
    phone = StreamDestination(label="Phone", host="c.example", mount="/c")
    settings = StreamSettings(host="a.example", mount="/a", destinations=(backup, phone))
    mapping = {
        credential_name(target_for(settings, backup)): "backup-pass-4410-qq",
        credential_name(target_for(settings, phone)): "phone-pass-9902-rr",
    }
    message = (
        f"ffmpeg -password {PASSWORD} icecast://a.example/a; "
        "ffmpeg -password backup-pass-4410-qq icecast://b.example/b; "
        "ffmpeg -password phone-pass-9902-rr icecast://c.example/c"
    )
    live_stream.LiveStream(
        settings,
        PASSWORD,
        ffmpeg="ffmpeg",
        sources=[],
        on_event=lambda *_a: None,
        passwords=mapping,
    )
    for said in (
        redaction.redact_known_secrets(message),
        redaction.redact_text_for_bundle(message),
    ):
        assert PASSWORD not in said
        for secret in mapping.values():
            assert secret not in said


def test_a_backup_servers_connection_test_never_echoes_its_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "backup-pass-4410-qq"

    def _login(settings, password):
        # A server (or a library) that quotes the credentials back in its failure.
        raise StreamingError(f"The Icecast server answered: {password} was wrong")

    monkeypatch.setattr(live_stream, "source_login", _login)
    said = live_stream.test_connection(_settings(), secret, "ffmpeg")
    assert "answered" in said
    assert secret not in said


def test_a_connection_test_registers_the_password_before_anything_is_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _login(settings, password):
        # Already registered by the time the login would be sent.
        assert password not in redaction.redact_known_secrets(f"login {password}")

        class _Socket:
            def close(self) -> None:
                return None

        return _Socket()

    monkeypatch.setattr(live_stream, "source_login", _login)
    assert live_stream.test_connection(_settings(), PASSWORD, "ffmpeg") == ""


def test_a_connection_test_never_starts_an_encoder(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[object] = []
    monkeypatch.setattr(live_stream.subprocess, "run", lambda *a, **k: started.append(a))
    monkeypatch.setattr(live_stream.subprocess, "Popen", lambda *a, **k: started.append(a))
    monkeypatch.setattr(
        live_stream,
        "source_login",
        lambda *_a: type("S", (), {"close": lambda self: None})(),
    )
    live_stream.test_connection(_settings(), PASSWORD, "ffmpeg")
    assert started == []  # the password is never near a process command line
