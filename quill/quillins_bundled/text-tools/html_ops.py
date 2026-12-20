"""HTML-to-Markdown converter vendored into the Text Tools Quillin.

Converts common structural and inline HTML to Markdown. Originally
``quill/core/html_to_markdown.py``; vendored here so the feature is
self-contained in the sandboxed worker and requires no host imports.

The converter targets the everyday "copied from a web page or word processor"
case: headings, paragraphs, bold/italic, inline code, code blocks, links,
ordered/unordered lists (with nesting), block quotes, and horizontal rules.
Unknown tags are dropped and their text content is kept.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

__all__ = ["extract_cf_html_fragment", "html_to_markdown"]


class _ListContext:
    __slots__ = ("kind", "index")

    def __init__(self, kind: str, index: int = 0) -> None:
        self.kind = kind
        self.index = index


_BLOCK_TAGS = {
    "p",
    "div",
    "section",
    "article",
    "header",
    "footer",
    "ul",
    "ol",
    "li",
    "blockquote",
    "pre",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "table",
    "tr",
    "hr",
}


def extract_cf_html_fragment(payload: str) -> str:
    """Return the HTML fragment from a Windows CF_HTML clipboard payload.

    Strips the ``<!--StartFragment-->`` / ``<!--EndFragment-->`` comment markers
    or falls back to the byte-offset header. Plain HTML passes straight through.
    """
    start_marker = "<!--StartFragment-->"
    end_marker = "<!--EndFragment-->"
    start = payload.find(start_marker)
    end = payload.find(end_marker)
    if start != -1 and end != -1 and end > start:
        return payload[start + len(start_marker) : end].strip()
    match_start = re.search(r"StartFragment:(\d+)", payload)
    match_end = re.search(r"EndFragment:(\d+)", payload)
    if match_start and match_end:
        try:
            begin = int(match_start.group(1))
            finish = int(match_end.group(1))
            if 0 <= begin < finish <= len(payload):
                return payload[begin:finish].strip()
        except ValueError:
            pass
    return payload


class _MarkdownWriter(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._list_stack: list[_ListContext] = []
        self._pre_depth = 0
        self._quotes: list[int] = []
        self._link_href: str | None = None
        self._link_text: list[str] = []
        self._skip_depth = 0

    def _emit(self, text: str) -> None:
        if self._link_href is not None:
            self._link_text.append(text)
        else:
            self._parts.append(text)

    def _newline_block(self) -> None:
        if self._parts and not self._parts[-1].endswith("\n\n"):
            if self._parts[-1].endswith("\n"):
                self._parts.append("\n")
            else:
                self._parts.append("\n\n")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in {"strong", "b"}:
            self._emit("**")
        elif tag in {"em", "i"}:
            self._emit("*")
        elif tag == "code" and self._pre_depth == 0:
            self._emit("`")
        elif tag == "pre":
            self._pre_depth += 1
            self._newline_block()
            self._parts.append("```\n")
        elif tag == "br":
            self._emit("\n")
        elif tag == "hr":
            self._newline_block()
            self._parts.append("---")
            self._newline_block()
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._newline_block()
            self._parts.append("#" * int(tag[1]) + " ")
        elif tag in {"ul", "ol"}:
            self._list_stack.append(_ListContext(kind=tag))
            self._newline_block()
        elif tag == "li":
            self._write_list_marker()
        elif tag == "blockquote":
            self._newline_block()
            self._quotes.append(len(self._parts))
        elif tag == "a":
            href = next((value for name, value in attrs if name == "href"), None)
            self._link_href = href or ""
            self._link_text = []
        elif tag in _BLOCK_TAGS:
            self._newline_block()

    def _write_list_marker(self) -> None:
        if not self._list_stack:
            self._parts.append("- ")
            return
        depth = len(self._list_stack) - 1
        context = self._list_stack[-1]
        indent = "  " * depth
        if self._parts and not self._parts[-1].endswith("\n"):
            self._parts.append("\n")
        if context.kind == "ol":
            context.index += 1
            self._parts.append(f"{indent}{context.index}. ")
        else:
            self._parts.append(f"{indent}- ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag in {"strong", "b"}:
            self._emit("**")
        elif tag in {"em", "i"}:
            self._emit("*")
        elif tag == "code" and self._pre_depth == 0:
            self._emit("`")
        elif tag == "pre":
            if not self._pre_depth:
                return
            self._pre_depth -= 1
            if not self._parts[-1].endswith("\n"):
                self._parts.append("\n")
            self._parts.append("```")
            self._newline_block()
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._newline_block()
        elif tag in {"ul", "ol"}:
            if self._list_stack:
                self._list_stack.pop()
            self._newline_block()
        elif tag == "li":
            if self._parts and not self._parts[-1].endswith("\n"):
                self._parts.append("\n")
        elif tag == "blockquote":
            self._finish_quote()
        elif tag == "a":
            text = "".join(self._link_text).strip()
            href = self._link_href or ""
            self._link_href = None
            self._link_text = []
            if href and text:
                self._parts.append(f"[{text}]({href})")
            elif text:
                self._parts.append(text)
        elif tag in {"p", "div", "section", "article", "tr"}:
            self._newline_block()

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._pre_depth:
            self._emit(data)
            return
        collapsed = re.sub(r"\s+", " ", data)
        if collapsed:
            self._emit(collapsed)

    def _finish_quote(self) -> None:
        if not self._quotes:
            return
        start = self._quotes.pop()
        quoted = "".join(self._parts[start:]).strip("\n")
        self._parts[start:] = [
            "\n".join("> " + line if line else ">" for line in quoted.splitlines())
        ]
        self._newline_block()

    def result(self) -> str:
        while self._quotes:
            self._finish_quote()
        text = "".join(self._parts)
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip() + "\n"


def html_to_markdown(html: str) -> str:
    """Convert an HTML fragment to Markdown.

    Handles headings, paragraphs, line breaks, bold/italic, inline code, code
    blocks, links, ordered/unordered lists (with nesting), block quotes, and
    horizontal rules. Unknown tags are dropped and their text is kept.
    Returns a trailing newline; empty/whitespace-only input yields ``""``.
    """
    fragment = extract_cf_html_fragment(html)
    if not fragment.strip():
        return ""
    writer = _MarkdownWriter()
    writer.feed(fragment)
    writer.close()
    rendered = writer.result()
    return rendered if rendered.strip() else ""
