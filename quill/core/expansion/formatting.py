"""Formatted expansions: bold, italic, underline, links and lists (parity 4.8).

Written in words, like the rest of the template language::

    ${bold}Please note:${end} the office is closed on Friday.
    Read the ${link:https://example.org/policy}refund policy${end}.
    ${list}
    Bring your ID
    Arrive ten minutes early
    ${end}
    ${numbered list}
    Open the app
    Choose Settings
    ${end}

Formatted text cannot be typed, so a surface that can carry it pastes it
(:func:`to_html` for the clipboard's HTML format, alongside the plain text);
everywhere else gets :func:`plain_text_fallback`, which keeps every word and
says each link's address after its words. That fallback is also what
:func:`quill.core.abbreviations.resolve_expansion` uses, so an entry with
formatting still types sensibly in a plain text box, QUILL's editor or QUILL
Lite.

The model is :class:`FormattedText`: blocks (a paragraph, a bullet, a numbered
item), each a list of :class:`Run` s carrying their own styles. Pure and
wx-free.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

#: Opening marks, folded, to the style or block they start. Each is closed by
#: ``${end}``.
INLINE_MARKS: dict[str, str] = {"bold": "bold", "italic": "italic", "underline": "underline"}
BLOCK_MARKS: dict[str, str] = {
    "list": "bullet",
    "bullet list": "bullet",
    "numbered list": "number",
}

_TOKEN = re.compile(r"\$\{([^{}]*)\}")


def _mark(content: str) -> tuple[str, str] | None:
    """``(kind, argument)`` for a formatting mark, else None."""
    keyword, _colon, argument = content.partition(":")
    folded = " ".join(keyword.split()).casefold()
    if folded in INLINE_MARKS and not argument:
        return INLINE_MARKS[folded], ""
    if folded == "link" and argument.strip():
        return "link", argument.strip()
    if folded in BLOCK_MARKS and not argument:
        return BLOCK_MARKS[folded], ""
    if folded == "end" and not argument:
        return "end", ""
    return None


def has_formatting(text: str) -> bool:
    """Whether *text* carries any formatting mark."""
    for match in _TOKEN.finditer(text):
        found = _mark(match.group(1))
        if found is not None and found[0] != "end":
            return True
    return False


@dataclass(frozen=True, slots=True)
class Run:
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False
    link: str = ""


@dataclass(slots=True)
class Block:
    #: ``paragraph``, ``bullet`` or ``number``.
    kind: str
    runs: list[Run] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(run.text for run in self.runs)


@dataclass(slots=True)
class FormattedText:
    blocks: list[Block] = field(default_factory=list)

    def plain_text(self) -> str:
        return _blocks_to_plain(self.blocks)

    def html(self) -> str:
        return _blocks_to_html(self.blocks)


def parse_formatted(text: str) -> FormattedText:
    """Read *text*'s formatting marks into a :class:`FormattedText`.

    Tolerant like the rest of the language: an unclosed mark runs to the end,
    and a stray ``${end}`` is kept as text.
    """
    blocks: list[Block] = [Block("paragraph")]
    styles: list[tuple[str, str]] = []
    list_kind = ""
    position = 0

    def emit(chunk: str) -> None:
        nonlocal blocks
        if not chunk:
            return
        lines = chunk.split("\n")
        for index, line in enumerate(lines):
            if index:
                blocks.append(Block(list_kind or "paragraph"))
            if line:
                if list_kind and not blocks[-1].runs and not line.strip():
                    continue
                blocks[-1].runs.append(_run(line, styles))

    for match in _TOKEN.finditer(text):
        found = _mark(match.group(1))
        if found is None:
            continue
        emit(text[position : match.start()])
        position = match.end()
        kind, argument = found
        if kind in ("bullet", "number"):
            list_kind = kind
            styles.append((kind, ""))
            if blocks[-1].runs:
                blocks.append(Block(kind))
            else:
                blocks[-1].kind = kind
            # The new line straight after the mark belongs to the mark.
            if text.startswith("\n", position):
                position += 1
        elif kind == "end":
            if not styles:
                emit(match.group(0))
                continue
            closed, _arg = styles.pop()
            if closed in ("bullet", "number"):
                list_kind = next((k for k, _a in reversed(styles) if k in ("bullet", "number")), "")
                if not blocks[-1].runs:
                    blocks.pop()
                blocks.append(Block(list_kind or "paragraph"))
                if text.startswith("\n", position):
                    position += 1
        else:
            styles.append((kind, argument))
    emit(text[position:])
    kept = [block for block in blocks if block.runs or block.kind == "paragraph"]
    while kept and not kept[-1].runs:
        kept.pop()
    return FormattedText(kept)


def _run(text: str, styles: list[tuple[str, str]]) -> Run:
    link = next((arg for kind, arg in reversed(styles) if kind == "link"), "")
    names = {kind for kind, _arg in styles}
    return Run(
        text=text,
        bold="bold" in names,
        italic="italic" in names,
        underline="underline" in names,
        link=link,
    )


def _plain_run(run: Run) -> str:
    if run.link and run.text.strip() and run.text.strip() != run.link:
        return f"{run.text} ({run.link})"
    if run.link and not run.text.strip():
        return run.link
    return run.text


def _blocks_to_plain(blocks: list[Block]) -> str:
    lines: list[str] = []
    number = 0
    for block in blocks:
        body = "".join(_plain_run(run) for run in block.runs)
        if block.kind == "bullet":
            number = 0
            lines.append("- " + body)
        elif block.kind == "number":
            number += 1
            lines.append(f"{number}. " + body)
        else:
            number = 0
            lines.append(body)
    return "\n".join(lines)


def _html_run(run: Run) -> str:
    out = html.escape(run.text)
    if run.bold:
        out = f"<strong>{out}</strong>"
    if run.italic:
        out = f"<em>{out}</em>"
    if run.underline:
        out = f"<u>{out}</u>"
    # Only web and mail addresses become links; anything else (a script
    # address, a file) is pasted as the words, never as something to click.
    if run.link and run.link.strip().lower().startswith(("http://", "https://", "mailto:")):
        out = f'<a href="{html.escape(run.link, quote=True)}">{out or html.escape(run.link)}</a>'
    return out


def _blocks_to_html(blocks: list[Block]) -> str:
    out: list[str] = []
    open_list = ""
    for block in blocks:
        body = "".join(_html_run(run) for run in block.runs)
        tag = {"bullet": "ul", "number": "ol"}.get(block.kind, "")
        if tag != open_list:
            if open_list:
                out.append(f"</{open_list}>")
            if tag:
                out.append(f"<{tag}>")
            open_list = tag
        out.append(f"<li>{body}</li>" if tag else f"<p>{body}</p>")
    if open_list:
        out.append(f"</{open_list}>")
    return "".join(out)


def plain_text_fallback(text: str) -> str:
    """*text* with its formatting marks turned into plain words.

    A text with no marks comes back unchanged, so this is safe to run on every
    expansion. Other ``${...}`` variables pass through untouched.
    """
    if not has_formatting(text):
        return text
    return parse_formatted(text).plain_text()


def to_html(text: str) -> str:
    """An HTML fragment for the clipboard, for a surface that pastes."""
    return parse_formatted(text).html()
