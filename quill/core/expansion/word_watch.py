"""What Quill Inkwell notices when a word ends, besides an abbreviation.

Four opt-in helpers, each off until somebody turns it on, and each deciding
from the word just typed and nothing older -- the typing buffer's limits
(:mod:`quill.core.expansion.ring_buffer`) are unchanged:

* **Near misses** (IW-SR-6, :func:`near_miss`): a word one letter away from a
  real trigger -- one letter wrong, missing, extra, or two swapped ("sgi" for
  "sig") -- so Inkwell can play a tone and offer the entry on the Expand Word
  key.
* **AutoCorrect everywhere** (IW-SPELL-2, :func:`correction`): the shared
  Common typos list (:mod:`quill.core.autocorrect`, the list QUILL and QUILL
  Lite use) with your own corrections, by the same word rules: letters only,
  so a web address, an email address or a path is never touched; capitals
  throughout are left alone; the typed case carries over.
* **Live spelling alert** (IW-SPELL-3, :func:`finished_word` and
  :func:`misspelled`): the word just finished, and whether QUILL's spelling
  dictionary knows it.
* **Learn mode** (IW-SR-5, :func:`describe_for_learning`): what a trigger
  would do, said in words, with nothing typed or erased.

Pure and wx-free. The spelling dictionary is only asked off the keyboard hook,
on the expansion worker, because its first look-up loads a word list.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.keys import fires_on_its_own
from quill.core.expansion.triggers import literal_triggers

if TYPE_CHECKING:
    from quill.core.expansion.matcher import GlobalMatch

__all__ = [
    "NearMiss",
    "correction",
    "describe_for_learning",
    "finished_word",
    "misspelled",
    "near_miss",
    "one_edit_apart",
]

#: Shorter than this, nearly every word is one letter from some trigger.
MIN_NEAR_MISS_CHARS = 3

#: How much of an expansion learn mode reads before "and more".
LEARN_PREVIEW_CHARS = 60

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


@dataclass(frozen=True, slots=True)
class NearMiss:
    """A typed word one letter away from *trigger*, *entry*'s trigger."""

    typed: str
    trigger: str
    entry: Abbreviation


def one_edit_apart(typed: str, trigger: str) -> bool:
    """Whether one letter changed, added, dropped, or two swapped turns one into the other.

    Case is ignored; the same word is not one edit apart.
    """
    a, b = typed.casefold(), trigger.casefold()
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diffs = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
        if len(diffs) == 1:
            return True
        return (
            len(diffs) == 2
            and diffs[1] == diffs[0] + 1
            and a[diffs[0]] == b[diffs[1]]
            and a[diffs[1]] == b[diffs[0]]
        )
    short, long = (a, b) if len(a) < len(b) else (b, a)
    for i in range(len(long)):
        if long[:i] + long[i + 1 :] == short:
            return True
    return False


def near_miss(
    word: str,
    library: AbbreviationLibrary,
    *,
    process_name: str = "",
    trigger_char: str = " ",
) -> NearMiss | None:
    """The entry *word* nearly typed, or ``None``.

    Only an entry that would have expanded here -- enabled, in a group that is
    on, allowed in this program, accepting this ending key -- and only a plain
    trigger of three letters or more. The most used entry wins a tie, so the
    tone points at the one you most likely meant.
    """
    if len(word) < MIN_NEAR_MISS_CHARS or _WORD.fullmatch(word) is None:
        return None
    best: NearMiss | None = None
    for entry in library.enabled_only():
        if not (
            entry.accepts_trigger(trigger_char)
            and entry.matches_app(process_name)
            and fires_on_its_own(entry.expansion)
        ):
            continue
        for trigger in literal_triggers(entry):
            if trigger.casefold() == word.casefold():
                return None  # it is a trigger: not a miss at all
            if len(trigger) < MIN_NEAR_MISS_CHARS or not one_edit_apart(word, trigger):
                continue
            if best is None or entry.usage_count > best.entry.usage_count:
                best = NearMiss(word, trigger, entry)
    return best


def finished_word(text: str) -> str:
    """The word *text*'s last character just ended, or ``""``.

    *text* ends with the character that finished the word. Letters only (an
    apostrophe inside is allowed): a web address, an email address, a path or
    anything with a digit is not a word, and neither is a run that filled the
    whole buffer, whose start is not known.
    """
    body = text[:-1]
    if not body or not body[-1].isalpha():
        return ""  # the word ended a key ago ("wrold," then a space): once only
    cut = max(body.rfind(c) for c in (" ", "\t", "\n", "\r"))
    token = body[cut + 1 :]
    token = token.lstrip("([{<\"'“‘").rstrip(".,;:!?)]}>\"'”’")
    if not token or _WORD.fullmatch(token) is None:
        return ""
    if cut < 0 and len(text) >= 64:
        return ""
    return token


def misspelled(word: str) -> bool:
    """Whether QUILL's spelling dictionary does not know *word*.

    A word in capitals throughout is an acronym far more often than a
    misspelling, so it is never flagged; nor is a single letter.
    """
    letters = [c for c in word if c.isalpha()]
    if len(letters) < 2 or all(c.isupper() for c in letters):
        return False
    from quill.core.spellcheck import is_known_word

    try:
        return not is_known_word(word)
    except Exception:  # noqa: BLE001 - a dictionary that cannot answer alerts nothing
        return False


def correction(
    text: str,
    library: AbbreviationLibrary | None,
    *,
    declined: frozenset[str] | set[str] = frozenset(),
) -> GlobalMatch | None:
    """The AutoCorrect fix for the word *text*'s last character just ended.

    *text* is the typing buffer, ending with the space or punctuation that
    finished the word; *declined* holds the lower-case words somebody took a
    correction back from, which are never corrected again this session. The
    match erases the word and anything after it (a closing bracket) and types
    the fix with that tail back, so ``(teh)`` becomes ``(the)``.
    """
    from quill.core.autocorrect import find_correction
    from quill.core.expansion.matcher import GlobalMatch
    from quill.core.text_units import text_index

    if len(text) < 2:
        return None
    before = text[:-1]
    # A buffer that has dropped its oldest characters does not know where its
    # first word started; find_correction refuses a run with no space then.
    offset = 1 if len(text) >= 64 else 0
    fix = find_correction(before, offset, library, declined=declined)
    if fix is None:
        return None
    start = text_index(before, fix.start - offset)
    typed = before[start:]
    tail = typed[len(fix.original) :]
    replacement = fix.replacement + tail
    return GlobalMatch(
        abbreviation=None,
        text=replacement,
        backspace_count=len(typed),
        cursor_offset=len(replacement),
        has_cursor=False,
        trailing_space=False,
        trigger_char=text[-1],
        template=replacement,
        typed=typed,
        kind="correction",
    )


def _preview(text: str) -> str:
    flat = " ".join(text.split())
    if len(flat) <= LEARN_PREVIEW_CHARS:
        return flat
    return flat[:LEARN_PREVIEW_CHARS].rstrip() + ", and more"


def describe_for_learning(match: GlobalMatch) -> str:
    """What *match* would do, in one sentence, for learn mode (IW-SR-5).

    "sig types Regards, Jeff. 2 lines, 1 field: Name." -- or, for a trigger
    several entries share, "sig: 3 choices: Work signature, Home, Short." The
    text is read from the entry as written; nothing is typed or erased.
    """
    from quill.core.expansion.review import summary

    typed = match.typed or (match.snippet.trigger if match.snippet is not None else "")
    if match.choices:
        names = [_choice_name(entry) for entry in match.choices]
        return f"{typed}: {len(names)} choices: " + ", ".join(names) + "."
    if match.snippet is not None:
        return f"{typed} inserts the snippet {match.snippet.name}. {summary(match.template)}."
    entry = match.abbreviation
    what = _preview(match.text) if match.text.strip() else "nothing"
    said = f"{typed} types {what}. {summary(match.template or match.text)}."
    if entry is not None and entry.description:
        said = f"{typed}, {entry.description}, types {what}. {summary(match.template)}."
    return said


def _choice_name(entry: Abbreviation) -> str:
    """How one entry is named among several that share a trigger."""
    if entry.description:
        return entry.description
    return _preview(entry.expansion.split("\n", 1)[0]) or entry.abbreviation
