"""Shared pieces of QUILL's cloud text-to-speech: errors and sentence chunking.

This module used to be the OpenAI Text-to-Speech client as well. OpenAI shuts
down every model its speech endpoint (``/v1/audio/speech``) runs -- tts-1,
tts-1-hd and gpt-4o-mini-tts -- on 2027-01-06, and names only a Realtime model
as the replacement, one its own text-to-speech guide says the speech endpoint
does not accept (developers.openai.com/api/docs/deprecations and
.../guides/text-to-speech, read 2026-12-15). With nothing left to ask that
endpoint for, OpenAI is no longer a read-aloud choice (Jeff, 2026-12-15: a model
that fails and cannot be recovered is removed, not kept); a saved OpenAI voice
moves on, as :func:`quill.core.ai.cloud_tts.current_provider` describes.

What remains is what the Gemini and ElevenLabs voices share: the
:class:`TTSError` family and :func:`chunk_text`.
"""

from __future__ import annotations

import re

from quill.core.error_codes import CodedError

TTS_CHUNK_CHARS = 4000  # a safe per-request ceiling for the cloud voices


class TTSError(CodedError):
    code = "QUILL-AI-TTS-FAILED"


class TTSAuthError(TTSError):
    pass


class TTSQuotaError(TTSError):
    pass


class TTSCancelledError(TTSError):
    pass


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_PARAGRAPH_BOUNDARY = re.compile(r"\n\n+")


def chunk_text(text: str, max_chars: int = TTS_CHUNK_CHARS) -> list[str]:
    """Split *text* at sentence boundaries to stay under *max_chars* per chunk.

    Splitting strategy (highest to lowest priority):
    1. Paragraph break (blank line).
    2. Sentence boundary: ". ", "! ", "? ".
    3. Word boundary (last space before limit).
    4. Hard split at limit (last resort; rare for natural prose).

    Returns a list of non-empty strings.
    """
    if not text.strip():
        return []
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= max_chars:
            chunks.append(remaining)
            break
        # Try paragraph boundary first
        para_match = None
        for m in _PARAGRAPH_BOUNDARY.finditer(remaining, 0, max_chars):
            para_match = m
        if para_match:
            chunks.append(remaining[: para_match.start()].rstrip())
            remaining = remaining[para_match.end() :]
            continue
        # Try sentence boundary
        sent_match = None
        for m in _SENTENCE_BOUNDARY.finditer(remaining, 0, max_chars):
            sent_match = m
        if sent_match:
            chunks.append(remaining[: sent_match.start() + 1].rstrip())
            remaining = remaining[sent_match.end() :]
            continue
        # Fall back to last word boundary
        space_pos = remaining.rfind(" ", 0, max_chars)
        if space_pos > 0:
            chunks.append(remaining[:space_pos])
            remaining = remaining[space_pos + 1 :]
        else:
            # Hard split
            chunks.append(remaining[:max_chars])
            remaining = remaining[max_chars:]
    return [c for c in chunks if c.strip()]
