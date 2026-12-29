"""The Template Builder: a template made of pieces, shown in words, previewed.

The Template Builder (:mod:`quill.ui.template_builder_dialog`) is how a person
who has never seen ``${...}`` builds a template: type the words that stay the
same, and wherever something changes each time, add a piece by answering a
few plain questions. This module is everything the builder knows, wx-free:

**Pieces in place.** :func:`locate` finds every piece in a template -- where it
starts, where its section ends, which section it is inside -- by the same rules
as the template parser (:func:`quill.core.expansion.template.parse_template`),
so the builder and the expansion agree about what is inside what.
:func:`piece_rows` says each in words for the pieces list, and
:func:`replace_piece`, :func:`remove_piece` and :func:`move_piece` change one.

**The text box.** The template is shown with each piece as short words in
square brackets -- "Dear [Question: Name]," -- rather than as code
(:func:`layout`). The words are remembered with the code they stand for, so
:func:`to_template` turns the text back into the template however it has been
edited around them; a piece whose words are deleted is gone, and a marker
retyped by hand is literal text. :func:`insert_piece` puts a new piece at the
caret, wrapping any selected text when it is a section.

**The preview.** :func:`preview` types the template with sample answers --
each question's starting answer, or a stand-in such as "(Customer name)", two
rows of any repeated block, and today's real date -- through the same steps the
fill-in form's Review uses (:func:`quill.core.expansion.review.review_text`), so
what is shown is what would arrive. :func:`problems` says what is wrong in
words, naming the piece.

The model of one piece is :mod:`.builder_pieces`; each kind's step is
:mod:`.builder_steps` and :mod:`.builder_answers`. Their public names are
re-exported here, so a caller imports one module.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

from quill.core.expansion.builder_answers import (
    check_answers,
    piece_from_answers,
    starting_answers,
    step_kind,
)
from quill.core.expansion.builder_pieces import (
    ELSE_MARKER,
    Piece,
    closing,
    describe,
    end_marker,
    marker,
    middle,
    opening,
    piece_from_token,
)
from quill.core.expansion.builder_steps import (
    KIND_CHOICES,
    TITLES,
    Ask,
    KindChoice,
    Question,
    StepForm,
    kind_example,
    questions_in,
    step_form,
)
from quill.core.expansion.compose import compose
from quill.core.expansion.formatting import _mark as _format_mark
from quill.core.expansion.nesting import NEST_TOKEN, Lookup
from quill.core.expansion.review import review_text, spoken_template, summary
from quill.core.expansion.template import _TOKEN, FIELD_KINDS, PICK_SEPARATOR, FieldSpec, fold
from quill.core.expansion.template_fill import form_specs, initial_value, render, template_problems

#: What the clipboard is shown as in a preview: nothing is read from it.
CLIPBOARD_SAMPLE = "(the clipboard)"
#: A number question with no starting answer, in a preview.
NUMBER_SAMPLE = "2"
#: Rows a repeated block shows in a preview, at least.
PREVIEW_ROWS = 2


@dataclass(frozen=True, slots=True)
class Located:
    """One piece where it is: its opening token, and a section's other parts."""

    piece: Piece
    #: The opening token exactly as the template has it.
    text: str
    start: int
    end: int
    #: Past the section's ``${end}``, or the end of the template if it never
    #: closes; the same as *end* for a piece that is not a section.
    stop: int
    section: bool = False
    else_at: tuple[int, int] | None = None
    end_at: tuple[int, int] | None = None
    #: The section it is inside, by index; -1 at the top.
    parent: int = -1


@dataclass(slots=True)
class _Open:
    piece: Piece
    text: str
    start: int
    end: int
    section: bool
    keyword: str
    parent: int
    else_at: tuple[int, int] | None = None
    end_at: tuple[int, int] | None = None


#: ``(start, end, role, owner)``: role ``open``, ``else``, ``end`` or ``leaf``.
_Tok = tuple[int, int, str, int]


def _scan(template: str) -> tuple[list[_Open], list[_Tok]]:
    found: list[_Open] = []
    toks: list[_Tok] = []
    stack: list[int] = []

    def add(match: re.Match[str], section: bool, word: str) -> None:
        raw = match.group(0)
        found.append(
            _Open(
                piece_from_token(raw),
                raw,
                match.start(),
                match.end(),
                section,
                word,
                stack[-1] if stack else -1,
            )
        )
        toks.append((match.start(), match.end(), "open" if section else "leaf", len(found) - 1))
        if section:
            stack.append(len(found) - 1)

    for match in _TOKEN.finditer(template):
        content = match.group(1)
        keyword, colon, _body = content.partition(":")
        word = fold(keyword)
        if colon and (word in FIELD_KINDS or word == "calc"):
            add(match, False, word)
        elif colon and word in ("optional", "if", "repeat"):
            add(match, True, word)
        elif not colon and word == "else":
            top = found[stack[-1]] if stack else None
            if top is not None and top.keyword == "if" and top.else_at is None:
                top.else_at = (match.start(), match.end())
                toks.append((match.start(), match.end(), "else", stack[-1]))
            else:
                add(match, False, word)
        else:
            mark = _format_mark(content)
            if mark is not None and mark[0] == "end" and stack:
                owner = stack.pop()
                found[owner].end_at = (match.start(), match.end())
                toks.append((match.start(), match.end(), "end", owner))
            else:
                add(match, mark is not None and mark[0] != "end", word)
    return found, toks


def locate(template: str) -> list[Located]:
    """Every piece in *template*, in the order they start."""
    found, _toks = _scan(template)
    return [
        Located(
            replace(item.piece, otherwise=True)
            if item.keyword == "if" and item.else_at is not None
            else item.piece,
            item.text,
            item.start,
            item.end,
            (item.end_at[1] if item.end_at else len(template)) if item.section else item.end,
            item.section,
            item.else_at,
            item.end_at,
            item.parent,
        )
        for item in found
    ]


def piece_rows(template: str, now: datetime.datetime | None = None) -> list[str]:
    """The pieces list: each piece in words, saying which section it is inside."""
    located = locate(template)
    rows: list[str] = []
    for item in located:
        words = describe(item.piece, now)
        if item.parent >= 0:
            words += f", inside {marker(located[item.parent].piece)[1:-1]}"
        rows.append(words)
    return rows


# -- the text box -------------------------------------------------------------


def _register(markers: dict[str, str], words: str, raw: str, avoid: str = "") -> str:
    """Remember *words* as standing for *raw*, numbering it if the words are taken."""
    candidate = words
    number = 2
    while (candidate in markers and markers[candidate] != raw) or (
        candidate not in markers and candidate in avoid
    ):
        candidate = f"{words[:-1]} {number}]"
        number += 1
    markers[candidate] = raw
    return candidate


@dataclass(frozen=True, slots=True)
class Layout:
    """The template as the text box shows it."""

    text: str
    #: Each marker's words -> the code it stands for.
    markers: dict[str, str]
    #: Where each piece's opening words start in :attr:`text`, by piece index.
    positions: tuple[int, ...]


def layout(template: str) -> Layout:
    """*template* with every piece in words, and the key back to the code."""
    found, toks = _scan(template)
    literal = _TOKEN.sub("", template)
    markers: dict[str, str] = {}
    out: list[str] = []
    positions = [0] * len(found)
    length = 0
    position = 0
    for start, end, role, owner in toks:
        chunk = template[position:start]
        out.append(chunk)
        length += len(chunk)
        position = end
        piece = found[owner].piece
        words = {"else": ELSE_MARKER, "end": end_marker(piece)}.get(role) or marker(piece)
        shown = _register(markers, words, template[start:end], literal)
        if role in ("open", "leaf"):
            positions[owner] = length
        out.append(shown)
        length += len(shown)
    out.append(template[position:])
    return Layout("".join(out), markers, tuple(positions))


def to_template(text: str, markers: Mapping[str, str]) -> str:
    """The text box's *text* back as a template, every marker turned back into code."""
    if not markers:
        return text
    pattern = re.compile("|".join(re.escape(k) for k in sorted(markers, key=len, reverse=True)))
    return pattern.sub(lambda match: markers[match.group(0)], text)


def insert_piece(
    text: str, markers: Mapping[str, str], start: int, end: int, piece: Piece
) -> tuple[str, dict[str, str], int]:
    """``(text, markers, caret)`` with *piece* put in at the caret.

    *start* and *end* are the selection (equal when nothing is selected). A
    section wraps the selected text and leaves the caret inside it, ready to
    type; anything else goes in before the selection, which is kept.
    """
    known = dict(markers)
    begin = _register(known, marker(piece), opening(piece))
    if not piece.is_section:
        return text[:start] + begin + text[start:], known, start + len(begin)
    body = text[start:end]
    otherwise = _register(known, ELSE_MARKER, middle(piece)) if middle(piece) else ""
    finish = _register(known, end_marker(piece), closing(piece))
    newline = "\n" if piece.kind == "format" and piece.style in ("list", "numbered list") else ""
    inserted = begin + newline + body + otherwise + newline + finish
    caret = start + len(begin) + len(newline) + len(body)
    return text[:start] + inserted + text[end:], known, caret


# -- changing a piece ---------------------------------------------------------


def _apply(template: str, edits: list[tuple[int, int, str]]) -> str:
    for start, end, replacement in sorted(edits, reverse=True):
        template = template[:start] + replacement + template[end:]
    return template


def replace_piece(template: str, index: int, piece: Piece) -> str:
    """*template* with piece *index* changed to *piece*; a section keeps its text.

    An if that gains "other text for when it is not" gets an ``${else}`` just
    before its end; one that loses it loses only the ``${else}``, never the
    words after it.
    """
    item = locate(template)[index]
    edits = [(item.start, item.end, opening(piece))]
    if item.section and piece.kind == "if":
        if piece.otherwise and item.else_at is None:
            at = item.end_at[0] if item.end_at else len(template)
            edits.append((at, at, middle(piece)))
        elif not piece.otherwise and item.else_at is not None:
            edits.append((item.else_at[0], item.else_at[1], ""))
    return _apply(template, edits)


def remove_piece(template: str, index: int) -> str:
    """*template* without piece *index*. A section's text stays; only its marks go."""
    item = locate(template)[index]
    edits = [(item.start, item.end, "")]
    for span in (item.else_at, item.end_at):
        if span is not None:
            edits.append((span[0], span[1], ""))
    return _apply(template, edits)


def move_piece(template: str, index: int, step: int) -> tuple[str, int] | None:
    """Swap piece *index* with the piece before (*step* -1) or after (+1) it.

    Only pieces inside the same section swap, each with everything inside it;
    the text between them stays where it is. ``None`` when there is nothing
    to swap with. Returns the new template and the moved piece's new index.
    """
    located = locate(template)
    item = located[index]
    siblings = [i for i, other in enumerate(located) if other.parent == item.parent]
    at = siblings.index(index) + step
    if not 0 <= at < len(siblings):
        return None
    other = located[siblings[at]]
    first, second = (item, other) if step > 0 else (other, item)
    moved = (
        template[: first.start]
        + template[second.start : second.stop]
        + template[first.stop : second.start]
        + template[first.start : first.stop]
        + template[second.stop :]
    )
    new_start = (
        first.start
        if step < 0
        else first.start + (second.stop - second.start) + (second.start - first.stop)
    )
    for number, found in enumerate(locate(moved)):
        if found.start == new_start:
            return moved, number
    return moved, index  # pragma: no cover - the moved piece always starts there


# -- the preview --------------------------------------------------------------


def _sample(spec: FieldSpec, today: datetime.date) -> str:
    if spec.kind == "date":
        return initial_value(spec, today)
    if spec.kind == "choices":
        return PICK_SEPARATOR.join(spec.choices[:2])
    if spec.kind == "optional" or spec.is_choice:
        return spec.default
    if spec.default:
        return spec.default
    if spec.kind == "number":
        return NUMBER_SAMPLE
    return f"({spec.label} {spec.row})" if spec.row else f"({spec.label})"


def sample_answers(template: str, today: datetime.date | None = None) -> dict[str, str]:
    """Answers for a preview: starting answers, else a stand-in for each kind.

    A question with a starting answer uses it; otherwise a line or lines show
    the question's name in brackets, a number is 2, a choice its first option,
    several choices the first two, and a date its real starting date. Every
    repeated block shows at least two rows, so the preview shows it repeating.
    """
    day = today or datetime.date.today()
    answers: dict[str, str] = {}
    for _round in range(4):
        specs = form_specs(template, answers)
        repeats = [s for s in specs if s.kind == "repeat" and s.key not in answers]
        for spec in repeats:
            rows = int(spec.default) if spec.default.isdigit() else 1
            answers[spec.key] = str(max(rows, PREVIEW_ROWS))
        if not repeats:
            break
    for spec in form_specs(template, answers):
        answers.setdefault(spec.key, _sample(spec, day))
    return answers


def finished_text(filled: str, now: datetime.datetime | None = None) -> str:
    """A filled template as it would arrive, keys and other stand-ins said in words."""
    moment = now or datetime.datetime.now()
    text = review_text(filled, now=moment, clipboard=CLIPBOARD_SAMPLE)
    text = text.replace("${day}", str(moment.day)).replace("${month}", moment.strftime("%B"))
    text = text.replace("${year}", str(moment.year)).replace("${username}", "(your user name)")
    text = text.replace("${selection}", "(the selected text)")
    text = NEST_TOKEN.sub(
        lambda m: (
            f"(the {'abbreviation' if m.group(1) == 'abbr' else 'snippet'} {m.group(2).strip()})"
        ),
        text,
    )
    return re.sub(r"\$\{capture:\s*(\d+)\s*\}", r"(pattern part \1)", text)


def preview(
    template: str,
    *,
    lookup: Lookup | None = None,
    now: datetime.datetime | None = None,
    answers: Mapping[str, str] | None = None,
) -> str:
    """What *template* would type, with sample answers unless *answers* are given."""
    moment = now or datetime.datetime.now()
    composed, _problem = compose(template, lookup)
    given = sample_answers(composed, moment.date()) if answers is None else dict(answers)
    return finished_text(render(composed, given, today=moment.date()), moment)


def template_summary(template: str, lookup: Lookup | None = None) -> str:
    """The one-line description Quick Insert gives: "3 lines, 2 fields: Name, Date"."""
    composed, _problem = compose(template, lookup)
    return summary(composed)


def _owner(sentence: str, located: list[Located]) -> int:
    for number, item in enumerate(located):
        if item.text in sentence:
            return number
    for number, item in enumerate(located):
        piece = item.piece
        if (item.section and f"the section {piece.label} " in sentence) or (
            piece.kind == "nested" and sentence.endswith(f" called {piece.value}")
        ):
            return number
        if piece.kind == "question" and f"the date field {piece.label}:" in sentence:
            return number
    return -1


def problems(template: str, lookup: Lookup | None = None) -> list[str]:
    """Everything wrong with *template*, each a sentence beginning with its piece."""
    located = locate(template)
    shown = layout(template)
    words_for = {raw: words for words, raw in shown.markers.items() if raw not in ("${end}",)}
    out: list[str] = []
    for sentence in template_problems(template, lookup=lookup):
        number = _owner(sentence, located)
        said = sentence
        for raw in sorted(words_for, key=len, reverse=True):
            said = said.replace(raw, words_for[raw])
        said = said[:1].upper() + said[1:]
        if number >= 0:
            words = marker(located[number].piece)
            if words not in said:
                said = f"{words}: {said}"
        out.append(said if said.endswith(".") else said + ".")
    return out


@dataclass(frozen=True, slots=True)
class Finish:
    """What the Finish step shows."""

    summary: str
    #: The text it would type with sample answers, keys said in words.
    typed: str
    #: The template read aloud, each piece named (:func:`.review.spoken_template`).
    reading: str
    code: str
    problems: tuple[str, ...]


def finish(
    template: str, *, lookup: Lookup | None = None, now: datetime.datetime | None = None
) -> Finish:
    """Everything the Finish step shows for *template*."""
    return Finish(
        template_summary(template, lookup),
        preview(template, lookup=lookup, now=now),
        spoken_template(template),
        template,
        tuple(problems(template, lookup)),
    )


__all__ = [
    "CLIPBOARD_SAMPLE",
    "KIND_CHOICES",
    "TITLES",
    "Ask",
    "Finish",
    "KindChoice",
    "Layout",
    "Located",
    "Piece",
    "Question",
    "StepForm",
    "check_answers",
    "describe",
    "finish",
    "finished_text",
    "insert_piece",
    "kind_example",
    "layout",
    "locate",
    "marker",
    "move_piece",
    "piece_from_answers",
    "piece_from_token",
    "piece_rows",
    "preview",
    "problems",
    "questions_in",
    "remove_piece",
    "replace_piece",
    "sample_answers",
    "starting_answers",
    "step_form",
    "step_kind",
    "template_summary",
    "to_template",
]
