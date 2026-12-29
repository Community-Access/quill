"""Insert by voice: "insert abbreviation sig" and "insert clip 3" (IW-TXT-4).

Quill Inkwell has no dictation, so the voice command for its entries lives in
QUILL Transcribe: said while dictating, the abbreviation's expansion or the
clip goes into the program you are dictating into, as one phrase, so "scratch
that" takes all of it back. This module decides **which entry was meant** and
**what goes in**, from a snapshot of the shared files
(:mod:`~quill.core.windows_dictation.voice_library`).

**Matching what was said to a trigger.** Spoken words and typed triggers are
rarely spelled alike, so the match is tolerant in the ways speech differs and
strict about everything else:

* case, accents and punctuation are ignored, and so are the spaces between
  words: "sig" finds ``;sig``, and spelled letters "s i g" find it too;
* numbers count either way: "addr two" finds ``addr2``;
* a punctuation mark said by name at the start ("semicolon sig") finds a
  trigger that starts with a mark;
* an entry's name (its description) works as well as its trigger, said whole
  or by its first words.

An exact trigger always wins over a name. When two entries answer equally,
nothing is guessed and nothing is typed: you hear how many matched.

**What is inserted is what Inkwell would type**, worked out the same way
(:func:`quill.core.expansion.compose.entry_template`, then
:func:`quill.core.abbreviations.resolve_expansion`): nested entries are
brought in, dates and other variables are filled from this computer's clock,
``${clipboard}`` is the clipboard's text, formatting goes in as plain text,
and the cursor stays at the end because it cannot be moved inside another
program's text without reading it. An entry switched off, kept to other
programs, or switched off for its keys is refused with the reason -- the same
entries Inkwell itself would not expand. Spoken words carry no capitals, so
the expansion goes in exactly as the entry is written.

**Three kinds of entry are not typed by voice, each said plainly:**

* one that **presses keys or waits** (``${key:Tab}``, ``${wait:500}``):
  dictation can only type, and typing "[Tab]" would be wrong; Inkwell's Quick
  Insert presses them;
* one that uses the **selected text** (``${selection}``), which dictation into
  another program never reads;
* one whose questions voice cannot answer -- a date, a several-choice list, a
  check box, a section or a repeating row. Text, number and single-choice
  questions **are** asked by voice (:class:`AbbreviationFill`), one at a time,
  exactly as a snippet's blanks are (``snippet_fill.py``).

Pure and wx-free.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

from quill.core.windows_dictation.speech_language import fold
from quill.core.windows_dictation.targets import match_names, number_from

if TYPE_CHECKING:
    from quill.core.abbreviations import Abbreviation
    from quill.core.expansion.template import FieldSpec
    from quill.core.windows_dictation.voice_library import ClipSlot, VoiceLibrary

__all__ = [
    "NOTHING_TYPED",
    "AbbreviationFill",
    "VoiceFill",
    "VoiceInsert",
    "abbreviation_insert",
    "clip_insert",
    "match_spoken",
]

NOTHING_TYPED = "Nothing was typed."

_TOKEN = re.compile(r"[^\W_]+")
_NUMBERS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen twenty"
).split()
_DIGITS = {word: str(value) for value, word in enumerate(_NUMBERS)}
#: Marks said by name at the start of a trigger: ";sig" said "semicolon sig".
_MARK_WORDS = frozenset({
    "semicolon",
    "colon",
    "comma",
    "period",
    "dot",
    "slash",
    "backslash",
    "hash",
    "hashtag",
    "dash",
    "hyphen",
    "underscore",
    "apostrophe",
    "equals",
    "tilde",
    "backtick",
    "asterisk",
    "ampersand",
    "percent",
})
#: The kinds of question voice can answer; anything else needs the fill-in form.
_ASKABLE = frozenset({"text", "area", "number", "choice"})


# -- the result --------------------------------------------------------------------- #


class VoiceFill(Protocol):
    """Questions asked by voice before anything is typed (a snippet's blanks,
    an abbreviation's fields): what the controller's fill loop drives."""

    name: str

    @property
    def done(self) -> bool: ...

    def prompt(self) -> str: ...

    def opening(self) -> str: ...

    def answer(self, words: list[str], text: str) -> str: ...

    def skip(self) -> None: ...

    def back(self) -> bool: ...

    def render(self) -> tuple[str, int]: ...

    def cancelled(self) -> str: ...

    def failed(self) -> str: ...

    def inserted(self) -> str: ...


@dataclass(frozen=True, slots=True)
class VoiceInsert:
    """What one insert command does: type *text*, ask *fill*, or say *refusal*."""

    text: str = ""
    #: What went in, for "Inserted sig" ("sig", "clip 3").
    what: str = ""
    #: Why nothing is typed, said as it is. Empty when something goes in.
    refusal: str = ""
    #: Questions to ask first; *text* is empty until they are answered.
    fill: VoiceFill | None = None
    #: The clip slot it came from (0 for an abbreviation).
    slot: int = 0

    def __repr__(self) -> str:  # never the text, which may be private
        return (
            f"VoiceInsert(<{len(self.text)} characters>, what={self.what!r}, "
            f"refusal={self.refusal!r}, fill={self.fill is not None}, slot={self.slot})"
        )


def _refused(sentence: str) -> VoiceInsert:
    return VoiceInsert(refusal=f"{sentence} {NOTHING_TYPED}")


# -- matching ------------------------------------------------------------------------ #


def _tokens(words: Sequence[str]) -> list[str]:
    found: list[str] = []
    for word in words:
        found.extend(_TOKEN.findall(fold(word)))
    return found


def _compact(tokens: Sequence[str], *, digits: bool) -> str:
    return "".join(_DIGITS.get(token, token) if digits else token for token in tokens)


def _trigger_key(trigger: str) -> str:
    return _compact(_TOKEN.findall(fold(trigger)), digits=True)


def _triggers(entry: Abbreviation) -> tuple[str, ...]:
    from quill.core.expansion.triggers import literal_triggers

    return literal_triggers(entry)  # a pattern trigger has no text to say


def _starts_with_mark(trigger: str) -> bool:
    return bool(trigger) and not trigger[0].isalnum()


def _unique(entries: Sequence[Abbreviation]) -> list[Abbreviation]:
    seen: set[int] = set()
    found: list[Abbreviation] = []
    for entry in entries:
        if id(entry) not in seen:
            seen.add(id(entry))
            found.append(entry)
    return found


def match_spoken(entries: Sequence[Abbreviation], words: Sequence[str]) -> list[Abbreviation]:
    """The entries *words* name, best kind of match first; ``[]`` for none.

    In order, the first that finds anything wins: the trigger said exactly
    (ignoring case, marks and spaces, numbers either way); the trigger with a
    leading mark said by name; the entry's name said exactly; the name's first
    words. More than one entry in the winning kind is a tie the caller reports.
    """
    tokens = _tokens(words)
    if not tokens:
        return []
    said = {_compact(tokens, digits=True), _compact(tokens, digits=False)}
    exact = [e for e in entries if any(_trigger_key(t) in said for t in _triggers(e))]
    if exact:
        return _unique(exact)
    marks = 0
    while marks < len(tokens) - 1 and tokens[marks] in _MARK_WORDS:
        marks += 1
    if marks:
        rest = {_compact(tokens[marks:], digits=True), _compact(tokens[marks:], digits=False)}
        marked = [
            e
            for e in entries
            if any(_starts_with_mark(t) and _trigger_key(t) in rest for t in _triggers(e))
        ]
        if marked:
            return _unique(marked)
    spoken = [_DIGITS.get(token, token) for token in tokens]
    named: list[Abbreviation] = []
    starts: list[Abbreviation] = []
    for entry in entries:
        name = [_DIGITS.get(t, t) for t in _TOKEN.findall(fold(entry.description))]
        if not name:
            continue
        if name == spoken or "".join(name) == "".join(spoken):
            named.append(entry)
        elif name[: len(spoken)] == spoken:
            starts.append(entry)
    return _unique(named or starts)


# -- abbreviations --------------------------------------------------------------------- #


def _label(entry: Abbreviation) -> str:
    """The entry as it is said back: its trigger without the marks around it
    (";sig" is "sig"), else its name."""
    trigger = entry.abbreviation.strip()
    bare = re.sub(r"^[^\w]+|[^\w]+$", "", trigger)
    return bare or trigger or entry.description.strip() or "that abbreviation"


def abbreviation_insert(
    voice: VoiceLibrary,
    words: Sequence[str],
    *,
    program: str = "",
    clipboard: Callable[[], str] = lambda: "",
) -> VoiceInsert:
    """What "insert abbreviation" and *words* does, against *voice*.

    *program* is the file name of the program in front ("outlook"), for an
    entry kept to some programs; *clipboard* is read only for an entry that
    uses ``${clipboard}``.
    """
    said = " ".join(words).strip()
    library = voice.library
    everything = list(library.abbreviations)
    active = [entry for entry in everything if library.is_active(entry)]
    here = [entry for entry in active if entry.matches_app(program)]
    found = match_spoken(here, words)
    if len(found) > 1:
        return _refused(f"{len(found)} abbreviations match {said}.")
    if found:
        return _entry_insert(voice, found[0], clipboard)
    elsewhere = match_spoken(active, words)
    if elsewhere:
        return _refused(f"{_label(elsewhere[0])} is not used in this program.")
    off = match_spoken(everything, words)
    if off:
        entry = off[0]
        if entry.id in voice.held_back:
            return _refused(
                f"{_label(entry)} presses keys, and keys are not allowed for its library."
            )
        return _refused(f"The abbreviation {_label(entry)} is switched off.")
    return VoiceInsert(refusal=f"No abbreviation called {said}.")


def _entry_insert(
    voice: VoiceLibrary, entry: Abbreviation, clipboard: Callable[[], str]
) -> VoiceInsert:
    from quill.core.expansion.compose import entry_template
    from quill.core.expansion.keys import has_keys
    from quill.core.expansion.template_fill import form_specs, needs_form

    name = _label(entry)
    template, problem = entry_template(entry, voice.library, snippet_library=voice.snippets)
    if problem:
        return _refused(problem.rstrip(".") + ".")
    if has_keys(template):
        return _refused(f"{name} presses keys, so insert it from Quill Inkwell's Quick Insert.")
    if "${selection}" in template:
        return _refused(f"{name} uses the selected text, which dictation cannot read.")

    def finish(filled: str) -> str:
        from quill.core.abbreviations import resolve_expansion

        clip = clipboard() if "${clipboard}" in filled else ""
        text, _cursor, _has_cursor = resolve_expansion(filled, clip)
        return text  # the cursor stays at the end in another program

    if needs_form(template):
        specs = form_specs(template)
        if not all(_askable(spec) for spec in specs):
            return _refused(
                f"{name} asks questions voice cannot answer, so insert it from Quill Inkwell."
            )
        return VoiceInsert(what=name, fill=AbbreviationFill(name, template, specs, finish))
    text = finish(template)
    if not text:
        return _refused(f"{name} is empty.")
    return VoiceInsert(text=text, what=name)


def _askable(spec: FieldSpec) -> bool:
    return spec.kind in _ASKABLE and not spec.conditions and not spec.group


def _or_list(options: Sequence[str]) -> str:
    if len(options) == 1:
        return options[0]
    return ", ".join(options[:-1]) + " or " + options[-1]


@dataclass(slots=True)
class AbbreviationFill:
    """An abbreviation's fields asked by voice, in the order they appear.

    The same loop as a snippet's blanks (``snippet_fill.py``): the question is
    said, the next thing dictated is the answer, "skip" keeps the field's
    starting value (or leaves it empty), "scratch that" asks the one before
    again, "cancel" types nothing. A field used twice is asked once, as in the
    fill-in form. Answers are never typed on their own and never remembered.
    """

    name: str
    template: str
    specs: list[FieldSpec]
    finish: Callable[[str], str]
    answers: dict[str, str] = field(default_factory=dict)
    index: int = 0

    @property
    def done(self) -> bool:
        return self.index >= len(self.specs)

    @property
    def current(self) -> FieldSpec:
        return self.specs[self.index]

    def prompt(self) -> str:
        spec = self.current
        label = spec.label.strip() or "Answer"
        if spec.is_choice:
            return f"{label}: {_or_list(spec.choices)}?"
        keeps = f" Skip keeps {spec.default}." if spec.default else ""
        if spec.kind == "number":
            return f"{label}, a number?{keeps}"
        return f"{label}?{keeps}"

    def opening(self) -> str:
        count = len(self.specs)
        asks = "1 question" if count == 1 else f"{count} questions"
        return f"Abbreviation {self.name}, {asks}. Say cancel to stop. {self.prompt()}"

    def answer(self, words: list[str], text: str) -> str:
        """Fill the current field. ``""`` when it took; otherwise what to say."""
        spec = self.current
        if spec.is_choice:
            said = [word for word in words if word not in ("choose", "number")]
            number = number_from(said) if said else None
            if number is not None and 1 <= number <= len(spec.choices):
                value = spec.choices[number - 1]
            else:
                found = match_names(spec.choices, words)
                if len(found) != 1:
                    return f"Say one of {_or_list(spec.choices)}, or choose and a number."
                value = found[0]
        elif spec.kind == "number":
            value = _number_answer(words, text)
            if not value:
                return f"Say a number for {spec.label.strip() or 'this'}, or say skip."
        else:
            value = text
        self.answers[spec.key] = value
        self.index += 1
        return ""

    def skip(self) -> None:
        self.answers.pop(self.current.key, None)  # its starting value, or empty
        self.index += 1

    def back(self) -> bool:
        if self.index == 0:
            return False
        self.index -= 1
        self.answers.pop(self.current.key, None)
        return True

    def render(self) -> tuple[str, int]:
        from quill.core.expansion.template_fill import render

        return self.finish(render(self.template, self.answers)), 0

    def cancelled(self) -> str:
        return f"Abbreviation cancelled. {NOTHING_TYPED}"

    def failed(self) -> str:
        return f"The abbreviation {self.name} could not be put in."

    def inserted(self) -> str:
        return f"Inserted {self.name}"


def _number_answer(words: Sequence[str], text: str) -> str:
    number = number_from(list(words))
    if number is not None:
        return str(number)
    cleaned = text.strip().replace(",", "")
    try:
        float(cleaned)
    except ValueError:
        return ""
    return cleaned


# -- clips ---------------------------------------------------------------------------- #

#: Said when "paste clip" is followed by no slot it can find (the editors' sentence).
SLOT_NUMBER_ADVICE = "Say a slot number, like paste clip three."


def clip_insert(
    slots: Sequence[ClipSlot], words: Sequence[str], *, pasting: bool = False
) -> VoiceInsert:
    """What "insert clip" (or "paste clip", *pasting*) and *words* does.

    A number picks that slot; otherwise the words are matched to the names
    you gave the slots, exactly first, then by their first words. Two slots
    with the same name are a tie, said, never guessed between.
    """
    said = " ".join(words).strip()
    count = len(slots)
    number = number_from(list(words))
    if number is None:
        named = [slot for slot in slots if slot.label.strip()]
        found = match_names([slot.label for slot in named], words)
        picked = [slot for slot in named if slot.label in found]
        if len(picked) > 1:
            return _refused(f"{len(picked)} clips are called {said}. Say its number.")
        if not picked:
            if pasting:
                return VoiceInsert(refusal=SLOT_NUMBER_ADVICE)
            return VoiceInsert(refusal=f"No clip called {said}.")
        number = picked[0].number
    slot = next((one for one in slots if one.number == number), None)
    if slot is None:
        if pasting:
            return VoiceInsert(refusal=SLOT_NUMBER_ADVICE)
        return VoiceInsert(refusal=f"There is no clip {number}. The clips are 1 to {count}.")
    if not slot.text:
        return VoiceInsert(refusal=f"Slot {slot.number} is empty.")
    return VoiceInsert(text=slot.text, what=f"clip {slot.number}", slot=slot.number)
