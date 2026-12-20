"""A short-lived failure or a cancel never skips a voice for good (#3318, #3368).

The voice-failure blacklist used to record every exception but an ``OSError``
(the partial #3318 fix that landed with #3890), at a threshold of one, with no
expiry: a rate limit, a busy server, a provider error wrapping a dropped
connection, or a cancelled run dropped that voice from every later round-robin
or casting run, and nothing ever put it back. These tests drive the real
recording wrapper and rotation builder in ``document_speech`` with fake
synthesizers; no engine, no audio, no network.
"""

from __future__ import annotations

import concurrent.futures
import io
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from quill.core.ai.tts import TTSAuthError, TTSCancelledError, TTSError, TTSQuotaError
from quill.core.speech import document_speech as ds
from quill.core.speech.provider import SpeechCancelledError
from quill.core.speech.voice_blacklist import (
    DEFAULT_EXPIRY_S,
    VoiceBlacklist,
    blames_voice,
    load_blacklist,
    save_blacklist,
    voice_key,
)


def _http(code: int) -> HTTPError:
    return HTTPError("https://tts.invalid/", code, "status", {}, io.BytesIO(b""))  # type: ignore[arg-type]


def _wrapped(error: BaseException) -> TTSError:
    try:
        raise error
    except BaseException as inner:  # noqa: BLE001 - building a chained error
        try:
            raise TTSError("provider said no") from inner
        except TTSError as outer:
            return outer


@pytest.mark.parametrize(
    "error",
    [
        OSError("disk full"),  # the #3890 exclusion, kept
        TimeoutError("timed out"),
        ConnectionResetError("reset"),
        URLError("name not resolved"),
        _http(429),
        _http(503),
        _http(401),
        TTSQuotaError("rate limited"),
        TTSAuthError("key rejected"),
        TTSCancelledError("stopped by user"),
        SpeechCancelledError("cancelled"),
        concurrent.futures.CancelledError(),
        _wrapped(URLError("refused")),  # a provider error raised from the network
        _wrapped(_http(502)),
    ],
    ids=repr,
)
def test_failures_that_say_nothing_about_the_voice(error: BaseException) -> None:
    assert blames_voice(error) is False


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("model file missing"),
        TTSError("unknown voice"),
        _http(404),
        _wrapped(_http(400)),
    ],
    ids=repr,
)
def test_failures_of_the_voice_itself(error: BaseException) -> None:
    assert blames_voice(error) is True


def _run_once(synth_error: BaseException | None, blacklist: VoiceBlacklist) -> None:
    def synth(text: str, out: Path) -> None:
        if synth_error is not None:
            raise synth_error

    wrapped = ds._wrap_with_failure_recording(synth, "gemini", "Kore", blacklist)
    if synth_error is None:
        wrapped("hi", Path("ignored.wav"))
        return
    with pytest.raises(type(synth_error)):
        wrapped("hi", Path("ignored.wav"))


@pytest.mark.parametrize(
    "transient",
    [
        TimeoutError("timed out"),
        TTSQuotaError("429"),
        _wrapped(URLError("refused")),
        TTSCancelledError("Stop pressed"),
        SpeechCancelledError("cancelled"),
    ],
    ids=repr,
)
def test_a_transient_failure_or_cancel_leaves_the_voice_in_the_next_run(
    monkeypatch: pytest.MonkeyPatch, transient: BaseException
) -> None:
    blacklist = VoiceBlacklist()
    _run_once(transient, blacklist)  # this run fails, and the error still propagates
    assert blacklist.entries == {}

    seen: list[str] = []
    monkeypatch.setattr(ds, "make_synthesizer", lambda spec: lambda t, o: seen.append(spec.voice))
    rotation = ds._build_voice_rotation(
        ds.SynthesisSpec(engine="gemini", voice="x"), ["Kore", "Puck"], None, blacklist
    )
    assert rotation is not None
    for synth in rotation:
        synth("hi", Path("ignored.wav"))
    assert seen == ["Kore", "Puck"]  # the voice recovered with the provider


def test_os_error_is_still_never_recorded() -> None:
    """The earlier partial #3318 evidence (landed with #3890) still holds."""
    blacklist = VoiceBlacklist()
    _run_once(OSError("socket closed"), blacklist)
    assert blacklist.entries == {}


def test_a_hard_failure_is_still_skipped_next_run() -> None:
    blacklist = VoiceBlacklist()
    _run_once(RuntimeError("voice model deleted"), blacklist)
    assert blacklist.is_blacklisted("gemini", "Kore")


def test_an_entry_expires() -> None:
    blacklist = VoiceBlacklist()
    entry = blacklist.record_failure("sapi5", "David", "broken token")
    assert blacklist.is_blacklisted("sapi5", "David", now=entry.last_failed_at + 60)
    later = entry.last_failed_at + DEFAULT_EXPIRY_S
    assert not blacklist.is_blacklisted("sapi5", "David", now=later)
    assert blacklist.filter_voices("sapi5", ["David", "Zira"]) == ["Zira"]
    assert blacklist.prune_expired(now=later) == 1
    assert blacklist.entries == {}


def test_a_stale_file_is_pruned_on_load(tmp_path: Path) -> None:
    path = tmp_path / "voice-blacklist.json"
    old = time.time() - DEFAULT_EXPIRY_S - 1
    path.write_text(
        json.dumps({
            "voices": [
                {"engine": "sapi5", "voice_id": "Old", "count": 3, "last_failed_at": old},
                {"engine": "sapi5", "voice_id": "Legacy", "count": 1},  # never timed
                {"engine": "sapi5", "voice_id": "Fresh", "count": 1, "last_failed_at": time.time()},
            ]
        }),
        encoding="utf-8",
    )
    loaded = load_blacklist(path)
    assert set(loaded.entries) == {voice_key("sapi5", "Fresh")}
    save_blacklist(loaded, path)  # the next save writes the stale ones away
    assert [v["voice_id"] for v in json.loads(path.read_text("utf-8"))["voices"]] == ["Fresh"]
