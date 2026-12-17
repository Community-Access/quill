"""Whisper's tokenizer, read from a model folder's ``tokenizer.json``.

The engine that takes names (:mod:`quill.core.transcription.whisper_ct2`) needs
two things from a tokenizer: turn a hint ("Talking Scripture, with Mike Day
and Bryce Dunford") into Whisper's tokens, and turn the tokens it writes back
into text. Hugging Face's ``tokenizers`` package does both, but it is one more
compiled download for an app that has no pip (the shared QuillVille runtime);
the algorithm is GPT-2's byte-level BPE, and short enough to keep here.

**Byte-level BPE** (Radford et al. 2019, GPT-2): text is split into word-like
pieces by GPT-2's pattern, every byte of a piece is written as one printable
character (:func:`_byte_alphabet`), and the pair of neighbours with the lowest
rank in ``merges`` is joined until no ranked pair is left. Decoding maps each
token back to its characters and those to bytes. Checked token for token
against ``tokenizers`` 0.23 in ``tests/unit/core/transcription/test_whisper_ct2.py``.

:meth:`WhisperTokens.non_speech` is OpenAI Whisper's list of tokens for sounds
rather than words (``whisper/tokenizer.py``), MIT, Copyright (c) 2022 OpenAI.

Pure: no numpy, no wx.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

__all__ = ["WhisperTokens"]

#: GPT-2's pre-tokenizer pattern (``tokenizers``' ByteLevel ``use_regex``).
_PATTERN = r"""'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
#: The same with ``re``'s classes, where the ``regex`` package is missing:
#: a letter is a word character that is not a digit or "_".
_FALLBACK = r"""'s|'t|'re|'ve|'m|'ll|'d| ?[^\W\d_]+| ?\d+| ?[^\s\w]+| ?_+|\s+(?!\S)|\s+"""


@lru_cache(maxsize=1)
def _byte_alphabet() -> dict[int, str]:
    """GPT-2's printable stand-in for each of the 256 bytes."""
    keep = [*range(ord("!"), ord("~") + 1), *range(ord("¡"), ord("¬") + 1)]
    keep += range(ord("®"), ord("ÿ") + 1)
    chars = list(keep)
    extra = 0
    for byte in range(256):
        if byte not in keep:
            keep.append(byte)
            chars.append(256 + extra)
            extra += 1
    return {byte: chr(char) for byte, char in zip(keep, chars, strict=True)}


def _splitter():  # type: ignore[no-untyped-def]
    try:
        import regex

        return regex.compile(_PATTERN).findall
    except ImportError:
        import re

        return re.compile(_FALLBACK).findall


class WhisperTokens:
    """Encode a hint and decode an answer, as the model folder's tokenizer does."""

    def __init__(self, vocab: dict[str, int], merges: Sequence[str], special: dict[str, int]):
        self._vocab = vocab
        self._ranks = {tuple(pair.split(" ", 1)): rank for rank, pair in enumerate(merges)}
        self._ids = {token_id: token for token, token_id in vocab.items()}
        self._ids.update({token_id: token for token, token_id in special.items()})
        self.special = special
        self._bytes = _byte_alphabet()
        self._back = {char: byte for byte, char in self._bytes.items()}
        self._split = _splitter()
        self._cache: dict[str, list[int]] = {}

    @classmethod
    def from_folder(cls, folder: Path) -> WhisperTokens:
        data = json.loads((folder / "tokenizer.json").read_text(encoding="utf-8"))
        model = data["model"]
        merges = [m if isinstance(m, str) else " ".join(m) for m in model["merges"]]
        special = {item["content"]: int(item["id"]) for item in data.get("added_tokens", ())}
        return cls(dict(model["vocab"]), merges, special)

    def id(self, token: str) -> int:
        """A special token's id, ``<|en|>`` or ``<|startofprev|>``."""
        found = self.special.get(token, self._vocab.get(token))
        if found is None:
            raise KeyError(token)
        return found

    @property
    def end(self) -> int:
        return self.id("<|endoftext|>")

    def _bpe(self, piece: str) -> list[int]:
        cached = self._cache.get(piece)
        if cached is not None:
            return cached
        parts = list(piece)
        while len(parts) > 1:
            pairs = [
                (self._ranks.get(pair, 1 << 30), i)
                for i, pair in enumerate(zip(parts, parts[1:], strict=False))
            ]
            rank, at = min(pairs)
            if rank == 1 << 30:
                break
            parts[at : at + 2] = [parts[at] + parts[at + 1]]
        ids = [self._vocab[part] for part in parts if part in self._vocab]
        self._cache[piece] = ids
        return ids

    def encode(self, text: str) -> list[int]:
        """*text* as token ids (no special tokens)."""
        out: list[int] = []
        for word in self._split(text):
            out += self._bpe("".join(self._bytes[b] for b in word.encode("utf-8")))
        return out

    def decode(self, ids: Sequence[int]) -> str:
        """Token ids as text; special tokens and timestamps are left out."""
        end = self.end
        chars = "".join(self._ids.get(i, "") for i in ids if i < end)
        return bytes(self._back[c] for c in chars if c in self._back).decode("utf-8", "replace")

    def non_speech(self) -> list[int]:
        """Tokens for sounds rather than words (OpenAI's list, as Whisper suppresses them)."""
        symbols = list('"#()*+/:;<=>@[\\]^_`{|}~「」『』')
        symbols += "<< >> <<< >>> -- --- -( -[ (' (\" (( )) ((( ))) [[ ]] {{ }} ♪♪ ♪♪♪".split()
        miscellaneous = set("♩♪♫♬♭♮♯")
        found = {self.encode(" -")[0], self.encode(" '")[0]}
        for symbol in symbols + sorted(miscellaneous):
            for ids in (self.encode(symbol), self.encode(" " + symbol)):
                if len(ids) == 1 or (ids and symbol in miscellaneous):
                    found.add(ids[0])
        return sorted(found)
