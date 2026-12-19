"""C219 (#4695): a completed cloud transcription response is validated.

A 200 body that was not JSON used to be returned verbatim as the transcript
(an HTML error page from a proxy landed in the person's document), JSON with
no transcript became an empty success, and the body was read without a limit.
"""

from __future__ import annotations

from email.message import Message
from pathlib import Path

import pytest

from quill.core.speech import cloud_transcribers as ct


class _Response:
    def __init__(self, payload: bytes, content_type: str = "") -> None:
        self._payload = payload
        self.headers = Message()
        if content_type:
            self.headers["Content-Type"] = content_type
        self.asked: list[int | None] = []

    def read(self, size: int | None = None) -> bytes:
        self.asked.append(size)
        return self._payload if size is None else self._payload[:size]

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def _run(monkeypatch, tmp_path: Path, response: _Response, spec: ct.RestSpec | None = None) -> str:
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    monkeypatch.setattr(ct, "urlopen", lambda request, context=None, timeout=None: response)
    return ct.transcribe_rest(spec or ct.CLOUD_REST_SPECS["groq"], audio, "sk-key")


@pytest.mark.parametrize(
    ("payload", "content_type"),
    [
        (b"<html><body>502 Bad Gateway</body></html>", "text/html"),
        (b"<html><body>Login required</body></html>", ""),
        (b"Service temporarily unavailable", ""),  # not JSON, from a JSON provider
        (b'{"text": ', "application/json"),  # truncated JSON
        (b'{"error": "quota"}', "application/json"),  # no transcript where it lives
        (b'{"text": {"nested": "object"}}', "application/json"),  # not a string
        (b'{"text": null}', "application/json"),
        (b'["text"]', "application/json"),
        (b"\xff\xfe\x00b\x00a\x00d", "application/json"),  # not UTF-8
    ],
)
def test_a_malformed_completed_response_is_a_failure_not_a_transcript(
    monkeypatch, tmp_path: Path, payload: bytes, content_type: str
) -> None:
    with pytest.raises(ct.CloudTranscribeError):
        _run(monkeypatch, tmp_path, _Response(payload, content_type))


def test_an_oversized_response_is_refused_and_read_with_a_bound(
    monkeypatch, tmp_path: Path
) -> None:
    big = b'{"text": "' + b"a" * (ct.MAX_RESPONSE_BYTES + 10) + b'"}'
    response = _Response(big, "application/json")
    with pytest.raises(ct.CloudTranscribeError, match="too large"):
        _run(monkeypatch, tmp_path, response)
    assert response.asked == [ct.MAX_RESPONSE_BYTES + 1]  # never an unbounded read


def test_a_good_json_transcript_still_reads(monkeypatch, tmp_path: Path) -> None:
    text = _run(
        monkeypatch, tmp_path, _Response(b'{"text": " hello \\u4e2d "}', "application/json")
    )
    assert text == "hello 中"


def test_an_empty_transcript_string_is_a_quiet_recording_not_an_error(
    monkeypatch, tmp_path: Path
) -> None:
    assert _run(monkeypatch, tmp_path, _Response(b'{"text": ""}', "application/json")) == ""


def test_plain_text_is_accepted_only_when_the_provider_answers_in_text(
    monkeypatch, tmp_path: Path
) -> None:
    text_spec = ct.RestSpec(
        host="example.com",
        endpoint="https://example.com/t",
        key_header="Authorization",
        text_response=True,
    )
    assert (
        _run(monkeypatch, tmp_path, _Response(b"spoken words\n", ""), text_spec) == "spoken words"
    )
    assert _run(monkeypatch, tmp_path, _Response(b"words", "text/plain"), None) == "words"
    with pytest.raises(ct.CloudTranscribeError):
        _run(monkeypatch, tmp_path, _Response(b"<html>oops</html>", "text/html"), text_spec)
