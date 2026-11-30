"""Convert an episode's HTML show notes/description into an accessible,
lightweight plain-text form -- real line breaks at paragraph boundaries (so a
screen reader's line-by-line navigation moves by line, not by wrapping a
single giant line word by word), and links rendered as ``text (url)`` rather
than being silently dropped. Also a minimal HTML sanitizer for the "rich"
view, which strips ``<img>`` tags so viewing show notes can never trigger a
silent, unaudited image fetch (QUILL's house rule: every network egress site
is reviewed; an HTML renderer quietly loading remote images would not be).

wx-free, strict-typed, pure (no I/O, no network).
"""

from __future__ import annotations

import re
from html import escape as html_escape
from html.parser import HTMLParser

from quill.core.display_text import clean_display_text, unwrap_escaped_html

#: Tags whose *end* implies a paragraph break in the plain-text conversion.
_BLOCK_END_TAGS = frozenset({"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"})
#: Tags that are themselves a line break (no matching end-tag content).
_BREAK_TAGS = frozenset({"br", "hr"})


class _PlainTextParser(HTMLParser):
    """Collects visible text, converting links to ``text (url)`` and block
    boundaries to real newlines."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._link_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BREAK_TAGS:
            self._parts.append("\n")
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            self._link_stack.append(href.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link_stack:
            href = self._link_stack.pop()
            if href:
                self._parts.append(f" ({href})")
        elif tag in _BLOCK_END_TAGS:
            # A blank line, not just a line break: paragraphs that touch read
            # as one wall to a screen reader's line navigation, and the blank
            # line is what makes "next paragraph" a real place to land.
            self._parts.append("\n\n")

    def handle_data(self, data: str) -> None:
        # The parser took one layer of encoding off; a double-encoded feed
        # (``&amp;#8217;``) still has another (display_text).
        self._parts.append(clean_display_text(data))

    def text(self) -> str:
        return "".join(self._parts)


def html_to_plain_text(html: str) -> str:
    """Convert *html* to plain text with real paragraph line breaks and
    ``link text (url)`` in place of ``<a>`` tags. Tolerant of malformed HTML
    (:class:`html.parser.HTMLParser` never raises on bad markup); returns the
    input with its entities decoded if it contains no tags at all
    (already-plain text). HTML published as escaped text (``&lt;p&gt;``) is
    read as the HTML it is."""
    html = unwrap_escaped_html(html)
    if "<" not in html:
        # Plain text still carries entities: ``Don&#8217;t`` must read as a
        # word, not as a code (QUILLVille list, 2026-10-11).
        return clean_display_text(html).strip()
    parser = _PlainTextParser()
    parser.feed(html)
    parser.close()
    text = parser.text()
    # One blank line between paragraphs, never more: block ends contribute
    # "\n\n" apiece, so an empty <p></p> or nested blocks would otherwise
    # stack into runs of blank filler lines.
    lines = [line.strip() for line in text.splitlines()]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return text.strip()


#: The only tags a saved or rendered show-notes page keeps. Everything else is
#: dropped (its text stays); the ones in _DROP_WITH_CONTENT lose their content too.
_SAFE_TAGS = frozenset(
    {"p", "a", "ul", "ol", "li", "em", "i", "strong", "b", "blockquote", "br", "code", "pre"}
    | {"h1", "h2", "h3", "h4", "h5", "h6"}
)
_DROP_WITH_CONTENT = frozenset({"script", "style", "iframe", "object", "embed", "svg", "template"})
_SAFE_SCHEMES = ("http://", "https://", "mailto:")


class _SafeHtmlParser(HTMLParser):
    """Rebuilds show-notes HTML from an allowlist (#2774).

    A feed's description is untrusted: a saved copy opened in a browser must not
    run its script or fetch its remote resources.  Attributes are dropped except
    an ``http``/``https``/``mailto`` ``href`` on links.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _DROP_WITH_CONTENT:
            self._skip_depth += 1
        elif self._skip_depth == 0 and tag in _SAFE_TAGS:
            href = ""
            if tag == "a":
                candidate = (dict(attrs).get("href") or "").strip()
                if candidate.lower().startswith(_SAFE_SCHEMES):
                    href = f' href="{html_escape(candidate, quote=True)}"'
            self._out.append(f"<{tag}{href}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "br":
            self._out.append("<br>")

    def handle_endtag(self, tag: str) -> None:
        if tag in _DROP_WITH_CONTENT:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif self._skip_depth == 0 and tag in _SAFE_TAGS and tag != "br":
            self._out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._out.append(html_escape(data, quote=False))

    def result(self) -> str:
        return "".join(self._out)


def strip_html_images(html: str) -> str:
    """Show-notes HTML reduced to a safe subset (pure string operation).

    The name is historical: it began as ``<img>`` removal.  A renderer that
    fetches ``<img src>``, ``<iframe>``, stylesheets or poster images would be a
    silent, unreviewed network egress site, and ``<script>`` in a saved file
    would run with the page's own access, so every tag outside the allowlist is
    dropped along with every attribute but a safe link target.
    """
    parser = _SafeHtmlParser()
    parser.feed(html)
    parser.close()
    return parser.result()
