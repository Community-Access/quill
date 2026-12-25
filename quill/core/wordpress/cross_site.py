"""Send This Document, Copy to Another Site as a Draft, and Duplicate (wordpress.md 9.16).

Three ways a draft comes from something that already exists:

* **Send This Document to WordPress:** any ordinary document becomes a new
  draft. Its first heading becomes the title, its headings become heading
  blocks (the Markdown conversion does that), and its pictures on this
  computer go to the Media Library on the send (:func:`local_pictures`).
* **Copy to Another Site as a Draft:** a post copied to another connected site as a
  draft there. Pictures are uploaded again; categories and tags are matched
  by name (:func:`match_terms`), and the missing ones created after asking.
* **Duplicate:** a new draft from any page or post, on the same site (same
  pictures, same terms) or another (as above), with everything but the date
  and the status.

Pictures are fetched only from the source site's own address, and without the
sign-in: they are its public uploads.

Wx-free.
"""

from __future__ import annotations

import html
import mimetypes
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request

from quill.core.safe_paths import resolve_within
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.site import Item, Term
from quill.core.wordpress.site_media import MediaItem, upload_media

# --------------------------------------------------------------------------- #
# Send This Document


_MD_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.M)
_HTML_H = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.I | re.S)


def title_and_body(text: str, text_format: str, fallback: str) -> tuple[str, str]:
    """The first heading as the title, and the text without it."""
    pattern = _HTML_H if text_format == "html" else _MD_HEADING
    match = pattern.search(text)
    if match is None:
        return fallback, text
    title = re.sub(r"<[^>]+>", "", match.group(2)).strip()
    body = (text[: match.start()] + text[match.end() :]).lstrip("\r\n")
    return html.unescape(title) or fallback, body


def document_format(path: Path | None) -> str:
    """``html`` for a web page, ``markdown`` for everything else (Markdown is plain text)."""
    if path is not None and path.suffix.lower() in {".html", ".htm"}:
        return "html"
    return "markdown"


#: What a document is, for Send This Document: the four sources it accepts.
SOURCE_MARKDOWN, SOURCE_BLOCKS, SOURCE_HTML, SOURCE_TEXT = "markdown", "blocks", "html", "text"
_MARKDOWN_SUFFIXES = frozenset({".md", ".markdown", ".mdown", ".mkd", ".mkdn", ".mdx"})
_HTML_SUFFIXES = frozenset({".html", ".htm", ".xhtml"})
_BLOCK_COMMENT = re.compile(r"<!--\s+wp:[a-z]")


def source_kind(path: Path | None, text: str) -> str:
    """Which of the four sources *text* is.

    Block markup (``<!-- wp:`` comments) is recognised whatever the file is
    called, because it must go to the site unchanged. Otherwise the name
    decides: a web page is HTML, a Markdown file (or a document never saved)
    is Markdown, and anything else is plain text -- which is never read as
    Markdown, so an asterisk or a ``#`` in it stays what it is.
    """
    if _BLOCK_COMMENT.search(text):
        return SOURCE_BLOCKS
    suffix = path.suffix.lower() if path is not None else ""
    if suffix in _HTML_SUFFIXES:
        return SOURCE_HTML
    if path is None or suffix in _MARKDOWN_SUFFIXES:
        return SOURCE_MARKDOWN
    return SOURCE_TEXT


@dataclass(frozen=True)
class PreparedDocument:
    """A document made ready to be a WordPress working copy."""

    title: str
    text: str
    text_format: str  # the working copy's: "markdown" or "html" (block markup)
    source: str  # one of the four SOURCE_* values


def prepare_document(text: str, path: Path | None, fallback: str) -> PreparedDocument:
    """Title and content for Send This Document, from any of the four sources.

    Markdown stays Markdown (Save Draft to Site turns it into blocks, as for
    any Markdown WordPress document). The other three become block markup:
    block markup is kept exactly, bar a heading block that opens it, which is
    the title; HTML is converted (:func:`~quill.core.wordpress.html_blocks.html_to_blocks`);
    plain text becomes paragraphs with its line breaks kept. Plain text has no
    headings, so its title is *fallback* (the file's name).
    """
    from quill.core.wordpress import html_blocks
    from quill.core.wordpress.blocks import parse

    kind = source_kind(path, text)
    if kind == SOURCE_MARKDOWN:
        title, body = title_and_body(text, "markdown", fallback)
        return PreparedDocument(title, body, "markdown", kind)
    if kind == SOURCE_HTML:
        title, body = html_blocks.html_title_and_blocks(text, fallback)
        return PreparedDocument(title, body, "html", kind)
    if kind == SOURCE_TEXT:
        return PreparedDocument(fallback, html_blocks.text_to_blocks(text), "html", kind)
    blocks = [b for b in parse(text) if b.name is not None or b.inner_html.strip()]
    if blocks and blocks[0].name == "core/heading":
        title = html.unescape(re.sub(r"<[^>]+>", "", blocks[0].inner_html)).strip()
        if title:
            start = text.index(blocks[0].raw_opener) if blocks[0].raw_opener else -1
            end = text.find(blocks[0].raw_closer, start) if start >= 0 else -1
            if start >= 0 and end >= 0:
                rest = text[:start] + text[end + len(blocks[0].raw_closer) :]
                return PreparedDocument(title, rest.lstrip("\r\n"), "html", kind)
    return PreparedDocument(fallback, text, "html", kind)


@dataclass(frozen=True)
class LocalPicture:
    reference: str  # the address as the document writes it
    path: Path
    alt: str


_MD_IMAGE = re.compile(r"!\[((?:\\.|[^\]\\])*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_IMG = re.compile(r"<img\b[^>]*>", re.I)
_ATTR = re.compile(r"\b(src|alt)\s*=\s*([\"'])(.*?)\2", re.I | re.S)


_PICTURE_SUFFIXES = frozenset({
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".bmp",
    ".svg",
    ".tif",
    ".tiff",
})


def _local(reference: str, base: Path | None) -> Path | None:
    ref = reference.strip()
    if re.match(r"^[a-z][a-z0-9+.-]*://", ref, re.I) and not ref.lower().startswith("file:"):
        return None
    # A document is untrusted text: never reach a network share (UNC, file://host)
    # or a non-picture file from it, and keep a relative picture inside its folder.
    if ref.startswith(("\\\\", "//")):
        return None
    if ref.lower().startswith("file:"):
        parsed = urlparse(ref)
        if parsed.netloc not in ("", "localhost"):
            return None
        local = unquote(parsed.path)
        candidate: Path | None = Path(local[1:] if re.match(r"^/[A-Za-z]:", local) else local)
    else:
        text = unquote(ref)
        if text.startswith(("\\\\", "//")):
            return None
        candidate = Path(text)
        if not candidate.is_absolute():
            candidate = resolve_within(base, text) if base is not None else None
    if candidate is None or candidate.suffix.lower() not in _PICTURE_SUFFIXES:
        return None
    try:
        return candidate if candidate.is_file() else None
    except OSError:
        return None


def _every_local_picture(text: str, base: Path | None) -> list[LocalPicture]:
    found: dict[str, LocalPicture] = {}
    for m in _MD_IMAGE.finditer(text):
        path = _local(m.group(2), base)
        if path is not None:
            found.setdefault(m.group(2), LocalPicture(m.group(2), path, m.group(1)))
    for m in _IMG.finditer(text):
        attrs = {k.lower(): v for k, _q, v in _ATTR.findall(m.group(0))}
        src = attrs.get("src", "")
        path = _local(src, base) if src else None
        if path is not None:
            found.setdefault(src, LocalPicture(src, path, html.unescape(attrs.get("alt", ""))))
    return list(found.values())


def _inside(path: Path, base: Path | None) -> bool:
    """Whether *path* is in the document's own folder (or a folder under it)."""
    if base is None:
        return False
    try:
        return path.resolve().is_relative_to(base.resolve())
    except OSError:
        return False


def local_pictures(text: str, base: Path | None) -> list[LocalPicture]:
    """Pictures the document shows from its own folder, each once.

    Only these go to the site without being asked about. A document is text
    from anywhere: one that names a private picture elsewhere on this disk must not get
    that file uploaded because it was opened and sent (#4699 D119). A picture
    anywhere else on this computer is in :func:`outside_pictures`.
    """
    return [p for p in _every_local_picture(text, base) if _inside(p.path, base)]


def outside_pictures(text: str, base: Path | None) -> list[LocalPicture]:
    """Pictures the document names that are on this computer but not in its folder.

    None is sent unless the person adds it, one by one or all together, before
    the send. A document not saved yet has no folder, so every picture it names
    is one of these.
    """
    return [p for p in _every_local_picture(text, base) if not _inside(p.path, base)]


def with_file_addresses(text: str, pictures: list[LocalPicture]) -> str:
    """Point each picture at its file address, which the send swaps for the library's."""
    for picture in pictures:
        uri = picture.path.resolve().as_uri()
        text = text.replace(f"]({picture.reference})", f"]({uri})")
        for quote in ('"', "'"):
            text = re.sub(
                r"(src\s*=\s*)" + quote + re.escape(picture.reference) + quote,
                r"\g<1>" + quote + uri.replace("\\", "\\\\") + quote,
                text,
            )
    return text


# --------------------------------------------------------------------------- #
# Copying an item between sites


def match_terms(source: list[Term], target: list[Term]) -> tuple[dict[int, int], list[Term]]:
    """Source term id -> target term id, by name (any case), and the names with no match."""
    by_name = {t.name.casefold(): t.id for t in target}
    mapping: dict[int, int] = {}
    missing: list[Term] = []
    for term in source:
        found = by_name.get(term.name.casefold())
        if found is None:
            missing.append(term)
        else:
            mapping[term.id] = found
    return mapping, missing


def as_new_draft(item: Item, *, same_site: bool, terms: dict[int, int] | None = None) -> Item:
    """A copy with everything but its id, date and status (a draft)."""
    terms = terms or {}
    keep = same_site
    return replace(
        item,
        id=0,
        status="draft",
        slug="",
        link="",
        modified_gmt="",
        date_gmt="",
        title=item.title if not same_site else f"{item.title} (copy)",
        categories=item.categories if keep else [terms[c] for c in item.categories if c in terms],
        tags=item.tags if keep else [terms[t] for t in item.tags if t in terms],
        featured_media=item.featured_media if keep else 0,
        parent=item.parent if keep else 0,
        author=item.author if keep else 0,
        password=item.password,
    )


_SRC = re.compile(r"(\bsrc\s*=\s*[\"'])([^\"']+)([\"'])", re.I)


def site_pictures(content: str, site_url: str) -> list[str]:
    """Picture addresses in *content* that live on the site at *site_url*."""
    host = (urlparse(site_url).hostname or "").lower()
    seen: dict[str, None] = {}
    for m in _SRC.finditer(content):
        url = html.unescape(m.group(2))
        if (urlparse(url).hostname or "").lower() == host and host:
            seen.setdefault(url, None)
    return list(seen)


def fetch_picture(api: WordPressApi, url: str) -> bytes:
    """A public upload from the source site, through the site's own opener, unsigned."""
    request = Request(url, headers={"User-Agent": "QUILL"}, method="GET")
    try:
        with api._opener(request, timeout=max(api.timeout, 60.0)) as response:
            return bytes(response.read())
    except Exception as exc:  # noqa: BLE001 - said as one sentence
        raise WordPressApiError(
            f"QUILL could not fetch a picture from {api.site_name}: {url}."
        ) from exc


def move_pictures(
    source: WordPressApi,
    target: WordPressApi,
    content: str,
    source_url: str,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[str, list[MediaItem]]:
    """Upload every picture of *content* again, to *target*, and point the content at them.

    A WordPress image block names its library item (``"id":12``); the copy's
    id is the new one, so the block still opens in the editor.
    """
    urls = site_pictures(content, source_url)
    uploaded: list[MediaItem] = []
    for number, url in enumerate(urls, 1):
        name = Path(unquote(urlparse(url).path)).name or "picture"
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        media = upload_media(target, name, fetch_picture(source, url), kind)
        uploaded.append(media)
        content = content.replace(url, media.source_url)
        content = content.replace(html.escape(url, quote=True), media.source_url)
        if progress is not None:
            progress(number, len(urls))
    return content, uploaded


def strip_image_ids(content: str) -> str:
    """Image blocks without the source site's library ids, which mean nothing elsewhere.

    The picture itself is the new upload (its address is in the block); the
    editor on the other site treats it as a picture by address.
    """

    from quill.core.wordpress import blocks

    def clean_class(match: re.Match[str]) -> str:
        value = match[2]
        kept = [name for name in value.split() if not re.fullmatch(r"wp-image-\d+", name)]
        if len(kept) == len(value.split()):
            return match[0]
        return match[1] + " ".join(kept) + match[3]

    def picture(match: re.Match[str]) -> str:
        return re.sub(
            r"""(\sclass\s*=\s*["'])(.*?)(["'])""", clean_class, match[0], flags=re.I | re.S
        )

    parsed = blocks.parse(content)
    for _, _, image in blocks.walk(parsed):
        if image.name == "core/image":
            image.attrs.pop("id", None)
            image.inner_content = [
                re.sub(r"<img\b[^>]*>", picture, part, flags=re.I) if part else part
                for part in image.inner_content
            ]
    return blocks.serialize(parsed)
