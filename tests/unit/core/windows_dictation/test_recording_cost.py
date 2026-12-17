"""Synthetic recording consents. Never read a user's account or audio."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.transcription.recording_output import Episode, RecordingOutput
from quill.core.windows_dictation import cloud_file_consent as consent
from quill.core.windows_dictation import cloud_files as cloud
from quill.core.windows_dictation.file_transcribe import FileJob

MODEL = cloud.GEMINI_MODEL


@pytest.fixture
def recording(tmp_path, monkeypatch):
    audio = tmp_path / "meeting.wav"
    audio.write_bytes(b"synthetic")
    monkeypatch.setattr(cloud, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud, "_azure_location", lambda: "test region")
    return FileJob(audio, MODEL)


@pytest.mark.parametrize(
    ("start", "end", "seconds", "quoted"),
    [
        (None, None, 3600, "about 20 cents"),
        (1800000, 2700000, 3600, "about 5 cents"),
        (1800000, 2700000, 0, "about 5 cents"),
        (1800000, 0, 3600, "about 10 cents"),
        (1800000, 4500000, 3600, "about 10 cents"),
        (0, 1000, 3600, "less than 1 cent"),
    ],
)
def test_quote_uses_only_the_transmitted_range(recording, start, end, seconds, quoted):
    chapter = Episode("show", "guid", "Title", "Show", start_ms=start, end_ms=end)
    job = replace(
        recording,
        output=RecordingOutput(episode=chapter),
        destination="chapter" if start is not None else "episode",
    )
    title, text = consent.question(job, measured_seconds=seconds)
    assert "Google" in title and "meeting.wav" in text
    assert (
        f"Estimated cost (USD): {quoted} with Google Gemini "
        "at list price; actual charges may differ." in text
    )
    assert "free tier" in text and "people at Google" in text
    assert ("Only the chapter" in text) == (start is not None)


@pytest.mark.parametrize("duration", [0, -10, float("nan"), float("inf"), 20])
def test_unknown_or_unmeasured_end_is_never_a_zero_bill(recording, duration):
    chapter = Episode("show", "guid", "Title", "Show", start_ms=20000, end_ms=0)
    job = replace(recording, output=RecordingOutput(episode=chapter), destination="chapter")
    _, text = consent.question(job, measured_seconds=duration)
    assert "duration is unknown. Charges may apply." in text
    assert "Estimated cost (USD)" not in text


def test_price_follows_selected_model_and_local_rate(recording, monkeypatch):
    for model in (cloud.AZURE_MAI_MODEL, cloud.AZURE_FAST_MODEL, MODEL, "openai:gpt-transcribe"):
        monkeypatch.setitem(cloud._USD_PER_HOUR, model, 1.28)
        job = replace(recording, model=model)
        _, text = consent.question(job, measured_seconds=3600)
        assert cloud.engine_name(model) in text
        assert "(USD): about $1.28" in text
        monkeypatch.delitem(cloud._USD_PER_HOUR, model)
        _, text = consent.question(job, measured_seconds=3600)
        assert "rate is unknown. Charges may apply." in text


def test_changed_account_and_older_receipts_cannot_authorize_a_new_send(recording, monkeypatch):
    key = ["synthetic key one"]
    monkeypatch.setattr(cloud, "_key_for", lambda provider: key[0])
    scope = consent.approval_scope(recording)
    assert scope and key[0] not in scope
    stored = SimpleNamespace(cloud_approved=True, cloud_scope=scope, file_job=lambda: recording)
    assert consent.can_send(stored, recording)
    assert not consent.can_send(stored, replace(recording, language="es"))
    key[0] = "synthetic key two"
    assert not consent.can_send(stored, recording)
    key[0] = ""
    assert not consent.can_send(stored, recording)
    monkeypatch.setattr(cloud, "safe_mode_on", lambda: True)
    monkeypatch.setattr(cloud, "_key_for", lambda *_: pytest.fail("key in Safe Mode"))
    assert not consent.can_send(stored, recording)


@pytest.mark.parametrize("decision", ["yes", "no", "changed", "replaced", "safe"])
def test_actual_prompt_binds_yes_to_job_and_account(recording, monkeypatch, decision):
    wx = pytest.importorskip("wx")
    from quill.ui import dialog_contract
    from quill.ui.transcription_queue_record import ask_to_send

    host = SimpleNamespace(_dictation_say=Mock(), _safe_mode=decision == "safe")
    key = ["mock account"]
    monkeypatch.setattr(cloud, "_key_for", lambda _provider: key[0])
    monkeypatch.setattr(cloud, "_switched_off", lambda: set())

    def confirm(text, title, style, parent):
        assert "Estimated cost (USD): about 10 cents" in text and "mock account" not in text
        assert style & wx.NO_DEFAULT
        assert decision != "safe"
        if decision == "changed":
            key[0] = "another account"
        if decision == "replaced":
            recording.path.write_bytes(b"a replacement")
        return wx.NO if decision == "no" else wx.YES

    monkeypatch.setattr(dialog_contract, "show_message_box", confirm)
    approved = ask_to_send(host, recording, measured_seconds=1800)
    assert bool(approved) == (decision == "yes")
    if approved:
        assert approved == consent.approval_scope(recording)


@pytest.mark.parametrize("provider", [cloud.GEMINI_MODEL, cloud.AZURE_FAST_MODEL])
def test_changed_account_during_chapter_preparation_stops_before_send(
    recording, monkeypatch, provider, tmp_path
):
    from contextlib import contextmanager

    from quill.core.podcasts import chapter_audio
    from quill.core.transcription.service import recognize
    from quill.core.windows_dictation import cloud_files_run as run
    from quill.core.windows_dictation.file_transcribe import FileTranscribeError

    episode = Episode("show", "guid", "Title", "Show", start_ms=1200, end_ms=5555)
    job = replace(
        recording, model=provider, output=RecordingOutput(episode=episode), destination="chapter"
    )
    account = ["synthetic test account"]
    send = Mock(side_effect=AssertionError("no service calls"))
    monkeypatch.setattr(cloud, "_key_for", lambda _service: account[0])
    monkeypatch.setattr(run, "_key_for", lambda _service: account[0])
    monkeypatch.setattr(run, "_azure_location", lambda: "test region")
    monkeypatch.setattr(run, "switched_off", lambda _: False)
    monkeypatch.setattr(run, "safe_mode_on", lambda: False)
    monkeypatch.setattr(run, "_run_azure", send)
    monkeypatch.setattr(run, "_run_gemini", send)
    scope = consent.approval_scope(job)
    stored = SimpleNamespace(cloud_approved=True, cloud_scope=scope, file_job=lambda: job)

    @contextmanager
    def prepare(path, start, end):
        assert (path, start, end) == (job.path, 1200, 5555)
        account[0] = "different test account"
        temporary = tmp_path / "chapter.wav"
        temporary.write_bytes(b"synthetic")
        yield temporary

    monkeypatch.setattr(chapter_audio, "chapter_recording", prepare)
    assert consent.can_send(stored, job)
    with pytest.raises(FileTranscribeError, match="account changed"):
        recognize(job, approval=lambda current: consent.can_send(stored, current))
    send.assert_not_called()


def test_changed_account_during_openai_retry_requires_new_consent(recording, monkeypatch):
    from quill.core.transcription.service import recognize
    from quill.core.windows_dictation import openai_models, openai_transcribe
    from quill.core.windows_dictation.file_transcribe import FileTranscribeError, FileTranscriber

    account = ["synthetic test key"]
    monkeypatch.setattr(openai_models, "load_key", lambda: account[0])
    monkeypatch.setattr(openai_models, "cloud_problem", lambda: "")
    monkeypatch.setattr(cloud, "openai_switched_off", lambda: False)
    job = replace(recording, model="openai:gpt-transcribe")
    scope = consent.approval_scope(job)
    stored = SimpleNamespace(cloud_approved=True, cloud_scope=scope, file_job=lambda: job)

    def interrupted(*args, **kwargs):
        account[0] = "another synthetic account"
        raise openai_transcribe.OpenAIDictationError("Interrupted.")

    send = Mock(side_effect=interrupted)
    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", send)

    def phrase(worker, *args):
        callback, _notice = worker.engine(worker.job)
        callback(b"synthetic")

    monkeypatch.setattr(FileTranscriber, "_recording", phrase)
    with pytest.raises(FileTranscribeError, match="Nothing else was sent"):
        recognize(job, approval=lambda current: consent.can_send(stored, current))
    send.assert_called_once()


def test_replacing_a_later_recording_cannot_reuse_its_measured_duration(recording, monkeypatch):
    from quill.ui import dialog_contract
    from quill.ui.transcription_queue_record import ask_to_send

    host = SimpleNamespace(_dictation_say=Mock(), _safe_mode=False)
    monkeypatch.setattr(cloud, "_key_for", lambda _provider: "synthetic")
    monkeypatch.setattr(cloud, "_switched_off", lambda: set())
    prompt = Mock(side_effect=AssertionError("stale estimate"))
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)
    identity = consent.source_identity(recording.path)
    recording.path.write_bytes(b"synthetic replacement audio")
    assert not ask_to_send(host, recording, measured_seconds=1800, source=identity)
    host._dictation_say.assert_called_once()
    assert "recording changed" in host._dictation_say.call_args.args[0]
    prompt.assert_not_called()
