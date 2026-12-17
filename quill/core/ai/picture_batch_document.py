"""What Describe a Folder says and writes: progress, the end sentence, the document.

The words half of :mod:`quill.core.ai.picture_batch`, which re-exports every
name here. Three things live here:

* **Progress, now and then** (:class:`ProgressCounter`): "40 of 212 described",
  never once per picture; declined and unreadable pictures count as finished.
* **The end sentence** (:func:`finished_sentence`): described, described after
  a retry (and in which style), declined (and why), unreadable, and what is left,
  each counted separately (#2277).
* **The document** (:func:`markdown_document`): every description as Markdown,
  a heading per picture so heading navigation moves between them, several
  descriptions of one picture side by side under it, labelled with who wrote
  it, and **Edited by you** where you changed it. Studio opens it in QUILL, and
  :func:`adopt_document_edits` reads back the words you changed there and
  saved, so your edit is recorded (#2281) before the document is written again.

Describe a Folder follows the approach of Kelly Ford's Image Description
Toolkit (MIT; see the third-party notices). strict-typed and network-free.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.ai.picture_batch import Description, PictureResult

__all__ = [
    "CREDIT",
    "ProgressCounter",
    "adopt_document_edits",
    "describe_label",
    "finished_sentence",
    "markdown_document",
    "write_document",
]

#: The credit the document and the user guide carry, word for word.
CREDIT = "Describe a Folder follows the approach of Kelly Ford's Image Description Toolkit."

_NO_TEXT = "No description came back."
_EDITED = "Edited by you on"
_HELD = "Kept beside your edited description, which is the one saved into copies."
_FACTS = ("- Folder: ", "- Taken: ", "- Camera: ", "- Already in the picture file: ")


def _count(number: int, noun: str = "picture") -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


# -- progress --------------------------------------------------------------------- #


class ProgressCounter:
    """Says how far a run has got now and then, as counts: never once per picture.

    A sentence comes every tenth of the run, and at least every five pictures
    apart, so a 12-picture run speaks twice and a 212-picture run ten times.
    """

    def __init__(self, total: int) -> None:
        self.total = max(0, total)
        self.described = 0
        self.skipped = 0
        self.declined = 0
        self._step = max(5, math.ceil(self.total / 10)) if self.total else 1

    @property
    def finished(self) -> int:
        return self.described + self.skipped + self.declined

    def step(self, *, skipped: bool = False, declined: bool = False) -> str:
        """Count one picture; the sentence to say now, or ""."""
        if skipped:
            self.skipped += 1
        elif declined:
            self.declined += 1
        else:
            self.described += 1
        if self.finished >= self.total or self.finished % self._step:
            return ""
        return f"{self.finished} of {self.total} described."


def _listed(pairs: Sequence[tuple[str, str]], how: str) -> str:
    shown = ", ".join(how.format(name=n, what=w) for n, w in pairs[:3])
    return shown + (" and others" if len(pairs) > 3 else "")


def finished_sentence(
    described: int,
    skipped: Sequence[str],
    *,
    left: int = 0,
    stopped: bool = False,
    declined: Sequence[tuple[str, str]] = (),
    retried: Sequence[tuple[str, str]] = (),
) -> str:
    """What is said when a run ends: counts, what was declined, retried, skipped, left.

    *declined* is (picture, the AI's reason) for each picture no style could
    describe; *retried* is (picture, the style that finally described it).
    """
    head = "Stopped. " if stopped else ""
    parts = [f"{head}Described {_count(described)}."]
    if retried:
        verb = "was" if len(retried) == 1 else "were"
        listed = _listed(retried, "{name} in the {what} style")
        parts.append(f"{_count(len(retried))} {verb} described after a retry: {listed}.")
    if declined:
        listed = _listed([(n, w.rstrip(". ")) for n, w in declined], "{name}: {what}")
        parts.append(f"The AI declined {_count(len(declined))}. {listed}.")
    if skipped:
        shown = ", ".join(skipped[:3]) + (" and others" if len(skipped) > 3 else "")
        parts.append(f"{_count(len(skipped))} could not be read: {shown}.")
    if left:
        parts.append(f"{left} still to describe; run Describe a Folder on it again to carry on.")
    return " ".join(parts)


# -- the document ------------------------------------------------------------------- #


def describe_label(description: Description) -> str:
    """ "Accessibility style, My own key (Anthropic), claude-sonnet-5"."""
    from quill.core.ai.picture_batch import connection_label

    parts = [
        f"{description.style_title or description.style or 'Describe'} style",
        connection_label(description),
    ]
    if description.model:
        parts.append(description.model)
    return ", ".join(parts)


_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+", re.MULTILINE)


def _body(text: str) -> str:
    """The model's words, with any heading it wrote made a plain line, so a
    picture's own heading stays the only heading navigation lands on."""
    return _HEADING.sub("", text.strip()) if text.strip() else _NO_TEXT


def _notes(description: Description) -> str:
    """What follows a description's words: edited, held, or written after a retry."""
    notes = []
    if description.retried_after:
        notes.append(f"Written after the {description.retried_after} style was declined.")
    if description.edited:
        notes.append(f"{_EDITED} {description.edited_at[:10]}.")
    if description.held:
        notes.append(_HELD)
    return " ".join(notes)


def _facts(result: PictureResult) -> list[str]:
    facts = []
    if result.relative != result.name:
        facts.append(f"- Folder: {Path(result.relative).parent.as_posix()}")
    if result.taken:
        facts.append(f"- Taken: {result.taken}")
    if result.camera:
        facts.append(f"- Camera: {result.camera}")
    if result.in_file:
        facts.append(f"- Already in the picture file: {' '.join(result.in_file.split())}")
    return facts


def _picture_section(result: PictureResult) -> list[str]:
    lines = [f"## {result.name}", ""]
    facts = _facts(result)
    if facts:
        lines += [*facts, ""]
    if len(result.descriptions) == 1 and not result.descriptions[0].declined:
        only = result.descriptions[0]
        notes = _notes(only)
        tail = f"Described with {describe_label(only)}.{f' {notes}' if notes else ''}"
        return [*lines, _body(only.words), "", tail, ""]
    for number, description in enumerate(result.descriptions, start=1):
        label = describe_label(description)
        if description.declined:
            lines += [f"### Description {number}: {label}, declined", ""]
            lines += [f"The AI declined: {' '.join(description.text.split())}", ""]
            continue
        lines += [f"### Description {number}: {label}", "", _body(description.words), ""]
        notes = _notes(description)
        if notes:
            lines += [notes, ""]
    return lines


def markdown_document(
    folder_name: str, results: Iterable[PictureResult], *, when: datetime | None = None
) -> str:
    """Every description as one Markdown document, a heading per picture."""
    kept = [r for r in results if r.descriptions]
    stamp = (when or datetime.now()).strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# Pictures in {folder_name}",
        "",
        f"{_count(len(kept))} described by AI, as of {stamp}. AI descriptions can be wrong; "
        "check anything that matters. Change any description here and save the document: "
        "Studio keeps your words, marked Edited by you, and saves them into described copies.",
        "",
        CREDIT,
        "",
    ]
    for result in kept:
        lines += _picture_section(result)
    return "\n".join(lines).rstrip() + "\n"


def write_document(results: Path, folder: Path) -> Path:
    """Write the Markdown document for a results folder; returns its path.

    Edits saved in the document since it was last written are kept first
    (:func:`adopt_document_edits`), so writing it again never loses them.
    """
    from quill.core.ai.picture_batch import BatchError, document_path, load_results
    from quill.core.storage import write_text_atomic

    adopt_document_edits(results, folder)
    target = document_path(results, folder)
    text = markdown_document(folder.name, load_results(results))
    try:
        write_text_atomic(target, text, encoding="utf-8")
    except OSError as error:
        raise BatchError(f"The descriptions document could not be written: {error}") from error
    return target


# -- reading your edits back ---------------------------------------------------------- #


def _same(one: str, other: str) -> bool:
    return " ".join(one.split()) == " ".join(other.split())


def _sections(text: str) -> dict[str, list[str]]:
    """Each picture's lines in the document, keyed by its path below the folder."""
    found: dict[str, list[str]] = {}
    name = ""
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            found[name] = []
        elif name:
            found[name].append(line)
    keyed: dict[str, list[str]] = {}
    for name, lines in found.items():
        folder = next((ln[len(_FACTS[0]) :] for ln in lines if ln.startswith(_FACTS[0])), "")
        keyed[f"{folder.strip()}/{name}" if folder.strip() else name] = lines
    return keyed


def _strip(lines: list[str]) -> str:
    """A description's words: its lines without the facts and the notes around them."""
    kept = [ln for ln in lines if not ln.startswith(_FACTS)]
    while kept and (not kept[-1].strip() or kept[-1].startswith(("Described with ", _HELD))):
        kept.pop()
    while kept and kept[-1].startswith(("Written after the ", _EDITED)):
        kept.pop()
        while kept and not kept[-1].strip():
            kept.pop()
    return "\n".join(kept).strip()


def _edited_words(result: PictureResult, lines: list[str]) -> dict[int, str]:
    """Description index -> the words the document now holds for it."""
    if len(result.descriptions) == 1 and not result.descriptions[0].declined:
        if not any(ln.startswith("Described with ") for ln in lines):
            return {}  # the shape changed; never guess
        return {0: _strip(lines)}
    words: dict[int, str] = {}
    current = -1
    block: list[str] = []
    heading = re.compile(r"^### Description (\d+): ")
    for line in [*lines, "### Description 0: end"]:
        match = heading.match(line)
        if match is None:
            block.append(line)
            continue
        if 0 <= current < len(result.descriptions) and not line.endswith(", declined"):
            words[current] = _strip(block)
        current = int(match.group(1)) - 1 if not line.endswith(", declined") else -1
        block = []
    return words


def adopt_document_edits(results: Path, folder: Path, *, now: str = "") -> int:
    """Record, as Edited by you, every description you changed in the saved document.

    Returns how many were recorded. A description whose words match what was
    written is left alone; a picture whose section cannot be read for certain is
    left alone too, because guessing could put words on the wrong picture.
    """
    from quill.core.ai.picture_batch import document_path, load_results, result_path, save_result

    document = document_path(results, folder)
    try:
        text = document.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 0
    sections = _sections(text)
    stamp = now or datetime.now().isoformat(timespec="seconds")
    adopted = 0
    for result in load_results(results):
        lines = sections.get(result.relative)
        if lines is None:
            continue
        changed = list(result.descriptions)
        for index, words in _edited_words(result, lines).items():
            old = changed[index]
            if old.declined or not words or _same(words, _body(old.words)):
                continue
            changed[index] = replace(old, edited_text=words, edited_at=stamp, held=False)
            adopted += 1
        if changed != list(result.descriptions):
            path = result_path(results, folder, folder / result.relative)
            save_result(path, replace(result, descriptions=tuple(changed)))
    return adopted
