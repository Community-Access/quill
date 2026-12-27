"""The family's Markdown-to-plain-text converter for plain-text boxes.

Release notes, update notes and family news are written in Markdown, and every
place the family shows them -- QuillVille's Release notes and Update notes
boxes, each app's Check for Updates dialog, a ``wx.MessageDialog`` body -- is a
plain ``TextCtrl`` or message box. A screen reader reads what is in the box, so
``## What's new`` is heard as "number sign number sign what's new" and
``**bold**`` as "star star bold star star". :func:`strip_md_to_plain` is the one
converter for all of them, and the published catalogue and feeds are run
through it before they are signed (``docs/release/RELEASE.md``,
"Published notes are plain text"). :func:`markdown_markers` is its other half:
what the publishing gate (``quill/tools/plain_notes_audit.py``) refuses.

What the converter does:

* a heading, ATX (``#``) or setext (underlined with ``===`` or ``---``),
  becomes its own line with a blank line around it;
* ``**bold**``, ``*italic*``, ``~~struck~~`` and ```code``` lose their markers;
* a list item becomes ``- item`` (an ordered one keeps its number), each nested
  level indented two more spaces;
* a link becomes ``text (url)``, or just the text when the text is the URL;
* an image becomes its alt text, or is dropped when it has none;
* HTML tags are stripped and entities unescaped;
* line endings become ``\\n`` and a run of blank lines collapses to one;
* the wrapped lines of a paragraph or a list item are joined into one line,
  because the box wraps them itself and a hard break mid-sentence reads badly.
  A Markdown hard break (two trailing spaces, or a trailing backslash) is kept.

It is idempotent: plain text it produced comes back unchanged.

Distinct from :func:`quill.core.speech_text.strip_markdown_for_speech`, which is
shaped for a *listener* (an announcement: no URLs, code blocks collapsed), and
from :func:`quill.io.export.markdown_to_plain_text`, which exports a whole
document and keeps its line structure. Pure, no ``wx``, safe in unit tests.

The About-Quill dialog rewrite (#260) deliberately does *not* flatten its
navigable document pages; this is for notes, which are read top to bottom.
"""

from __future__ import annotations

import html
import re

__all__ = ["markdown_markers", "plain_notes", "strip_md_to_plain"]

# -- blocks -------------------------------------------------------------------- #

_FENCE = re.compile(r"^\s{0,3}(```|~~~)")
_ATX = re.compile(r"^\s{0,3}#{1,6}(?:\s+(?P<text>.*?))?(?:\s+#+)?\s*$")
_SETEXT = re.compile(r"^\s{0,3}(?:=+|-+)\s*$")
_RULE = re.compile(r"^\s{0,3}(?:(?:\*\s*){3,}|(?:-\s*){3,}|(?:_\s*){3,})$")
_QUOTE = re.compile(r"^\s{0,3}(?:>\s?)+")
_ITEM = re.compile(r"^(?P<indent>\s*)(?P<marker>[-*+]|\d{1,9}[.)])(?:\s+(?P<text>.*)|$)")
_TABLE_DIVIDER = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
_HARD_BREAK = re.compile(r"(?: {2,}|\\)$")

# -- inline -------------------------------------------------------------------- #

#: The HTML a release body actually carries. Only these are tags: "<Enter>" or
#: "<file name>" in prose is text, and stays.
_HTML_NAMES = (
    "a|abbr|b|blockquote|br|code|dd|del|details|div|dl|dt|em|h[1-6]|hr|i|img|ins|kbd"
    "|li|mark|ol|p|picture|pre|s|samp|small|source|span|strike|strong|sub|summary|sup"
    "|table|tbody|td|tfoot|th|thead|tr|u|ul|var|video"
)
_HTML_TAG = re.compile(rf"</?(?:{_HTML_NAMES})\b[^<>]*>", re.IGNORECASE)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_HTML_BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)
_HTML_BLOCK_END = re.compile(r"</(?:p|div|li|h[1-6]|tr|ul|ol|table|blockquote)>", re.IGNORECASE)
_HTML_IMG = re.compile(r"<img\b[^<>]*>", re.IGNORECASE)
_HTML_ALT = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_HTML_LINK = re.compile(
    r"""<a\b[^<>]*?\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')[^<>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)

_IMAGE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<url>[^)\s]*)(?:\s+\"[^\"]*\")?\)")
_REF_IMAGE = re.compile(r"!\[(?P<alt>[^\]]*)\]\[[^\]]*\]")
_LINK = re.compile(r"\[(?P<text>(?:[^\[\]]|\[[^\[\]]*\])+)\]\((?P<url>[^)\s]*)(?:\s+\"[^\"]*\")?\)")
_REF_LINK = re.compile(r"\[(?P<text>[^\]]+)\]\[[^\]]*\]")
_REF_DEFINITION = re.compile(r"^\s{0,3}\[[^\]]+\]:\s+\S+.*$")
_AUTOLINK = re.compile(r"<((?:https?|mailto):[^<>\s]+)>")
_CODE = re.compile(r"(?<!`)(`+)(?!`)(?P<code>.+?)(?<!`)\1(?!`)")
#: ``__bold__`` is not handled: the family's notes never use it, and the same
#: shape is ``__init__`` in a code name.
_STRONG = re.compile(r"\*\*(?=\S)(?P<text>.+?)(?<=\S)\*\*")
_EMPHASIS_STAR = re.compile(r"(?<![\w*])\*(?=\S)(?P<text>[^*\n]+?)(?<=\S)\*(?![\w*])")
_EMPHASIS_UNDER = re.compile(r"(?<![\w_])_(?=\S)(?P<text>[^_\n]+?)(?<=\S)_(?![\w_])")
_STRIKE = re.compile(r"~~(?=\S)(?P<text>.+?)(?<=\S)~~")
#: Only the escapes notes use; ``C:\Users\...`` and ``\\server`` are paths.
_ESCAPE = re.compile(r"\\([`*_\[\]#|~])")
#: An unclosed ``**`` touching a word (a note cut short mid-bold), or a lone
#: backtick. A ``**`` standing alone, as in "Ctrl+B wraps ``**``", is text.
_STRAY = re.compile(r"\*\*(?=\w)|(?<=[\w.,;:!?)])\*\*(?!\w)|`")
#: A link inside a code span stays literal, but must not read as a link later.
_CODE_LINK = re.compile(r"\]\(")
_SPACES = re.compile(r"[ \t]{2,}")
_STASH = re.compile("\x00(\\d+)\x00")


def _same_target(text: str, url: str) -> bool:
    def bare(value: str) -> str:
        value = value.strip().lower().removeprefix("mailto:")
        value = re.sub(r"^https?://", "", value)
        return value.removeprefix("www.").rstrip("/")

    return bare(text) == bare(url)


def _link(text: str, url: str) -> str:
    text = text.strip()
    if not url or url.startswith("#") or _same_target(text, url):
        return text
    return f"{text} ({url})"


def _html_to_markdownish(text: str) -> str:
    """HTML the converter understands, then no HTML at all."""
    text = _HTML_COMMENT.sub("", text)
    text = _HTML_LINK.sub(lambda m: f"[{m.group(3)}]({m.group(1) or m.group(2) or ''})", text)

    def image(match: re.Match[str]) -> str:
        alt = _HTML_ALT.search(match.group(0))
        return (alt.group(1) or alt.group(2) or "") if alt else ""

    text = _HTML_IMG.sub(image, text)
    text = _HTML_BREAK.sub("  \n", text)
    text = _HTML_BLOCK_END.sub("\n\n", text)
    return _HTML_TAG.sub("", text)


def _inline(text: str) -> str:
    """One block's text with every inline marker gone."""
    stash: list[str] = []

    def keep(value: str) -> str:
        stash.append(value)
        return f"\x00{len(stash) - 1}\x00"

    text = _CODE.sub(lambda m: keep(_CODE_LINK.sub("] (", m.group("code").strip())), text)
    text = _ESCAPE.sub(lambda m: keep(m.group(1)), text)
    text = _IMAGE.sub(lambda m: m.group("alt").strip(), text)
    text = _REF_IMAGE.sub(lambda m: m.group("alt").strip(), text)
    text = _LINK.sub(lambda m: keep(_link(_inline(m.group("text")), m.group("url"))), text)
    text = _REF_LINK.sub(lambda m: m.group("text"), text)
    text = _AUTOLINK.sub(lambda m: keep(m.group(1).removeprefix("mailto:")), text)
    for _ in range(3):  # nested emphasis: ***both***, **bold *and italic***
        text = _STRONG.sub(lambda m: m.group("text"), text)
        text = _STRIKE.sub(lambda m: m.group("text"), text)
        text = _EMPHASIS_STAR.sub(lambda m: m.group("text"), text)
        text = _EMPHASIS_UNDER.sub(lambda m: m.group("text"), text)
    text = _STRAY.sub("", text)  # an unclosed marker, as when a note was cut short
    text = html.unescape(text)
    text = _SPACES.sub(" ", text).strip()
    while _STASH.search(text):
        text = _STASH.sub(lambda m: stash[int(m.group(1))], text)
    return text


# -- the converter ------------------------------------------------------------- #


def _table_row(line: str) -> str:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return ", ".join(cell for cell in cells if cell)


def strip_md_to_plain(text: str) -> str:
    """*text* (Markdown, perhaps with some HTML) as plain text for a text box.

    See the module docstring for every rule. Never raises; ``""`` gives ``""``.
    """
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("﻿", "")
    text = _html_to_markdownish(text)

    # Each block: (kind, prefix, lines, blank_before). kind is "p", "h", "li"
    # (a table row is one too) or "code"; prefix is a list item's "  - " or "1. ".
    blocks: list[tuple[str, str, list[str], bool]] = []
    open_block: list[str] | None = None  # the lines of the block still being read
    open_kind = ""
    item_indents: list[int] = []  # the source indent of each open list level
    blank = False
    in_fence = False

    def start(kind: str, prefix: str, first: str) -> list[str]:
        lines = [first]
        blocks.append((kind, prefix, lines, blank))
        return lines

    for raw in text.split("\n"):
        if _FENCE.match(raw):
            in_fence = not in_fence
            if in_fence:
                open_block, open_kind = start("code", "", ""), "code"
                open_block.clear()
            else:
                open_block, open_kind, blank = None, "", True
            continue
        if in_fence:
            assert open_block is not None
            open_block.append(raw.rstrip())
            continue
        line = _QUOTE.sub("", raw)
        if not line.strip():
            blank = True
            if open_kind == "p":
                open_block, open_kind = None, ""
            continue
        if _REF_DEFINITION.match(line) or _TABLE_DIVIDER.match(line) and "|" in line:
            continue
        stripped = line.strip()
        # A setext underline turns the paragraph above it into a heading.
        if _SETEXT.match(line) and open_kind == "p" and not blank and open_block:
            kind, prefix, lines, before = blocks[-1]
            blocks[-1] = ("h", "", lines, before)
            open_block, open_kind, blank = None, "", False
            continue
        if _RULE.match(line):
            open_block, open_kind, blank, item_indents = None, "", True, []
            continue
        heading = _ATX.match(line)
        if heading and len(line) - len(line.lstrip()) <= 3:
            start("h", "", heading.group("text") or "")
            open_block, open_kind, blank, item_indents = None, "", False, []
            continue
        item = _ITEM.match(line)
        if item and (item.group("text") or "").strip():
            indent = len(item.group("indent").expandtabs(4))
            while item_indents and indent < item_indents[-1]:
                item_indents.pop()
            if not item_indents or indent > item_indents[-1]:
                item_indents.append(indent)
            depth = len(item_indents) - 1
            marker = item.group("marker")
            bullet = f"{marker[:-1]}." if marker[0].isdigit() else "-"
            open_block = start("li", f"{'  ' * depth}{bullet} ", item.group("text") or "")
            open_kind, blank = "li", False
            continue
        indent = len(line) - len(line.lstrip())
        if open_kind == "li" and open_block is not None and (not blank or indent >= 2):
            # A wrapped line of a list item, or a paragraph indented under it.
            open_block.append(line.lstrip())
            blank = False
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            # A table row reads as one line of its cells: "- Download, Take this if".
            start("li", "- ", _table_row(stripped))
            open_block, open_kind, blank = None, "", False
            continue
        if indent >= 4 and open_kind != "p":
            # An indented code block: kept line for line, as a fenced one is.
            if open_kind != "code" or open_block is None:
                open_block, open_kind = start("code", "", line[4:].rstrip()), "code"
            else:
                open_block.append(line[4:].rstrip())
            blank = False
            continue
        if open_kind == "p" and open_block is not None:
            open_block.append(line)
        else:
            if indent < 2:
                item_indents = []
            open_block, open_kind = start("p", "", line), "p"
        blank = False

    out: list[str] = []
    previous = ""
    for kind, prefix, lines, before in blocks:
        if kind == "code":
            # Four spaces in, so the box shows it apart and a second pass keeps it.
            body = [f"    {line}" if line else "" for line in lines]
        else:
            joined: list[str] = []
            current: list[str] = []
            for line in lines:
                current.append(line.strip())
                if _HARD_BREAK.search(line):
                    current[-1] = current[-1].rstrip("\\").rstrip()
                    joined.append(" ".join(current))
                    current = []
            if current:
                joined.append(" ".join(current))
            body = [_inline(part) for part in joined]
            body = [part for part in body if part]
            if not body:
                continue
            if prefix:
                body = [prefix + body[0], *(" " * len(prefix) + part for part in body[1:])]
        # Consecutive list items sit together unless the source spaced them out;
        # every other pair of blocks has a blank line between them.
        together = kind == previous == "li"
        separate = before if together else True
        if out and separate:
            out.append("")
        out.extend(body)
        previous = kind

    kept: list[str] = []
    for line in out:
        line = line.rstrip()
        if not line and (not kept or not kept[-1]):
            continue
        kept.append(line)
    return "\n".join(kept).strip("\n")


def plain_notes(text: str) -> str:
    """*text* as the plain text a notes box shows; already-plain text is unchanged.

    What the publishers (the feed tooling, the QuillVille catalogue builder)
    and the windows call. Text in which :func:`markdown_markers` finds nothing
    is only stripped, so converting at every step -- the feed, the catalogue,
    the window -- never rejoins two lines an earlier pass kept apart.
    """
    text = (text or "").strip()
    if not markdown_markers(text) and "\n\n\n" not in text:
        return text
    return strip_md_to_plain(text)


# -- the gate's half ------------------------------------------------------------ #

_MARK_ATX = re.compile(r"^\s{0,3}#{1,6}\s", re.MULTILINE)
_MARK_SETEXT = re.compile(r"^\s{0,3}(?:={3,}|-{3,})\s*$", re.MULTILINE)
_MARK_BULLET = re.compile(r"^\s*[*+]\s+\S", re.MULTILINE)
#: Bold that would render, or an unclosed ``**`` touching a word; never a lone
#: ``**`` that is itself the subject ("Ctrl+B wraps **").
_MARK_STRONG = re.compile(
    r"\*\*(?=[^\s*])[^\n]*?(?<=[^\s*])\*\*|\*\*(?=\w)|(?<=[\w.,;:!?)])\*\*(?!\w)"
)
#: ``[text](url)`` or ``![alt](url)``; a ``](`` inside a code span became ``] (``.
_MARK_LINK = re.compile(r"\]\(")
_MARK_EMPHASIS = re.compile(r"(?<![\w*])\*(?=\S)[^*\n]+?(?<=\S)\*(?![\w*])")


def markdown_markers(text: str) -> list[str]:
    """What in *text* would be read aloud as markup in a plain-text box.

    ``[]`` means *text* is plain. Each entry names one kind of marker, once:
    ``#`` headings, setext underlines, ``**``, ``*emphasis*``, backticks,
    ``](`` links, ``*`` or ``+`` list markers, HTML tags, ``\\r`` and U+FFFD
    (the mark a wrongly decoded character leaves behind).
    """
    found: list[str] = []
    checks = (
        ("a carriage return (\\r)", "\r" in text),
        ("U+FFFD, a character decoded with the wrong encoding", "\ufffd" in text),
        ("a # heading", bool(_MARK_ATX.search(text))),
        ("a heading underline (=== or ---)", bool(_MARK_SETEXT.search(text))),
        ("** bold markers", bool(_MARK_STRONG.search(text))),
        ("* emphasis markers", bool(_MARK_EMPHASIS.search(text))),
        ("a ` code marker", "`" in text),
        ("a Markdown link or image ](", bool(_MARK_LINK.search(text))),
        ("a * or + list marker", bool(_MARK_BULLET.search(text))),
        ("an HTML tag", bool(_HTML_TAG.search(text))),
    )
    for name, hit in checks:
        if hit:
            found.append(name)
    return found
