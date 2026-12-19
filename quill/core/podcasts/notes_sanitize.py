"""Show notes HTML made safe to open in a browser (#4699 D113).

View in Browser writes a podcast's own show-notes HTML to a local page. That
HTML comes from a feed anybody can publish, so it is rebuilt from an
allowlist rather than cleaned with patterns: a pattern misses ``<img/onerror=``,
an unclosed ``<script>``, a ``javascript:`` link or a ``<meta http-equiv=
refresh>``, and an allowlist misses nothing it was not told to keep.

Kept: the readable structure (paragraphs, headings, lists, tables, emphasis,
quotes, code) with its text, links to ``http``, ``https`` and ``mailto``
addresses, and images by ``http``/``https`` address -- the podcast's own
pictures, which View in Browser exists to show. Dropped with their content:
scripts, styles, frames, objects, forms, media and anything else not listed.
Dropped, keeping their text: every other tag. No attribute survives that is
not listed for its tag, so no event handler, style or ``srcdoc`` does either.
The page itself also carries a Content-Security-Policy, so even a gap here
could not run a script or load anything but an image.

wx-free, strict-typed.
"""

from __future__ import annotations

from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

__all__ = ["BROWSER_PAGE_POLICY", "sanitize_notes_html"]

#: The policy line every View in Browser page carries: images by address and
#: the page's own inline style, nothing else -- no script, frame, font,
#: connection, form target or base URL.
BROWSER_PAGE_POLICY = (
    "default-src 'none'; img-src http: https:; style-src 'unsafe-inline'; "
    "base-uri 'none'; form-action 'none'"
)

_KEEP: frozenset[str] = frozenset({
    "a", "abbr", "b", "blockquote", "br", "caption", "cite", "code", "dd", "del",
    "div", "dl", "dt", "em", "figcaption", "figure", "h1", "h2", "h3", "h4", "h5",
    "h6", "hr", "i", "img", "ins", "li", "mark", "ol", "p", "pre", "q", "s",
    "small", "span", "strong", "sub", "sup", "table", "tbody", "td", "tfoot",
    "th", "thead", "tr", "u", "ul",
})  # fmt: skip

#: Elements whose content is never readable text, dropped whole.
_DROP_WITH_CONTENT: frozenset[str] = frozenset({
    "applet", "audio", "button", "canvas", "embed", "frame", "frameset", "head",
    "iframe", "math", "noembed", "noframes", "noscript", "object", "script",
    "select", "style", "svg", "template", "textarea", "title", "video",
})  # fmt: skip

_VOID: frozenset[str] = frozenset({"br", "hr", "img"})

_ATTRIBUTES: dict[str, frozenset[str]] = {
    "a": frozenset({"href", "title"}),
    "abbr": frozenset({"title"}),
    "img": frozenset({"src", "alt", "title", "width", "height"}),
    "ol": frozenset({"start"}),
    "td": frozenset({"colspan", "rowspan"}),
    "th": frozenset({"colspan", "rowspan", "scope"}),
}

_URL_ATTRIBUTES: dict[tuple[str, str], frozenset[str]] = {
    ("a", "href"): frozenset({"http", "https", "mailto"}),
    ("img", "src"): frozenset({"http", "https"}),
}

#: Deeper nesting than this is not show notes; it is an attempt to exhaust.
_MAX_DEPTH = 200


def _safe_url(value: str, schemes: frozenset[str]) -> str | None:
    text = "".join(ch for ch in value.strip() if ch >= " " and ch != "\x7f")
    try:
        scheme = urlsplit(text).scheme.lower()
    except ValueError:
        return None
    # A relative address would resolve against the temporary file's own
    # folder, i.e. the local disk; only absolute addresses are kept.
    return text if scheme in schemes else None


class _Rebuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.open: list[str] = []
        self.dropping: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self.dropping:
            if tag in _DROP_WITH_CONTENT and tag not in _VOID:
                self.dropping.append(tag)
            return
        if tag in _DROP_WITH_CONTENT:
            self.dropping.append(tag)
            return
        if tag not in _KEEP or len(self.open) >= _MAX_DEPTH:
            return
        kept: list[str] = []
        allowed = _ATTRIBUTES.get(tag, frozenset())
        for name, value in attrs:
            name = name.lower()
            if name not in allowed or value is None:
                continue
            schemes = _URL_ATTRIBUTES.get((tag, name))
            if schemes is not None:
                safe = _safe_url(value, schemes)
                if safe is None:
                    continue
                value = safe
            kept.append(f' {name}="{escape(value, quote=True)}"')
        if tag == "a":
            kept.append(' rel="noopener noreferrer"')
        if tag == "img" and not any(item.startswith(" src=") for item in kept):
            return
        self.out.append(f"<{tag}{''.join(kept)}>")
        if tag not in _VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in _VOID:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        if tag not in self.open:
            return
        while self.open:
            name = self.open.pop()
            self.out.append(f"</{name}>")
            if name == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self.dropping:
            self.out.append(escape(data, quote=False))

    def result(self) -> str:
        self.close()
        while self.open:
            self.out.append(f"</{self.open.pop()}>")
        return "".join(self.out)


def sanitize_notes_html(html: str) -> str:
    """*html* rebuilt from the allowlist above; comments and doctypes are gone."""
    rebuilder = _Rebuilder()
    rebuilder.feed(html or "")
    return rebuilder.result()
