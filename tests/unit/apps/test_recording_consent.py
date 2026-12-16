"""Recording consent, provider boundaries and restarts. No network or real key store."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
import wx

from quill.core.windows_dictation import cloud_file_consent as consent
from quill.core.windows_dictation import cloud_files as cloud
from quill.core.windows_dictation import cloud_files_run as run
from quill.core.windows_dictation import openai_models
from quill.core.windows_dictation.file_models import FileModel, openai_file_models
from quill.core.windows_dictation.file_queue import FAILED, TranscriptionJob
from quill.core.windows_dictation.file_transcribe import FileJob, FileTranscribeError
from quill.ui import dialog_contract
from quill.ui import transcription_queue_runtime as runtime
from quill.ui.transcription_queue_record import stored_job
from tests.unit.apps.test_lite_transcribe_audio_file import (
    _choose,
    _FakeTranscriber,
)
from tests.unit.apps.test_lite_transcribe_audio_file import transcribe as transcribe

_ENGINES = (
    cloud.GEMINI_MODEL,
    cloud.AZURE_MAI_MODEL,
    cloud.AZURE_FAST_MODEL,
    "openai:gpt-transcribe",
)


@pytest.fixture
def account(tmp_path, monkeypatch):
    saved = dict.fromkeys((cloud.GEMINI, cloud.OPENAI, cloud.AZURE), "mock-only-key")
    store = cloud.KeyStore(
        folder=lambda: tmp_path,
        ai_key=lambda provider: saved.get(provider, ""),
        save_ai_key=lambda provider, value: saved.__setitem__(provider, value) or "",
        azure_key=lambda: saved.get(cloud.AZURE, ""),
        save_azure_key=lambda value: saved.__setitem__(cloud.AZURE, value) or "",
        delete_azure_key=lambda: saved.pop(cloud.AZURE, "") and None,
    )
    monkeypatch.setattr(cloud, "store", store)
    monkeypatch.setattr(openai_models, "load_key", lambda: saved.get("openai", ""))
    monkeypatch.setattr(run, "seams", run._Seams())
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    cloud.save_service(cloud.AZURE, "", "eastus")
    return saved


@pytest.mark.parametrize("model", _ENGINES)
def test_lite_shift_f5_asks_for_every_file_and_only_queues_yes(
    model, account, transcribe, monkeypatch
):
    host, first, _ = transcribe
    second = first.with_name("second.mp3")
    second.write_bytes(b"not audio")
    asked = []

    def confirm(message, title, style, parent):
        assert style & wx.NO_DEFAULT
        assert "mock-only-key" not in message
        asked.append(message)
        return wx.YES if second.name in message else wx.NO

    monkeypatch.setattr(dialog_contract, "show_message_box", confirm)
    monkeypatch.setattr(host, "_transcribe_keywords", lambda: ("Okonkwo",))
    row = FileModel(model, model, "", ("en",), None)
    _choose(first, model=row, paths=(first, second))
    host.cmd_transcribe_audio_file()
    assert len(asked) == 2
    assert first.name in asked[0] and second.name in asked[1]
    assert cloud.engine_name(model) in asked[0]
    assert ("My Words and Phrases" in asked[0]) == (model != cloud.AZURE_FAST_MODEL)
    if model == cloud.GEMINI_MODEL:
        assert "free tier" in asked[0] and "people at Google" in asked[0]
    assert [job.path for job in _FakeTranscriber.jobs] == [second]
    queue = runtime.repository_for(host)
    [stored] = queue.jobs()
    assert consent.can_send(stored, _FakeTranscriber.jobs[0])
    assert "mock-only-key" not in queue.path.read_text(encoding="utf-8")


@pytest.mark.parametrize("model", _ENGINES)
def test_retry_requires_a_new_yes_then_dispatches_exactly_once(
    model, account, transcribe, monkeypatch
):
    host, first, _ = transcribe
    queue = runtime.repository_for(host)
    job = FileJob(first, model)
    queued = stored_job(
        job, host, batch="", cloud_approved=True, cloud_scope=consent.approval_scope(job)
    )
    queued.state = FAILED
    queue.add([queued])
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.NO)
    assert not runtime.retry(queued.id, host)
    assert queue.get(queued.id).state == FAILED and not _FakeTranscriber.jobs
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    assert runtime.retry(queued.id, host)
    assert [j.model for j in _FakeTranscriber.jobs] == [model]


@pytest.mark.parametrize("model", _ENGINES)
def test_safe_mode_stops_setup_queue_and_recovery_before_key_reads(
    model, account, transcribe, monkeypatch
):
    host, path, _ = transcribe
    job = FileJob(path, model)
    queued = stored_job(
        job, host, batch="", cloud_approved=True, cloud_scope=consent.approval_scope(job)
    )
    queue = runtime.repository_for(host)
    queue.add([queued])
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    monkeypatch.setattr(cloud, "_key_for", lambda *_: pytest.fail("read a key"))
    monkeypatch.setattr(openai_models, "load_key", lambda: pytest.fail("read a key"))
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: pytest.fail("asked"))
    _choose(path, model=FileModel(model, model, "", ("en",), None))
    host.cmd_transcribe_audio_file()
    assert not cloud.service_state(cloud.AZURE).offered
    with pytest.raises(cloud.CloudFileError, match="Safe Mode"):
        cloud.remove_service(cloud.GEMINI)
    assert runtime.resume(host) == 0
    assert "Safe Mode" in queue.get(queued.id).message
    assert _FakeTranscriber.jobs == []


@pytest.mark.parametrize(
    "change", ["file", "model", "path", "vocabulary", "version", "wrong-type", "missing", "region"]
)
def test_recovery_refuses_to_reuse_stale_approval(change, account, transcribe, monkeypatch):
    host, first, _ = transcribe
    job = FileJob(first, cloud.AZURE_MAI_MODEL)
    stored = stored_job(
        job, host, batch="", cloud_approved=True, cloud_scope=consent.approval_scope(job)
    )
    data = stored.to_mapping()
    if change == "file":
        first.write_bytes(b"replacement contents, never audio")
    elif change == "model":
        data["model"] = cloud.GEMINI_MODEL
    elif change == "path":
        data["source_path"] += ".changed"
    elif change == "vocabulary":
        data["keywords"] = ["changed"]
    elif change == "version":
        provider = cloud.service(cloud.AZURE)
        monkeypatch.setitem(cloud._BY_ID, cloud.AZURE, replace(provider, consent_version=2))
    elif change == "wrong-type":
        data["cloud_approved"] = "false"
    elif change == "missing":
        del data["cloud_scope"]
    else:
        cloud.save_service(cloud.AZURE, "", "westeurope")
    queue = runtime.repository_for(host)
    queue.add([TranscriptionJob.from_mapping(data)])
    assert runtime.resume(host) == 0
    assert queue.get(stored.id).state == FAILED and not _FakeTranscriber.jobs


def test_disabling_service_blocks_in_flight_queue_before_worker(account, transcribe, monkeypatch):
    host, first, _ = transcribe
    job = FileJob(first, cloud.GEMINI_MODEL)
    scope = consent.approval_scope(job)
    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_start_next", lambda: None)
        entries = runtime.enqueue_many([job], host, cloud_approved=True, scopes=[scope])
    cloud.remove_service(cloud.GEMINI)
    runtime._start_next()
    assert _FakeTranscriber.jobs == []
    assert runtime.repository_for(host).get(entries[0].queue_job.id).state == FAILED


def test_unsupported_models_are_not_fallbacks(account, tmp_path):
    assert openai_file_models([
        "whisper-1",
        "gpt-live-transcribe",
        "gpt-transcribe",
        "gpt-4o-transcribe",
        "unreviewed-transcribe",
    ]) == ["gpt-transcribe"]
    path = tmp_path / "file"
    path.write_bytes(b"x")
    for model in ("azure_mai:MAI-Transcribe-2.5", "gemini:chat"):
        with pytest.raises(cloud.CloudFileError, match="supported"):
            run.transcribe_whole(FileJob(path, model))
    from quill.core.windows_dictation.file_transcribe import openai_engine

    with pytest.raises(FileTranscribeError):
        openai_engine("unreviewed-transcribe", "en", ())


def test_exceptions_and_settings_never_expose_input_key(account, tmp_path, monkeypatch):
    secret = "mock-only-key"
    monkeypatch.setattr(run.seams, "gemini", lambda *_: (_ for _ in ()).throw(RuntimeError(secret)))
    with pytest.raises(cloud.CloudFileError) as error:
        run.check_service(cloud.GEMINI, secret)
    assert secret not in str(error.value)
    config = tmp_path / "cloud-transcription.json"
    config.write_text(
        json.dumps({"key": secret, "off": [secret], "azure_location": "https://outside.invalid"})
    )
    cloud.save_service(cloud.OPENAI, secret)
    assert json.loads(config.read_text()) == {"off": []}
    with pytest.raises(cloud.CloudFileError):
        cloud._endpoint("https://outside.invalid")
    for region in (
        "a" * 32,
        "secret",
        "https://secret.cognitiveservices.azure.com",
        "https://abc.cognitiveservices.azure.com/?key=secret",
    ):
        with pytest.raises(cloud.CloudFileError):
            cloud.save_service(cloud.AZURE, "secret", region)
    assert "secret" not in config.read_text()


def test_unavailable_key_store_never_reports_false_save_or_remove(account, monkeypatch):
    monkeypatch.setattr(cloud.store, "save_azure_key", lambda _: "")
    monkeypatch.setattr(cloud.store, "delete_azure_key", lambda: None)
    with pytest.raises(cloud.CloudFileError, match="could not verify"):
        cloud.save_service(cloud.AZURE, "new-mock-key", "westus")
    with pytest.raises(cloud.CloudFileError, match="could not remove"):
        cloud.remove_service(cloud.AZURE)
    assert cloud.service_state(cloud.AZURE).location == "eastus"


def test_fast_honours_other_language_and_cancel_during_backoff(account, transcribe, monkeypatch):
    from quill.core.speech import azure_fast_transcribe as azure

    _, path, _ = transcribe
    stop = []

    def fast(*a, **kw):
        assert kw["diarize"] and kw["locales"] == ("es-ES",)
        stop.append(True)
        assert kw["cancel"].wait(10)
        return []

    monkeypatch.setattr(azure, "transcribe_fast", fast)
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled

    with pytest.raises(TranscriptionCancelled):
        run.transcribe_whole(
            FileJob(path, cloud.AZURE_FAST_MODEL, language="es", find_speakers=True),
            cancelled=lambda: bool(stop),
        )
