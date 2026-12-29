"""The word before the cursor, looked up: Spell and Define (IW-SPELL-4).

One key in any program gives a small window about the word just typed: its
letters, the same letters in the phonetic alphabet, its syllables, whether it
is spelled right, and its senses with their synonyms and opposites from QUILL's
thesaurus (:mod:`quill.core.thesaurus`, on this computer). Enter puts a chosen
synonym in place of the word. A definition in words comes from the AI only
when somebody asks for one. wx-free.
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "PHONETIC",
    "WordReport",
    "phonetic",
    "spelled",
    "word_and_tail",
    "word_before",
    "word_report",
]

PHONETIC: dict[str, str] = {
    "a": "Alfa", "b": "Bravo", "c": "Charlie", "d": "Delta", "e": "Echo",
    "f": "Foxtrot", "g": "Golf", "h": "Hotel", "i": "India", "j": "Juliett",
    "k": "Kilo", "l": "Lima", "m": "Mike", "n": "November", "o": "Oscar",
    "p": "Papa", "q": "Quebec", "r": "Romeo", "s": "Sierra", "t": "Tango",
    "u": "Uniform", "v": "Victor", "w": "Whiskey", "x": "X-ray", "y": "Yankee",
    "z": "Zulu",
}  # fmt: skip

#: How far back a word may start: longer than any word, short of a paragraph.
_LOOK_BACK = 64
#: What may follow the word: a space, a full stop and the like, a few of them.
_TAIL = " 	.,;:!?"
_MAX_TAIL = 3


def word_before(text_before_caret: str) -> str:
    """The word that ends at the caret, or ``""`` when the caret follows a space.

    Letters and the apostrophes inside a word count; a word ended by a space or
    punctuation is not the word "before the cursor" any more.
    """
    tail = text_before_caret[-_LOOK_BACK:]
    end = len(tail)
    start = end
    while start > 0 and (tail[start - 1].isalpha() or tail[start - 1] in "'’"):
        start -= 1
    return tail[start:end].strip("'’")


def word_and_tail(text_before_caret: str) -> tuple[str, str]:
    """The last word before the caret and what follows it there.

    ``"I am happy. "`` -> ``("happy", ". ")``: the word just typed, even when a
    space or a full stop already follows it, and that tail, so the word can be
    replaced with the tail put back after it.
    """
    text = text_before_caret[-_LOOK_BACK:]
    trimmed = text.rstrip(_TAIL)
    tail = text[len(trimmed) :]
    if len(tail) > _MAX_TAIL:
        return "", ""
    word = word_before(trimmed)
    return (word, tail) if word and trimmed.endswith(word) else ("", "")


def spelled(word: str) -> str:
    """ "cat" -> "c a t", with "capital" before each capital letter."""
    return " ".join(f"capital {c.lower()}" if c.isupper() else c for c in word)


def phonetic(word: str) -> str:
    """ "cat" -> "Charlie Alfa Tango"; anything else is said as itself."""
    return " ".join(PHONETIC.get(c.lower(), c) for c in word)


@dataclass(frozen=True, slots=True)
class WordReport:
    word: str
    #: ``(heading, text)`` rows for the window's list, in order.
    rows: tuple[tuple[str, str], ...]
    #: Every synonym, then every opposite marked as one: ``(row text, word)``.
    choices: tuple[tuple[str, str], ...] = field(default=())
    known: bool = True


def word_report(word: str, *, dictionary: set[str] | frozenset[str] | None = None) -> WordReport:
    """Everything the window says about *word*, from this computer alone."""
    from quill.core import thesaurus
    from quill.core.readability import count_syllables
    from quill.core.spellcheck import is_known_word, suggest_words

    known = is_known_word(word, set(dictionary or ()))
    syllables = count_syllables(word)
    rows: list[tuple[str, str]] = [
        ("Spelling", spelled(word)),
        ("Phonetic", phonetic(word)),
        ("Syllables", str(syllables)),
    ]
    if not known:
        suggestions = suggest_words(word, set(dictionary or ()), limit=5)
        rows.append((
            "Not in the dictionary",
            f"Did you mean {', '.join(suggestions)}?" if suggestions else "No suggestions.",
        ))
    choices: list[tuple[str, str]] = []
    entry = thesaurus.lookup(word) if thesaurus.is_available() else None
    if entry is not None:
        for sense in thesaurus.sense_rows(entry):
            rows.append(("Meaning", sense.label))
        choices.extend((term, term) for term in entry.all_synonyms)
        choices.extend((f"opposite: {term}", term) for term in entry.all_antonyms)
        if entry.all_antonyms:
            rows.append(("Opposites", ", ".join(entry.all_antonyms[:8])))
    elif known:
        rows.append(("Meaning", "Not in the thesaurus."))
    return WordReport(word=word, rows=tuple(rows), choices=tuple(choices), known=known)
