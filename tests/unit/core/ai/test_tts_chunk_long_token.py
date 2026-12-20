"""One token longer than the provider's cap is cut, never sent oversize (#2942).

``_split_long_sentence`` only ever split at spaces, so a URL, a hash or any run
of characters with no space that exceeded the per-request limit came out as one
oversize chunk -- a request the provider refuses. These tests check the chunker
alone and then the Gemini export path with a fake provider that enforces the
limit, so no audio is played and nothing reaches the network.
"""

from __future__ import annotations

import pytest

from quill.core.ai import gemini_tts
from quill.core.ai.tts_chunk import chunk_text


def _letters(chunks: list[str]) -> str:
    return "".join("".join(chunk.split()) for chunk in chunks)


@pytest.mark.parametrize("limit", [1, 7, 20, 64])
def test_a_token_longer_than_the_limit_is_hard_split(limit: int) -> None:
    token = "https://example.invalid/" + "a1b2c3d4" * 40
    text = f"See {token} for details. Then carry on reading."
    chunks = chunk_text(text, limit)
    assert chunks, "text must not vanish"
    assert all(len(chunk) <= limit for chunk in chunks)
    assert _letters(chunks) == "".join(text.split())  # nothing dropped, order kept


def test_a_text_that_is_one_huge_token_is_kept_whole() -> None:
    token = "z" * 1001
    chunks = chunk_text(token, 100)
    assert [len(c) for c in chunks] == [100] * 10 + [1]
    assert "".join(chunks) == token


def test_ordinary_words_still_split_only_at_spaces() -> None:
    sentence = "alpha bravo charlie delta echo foxtrot golf hotel india juliet"
    chunks = chunk_text(sentence, 20)
    assert all(word in sentence.split() for chunk in chunks for word in chunk.split())


def test_export_sends_every_request_within_the_mocked_provider_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    limit = 50
    monkeypatch.setattr(gemini_tts, "TTS_CHUNK_CHARS", limit)
    sent: list[str] = []

    def provider(text: str, key: str, model: str, voice: str) -> bytes:
        if len(text) > limit:  # what the real service would refuse
            raise AssertionError(f"request of {len(text)} characters exceeds {limit}")
        sent.append(text)
        return b"\x01\x00" * 10

    monkeypatch.setattr(gemini_tts, "request_speech_pcm", provider)
    text = "Intro sentence. " + "K" * 180 + " trailing words here."
    wav = gemini_tts.synthesize_wav_bytes(text, "key")
    assert len(wav) > 44
    assert _letters(sent) == "".join(text.split())
