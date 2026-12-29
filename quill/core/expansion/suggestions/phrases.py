"""Words into phrases: what the learner counts after each finished word.

The keyboard hook hands over the typing buffer as it stood when a word ended
(:class:`~quill.core.expansion.suggestions.learner.TypedWord`). The buffer holds
at most 64 characters and forgets itself after a pause, so a phrase of up to 12
words is assembled here, one word at a time, by :class:`PhraseWindow` -- and the
window starts again whenever the buffer shows that something else happened in
between: the buffer was emptied (a caret move, a click, a pause, a password
box), focus moved to another window, a sentence ended, or a "word" that is not
a word was typed (a number, a web address, a path).

Pure, wx-free, strict-typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "MAX_WORDS",
    "MIN_WORDS",
    "PhraseWindow",
    "Step",
    "ends_sentence",
    "finished_token",
    "propose_abbreviation",
    "word_of",
]

#: The shortest phrase counted: never single words, and never pairs.
MIN_WORDS = 3
#: The longest phrase counted.
MAX_WORDS = 12

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_OPENERS = "([{<\"'“‘"
_CLOSERS = ".,;:!?)]}>\"'”’"
#: Punctuation after a word that ends the phrase with it.
_SENTENCE_ENDS = frozenset(".!?;:")


def finished_token(text: str) -> str:
    """The token just finished in *text*, which ends with the space that ended it.

    "" when *text* does not end with white space (a word ended by punctuation
    is taken at the space that follows, so it is counted once), or when there
    is no token before it.
    """
    if not text or not text[-1].isspace():
        return ""
    body = text[:-1]
    if not body or body[-1].isspace():
        return ""
    cut = max(body.rfind(c) for c in (" ", "\t", "\n", "\r"))
    return body[cut + 1 :]


def _before(text: str, token: str) -> str:
    """What the buffer held before *token*, without the white space between."""
    return text[: len(text) - 1 - len(token)].rstrip()


def _ends_with_token(before: str, token: str) -> bool:
    """Whether *before* ends with the whole of *token* (the buffer kept it)."""
    if not before.endswith(token):
        return False
    rest = before[: len(before) - len(token)]
    # "thank u" does not end with the token "you": a letter on its left means
    # the word was edited, not kept.
    return not rest or rest[-1].isspace()


def word_of(token: str) -> str:
    """*token* as the word it is, lower case, or "" when it is not a word.

    Letters only (an apostrophe inside is allowed), with opening and closing
    punctuation taken off: a number, a web address, an email address or a
    path is not a word.
    """
    core = token.lstrip(_OPENERS).rstrip(_CLOSERS)
    if not core or _WORD.fullmatch(core) is None:
        return ""
    return core.replace("’", "'").casefold()


def ends_sentence(token: str) -> bool:
    """Whether *token* closes a phrase: it ends with . ! ? ; or :."""
    tail = token[len(token.rstrip(_CLOSERS)) :]
    return any(c in _SENTENCE_ENDS for c in tail)


@dataclass(frozen=True, slots=True)
class Step:
    """What one finished word added.

    *phrases* are ``(words, text)`` pairs ending at this word, shortest first:
    *words* the lower-case words (what is counted), *text* as typed (what is
    shown, once a phrase is kept). *broke* is true when the window started
    again, or closed, at this word: a moment to settle what was just learned.
    """

    phrases: tuple[tuple[tuple[str, ...], str], ...]
    broke: bool


@dataclass(slots=True)
class PhraseWindow:
    """The last few words typed in one place, for counting phrases."""

    _tokens: list[str] = field(default_factory=list)
    _words: list[str] = field(default_factory=list)
    _window: int = 0
    _closed: bool = False

    def clear(self) -> None:
        """Forget every word (pausing, forgetting, turning suggestions off)."""
        self._tokens.clear()
        self._words.clear()
        self._closed = False

    def __len__(self) -> int:
        return len(self._words)

    def push(self, text: str, window: int) -> Step:
        """The word that ended *text*, typed in *window*: the phrases it ends."""
        token = finished_token(text)
        if not token:
            return Step((), False)
        broke = False
        follows = (
            bool(self._tokens)
            and not self._closed
            and window == self._window
            and _ends_with_token(_before(text, token), self._tokens[-1])
        )
        if not follows:
            broke = bool(self._tokens)
            self.clear()
        self._window = window
        word = word_of(token)
        if not word:
            # A number, an address, a path: the phrase stops here.
            return Step((), broke or self._forget())
        self._tokens.append(token)
        self._words.append(word)
        if len(self._words) > MAX_WORDS:
            del self._tokens[0]
            del self._words[0]
        phrases = tuple(
            (tuple(self._words[-n:]), " ".join(self._tokens[-n:]))
            for n in range(MIN_WORDS, len(self._words) + 1)
        )
        if ends_sentence(token):
            self._closed = True
            broke = True
        return Step(phrases, broke)

    def _forget(self) -> bool:
        had = bool(self._tokens)
        self.clear()
        return had


def propose_abbreviation(text: str, taken: set[str]) -> str:
    """A short form for *text*: the first letter of each word, lower case.

    "Thank you for your help" proposes "tyfyh". One already in *taken* (lower
    case) gets a number on the end: "tyfyh2".
    """
    letters = "".join(word[0] for word in (word_of(t) for t in text.split()) if word)
    base = letters or "phrase"
    if base not in taken:
        return base
    number = 2
    while f"{base}{number}" in taken:
        number += 1
    return f"{base}{number}"
