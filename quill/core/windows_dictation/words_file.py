"""``dictation.md`` as three lists a window can edit, instead of a file to hand-edit.

The file format is unchanged (:mod:`quill.core.speech.dictation_profile`),
so anyone who did edit it by hand loses nothing, and QUILL's Locked
Dictation keeps reading the same file. What this adds is a model with three
kinds of entry -- **words** (Vocabulary), **phrases** (Replacements: say
this, write that) and **corrections** (a "Corrections" section: heard this,
write that) -- and a writer that puts them back in that shape.

Phrases and corrections are the same mechanism at recognition time (the
parser folds both headings into ``replacements``, applied case-insensitively
on word boundaries). They are kept apart in the file and the window because
they are different things to a person: a phrase is a shortcut you *say on
purpose*, a correction is what the engine *keeps getting wrong*. Listing "quill
light writes QUILL Lite" under "your own phrases" would tell someone to say
"quill light".

**Lists per context** (D-21): a ``## Context: email`` section holds words
(one a line) and corrections (``heard => written``) used only while the
dictation profile of that name is active (D-23 profiles), on top of the main
lists. :func:`context_list` picks one by name, without case; the general
profile parser ignores these sections, so they never apply anywhere else.

Saving rewrites the whole file from the model: the explanatory text is
regenerated, a ``## Commands`` section (QUILL-only, parsed but unused here) and
the context sections are carried across, and anything else is dropped -- the
window is the editor now. wx-free.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.speech.dictation_profile import (
    _HEADING_RE,
    _SEP,
    _section_of,
    escape_written,
    looks_like_prose,
)
from quill.core.speech.dictation_profile import _unescape as _profile_unescape
from quill.core.storage import StoreUnreadableError, write_text_atomic

__all__ = ["ContextList", "Entry", "WordsFile", "context_list", "load_words", "save_words"]

_CORRECTION_HEADINGS = {"corrections"}
_CONTEXT_HEADING = re.compile(r"^context\s*:\s*(.+?)\s*$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Entry:
    """One line of the file: a word, a phrase, or a correction."""

    kind: str  # "word" | "phrase" | "correction"
    spoken: str  # the word itself, the phrase you say, or what was heard
    written: str = ""  # what it writes (empty for a word)

    def label(self) -> str:
        """One line for a list: the kind, then the entry in plain words."""
        if self.kind == "word":
            return f"Word: {self.spoken}"
        writes = self.written.replace("\n", " (new line) ").replace("\t", " (tab) ")
        if self.kind == "phrase":
            return f"Phrase: say {self.spoken}, writes {writes}"
        return f"Correction: heard {self.spoken}, write {writes}"


@dataclass
class ContextList:
    """The words and corrections for one context ("email"), D-21."""

    name: str
    words: list[str] = field(default_factory=list)
    corrections: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class WordsFile:
    """The three lists, plus any Commands section carried across untouched."""

    words: list[str] = field(default_factory=list)
    phrases: list[tuple[str, str]] = field(default_factory=list)
    corrections: list[tuple[str, str]] = field(default_factory=list)
    commands_lines: list[str] = field(default_factory=list)
    #: Per-context lists, in file order (``## Context: email``).
    contexts: list[ContextList] = field(default_factory=list)

    def entries(self) -> list[Entry]:
        """Every entry, words first, then phrases, then corrections."""
        out = [Entry("word", w) for w in self.words]
        out += [Entry("phrase", s, w) for s, w in self.phrases]
        out += [Entry("correction", s, w) for s, w in self.corrections]
        return out

    def add(self, entry: Entry) -> bool:
        """Add *entry*; ``False`` (and nothing changes) for a duplicate or a blank."""
        spoken = " ".join(entry.spoken.split())
        if not spoken:
            return False
        if entry.kind == "word":
            if any(w.lower() == spoken.lower() for w in self.words):
                return False
            self.words.append(spoken)
            return True
        written = entry.written.strip("\r\n")
        if not written:
            return False
        target = self.phrases if entry.kind == "phrase" else self.corrections
        if any(s.lower() == spoken.lower() for s, _w in target):
            return False
        target.append((spoken, written))
        return True

    def remove(self, entry: Entry) -> bool:
        if entry.kind == "word":
            before = len(self.words)
            self.words = [w for w in self.words if w != entry.spoken]
            return len(self.words) != before
        target = self.phrases if entry.kind == "phrase" else self.corrections
        kept = [(s, w) for s, w in target if s != entry.spoken]
        changed = len(kept) != len(target)
        if entry.kind == "phrase":
            self.phrases = kept
        else:
            self.corrections = kept
        return changed

    def replace(self, old: Entry, new: Entry) -> bool:
        """Edit in place: *old* becomes *new*, keeping its position."""
        if old.kind != new.kind:
            return self.remove(old) and self.add(new)
        spoken = " ".join(new.spoken.split())
        if not spoken:
            return False
        if new.kind == "word":
            if spoken.lower() != old.spoken.lower() and any(
                w.lower() == spoken.lower() for w in self.words
            ):
                return False
            self.words = [spoken if w == old.spoken else w for w in self.words]
            return True
        written = new.written.strip("\r\n")
        if not written:
            return False
        target = self.phrases if new.kind == "phrase" else self.corrections
        if spoken.lower() != old.spoken.lower() and any(
            s.lower() == spoken.lower() for s, _w in target
        ):
            return False
        edited = [(spoken, written) if s == old.spoken else (s, w) for s, w in target]
        if new.kind == "phrase":
            self.phrases = edited
        else:
            self.corrections = edited
        return True


def _unescape(value: str) -> str:
    return _profile_unescape(value)


def _escape(value: str) -> str:
    # The one escape the profile parser reads back (dictation_profile): a
    # backslash is doubled, so a path such as C:\new is not saved as a new line.
    return escape_written(value)


def parse_words(text: str) -> WordsFile:
    """The file's three lists. Tolerant of the same headings the profile parser takes."""
    result = WordsFile()
    section: str | None = None
    seen: set[str] = set()
    context: ContextList | None = None
    for raw in text.splitlines():
        line = raw.strip()
        heading = _HEADING_RE.match(line)
        if heading:
            name = heading.group(1).strip().lower()
            named = _CONTEXT_HEADING.match(heading.group(1).strip())
            context = None
            if named:
                context = context_list(result, named.group(1))
                if context is None:
                    context = ContextList(" ".join(named.group(1).split()))
                    result.contexts.append(context)
                section = "context"
            elif name in _CORRECTION_HEADINGS:
                section = "corrections"
            else:
                section = _section_of(heading.group(1))
            continue
        if section == "commands":
            if line:
                result.commands_lines.append(raw.rstrip())
            continue
        if not line or section is None:
            continue
        if line.startswith(("-", "*", "+")):
            line = line[1:].strip()
        if not line:
            continue
        if section == "context" and context is not None:
            _context_line(context, line)
            continue
        if section == "vocabulary":
            if looks_like_prose(line):
                continue
            if line.lower() not in seen:
                seen.add(line.lower())
                result.words.append(line)
        elif _SEP in line:
            left, right = line.split(_SEP, 1)
            left, right = left.strip(), right.strip()
            if not left:
                continue
            pair = (left, _unescape(right))
            (result.corrections if section == "corrections" else result.phrases).append(pair)
    return result


def _context_line(context: ContextList, line: str) -> None:
    if _SEP in line:
        left, right = (part.strip() for part in line.split(_SEP, 1))
        if left and right and not any(s.lower() == left.lower() for s, _w in context.corrections):
            context.corrections.append((left, _unescape(right)))
    elif not looks_like_prose(line) and not any(w.lower() == line.lower() for w in context.words):
        context.words.append(line)


def context_list(words: WordsFile, name: str) -> ContextList | None:
    """The list for the context (profile) called *name*, without case; ``None``."""
    wanted = " ".join(str(name or "").split()).lower()
    if not wanted:
        return None
    for context in words.contexts:
        if context.name.lower() == wanted:
            return context
    return None


def render_words(words: WordsFile) -> str:
    """The file, regenerated: three sections, each explained in a sentence."""
    lines = [
        "# My dictation words and phrases",
        "",
        "Kept up to date by My Words and Phrases in Dictation Settings. You can",
        "also edit it by hand; the next phrase you dictate uses it either way.",
        "A section headed Context: and a name, such as Context: email, holds",
        "words and corrections used only while the dictation profile of that",
        "name is in use, one a line, corrections written heard => write.",
        "",
        "## Vocabulary",
        "",
        "Names, jargon and acronyms, spelled the way you want them. When the speech",
        "engine writes something that sounds or looks close, it is corrected to this.",
        "",
    ]
    lines += [f"- {word}" for word in words.words]
    lines += [
        "",
        "## Replacements",
        "",
        "Your own spoken phrases: say the words on the left and dictation writes",
        "the text on the right. \\n is a new line and \\t a tab.",
        "",
    ]
    lines += [f"{spoken} {_SEP} {_escape(written)}" for spoken, written in words.phrases]
    lines += [
        "",
        "## Corrections",
        "",
        "What the engine keeps hearing wrong, and what to write instead.",
        "",
    ]
    lines += [f"{heard} {_SEP} {_escape(written)}" for heard, written in words.corrections]
    for context in words.contexts:
        if not context.words and not context.corrections:
            continue
        lines += ["", f"## Context: {context.name}", ""]
        lines += [f"- {word}" for word in context.words]
        lines += [f"{heard} {_SEP} {_escape(written)}" for heard, written in context.corrections]
    if words.commands_lines:
        lines += ["", "## Commands", ""] + words.commands_lines
    return "\n".join(lines).rstrip("\n") + "\n"


def load_words(path: Path) -> WordsFile:
    """The lists at *path*; empty lists for a missing or unreadable file."""
    try:
        return parse_words(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return WordsFile()


def load_words_strict(path: Path) -> WordsFile:
    """Like :func:`load_words`, but an existing file that cannot be read raises.

    For read-modify-write callers: a locked file read as "empty" and then saved
    back replaced the user's whole My Words list (review #3586, #2799).
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return WordsFile()
    except OSError as exc:
        raise StoreUnreadableError(
            f"{path.name} could not be read right now; it was left as it is."
        ) from exc
    return parse_words(text)


def save_words(path: Path, words: WordsFile) -> None:
    """Write *words* back. Raises ``OSError`` for the caller to say out loud."""
    # Atomic (#2449): a crash mid-write must not leave a truncated list that the
    # next load reads as empty and the next save then persists. The platform
    # line ending is what ``Path.write_text`` always gave this file.
    write_text_atomic(path, render_words(words), newline=os.linesep)
