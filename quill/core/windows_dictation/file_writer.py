"""The transcript of a recording as it grows: Transcribe a Recording's writer.

Each recognised phrase is tidied the way dictation tidies it (fillers, My Words
and Phrases, the composer) and joined into paragraphs. Split out of
file_transcribe.py; it and cloud_files_run.py are its users.

wx-free.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from quill.core.windows_dictation.composer import compose
from quill.core.windows_dictation.editing import _CONTINUATIONS
from quill.core.windows_dictation.file_transcript import Paragraph, Phrase
from quill.core.windows_dictation.options import clean_phrase
from quill.core.windows_dictation.parser import Piece, RecognizedPhrase, parse, words_from_text
from quill.core.windows_dictation.vocabulary import Command, vocabulary_for

if TYPE_CHECKING:
    from quill.core.windows_dictation.file_transcribe import FileJob

__all__ = ["commands_written_sentence"]

_WORD = re.compile(r"[a-z0-9']+")
_GLUED_CURRENCY = re.compile(r"(?<=[a-z])(?=[$\u00a3\u20ac]\d)")


def _plain_pieces(phrase: RecognizedPhrase) -> tuple[tuple[Piece, ...], bool]:
    """A phrase's words as they were said, and whether it ends on a full stop."""
    pieces = tuple(Piece(word.display) for word in phrase.words if word.display)
    last = pieces[-1].text if pieces else ""
    return pieces, last.endswith(".") and not last.endswith("..")


def commands_written_sentence(count: int) -> str:
    """The notice for phrases that sounded like editing commands (#3572)."""
    if count <= 0:
        return ""
    if count == 1:
        return (
            "One phrase sounded like an editing command; it was written as words, "
            "since nothing in a recording can act on it."
        )
    return (
        f"{count} phrases sounded like editing commands; they were written as words, "
        "since nothing in a recording can act on them."
    )


@dataclass
class _Writer:
    """The transcript as it grows: paragraphs, tidied the way dictation tidies."""

    job: FileJob
    rewrite: Callable[[str], str] | None = None
    paragraphs: list[Paragraph] = field(default_factory=list)
    _text: str = ""
    _start: float = 0.0
    #: Each phrase's written length, and its (start, end): a paragraph's text is
    #: exactly these pieces in order, so a phrase's text is its slice of it.
    _pieces_added: list[int] = field(default_factory=list)
    _times: list[tuple[float, float]] = field(default_factory=list)
    _auto_period: bool = False
    #: Who is speaking now, for an engine that names speakers.
    speaker: str = ""
    #: Phrases that parsed as an editing command and were written as words.
    commands_written: int = 0

    def break_paragraph(self) -> None:
        text = self._text.strip()
        if text:
            self.paragraphs.append(Paragraph(self._start, text, self._phrases(), self.speaker))
        self._text = ""
        self._pieces_added = []
        self._times = []
        self._auto_period = False

    def _phrases(self) -> tuple[Phrase, ...]:
        out, at = [], 0
        for size, (start, end) in zip(self._pieces_added, self._times, strict=True):
            piece, at = self._text[at : at + size].strip(), at + size
            if piece:
                out.append(Phrase(start, max(start, end), piece, self.speaker))
        return tuple(out)

    def add(self, heard: str, start: float, end: float, *, carry_on: bool = True) -> None:
        """One phrase's words. *carry_on* False keeps a full stop the engine
        wrote: within one recognised turn the punctuation is the engine's own,
        not a breath's."""
        # Parakeet's tokens join a currency sign to the word before it
        # ("about$12,000", measured 2026-10-05); a space puts it back.
        heard = _GLUED_CURRENCY.sub(" ", " ".join(heard.split()))
        if not heard:
            return
        if self.rewrite is not None:
            try:
                heard = " ".join(self.rewrite(heard).split()) or heard
            except Exception:  # noqa: BLE001 - a broken profile never stops a transcription
                pass
        phrase = clean_phrase(
            RecognizedPhrase(words_from_text(heard), text=heard),
            remove_fillers=self.job.remove_fillers,
            strip_punctuation=False,
            language=self.job.language,
        )
        if self.job.obey_commands:
            parsed = parse(phrase, vocabulary=vocabulary_for(self.job.language))
            if parsed.command is Command.SCRATCH:
                self._scratch()
                return
            pieces, auto = parsed.pieces, parsed.auto_period
            if parsed.command is not None:
                # Nothing in a recording can act on an editing command, and a
                # transcript is the record of what was said: write the words,
                # and say so in the notice (#3572).
                self.commands_written += 1
                if not pieces:
                    pieces, auto = _plain_pieces(phrase)
        else:
            pieces, auto = _plain_pieces(phrase)
        if not pieces:
            return
        if not self._text:
            self._start = start
        if carry_on:
            pieces = self._carry_on(pieces)
        written = compose(
            pieces, before=self._text[-300:], dash=self.job.dash, close_paragraphs=True
        )
        if not written.strip():
            return
        self._text += written
        self._pieces_added.append(len(written))
        self._times.append((start, end))
        self._auto_period = auto

    def _carry_on(self, pieces: tuple[Piece, ...]) -> tuple[Piece, ...]:
        """Take back a full stop a breath put in, when this phrase continues it."""
        first = pieces[0]
        if not self._auto_period or first.mark is not None or not self._text.endswith("."):
            return pieces
        word = "".join(_WORD.findall(first.text.lower()))
        if word not in _CONTINUATIONS:
            return pieces
        self._text = self._text[:-1]
        if self._pieces_added:
            self._pieces_added[-1] -= 1
        lowered = first.text[:1].lower() + first.text[1:] if first.text != "I" else first.text
        return (Piece(lowered, first.mark, first.verbatim), *pieces[1:])

    def _scratch(self) -> None:
        if self._pieces_added:
            size = self._pieces_added.pop()
            self._times.pop()
            self._text = self._text[:-size] if size else self._text
            self._auto_period = False
