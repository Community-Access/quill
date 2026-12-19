from __future__ import annotations

import html
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from quill.core.safe_archive import open_zip
from quill.core.safe_xml import UnsafeXMLError
from quill.core.safe_xml import fromstring as safe_xml_fromstring

_HTML_HEADING_PATTERN = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
#: Block elements we consider as candidate *inferred* headings when a chapter
#: carries no true <h1>-<h6> markup (common in older/hand-made EPUBs).
_BLOCK_PATTERN = re.compile(r"<(p|div)\b([^>]*)>(.*?)</\1>", re.IGNORECASE | re.DOTALL)
_CLASS_PATTERN = re.compile(r'class\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)
#: A block whose entire visible text is wrapped in one bold run is a strong
#: heading signal (a centered/bold standalone line acting as a title).
_ALL_BOLD_PATTERN = re.compile(
    r"^\s*<(?:b|strong)\b[^>]*>(.*?)</(?:b|strong)>\s*$", re.IGNORECASE | re.DOTALL
)
#: Class-name keywords -> inferred heading level, most specific first.
_CLASS_LEVEL_HINTS: tuple[tuple[str, int], ...] = (
    ("h1", 1),
    ("h2", 2),
    ("h3", 3),
    ("h4", 4),
    ("h5", 5),
    ("h6", 6),
    ("chapter", 1),
    ("title", 1),
    ("subtitle", 2),
    ("section", 2),
    ("subhead", 3),
    ("heading", 2),
    ("head", 2),
)
#: An inferred (bold/short) heading must be at most this many words -- longer
#: bold runs are emphasis inside a paragraph, not a title.
_MAX_INFERRED_HEADING_WORDS = 14


@dataclass(frozen=True, slots=True)
class EpubHeading:
    level: int
    title: str


@dataclass(frozen=True, slots=True)
class EpubChapter:
    title: str
    href: str
    text: str
    headings: tuple[EpubHeading, ...] = ()
    #: Reading-order body with (true or inferred) headings kept inline as
    #: Markdown ``#`` lines, so single-key heading navigation reaches them.
    #: Falls back to ``text`` (flattened) when there is nothing to structure.
    body: str = ""
    #: True when ``headings`` were inferred from structure rather than read
    #: from real <h1>-<h6> tags.
    headings_inferred: bool = False


@dataclass(frozen=True, slots=True)
class EpubBook:
    title: str
    chapters: tuple[EpubChapter, ...]
    #: The book's language tag, or ``""`` when it has none worth trusting.
    language: str = ""


#: A BCP 47 shape: a 2 or 3 letter language, then subtags. Scribe's EPUB says
#: ``C`` (a POSIX locale name, not a language), so it fails this (F5).
_LANGUAGE_TAG = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{1,8})*$")
_HTML_LANG = re.compile(r"<html\b[^>]*?\b(?:xml:)?lang\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)


def book_language(declared: str, contents: list[str]) -> str:
    """*declared* (the OPF's ``dc:language``) when it is a language tag, else
    the first content document's own ``lang``, else ``""`` -- never ``C``."""
    for candidate in (declared, *(_html_lang(content) for content in contents)):
        tag = (candidate or "").strip()
        if _LANGUAGE_TAG.match(tag) and tag.lower() not in {"und", "zxx"}:
            return tag
    return ""


def _html_lang(content: str) -> str:
    found = _HTML_LANG.search(content)
    return found.group(1) if found else ""


def epub_metadata(book: EpubBook) -> dict[str, object]:
    """The open flow's ``source_metadata`` for an EPUB."""
    metadata: dict[str, object] = {"source_kind": "epub", "engine": "epub", "quality_score": 100}
    if book.language:
        metadata["language"] = book.language
    return metadata


def load_epub_book(path: Path) -> EpubBook:
    with open_zip(path) as archive:
        chapter_files = _chapter_files(archive)
        toc = _read_toc(archive)
        title = _read_book_title(archive) or path.stem
        chapters: list[EpubChapter] = []
        contents: list[str] = []
        ordered = toc if toc else [(Path(name).stem, name) for name in _reading_order(archive)]
        seen: set[str] = set()
        for label, href in ordered:
            matched = _resolve_href(chapter_files, href)
            # A TOC points at sections inside one file (ch1.xhtml#s1,
            # ch1.xhtml#s2); the file is one chapter, read once (#4699 D104).
            if matched is None or matched in seen:
                continue
            seen.add(matched)
            content = _readable_markup(archive.read(matched).decode("utf-8", errors="ignore"))
            contents.append(content)
            text = _extract_text(content)
            true_spans = _true_heading_spans(content)
            inferred = False
            spans = true_spans
            if not spans:
                spans = _infer_heading_spans(content)
                inferred = bool(spans)
            headings = tuple(
                EpubHeading(level=level, title=title) for _s, _e, level, title in spans
            )
            body = _render_chapter_body(content, spans) if spans else text
            chapters.append(
                EpubChapter(
                    title=label or Path(matched).stem,
                    href=matched,
                    text=text,
                    headings=headings,
                    body=body,
                    headings_inferred=inferred,
                )
            )
        language = book_language(_read_book_language(archive), contents)
    return EpubBook(title=title, chapters=tuple(chapters), language=language)


def render_epub_book(book: EpubBook) -> str:
    lines = [f"# EPUB: {book.title}", ""]
    if not book.chapters:
        lines.append("(no chapters)")
        return "\n".join(lines) + "\n"
    for index, chapter in enumerate(book.chapters, start=1):
        lines.append(f"## {index}. {chapter.title}")
        lines.append(chapter.body or chapter.text or "(empty chapter)")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _chapter_files(archive: zipfile.ZipFile) -> list[str]:
    return sorted(
        name for name in archive.namelist() if name.lower().endswith((".xhtml", ".html", ".htm"))
    )


#: Markup that is document structure, not reading text: the ``<head>`` (its
#: ``<title>`` repeats the chapter name), style sheets, scripts and comments.
_NON_READING_MARKUP = re.compile(
    r"<!--.*?-->|<(head|style|script|title)\b[^>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)


def _readable_markup(content: str) -> str:
    """*content* without the markup a reader never sees (#4699 D104)."""
    return _NON_READING_MARKUP.sub(" ", content)


def _archive_href(base_file: str, href: str) -> str:
    """Resolve *href* as written in *base_file* to an archive member name.

    EPUB references are URLs relative to the file that holds them, so
    ``../Text/ch%201.xhtml#s2`` in ``OEBPS/toc/toc.ncx`` is
    ``OEBPS/Text/ch 1.xhtml``. The fragment is dropped; the result never
    starts with ``/`` and keeps any ``..`` that climbs out of the book, which
    then matches no member.
    """
    target = unquote(href.split("#", 1)[0].replace("\\", "/").strip())
    if not target:
        return ""
    joined = posixpath.join(posixpath.dirname(base_file), target.lstrip("/"))
    return posixpath.normpath(joined).lstrip("/") if joined else ""


def _reading_order(archive: zipfile.ZipFile) -> list[str]:
    """Content files in the OPF spine's order, then any the spine left out.

    Without a TOC the spine is the book's own reading order; sorting file
    names put ``ch10`` before ``ch2`` (#4699 D104).
    """
    chapter_files = _chapter_files(archive)
    ordered: list[str] = []
    for opf_name in [name for name in archive.namelist() if name.lower().endswith(".opf")]:
        try:
            root = safe_xml_fromstring(archive.read(opf_name).decode("utf-8", errors="ignore"))
        except (ET.ParseError, UnsafeXMLError):
            continue
        ns = {"opf": "http://www.idpf.org/2007/opf"}
        manifest = {
            item.attrib.get("id", ""): item.attrib.get("href", "")
            for item in root.findall(".//opf:manifest/opf:item", ns)
        }
        for itemref in root.findall(".//opf:spine/opf:itemref", ns):
            href = manifest.get(itemref.attrib.get("idref", ""), "")
            member = _resolve_href(chapter_files, _archive_href(opf_name, href)) if href else None
            if member is not None and member not in ordered:
                ordered.append(member)
        if ordered:
            break
    return ordered + [name for name in chapter_files if name not in ordered]


def _read_toc(archive: zipfile.ZipFile) -> list[tuple[str, str]]:
    toc_entries: list[tuple[str, str]] = []
    toc_names = [name for name in archive.namelist() if name.lower().endswith(".ncx")]
    for toc_name in toc_names:
        xml_text = archive.read(toc_name).decode("utf-8", errors="ignore")
        try:
            root = safe_xml_fromstring(xml_text)
        except (ET.ParseError, UnsafeXMLError):
            continue
        namespace = {"ncx": "http://www.daisy.org/z3986/2005/ncx/"}
        for navpoint in root.findall(".//ncx:navPoint", namespace):
            label = "".join(
                node.text or "" for node in navpoint.findall("./ncx:navLabel/ncx:text", namespace)
            ).strip()
            content = navpoint.find("./ncx:content", namespace)
            if content is None:
                continue
            src = _archive_href(toc_name, content.attrib.get("src", ""))
            if src:
                toc_entries.append((label, src))
    return toc_entries


def _read_book_title(archive: zipfile.ZipFile) -> str | None:
    opf_names = [name for name in archive.namelist() if name.lower().endswith(".opf")]
    for opf_name in opf_names:
        xml_text = archive.read(opf_name).decode("utf-8", errors="ignore")
        try:
            root = safe_xml_fromstring(xml_text)
        except (ET.ParseError, UnsafeXMLError):
            continue
        namespace = {"dc": "http://purl.org/dc/elements/1.1/"}
        title_node = root.find(".//dc:title", namespace)
        if title_node is not None and title_node.text:
            candidate = title_node.text.strip()
            if candidate:
                return candidate
    return None


def _read_book_language(archive: zipfile.ZipFile) -> str:
    for opf_name in [name for name in archive.namelist() if name.lower().endswith(".opf")]:
        try:
            root = safe_xml_fromstring(archive.read(opf_name).decode("utf-8", errors="ignore"))
        except (ET.ParseError, UnsafeXMLError):
            continue
        node = root.find(".//dc:language", {"dc": "http://purl.org/dc/elements/1.1/"})
        if node is not None and node.text and node.text.strip():
            return node.text.strip()
    return ""


def _resolve_href(chapter_files: list[str], href: str) -> str | None:
    """The content file *href* (already archive-relative) names, or ``None``.

    Exact first, then case-insensitively, then -- for books whose TOC paths
    omit a leading folder -- a match on whole trailing path segments only, so
    ``1.xhtml`` never resolves to ``ch11.xhtml`` (#4699 D104).
    """
    normalized = href.split("#", 1)[0].replace("\\", "/").strip().lstrip("/")
    if not normalized or normalized.startswith("../") or normalized == "..":
        return None
    if normalized in chapter_files:
        return normalized
    folded = normalized.casefold()
    for entry in chapter_files:
        if entry.casefold() == folded:
            return entry
    for entry in chapter_files:
        if entry.casefold().endswith("/" + folded):
            return entry
    return None


_MATH_TAG_PATTERN = re.compile(r"<math\b[^>]*>.*?</math>", re.DOTALL | re.IGNORECASE)
_LATEX_TAG_PATTERN = re.compile(
    r"<(span|div)\b[^>]*\bclass\s*=\s*['\"][^'\"]*?\b(?:math|latex)\b[^'\"]*?['\"][^>]*>(.*?)</\1>",
    re.DOTALL | re.IGNORECASE,
)


def _strip_latex_delimiters(text: str) -> str:
    t = text.strip()
    if t.startswith("$$") and t.endswith("$$") and len(t) > 4:
        return t[2:-2].strip()
    if t.startswith("\\(") and t.endswith("\\)") and len(t) > 4:
        return t[2:-2].strip()
    if t.startswith("\\[") and t.endswith("\\]") and len(t) > 4:
        return t[2:-2].strip()
    if t.startswith("$") and t.endswith("$") and len(t) > 2:
        return t[1:-1].strip()
    return t


_XML_ENTITIES = re.compile(r"&(lt|gt|amp|quot|apos|#\d+|#x[0-9a-fA-F]+);")


def _html_entities_only(text: str) -> str:
    """Decode HTML's named entities (&nbsp;, &InvisibleTimes;) and leave XML's
    own five, so an escaped ``&lt;`` stays a less-than sign in the parsed tree."""
    kept: list[str] = []

    def _park(match: re.Match[str]) -> str:
        kept.append(match.group(0))
        return f"\x00{len(kept) - 1}\x00"

    parked = _XML_ENTITIES.sub(_park, text)
    decoded = html.unescape(parked)
    return re.sub("\x00(\\d+)\x00", lambda m: kept[int(m.group(1))], decoded)


def _convert_mathml_to_speech(mathml_str: str) -> str:
    """Speak a MathML island. Parsed *before* any unescaping (PR #1618, qc.md
    X-08): unescaping first turned ``<mo>&lt;</mo>`` into a bare ``<``, the parse
    failed, and the symbol was lost from what was spoken."""
    from quill.core.math.mathml import parse_mathml
    from quill.core.math.navigator import _normalize
    from quill.core.math.speech import speak

    for candidate in (mathml_str, _html_entities_only(mathml_str)):
        try:
            return speak(_normalize(parse_mathml(candidate)))
        except Exception:  # noqa: BLE001 - try the next form, then plain text
            continue
    without_tags = re.sub(r"<[^>]+>", " ", mathml_str)
    decoded = html.unescape(without_tags)
    return " ".join(decoded.split())


def _convert_latex_to_speech(latex_str: str) -> str:
    try:
        latex_str = html.unescape(latex_str)
        from quill.core.math.latex_bridge import latex_to_mathml

        mathml = latex_to_mathml(latex_str)
        return _convert_mathml_to_speech(mathml)
    except Exception:
        return latex_str


def _extract_math_placeholders(content: str) -> tuple[str, dict[str, str]]:
    placeholders = {}
    counter = 0

    def math_replacer(match: re.Match[str]) -> str:
        nonlocal counter
        mathml_str = match.group(0)
        placeholder = f"___MATH_EQ_PLACEHOLDER_{counter}___"
        spoken = _convert_mathml_to_speech(mathml_str)
        placeholders[placeholder] = f"[Math Equation: {spoken}]"
        counter += 1
        return f" {placeholder} "

    def latex_replacer(match: re.Match[str]) -> str:
        nonlocal counter
        latex_str = match.group(2).strip()
        placeholder = f"___MATH_EQ_PLACEHOLDER_{counter}___"
        clean_latex = _strip_latex_delimiters(latex_str)
        spoken = _convert_latex_to_speech(clean_latex)
        placeholders[placeholder] = f"[Math Equation: {spoken}]"
        counter += 1
        return f" {placeholder} "

    content = _MATH_TAG_PATTERN.sub(math_replacer, content)
    content = _LATEX_TAG_PATTERN.sub(latex_replacer, content)
    return content, placeholders


def _process_embedded_latex_delimiters(text: str) -> str:
    def replace_latex(match: re.Match[str]) -> str:
        latex_str = match.group(1).strip()
        spoken = _convert_latex_to_speech(latex_str)
        return f" [Math Equation: {spoken}] "

    text = re.sub(r"\$\$(.*?)\$\$", replace_latex, text, flags=re.DOTALL)
    text = re.sub(r"\\\[(.*?)\\\]", replace_latex, text, flags=re.DOTALL)
    text = re.sub(r"\\\((.*?)\\\)", replace_latex, text, flags=re.DOTALL)
    return text


def _extract_text(content: str) -> str:
    content, placeholders = _extract_math_placeholders(content)
    without_tags = re.sub(r"<[^>]+>", " ", content)
    for placeholder, math_repr in placeholders.items():
        without_tags = without_tags.replace(placeholder, math_repr)
    without_tags = _process_embedded_latex_delimiters(without_tags)
    decoded = html.unescape(without_tags)
    return " ".join(decoded.split())


def _clean_inline_text(raw: str) -> str:
    """Strip inline tags and collapse whitespace to a single clean line."""
    stripped = _HTML_TAG_PATTERN.sub("", raw)
    return " ".join(html.unescape(stripped).split())


def _extract_headings(content: str) -> list[EpubHeading]:
    """Real <h1>-<h6> headings only (unchanged public behavior)."""
    return [
        EpubHeading(level=level, title=title)
        for _s, _e, level, title in _true_heading_spans(content)
    ]


def _true_heading_spans(content: str) -> list[tuple[int, int, int, str]]:
    """Positions + levels + titles of real <h1>-<h6> headings, in order."""
    spans: list[tuple[int, int, int, str]] = []
    for match in _HTML_HEADING_PATTERN.finditer(content):
        title = _clean_inline_text(match.group(2))
        if title:
            spans.append((match.start(), match.end(), int(match.group(1)), title))
    return spans


def _heading_level_from_class(class_attr: str) -> int | None:
    """Map a block's class attribute to an inferred heading level, or None."""
    lowered = class_attr.lower()
    for keyword, level in _CLASS_LEVEL_HINTS:
        if keyword in lowered:
            return level
    return None


def _infer_heading_spans(content: str) -> list[tuple[int, int, int, str]]:
    """Guess headings from block structure when no true <h1>-<h6> tags exist.

    Two conservative signals, both common in hand-made EPUBs that never used
    real heading tags: (1) a <p>/<div> whose class names it a heading/title/
    chapter/section, and (2) a short <p>/<div> whose entire visible text is one
    bold run (a centered, standalone bold line acting as a title). Body text
    and long bold emphasis are deliberately left alone.
    """
    spans: list[tuple[int, int, int, str]] = []
    for match in _BLOCK_PATTERN.finditer(content):
        attrs, inner = match.group(2), match.group(3)
        title = _clean_inline_text(inner)
        if not title:
            continue
        level: int | None = None
        class_match = _CLASS_PATTERN.search(attrs)
        if class_match:
            level = _heading_level_from_class(class_match.group(1))
        if level is None and _ALL_BOLD_PATTERN.match(inner.strip()):
            if len(title.split()) <= _MAX_INFERRED_HEADING_WORDS:
                level = 2
        if level is not None:
            spans.append((match.start(), match.end(), level, title))
    return spans


def _render_chapter_body(content: str, spans: list[tuple[int, int, int, str]]) -> str:
    """Render chapter text with headings kept inline as Markdown ``#`` lines.

    Headings are emitted two levels below the chapter (whose own title renders
    as ``##``), so the book -> chapter -> in-chapter-heading hierarchy stays
    sane and single-key ``H`` navigation can walk them.
    """
    ordered = sorted(spans, key=lambda span: span[0])
    parts: list[str] = []
    cursor = 0
    for start, end, level, title in ordered:
        pre = _extract_text(content[cursor:start])
        if pre:
            parts.append(pre)
        markers = "#" * min(level + 2, 6)
        parts.append(f"{markers} {title}")
        cursor = end
    tail = _extract_text(content[cursor:])
    if tail:
        parts.append(tail)
    return "\n\n".join(parts)
