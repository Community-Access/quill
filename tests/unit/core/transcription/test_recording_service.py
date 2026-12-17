"""Offline recording service, local selection, chapter cache and cancellation."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import transcripts
from quill.core.speech import service as engines
from quill.core.speech.provider import (
    SpeechCancelledError,
    SpeechError,
    TranscriptionRequest,
    TranscriptionResult,
    TranscriptionSegment,
)
from quill.core.speech.providers.sherpa_shared import SherpaSharedProvider
from quill.core.speech.registry import SpeechProviderRegistry
from quill.core.speech.transcribe import has_installed_offline_model, transcribe_audio_file
from quill.core.transcription import service, transcribe
from quill.core.transcription.recording_output import RecordingOutput
from quill.core.windows_dictation import cloud_files
from quill.core.windows_dictation.file_transcribe import (
    FileJob,
    FileTranscribeError,
    FileTranscriber,
    FileTranscript,
    Paragraph,
    Phrase,
    TranscriptionCancelled,
)


def transcript() -> FileTranscript:
    return FileTranscript(
        (
            Paragraph(
                0.5,
                "My name is Jane.",
                (Phrase(0.5, 2, "My name is Jane.", "Speaker 1"),),
                "Speaker 1",
            ),
            Paragraph(4.0, "Welcome!", (Phrase(4, 5, "Welcome!", "Speaker 2"),), "Speaker 2"),
        ),
        6,
        1,
    )


def local(provider_id, *models):
    provider = SimpleNamespace(
        id=provider_id,
        is_available=Mock(return_value=True),
        list_installed_models=Mock(return_value=[SimpleNamespace(id=name) for name in models]),
        list_supported_models=Mock(return_value=[SimpleNamespace(id="bundled")]),
        transcribe_file=Mock(
            return_value=TranscriptionResult(
                "Welcome!",
                (TranscriptionSegment(1.25, 3.5, "Welcome!", "Jane"),),
                provider_id=provider_id,
            )
        ),
    )
    return provider


def registry(*providers):
    result = SpeechProviderRegistry()
    for provider in providers:
        result.register(provider)
    return result


def network():
    provider = local("quillin", "cloud")
    provider.requires_network = True
    provider.is_available = Mock(side_effect=AssertionError("must not look for a key"))
    provider.list_installed_models = Mock(
        side_effect=AssertionError("must not inspect cloud models")
    )
    provider.transcribe_file = Mock(side_effect=AssertionError("no upload"))
    return provider


def test_default_uses_shared_model_once_and_honours_a_different_installed_choice(
    tmp_path, monkeypatch
):
    path = tmp_path / "synthetic.wav"
    path.write_bytes(b"test")
    seen = []

    def run(self, progress, cancelled):
        assert not cancelled()
        seen.append(self.job)
        return transcript()

    monkeypatch.setattr(FileTranscriber, "run", run)
    shared = SherpaSharedProvider(
        sherpa_present=lambda: True,
        built_in_folder=lambda _name: tmp_path,
        downloaded=lambda: [],
        adopt=lambda: [],
        speakers_ready=lambda: True,
    )
    network_only = network()
    old = local("whispercpp", "base")
    reg = registry(network_only, old, shared)
    result = transcribe_audio_file(path, registry=reg, language="es", output_timestamps=True)
    assert len(seen) == 1 and seen[0].language == "es" and seen[0].model == "whisper"
    assert result.provider_id == "sherpa" and result.segments[0].speaker == "Speaker 1"
    assert result.segments[1].start_seconds == 4 and old.transcribe_file.call_count == 0
    transcribe_audio_file(path, registry=reg, model_id="base")
    assert old.transcribe_file.call_count == 1 and len(seen) == 1
    assert transcribe_audio_file(path, registry=reg, model_id="whisper").provider_id == "sherpa"
    assert len(seen) == 2
    network_only.is_available.assert_not_called()
    network_only.transcribe_file.assert_not_called()


def test_document_and_metadata_are_built_once_without_saving(tmp_path, monkeypatch):
    seen = []

    def run(self):
        seen.append(self.job)
        return transcript()

    monkeypatch.setattr(FileTranscriber, "run", run)
    job = FileJob(
        tmp_path / "Seeds.wav", "local", language="es", output=RecordingOutput(sections="none")
    )
    result = transcribe(job)
    assert seen == [job] and result.meta.title == "Seeds"
    assert result.meta.language == "es" and result.meta.duration_ms == 6000
    assert result.meta.automatic and result.meta.engine == "local"
    assert [turn.start_ms for turn in result.turns] == [500, 4000]
    assert result.display_name("s1") == "Speaker 1"
    assert not list(tmp_path.iterdir())


def test_an_offline_route_never_reads_a_cloud_key_or_silently_uses_vosk(tmp_path):
    net = network()
    vosk = local("vosk", "lite")
    reg = registry(net, vosk)
    assert not has_installed_offline_model(reg)
    with pytest.raises(SpeechError, match="offline"):
        transcribe_audio_file(tmp_path / "test.wav", registry=reg)
    with pytest.raises(SpeechError, match="offline"):
        service.transcribe_provider(net, TranscriptionRequest(tmp_path / "test.wav", "cloud"))
    net.is_available.assert_not_called()
    net.transcribe_file.assert_not_called()
    vosk.transcribe_file.assert_not_called()


@pytest.mark.parametrize("installed", [True, False])
def test_deep_chapter_entry_keeps_its_fast_pass_both_caches_and_the_speaker(
    tmp_path, monkeypatch, installed
):
    from quill.ui.podcasts import chapter_cues

    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path / "cache")
    path = tmp_path / "part.fake"
    path.write_bytes(b"synthetic")
    fast = local("vosk", *(["fast"] if installed else []))
    other = local("sherpa", "accurate")
    net = network()
    monkeypatch.setattr(engines, "default_registry", lambda: registry(net, other, fast))
    progress = []
    rows = chapter_cues._transcribe_cues(path, "show", "episode", progress.append)
    assert len(rows) == 1 and rows[0].start_ms == 1250 and "Welcome" in rows[0].text
    assert progress and fast.transcribe_file.call_count == 1
    request = fast.transcribe_file.call_args.args[0]
    assert request.model_id == ("fast" if installed else "bundled")
    assert request.output_timestamps and request.source_path == path
    assert "Welcome!" in transcripts.load_cached_transcript("show", "episode")
    timed = transcripts.load_cached_transcript_vtt("show", "episode")
    assert "00:00:01.250 --> 00:00:03.500" in timed and "<v Jane>" in timed
    net.is_available.assert_not_called()
    other.transcribe_file.assert_not_called()


def test_chapter_fallback_is_local_and_never_retries_a_cancellation(tmp_path):
    fast = local("vosk", "quick")
    other = local("sherpa", "shared")
    net = network()
    reg = registry(net, fast, other)
    fast.transcribe_file.side_effect = SpeechCancelledError("stop")
    with pytest.raises(SpeechCancelledError):
        service.chapter_pass(tmp_path / "x", registry=reg)
    other.transcribe_file.assert_not_called()
    fast.transcribe_file.side_effect = SpeechError("missing model")
    assert service.chapter_pass(tmp_path / "x", registry=reg).provider_id == "sherpa"
    assert other.transcribe_file.call_count == 1
    net.is_available.assert_not_called()


@pytest.mark.parametrize(
    "model", ["openai:gpt-transcribe", cloud_files.GEMINI_MODEL, cloud_files.AZURE_MAI_MODEL]
)
def test_a_model_name_alone_never_authorizes_a_service_request(tmp_path, monkeypatch, model):
    run = Mock(side_effect=AssertionError("no provider"))
    monkeypatch.setattr(FileTranscriber, "run", run)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    job = FileJob(tmp_path / "a", model)
    with pytest.raises(FileTranscribeError, match="permission"):
        transcribe(job)
    with pytest.raises(FileTranscribeError, match="permission"):
        transcribe(job, approval=lambda _job: False)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: True)
    with pytest.raises(FileTranscribeError, match="Safe Mode"):
        transcribe(job, approval=lambda _job: True)
    run.assert_not_called()


def test_stopping_a_preview_does_not_cancel_or_reuse_its_sibling_job(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    began = Event()
    stopped = Event()

    def run(self, progress, cancelled):
        if self.job.path.name == "clip":
            began.set()
            assert stopped.wait(4)
            assert cancelled()
        else:
            assert not cancelled()
        return transcript()

    monkeypatch.setattr(FileTranscriber, "run", run)
    with ThreadPoolExecutor(max_workers=2) as pool:
        preview = pool.submit(
            service.recognize, FileJob(tmp_path / "clip", "local"), cancelled=stopped.is_set
        )
        assert began.wait(4)
        queued = pool.submit(
            service.recognize, FileJob(tmp_path / "queued", "local"), cancelled=lambda: False
        )
        stopped.set()
        with pytest.raises(TranscriptionCancelled):
            preview.result(5)
        assert queued.result(5) == transcript()


@pytest.mark.parametrize("host_kind", ["studio", "quill"])
@pytest.mark.parametrize("chosen", ["", "quillin", "whispercpp", "fasterwhisper"])
def test_caption_commands_check_local_models_off_thread_and_keep_language(
    tmp_path, monkeypatch, host_kind, chosen
):
    from contextlib import nullcontext
    from threading import Thread, get_ident

    from quill.ui.audio_studio import captions_command as studio
    from quill.ui.main_frame_speech import SpeechCommandsMixin

    source = tmp_path / "speech.wav"
    cloud = network()
    shared = local("sherpa", "moonshine", "whisper")
    cpp = local("whispercpp", "small")
    faster = local("fasterwhisper", "legacy")
    reg = registry(cpp, faster, shared, cloud)
    dialog = SimpleNamespace(GetPath=lambda: str(source))
    ui = get_ident()
    saves = []

    def background(_title, work, done):
        assert get_ident() == ui
        results = []
        worker = Thread(target=lambda: results.append(work(Mock())))
        worker.start()
        worker.join(3)
        done(results.pop())

    def on_worker():
        assert get_ident() != ui
        return reg

    host = SimpleNamespace(
        _wx=SimpleNamespace(
            FD_OPEN=1,
            FD_FILE_MUST_EXIST=2,
            ID_OK=1,
            FileDialog=lambda *_, **kw: nullcontext(dialog),
        ),
        settings=SimpleNamespace(windows_dictation_speech_language="es", speech_provider=chosen),
        frame=object(),
        _run_background_task=background,
        _speech_registry=on_worker,
        _show_modal_dialog=lambda *_: 1,
        _save_captions=lambda result, path: saves.append((result.provider_id, path)),
    )
    if host_kind == "studio":
        from quill.apps.studio import StudioAppFrame

        monkeypatch.setattr(studio, "_wildcard", lambda: "*")
        monkeypatch.setattr(
            studio, "_save_captions", lambda owner, result, path: owner._save_captions(result, path)
        )
        StudioAppFrame.generate_captions_offline(host)
    else:
        SpeechCommandsMixin.generate_captions_offline(host)
    expected = {"whispercpp": cpp, "fasterwhisper": faster}.get(chosen, shared)
    req = expected.transcribe_file.call_args.args[0]
    assert req.language == "es" and req.output_timestamps and not req.cloud_approved
    if expected is shared:
        assert req.model_id == "whisper"
    assert saves == [(expected.id, source)]
    cloud.is_available.assert_not_called()
    cloud.transcribe_file.assert_not_called()


def test_studio_beside_recording_keeps_offsets_speakers_and_existing_siblings(
    tmp_path, monkeypatch
):
    from quill.ui import outcome_report
    from quill.ui.audio_studio.captions_command import generate_captions

    source = tmp_path / "session.wav"
    previous = source.with_suffix(".vtt")
    previous.write_text("keep", encoding="utf-8")
    shared = local("sherpa", "whisper")
    shared.transcribe_file.return_value = TranscriptionResult(
        "A --> B", (TranscriptionSegment(1.125, 2.825, "A --> B", "Jo & Lee"),)
    )
    calls = []
    monkeypatch.setattr(outcome_report, "report_outcome", lambda *a, **kw: calls.append((a, kw)))
    host = SimpleNamespace(
        _wx=object(),
        settings=SimpleNamespace(),
        _speech_registry=lambda: registry(shared),
        _run_background_task=lambda _, work, done: done(work(Mock())),
    )
    generate_captions(host, source)
    assert len(calls) == 1 and shared.transcribe_file.call_count == 1
    assert previous.read_text(encoding="utf-8") == "keep"
    new_vtt = next(p for p in tmp_path.glob("*.vtt") if p != previous).read_text(encoding="utf-8")
    assert "00:00:01.125 --> 00:00:02.825" in new_vtt
    assert "<v Jo &amp; Lee>A --&gt; B</v>" in new_vtt
    assert "Jo & Lee: A --> B" in source.with_suffix(".srt").read_text(encoding="utf-8")
    assert "A --> B" in source.with_suffix(".transcript.txt").read_text(encoding="utf-8")
