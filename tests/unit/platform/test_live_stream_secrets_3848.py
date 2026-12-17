"""The stream password stays out of reports and messages (family #3848, review #2724).

FFmpeg still takes the Icecast password as an argument (see
``live_stream._keep_out_of_reports``), so these tests cover what the app does
control: the value is registered for redaction, and no sentence the app
builds quotes the command. Nothing is spawned and nothing leaves the machine.
"""

from __future__ import annotations

import subprocess

import pytest

from quill.core.streaming import StreamSettings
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


def test_every_password_mapping_value_is_registered_for_redaction() -> None:
    extra = "second-server-secret-9912"
    live_stream.LiveStream(
        _settings(),
        PASSWORD,
        ffmpeg="ffmpeg",
        sources=[],
        on_event=lambda *_a: None,
        passwords={"server-two": extra},
    )
    line = f"{PASSWORD} {extra}"
    scrubbed = redaction.redact_known_secrets(line)
    assert PASSWORD not in scrubbed
    assert extra not in scrubbed


def test_a_connection_test_registers_the_password_before_anything_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _run(command, **_kw):
        # Already registered by the time the encoder would start.
        assert PASSWORD not in redaction.redact_known_secrets(" ".join(command))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(live_stream.subprocess, "run", _run)
    assert live_stream.test_connection(_settings(), PASSWORD, "ffmpeg") == ""


def test_a_timed_out_connection_test_does_not_quote_the_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _run(command, **_kw):
        raise subprocess.TimeoutExpired(command, 30)

    monkeypatch.setattr(live_stream.subprocess, "run", _run)
    said = live_stream.test_connection(_settings(), PASSWORD, "ffmpeg")
    assert said.startswith("The test could not run")
    assert PASSWORD not in said
    assert "-password" not in said


def test_a_connection_test_that_cannot_start_still_says_why(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _run(command, **_kw):
        raise FileNotFoundError(2, "The system cannot find the file specified")

    monkeypatch.setattr(live_stream.subprocess, "run", _run)
    said = live_stream.test_connection(_settings(), PASSWORD, "ffmpeg")
    assert "cannot find the file" in said
    assert PASSWORD not in said
