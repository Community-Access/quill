"""Cloud transcription for Transcribe a Recording: setup, Test, dispatch and sentences.

Transcription plan phases 5 and 6. Every request is replaced: the key store is a
dictionary, each engine's entry point is patched, and no test reaches the
network or the real Credential Manager.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pytest

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.windows_dictation import cloud_files, cloud_files_run
from quill.core.windows_dictation.cloud_files import (
    AZURE,
    AZURE_FAST_MODEL,
    AZURE_MAI_MODEL,
    GEMINI,
    GEMINI_MODEL,
    OPENAI,
    SAFE_MODE_SENTENCE,
    CloudFileError,
    KeyStore,
)
from quill.core.windows_dictation.cloud_files_run import check_service, transcribe_whole
from quill.core.windows_dictation.file_models import FileModel, estimate_sentence, file_models
from quill.core.windows_dictation.file_transcribe import (
    FileJob,
    FileTranscribeError,
    FileTranscriber,
    TranscriptionCancelled,
)

GEMINI_KEY = "AIzaFAKEgeminiKEY0123456789"
AZURE_KEY = "azurefakekey0123456789abcdef"


@pytest.fixture
def keys(tmp_path, monkeypatch):
    """A key store in memory and a settings folder of this test's own."""
    saved: dict[str, str] = {}

    def save_ai(provider: str, key: str) -> str:
        saved[provider] = key
        return ""

    def save_azure(key: str) -> str:
        saved[AZURE] = key
        return ""

    fake = KeyStore(
        ai_key=lambda provider: saved.get(provider, ""),
        save_ai_key=save_ai,
        azure_key=lambda: saved.get(AZURE, ""),
        save_azure_key=save_azure,
        delete_azure_key=lambda: saved.pop(AZURE, None) and None,
        folder=lambda: tmp_path / "speech-providers",
    )
    monkeypatch.setattr(cloud_files, "store", fake)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files_run, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files_run, "seams", cloud_files_run._Seams())
    return saved


@pytest.fixture
def recording(tmp_path) -> Path:
    path = tmp_path / "meeting.mp3"
    path.write_bytes(b"not really sound")
    return path


# -- setup: save, remove, offered -------------------------------------------------


def test_nothing_is_offered_until_a_key_is_saved(keys):
    assert cloud_files.offered_models() == []
    assert not cloud_files.service_state(GEMINI).offered


def test_saving_gemini_offers_it_and_says_choose_your_ai_shares_the_key(keys):
    sentence = cloud_files.save_service(GEMINI, GEMINI_KEY)
    assert keys[GEMINI] == GEMINI_KEY
    assert "Google Gemini is set up for transcription" in sentence
    assert "Choose Your AI uses the same key" in sentence
    assert [row[0] for row in cloud_files.offered_models()] == [GEMINI_MODEL]


def test_a_key_saved_in_choose_your_ai_is_offered_with_nothing_to_set_up(keys):
    keys[GEMINI] = GEMINI_KEY
    assert [row[0] for row in cloud_files.offered_models()] == [GEMINI_MODEL]


def test_azure_needs_a_region_or_endpoint_and_offers_both_engines(keys):
    with pytest.raises(CloudFileError, match="region of your Speech resource"):
        cloud_files.save_service(AZURE, AZURE_KEY, "not a region!")
    assert AZURE not in keys
    cloud_files.save_service(AZURE, AZURE_KEY, "EastUS")
    state = cloud_files.service_state(AZURE)
    assert state.offered and state.location == "eastus"
    assert [row[0] for row in cloud_files.offered_models()] == [AZURE_MAI_MODEL, AZURE_FAST_MODEL]


def test_an_endpoint_address_is_accepted_for_azure(keys):
    cloud_files.save_service(AZURE, AZURE_KEY, "https://my-speech.cognitiveservices.azure.com/")
    assert cloud_files.service_state(AZURE).location == (
        "https://my-speech.cognitiveservices.azure.com"
    )


def test_an_empty_key_with_nothing_saved_is_refused(keys):
    with pytest.raises(CloudFileError, match="Paste your Google Gemini key first"):
        cloud_files.save_service(GEMINI, "")


def test_removing_azure_forgets_its_key_and_region(keys):
    cloud_files.save_service(AZURE, AZURE_KEY, "eastus")
    sentence = cloud_files.remove_service(AZURE)
    assert AZURE not in keys
    assert "forgotten" in sentence
    assert cloud_files.offered_models() == []


def test_removing_gemini_keeps_its_key_for_choose_your_ai_and_save_restores_it(keys):
    cloud_files.save_service(GEMINI, GEMINI_KEY)
    sentence = cloud_files.remove_service(GEMINI)
    assert keys[GEMINI] == GEMINI_KEY
    assert "stays saved for Choose Your AI" in sentence
    assert cloud_files.offered_models() == []
    cloud_files.save_service(GEMINI, "")  # an empty box keeps the saved key
    assert [row[0] for row in cloud_files.offered_models()] == [GEMINI_MODEL]


def test_removing_openai_hides_it_from_the_model_list(keys):
    keys[OPENAI] = "sk-fake"
    cloud_files.remove_service(OPENAI)
    assert cloud_files.openai_switched_off()


def test_no_key_is_written_to_the_settings_file(keys, tmp_path):
    cloud_files.save_service(GEMINI, GEMINI_KEY)
    cloud_files.save_service(AZURE, AZURE_KEY, "eastus")
    written = (tmp_path / "speech-providers" / "cloud-transcription.json").read_text("utf-8")
    assert GEMINI_KEY not in written and AZURE_KEY not in written


def test_safe_mode_refuses_saving_and_offers_nothing(keys, monkeypatch):
    keys[GEMINI] = GEMINI_KEY
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: True)
    with pytest.raises(CloudFileError, match="Safe Mode"):
        cloud_files.save_service(GEMINI, GEMINI_KEY)
    assert cloud_files.offered_models() == []


# -- the model list, cost and consent ---------------------------------------------


def test_cloud_rows_join_the_list_last_and_are_never_suggested(keys):
    keys[GEMINI] = GEMINI_KEY
    rows = file_models(
        "en", installed=(), built_in=("whisper",), cloud=cloud_files.offered_models()
    )
    assert rows[-1].id == GEMINI_MODEL
    assert rows[-1].cloud
    from quill.core.windows_dictation.file_models import default_model

    chosen = default_model(rows)
    assert chosen is not None and not chosen.cloud


def test_the_estimate_says_what_a_recording_costs(keys):
    model = FileModel(AZURE_MAI_MODEL, "Microsoft MAI-Transcribe-2", "", ("en",), None)
    sentence = estimate_sentence(model, 58 * 60, weak=False)
    assert "Microsoft Azure's speed depends on your internet connection" in sentence
    assert "about 52 cents with Microsoft Azure" in sentence
    assert "check the company's current price" in sentence


def test_each_company_has_its_own_consent_question(keys):
    title, text = cloud_files.consent_for(GEMINI_MODEL)
    assert title == "Send this recording to Google?"
    assert "Audio leaves this computer" in text and "free tier" in text
    title, _ = cloud_files.consent_for(AZURE_FAST_MODEL)
    assert title == "Send this recording to Microsoft?"
    title, _ = cloud_files.consent_for("openai:gpt-transcribe")
    assert title == "Send this recording to OpenAI?"


# -- Test --------------------------------------------------------------------------


def test_test_sends_one_request_and_says_how_long_it_took(keys, monkeypatch):
    sent: list[tuple[str, bytes]] = []
    times = iter([10.0, 11.25])
    monkeypatch.setattr(
        cloud_files_run,
        "seams",
        cloud_files_run._Seams(
            gemini=lambda key, audio: sent.append((key, audio)), clock=lambda: next(times)
        ),
    )
    sentence = check_service(GEMINI, GEMINI_KEY)
    assert sentence == "Google Gemini answered in 1.2 seconds. Your key works for transcription."
    assert len(sent) == 1 and sent[0][0] == GEMINI_KEY
    assert sent[0][1][:4] == b"RIFF" and sent[0][1][44:] == bytes(3 * 16_000 * 2)


def test_test_uses_the_saved_key_when_the_box_is_empty(keys, monkeypatch):
    keys[AZURE] = AZURE_KEY
    cloud_files.save_service(AZURE, "", "westeurope")
    heard: list[tuple[str, str]] = []
    monkeypatch.setattr(
        cloud_files_run,
        "seams",
        cloud_files_run._Seams(azure=lambda key, place, path: heard.append((key, place))),
    )
    assert "Microsoft Azure answered" in check_service(AZURE)
    assert heard == [(AZURE_KEY, "westeurope")]


def test_test_without_a_key_sends_nothing(keys):
    with pytest.raises(CloudFileError, match="Paste your OpenAI key first"):
        check_service(OPENAI)


@pytest.mark.parametrize(
    ("error_name", "expected"),
    [
        ("AzureKeyError", "did not accept the key, or the Speech resource has used up"),
        ("AzureRegionError", "could not find that Speech resource"),
        ("AzureRateError", "limiting requests"),
        ("AzureSizeError", "shorter than 2 hours and smaller than 250 MB"),
        ("AzureTimeoutError", "did not answer in time"),
    ],
)
def test_azure_failures_become_plain_sentences(keys, monkeypatch, error_name, expected):
    from quill.core.speech import azure_fast_transcribe

    error_type = getattr(azure_fast_transcribe, error_name)

    def fail(_key: str, _place: str, _path: Path) -> None:
        raise error_type("raw")

    monkeypatch.setattr(cloud_files_run, "seams", cloud_files_run._Seams(azure=fail))
    with pytest.raises(CloudFileError, match=expected):
        check_service(AZURE, AZURE_KEY, "eastus")


def test_gemini_failure_sentences_pass_through_without_the_key(keys, monkeypatch):
    from quill.core.speech.gemini_transcribe_api import failure_for

    def fail(key: str, _audio: bytes) -> None:
        raise failure_for(401, b'{"error": {"message": "API key not valid"}}', key)

    monkeypatch.setattr(cloud_files_run, "seams", cloud_files_run._Seams(gemini=fail))
    with pytest.raises(CloudFileError) as caught:
        check_service(GEMINI, GEMINI_KEY)
    assert "did not accept the saved key" in str(caught.value)
    assert GEMINI_KEY not in str(caught.value)


def test_gemini_rate_limit_and_no_credit_say_so(keys, monkeypatch):
    from quill.core.speech.gemini_transcribe_api import failure_for

    def fail(key: str, _audio: bytes) -> None:
        raise failure_for(429, b"{}", key)

    monkeypatch.setattr(cloud_files_run, "seams", cloud_files_run._Seams(gemini=fail))
    with pytest.raises(CloudFileError, match="rate limit or its daily quota"):
        check_service(GEMINI, GEMINI_KEY)


def test_test_is_refused_in_safe_mode_before_anything_is_sent(keys, monkeypatch):
    sent: list[str] = []
    monkeypatch.setattr(cloud_files_run, "safe_mode_on", lambda: True)
    monkeypatch.setattr(
        cloud_files_run,
        "seams",
        cloud_files_run._Seams(gemini=lambda key, audio: sent.append(key)),
    )
    with pytest.raises(CloudFileError) as caught:
        check_service(GEMINI, GEMINI_KEY)
    assert caught.value.args[0] == SAFE_MODE_SENTENCE
    assert sent == []


def test_the_gemini_test_puts_the_key_in_a_header_never_the_address(keys, monkeypatch):
    from quill.core.speech import gemini_transcribe_api as api

    seen: list[tuple[str, dict[str, str]]] = []

    def opener(method: str, url: str, headers: Any, body: Any, timeout: float) -> Any:
        seen.append((url, dict(headers)))
        return api.HttpReply(200, {}, b'{"status": "completed", "outputs": []}')

    real_client = api.GeminiTranscribeClient
    monkeypatch.setattr(
        api,
        "GeminiTranscribeClient",
        lambda key, **kw: real_client(key, opener=opener, sleep=lambda _s: None, **kw),
    )
    monkeypatch.setattr(api, "_safe_mode", lambda: False)
    check_service(GEMINI, GEMINI_KEY)
    assert seen and all(GEMINI_KEY not in url for url, _headers in seen)
    assert seen[0][1]["x-goog-api-key"] == GEMINI_KEY


# -- running a recording --------------------------------------------------------


def _cues(*rows: tuple[int, int, str, str]) -> list[TranscriptCue]:
    return [TranscriptCue(start, end, text, speaker) for start, end, text, speaker in rows]


def test_gemini_dispatch_passes_speakers_language_and_my_words(keys, monkeypatch, recording):
    from quill.core.speech import gemini_transcribe

    keys[GEMINI] = GEMINI_KEY
    asked: dict[str, Any] = {}

    def fake(path: Path, **kwargs: Any) -> Any:
        asked.update(kwargs, path=path)
        return gemini_transcribe.GeminiTranscript(
            tuple(_cues((0, 1500, "Hello there.", "Speaker 1"))), (), 1, ("Speaker 1",)
        )

    monkeypatch.setattr(gemini_transcribe, "transcribe_file", fake)
    job = FileJob(recording, GEMINI_MODEL, language="es", keywords=("Okonkwo",), find_speakers=True)
    result = transcribe_whole(job)
    assert asked["speakers"] is True and asked["language"] == "es"
    assert asked["vocabulary"] == ("Okonkwo",) and asked["key"] == GEMINI_KEY
    assert result.cues[0].speaker == "Speaker 1" and result.audio_seconds == 1.5


def test_azure_mai_and_fast_respect_find_speakers(keys, monkeypatch, recording):
    from quill.core.speech import azure_fast_transcribe

    cloud_files.save_service(AZURE, AZURE_KEY, "eastus")
    calls: list[tuple[str, str, dict[str, Any]]] = []

    def mai(path: Path, key: str, endpoint: str, **kwargs: Any) -> list[TranscriptCue]:
        calls.append(("mai", endpoint, kwargs))
        return _cues((0, 900, "Hi.", "Speaker 1"))

    def fast(path: Path, key: str, endpoint: str, **kwargs: Any) -> list[TranscriptCue]:
        calls.append(("fast", endpoint, kwargs))
        return _cues((0, 900, "Hi.", "Speaker 1"))

    monkeypatch.setattr(azure_fast_transcribe, "transcribe_mai", mai)
    monkeypatch.setattr(azure_fast_transcribe, "transcribe_fast", fast)
    transcribe_whole(FileJob(recording, AZURE_MAI_MODEL, keywords=("QUILL",), find_speakers=True))
    transcribe_whole(FileJob(recording, AZURE_FAST_MODEL))
    assert calls[0][0] == "mai" and calls[0][2]["diarize"] is True
    assert calls[0][2]["phrases"] == ("QUILL",)
    assert calls[0][1] == "https://eastus.api.cognitive.microsoft.com"
    assert calls[1][0] == "fast" and calls[1][2]["diarize"] is False
    assert calls[1][2]["locales"] == ("en-US",)


def test_a_cloud_run_with_no_key_says_where_to_set_it_up(keys, recording):
    with pytest.raises(CloudFileError, match="Set Up Cloud Transcription"):
        transcribe_whole(FileJob(recording, GEMINI_MODEL))


def test_a_cloud_run_is_refused_in_safe_mode(keys, monkeypatch, recording):
    keys[GEMINI] = GEMINI_KEY
    monkeypatch.setattr(cloud_files_run, "safe_mode_on", lambda: True)
    with pytest.raises(CloudFileError, match="Safe Mode"):
        transcribe_whole(FileJob(recording, GEMINI_MODEL))


def test_gemini_refuses_a_file_over_two_gigabytes(keys, monkeypatch, recording):
    keys[GEMINI] = GEMINI_KEY
    monkeypatch.setattr(cloud_files_run, "_GEMINI_MAX_BYTES", 4)
    with pytest.raises(CloudFileError, match="too large for Google Gemini"):
        transcribe_whole(FileJob(recording, GEMINI_MODEL))


def test_network_down_is_a_plain_sentence(keys, monkeypatch, recording):
    from quill.core.speech import gemini_transcribe
    from quill.core.speech.gemini_transcribe_api import GeminiTranscribeError

    keys[GEMINI] = GEMINI_KEY

    def offline(_path: Path, **_kwargs: Any) -> Any:
        raise GeminiTranscribeError(
            "Google Gemini could not be reached. Check the internet connection and try again."
        )

    monkeypatch.setattr(gemini_transcribe, "transcribe_file", offline)
    with pytest.raises(CloudFileError, match="could not be reached"):
        transcribe_whole(FileJob(recording, GEMINI_MODEL))


def test_the_transcriber_turns_speaker_cues_into_labelled_paragraphs(recording):
    from quill.core.windows_dictation.cloud_files_run import CloudFileResult

    cues = _cues(
        (0, 2000, "Welcome to the show.", "Speaker 1"),
        (2100, 4000, "Thanks for having me.", "Speaker 2"),
        (4100, 6000, "Let us begin.", "Speaker 1"),
    )
    transcriber = FileTranscriber(
        FileJob(recording, GEMINI_MODEL),
        whole_file=lambda job, progress, cancelled: CloudFileResult(tuple(cues), 6.0),
    )
    transcript = transcriber.run()
    assert [p.speaker for p in transcript.paragraphs] == ["Speaker 1", "Speaker 2", "Speaker 1"]
    assert transcript.text().splitlines()[0] == "Speaker 1: Welcome to the show."
    assert [cue.speaker for cue in transcript.cues()] == ["Speaker 1", "Speaker 2", "Speaker 1"]
    assert cloud_files.last_engine() == GEMINI_MODEL
    assert "Google Gemini, gemini-transcribe-1, in Google's cloud" in (
        cloud_files.transcription_clause()
    )


def test_one_speaker_is_not_labelled(recording):
    from quill.core.windows_dictation.cloud_files_run import CloudFileResult

    cues = _cues((0, 2000, "Just me talking.", "Speaker 1"))
    transcriber = FileTranscriber(
        FileJob(recording, AZURE_FAST_MODEL),
        whole_file=lambda job, progress, cancelled: CloudFileResult(tuple(cues), 2.0),
    )
    assert transcriber.run().text() == "Just me talking."


def test_a_cloud_error_reaches_the_queue_as_a_file_transcribe_error(recording):
    def fail(job: Any, progress: Any, cancelled: Any) -> Any:
        raise CloudFileError("Microsoft Azure is limiting requests from this resource.")

    with pytest.raises(FileTranscribeError, match="limiting requests"):
        FileTranscriber(FileJob(recording, AZURE_MAI_MODEL), whole_file=fail).run()


def test_stopping_a_cloud_run_cancels(keys, recording):
    keys[GEMINI] = GEMINI_KEY
    with pytest.raises(TranscriptionCancelled):
        transcribe_whole(FileJob(recording, GEMINI_MODEL), cancelled=lambda: True)


def test_keys_never_reach_the_log(keys, monkeypatch, caplog, recording):
    from quill.core.speech import azure_fast_transcribe

    caplog.set_level(logging.DEBUG)
    cloud_files.save_service(AZURE, AZURE_KEY, "eastus")
    cloud_files.save_service(GEMINI, GEMINI_KEY)

    def fail(*_args: Any, **_kwargs: Any) -> Any:
        raise azure_fast_transcribe.AzureKeyError("refused")

    monkeypatch.setattr(azure_fast_transcribe, "transcribe_fast", fail)
    with pytest.raises(CloudFileError) as caught:
        transcribe_whole(FileJob(recording, AZURE_FAST_MODEL))
    assert AZURE_KEY not in str(caught.value)
    assert AZURE_KEY not in caplog.text and GEMINI_KEY not in caplog.text


def test_the_azure_key_travels_in_a_header_not_the_address(keys, monkeypatch, recording):
    from quill.core.speech import azure_fast_transcribe

    seen: list[Any] = []

    def capture(request: Any, cancel: Any) -> dict[str, Any]:
        seen.append(request)
        return {"phrases": []}

    monkeypatch.setattr(azure_fast_transcribe, "_send", capture)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    cloud_files.save_service(AZURE, AZURE_KEY, "eastus")
    transcribe_whole(FileJob(recording, AZURE_FAST_MODEL))
    request = seen[0]
    assert AZURE_KEY not in request.full_url
    assert request.unredirected_hdrs["Ocp-apim-subscription-key"] == AZURE_KEY
