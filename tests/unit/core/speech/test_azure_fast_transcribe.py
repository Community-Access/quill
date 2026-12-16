"""Exercise the two public cue clients and the legacy text route with mocked HTTP only."""

from __future__ import annotations

import io
import json
from email import policy
from email.parser import BytesParser
from unittest.mock import Mock
from urllib.error import HTTPError, URLError

import pytest

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.speech import azure_fast_transcribe as azure
from quill.core.speech import cloud_transcribers as registry

ENDPOINT = "https://sample.cognitiveservices.azure.com"
KEY = "test-placeholder"
PAYLOAD = {
    "phrases": [
        {
            "text": "Good day.",
            "offsetMilliseconds": 500,
            "durationMilliseconds": 240,
            "speaker": 0,
            "words": [
                {"text": "Good", "offsetMilliseconds": 510, "durationMilliseconds": 90},
                {"text": "day.", "offsetMilliseconds": 620, "durationMilliseconds": 110},
            ],
        }
    ],
    "combinedPhrases": [{"text": "Good day."}],
}


@pytest.fixture(autouse=True)
def http(monkeypatch):
    fake = Mock(side_effect=lambda *_a, **_kw: io.BytesIO(json.dumps(PAYLOAD).encode()))
    monkeypatch.setattr(azure.transport, "urlopen", fake)
    return fake


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "sample.bin"
    path.write_bytes(b"mock file contents")
    return path


def definition(http):
    request = http.call_args.args[0]
    assert (
        request.full_url
        == ENDPOINT + "/speechtotext/transcriptions:transcribe?api-version=2025-10-15"
    )
    assert request.get_method() == "POST"
    assert not isinstance(request.data, bytes)
    body = b"".join(request.data)
    assert len(body) == int(request.get_header("Content-length"))
    assert KEY not in request.full_url and KEY.encode() not in body
    assert request.unredirected_hdrs["Ocp-apim-subscription-key"] == KEY
    header = f"Content-Type: {request.get_header('Content-type')}\r\n\r\n".encode()
    message = BytesParser(policy=policy.default).parsebytes(header + body)
    parts = {p.get_param("name", header="content-disposition"): p for p in message.iter_parts()}
    assert set(parts) == {"definition", "audio"}
    assert parts["audio"].get_payload(decode=True) == b"mock file contents"
    assert parts["definition"].get_content_type() == "application/json"
    return json.loads(parts["definition"].get_payload(decode=True))


def test_fast_request_and_phrase_response(clip, http, caplog):
    cues = azure.transcribe_fast(clip, KEY, ENDPOINT, locales=["fr-FR", "en-GB"], max_speakers=4)
    assert cues == [TranscriptCue(500, 740, "Good day.", "Speaker 1")]
    assert definition(http) == {
        "profanityFilterMode": "None",
        "locales": ["fr-FR", "en-GB"],
        "diarization": {"enabled": True, "maxSpeakers": 4},
    }
    assert KEY not in caplog.text


@pytest.mark.parametrize("client", [azure.transcribe_fast, azure.transcribe_mai])
def test_word_cues_keep_the_phrase_speaker(client, clip, http):
    assert client(clip, KEY, ENDPOINT, word_level=True) == [
        TranscriptCue(510, 600, "Good", "Speaker 1"),
        TranscriptCue(620, 730, "day.", "Speaker 1"),
    ]
    fields = definition(http)
    if client == azure.transcribe_mai:
        assert fields["enhancedMode"]["modelOptions"]["timestamps"] == "word"
        assert fields["enhancedMode"]["model"] == "MAI-Transcribe-2"


def test_existing_mai_route_uses_the_pinned_model_and_combined_text(clip, http):
    spec = registry.CLOUD_REST_SPECS["azure_mai"]
    assert spec.max_file_mb == 250
    assert (
        registry.transcribe_rest(
            spec, clip, KEY, endpoint=registry.azure_mai_url(ENDPOINT), language="fr"
        )
        == "Good day."
    )
    fields = definition(http)
    assert fields["enhancedMode"]["model"] == "MAI-Transcribe-2"
    assert fields["locales"] == ["fr"]


def failed(status):
    return HTTPError(ENDPOINT, status, "synthetic failure", {}, io.BytesIO())


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, azure.AzureKeyError),
        (403, azure.AzureKeyError),
        (404, azure.AzureRegionError),
        (413, azure.AzureSizeError),
        (408, azure.AzureTimeoutError),
        (504, azure.AzureTimeoutError),
        (400, registry.CloudTranscribeError),
    ],
)
def test_http_error_without_echoing_secrets(clip, http, status, error):
    http.side_effect = failed(status)
    with pytest.raises(error) as caught:
        azure.transcribe_fast(clip, KEY, ENDPOINT)
    assert KEY not in str(caught.value)
    assert caught.value.code.startswith("QUILL-")


def test_rate_limit_retries_then_succeeds(clip, http, monkeypatch):
    sleep = Mock()
    monkeypatch.setattr(azure.time, "sleep", sleep)
    http.side_effect = [failed(429), failed(429), io.BytesIO(json.dumps(PAYLOAD).encode())]
    assert azure.transcribe_mai(clip, KEY, ENDPOINT)[0].text == "Good day."
    assert [call.args for call in sleep.call_args_list] == [(2,), (4,)]


def test_repeated_rate_limit_is_bounded(clip, http, monkeypatch):
    monkeypatch.setattr(azure.time, "sleep", lambda _: None)
    http.side_effect = [failed(429) for _ in range(6)]
    with pytest.raises(azure.AzureRateError):
        azure.transcribe_fast(clip, KEY, ENDPOINT)
    assert http.call_count == 6


@pytest.mark.parametrize("failure", [TimeoutError(), URLError(TimeoutError())])
def test_timeout(clip, http, failure):
    http.side_effect = failure
    with pytest.raises(azure.AzureTimeoutError):
        azure.transcribe_fast(clip, KEY, ENDPOINT)


@pytest.mark.parametrize("client", [azure.transcribe_fast, azure.transcribe_mai])
def test_safe_mode_before_file_or_network(client, monkeypatch, tmp_path, http):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(registry.CloudTranscribeError, match="Safe Mode"):
        client(tmp_path / "absent", KEY, ENDPOINT)
    http.assert_not_called()


@pytest.mark.parametrize("size", [250_000_000, 250_000_001])
def test_exclusive_size_cap(clip, http, size):
    with clip.open("wb") as stream:
        stream.truncate(size)
    with pytest.raises(azure.AzureSizeError):
        registry.transcribe_rest(
            registry.CLOUD_REST_SPECS["azure_mai"], clip, KEY, endpoint=ENDPOINT
        )
    http.assert_not_called()


def test_duration_and_region_validation(clip, http):
    with pytest.raises(azure.AzureSizeError):
        azure.transcribe_fast(clip, KEY, ENDPOINT, duration_ms=7_200_000)
    for address in [
        "http://sample.cognitiveservices.azure.com",
        ENDPOINT + "@example.com",
        ENDPOINT + "?key=bogus",
    ]:
        with pytest.raises(azure.AzureRegionError):
            azure.transcribe_mai(clip, KEY, address)
    http.assert_not_called()


@pytest.mark.parametrize("body", [b"<error>", b"[]", b"{}", b'{"phrases":[{}]}'])
def test_malformed_response(clip, http, body):
    http.side_effect = lambda *_a, **_kw: io.BytesIO(body)
    with pytest.raises(registry.CloudTranscribeError):
        azure.transcribe_fast(clip, KEY, ENDPOINT)


def test_single_locale_and_unlabelled_phrase(clip, http):
    payload = {"phrases": [{"offsetMilliseconds": 0, "durationMilliseconds": 100, "text": "Hello"}]}
    http.side_effect = lambda *_a, **_kw: io.BytesIO(json.dumps(payload).encode())
    assert azure.transcribe_fast(clip, KEY, ENDPOINT, locales="fr-FR", diarize=False) == [
        TranscriptCue(0, 100, "Hello")
    ]
    assert definition(http) == {"locales": ["fr-FR"], "profanityFilterMode": "None"}


def test_invalid_options_stop_before_upload(clip, http):
    with pytest.raises(azure.AzureKeyError):
        azure.transcribe_fast(clip, "", ENDPOINT)
    with pytest.raises(registry.CloudTranscribeError, match="speakers"):
        azure.transcribe_fast(clip, KEY, ENDPOINT, max_speakers=36)
    with pytest.raises(registry.CloudTranscribeError, match="200"):
        azure.transcribe_mai(clip, KEY, ENDPOINT, phrases=["hint"] * 201)
    with pytest.raises(registry.CloudTranscribeError, match="definition"):
        registry.transcribe_rest(
            registry.CLOUD_REST_SPECS["azure_mai"],
            clip,
            KEY,
            endpoint=ENDPOINT,
            json_fields=(("definition", "{}"),),
        )
    http.assert_not_called()


def test_unreachable_host_keeps_transport_detail_private(clip, http):
    http.side_effect = URLError("synthetic transport failure")
    with pytest.raises(registry.CloudTranscribeError, match="could not be reached"):
        azure.transcribe_fast(clip, KEY, ENDPOINT)


def test_size_checked_again_on_read(monkeypatch, clip, http):
    monkeypatch.setattr(azure, "AZURE_MAX_BYTES", len(clip.read_bytes()))
    original = type(clip).stat

    def stale_size(path, **kwargs):
        if path == clip:
            from types import SimpleNamespace

            return SimpleNamespace(st_size=1)
        return original(path, **kwargs)

    monkeypatch.setattr(type(clip), "stat", stale_size)
    with pytest.raises(azure.AzureSizeError):
        azure.transcribe_fast(clip, KEY, ENDPOINT)
    http.assert_not_called()


def test_speakers_are_numbered_from_one_in_order_of_appearance(clip, http):
    def phrase(start, speaker):
        return {
            "offsetMilliseconds": start,
            "durationMilliseconds": 10,
            "text": "x",
            "speaker": speaker,
        }

    payload = {"phrases": [phrase(0, 3), phrase(20, 0), phrase(40, 3)]}
    http.side_effect = lambda *_a, **_kw: io.BytesIO(json.dumps(payload).encode())
    cues = azure.transcribe_fast(clip, KEY, ENDPOINT)
    assert [c.speaker for c in cues] == ["Speaker 1", "Speaker 2", "Speaker 1"]


@pytest.mark.parametrize(
    ("tag", "locale", "language"),
    [
        ("en-US", "en-US", "en"),
        ("pt-BR", "pt-BR", "pt"),
        ("zh-Hans-CN", "zh-CN", "zh"),
        ("en", "en-US", "en"),
        ("FR-ca", "fr-CA", "fr"),
        ("pt", "pt-BR", "pt"),
    ],
)
def test_language_mapping(clip, http, tag, locale, language):
    azure.transcribe_fast(clip, KEY, ENDPOINT, locales=tag)
    assert definition(http)["locales"] == [locale]
    azure.transcribe_mai(clip, KEY, ENDPOINT, language=tag)
    assert definition(http)["locales"] == [language]


def test_unknown_language(clip, http):
    for client, kwargs in [
        (azure.transcribe_fast, {"locales": "zz-ZZ"}),
        (azure.transcribe_mai, {"language": "zz-ZZ"}),
    ]:
        with pytest.raises(registry.CloudTranscribeError, match="zz-ZZ"):
            client(clip, KEY, ENDPOINT, **kwargs)
    http.assert_not_called()


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("90", 60),
        ("17", 17),
        ("invalid", 2),
        ("Thu, 01 Jan 1970 00:00:37 GMT", 27),
        ("Thu, 01 Jan 1970 00:00:01 GMT", 0),
    ],
)
@pytest.mark.parametrize("status", [429, 503])
def test_retry_after(clip, http, monkeypatch, header, expected, status):
    failure = failed(status)
    failure.headers["Retry-After"] = header
    http.side_effect = [failure, io.BytesIO(json.dumps(PAYLOAD).encode())]
    sleep = Mock()
    monkeypatch.setattr(azure.time, "time", lambda: 10)
    monkeypatch.setattr(azure.time, "sleep", sleep)
    azure.transcribe_fast(clip, KEY, ENDPOINT)
    sleep.assert_called_once_with(expected)


def test_cancel_during_retry(clip, http):
    cancel = Mock()
    cancel.is_set.return_value = False
    cancel.wait.return_value = True
    http.side_effect = failed(503)
    with pytest.raises(registry.CloudTranscribeError, match="cancelled"):
        azure.transcribe_mai(clip, KEY, ENDPOINT, cancel=cancel)
    cancel.wait.assert_called_once_with(2)
    assert http.call_count == 1


def test_replay_stream_on_retry(clip, http, monkeypatch):
    data = b"x" * 180000
    clip.write_bytes(data)
    monkeypatch.setattr(type(clip), "read_bytes", Mock(side_effect=AssertionError))
    monkeypatch.setattr(azure.time, "sleep", Mock())
    bodies = []

    def consume(request, **kwargs):
        chunks = list(request.data)
        assert max(map(len, chunks)) <= 65536
        bodies.append(b"".join(chunks))
        if len(bodies) == 1:
            raise failed(503)
        return io.BytesIO(json.dumps(PAYLOAD).encode())

    http.side_effect = consume
    azure.transcribe_fast(clip, KEY, ENDPOINT)
    assert bodies[0] == bodies[1]
    assert data in bodies[0]
