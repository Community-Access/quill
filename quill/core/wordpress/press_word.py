"""Read local Word documents before asking to create a WordPress page."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4

from quill.core.wordpress import html_blocks


@dataclass
class Page:
    title: str
    blocks: str = ""
    pictures: list[tuple[str, bytes, str]] = field(default_factory=list)

    def picture(self, data: bytes, alt: str = "") -> str:
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
        elif data.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        else:
            raise ValueError("Save images as PNG or JPEG.")
        token = f"https://preview.invalid/{uuid4().hex}"
        self.pictures.append((token, data, mime))
        return f'<img src="{token}" alt="{escape(alt)}"/>'

    def summary(self) -> str:
        def count(n: int, noun: str) -> str:
            return f"{n} {noun}" + ("" if n == 1 else "s")

        headings = count(self.blocks.count("<!-- wp:heading"), "heading")
        lists = count(len(re.findall(r"<!-- wp:list\s", self.blocks)), "list")
        return f"{self.title}: {headings}, {lists}, {count(len(self.pictures), 'image')}."


def _line(p: Any) -> str:
    from docx.text.hyperlink import Hyperlink

    parts = []
    for span in p.iter_inner_content():
        text = escape(span.text)
        if isinstance(span, Hyperlink) and span.url.lower().startswith((
            "https://",
            "http://",
            "mailto:",
        )):
            text = f'<a href="{escape(span.url)}">{text}</a>'
        parts.append(text)
    return "".join(parts)


def _docx(path: Path, page: Page) -> str:
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table

    doc = Document(str(path))
    parts = []
    listing = ""
    for block in doc.iter_inner_content():
        style = "" if isinstance(block, Table) or not block.style else block.style.name
        kind = ""
        if not isinstance(block, Table) and (
            style.startswith(("List Number", "List Bullet")) or block._p.xpath("./w:pPr/w:numPr")
        ):
            kind = "ol" if style.startswith("List Number") else "ul"
        if kind != listing:
            if listing:
                parts.append(f"</{listing}>")
            if kind:
                parts.append(f"<{kind}>")
            listing = kind
        if isinstance(block, Table):
            parts.append("<table>")
            for row in block.rows:
                parts.append("<tr>")
                for cell in row.cells:
                    parts.append("<td>" + "<br>".join(_line(p) for p in cell.paragraphs) + "</td>")
                parts.append("</tr>")
            parts.append("</table>")
        else:
            heading = re.fullmatch(r"Heading ([1-6])", style)
            tag = "li" if listing else f"h{heading[1]}" if heading else "p"
            if text := _line(block):
                parts.append(f"<{tag}>{text}</{tag}>")
        for drawing in block._element.xpath(".//w:drawing"):
            for image in drawing.xpath(".//a:blip"):
                key = image.get(qn("r:embed"))
                if not key or doc.part.rels[key].is_external:
                    raise ValueError("Embed linked images first.")
                props = drawing.xpath(".//wp:docPr")
                alt = props[0].get("descr", "") if props else ""
                picture = page.picture(doc.part.related_parts[key].blob, alt)
                parts.append(f"<li>{picture}</li>" if listing else picture)
    if listing:
        parts.append(f"</{listing}>")
    return "".join(parts)


def _rtf(path: Path, page: Page) -> str:
    from quill.io.pandoc import convert_file_with_pandoc
    from quill.io.rtf import _detect_rtf_encoding, read_rtf_sanitized, rtf_to_markdown

    report = read_rtf_sanitized(path)
    if report.blocked or report.warnings:
        raise ValueError("Review embedded or linked content first.")
    raw = report.sanitized_rtf
    if not re.search(r"\\(?:pict|trowd|intbl|listtable|stylesheet)\b", raw):
        from quill.core.wordpress.fences import markdown_to_blocks

        page.blocks = markdown_to_blocks(rtf_to_markdown(raw))
        return ""
    with TemporaryDirectory() as temp:
        source = Path(temp) / "page.rtf"
        source.write_text(raw, encoding=_detect_rtf_encoding(path))
        target = Path(temp) / "page.html"
        convert_file_with_pandoc(
            source,
            target,
            from_format="rtf",
            to_format="html",
            extra_args=("--sandbox", "--wrap=none"),
        )
        markup = target.read_text(encoding="utf-8")
    # The sandboxed reader emits image names. Only use the document's own
    # inline picture data, never open a named resource or follow a link.
    images = re.findall(r"<img\b[^>]*>", markup)
    pictures = []
    for group in re.findall(r"\\pict\b[^{}]*}", raw):
        match = re.search(r"(?:89504e47|ffd8ff)[a-f0-9\s]+(?=})", group, re.I)
        if match:
            pictures.append(match[0])
    if len(images) != len(pictures) or len(images) != raw.count("\\pict"):
        raise ValueError("Save the document as DOCX with embedded pictures.")
    for tag, payload in zip(images, pictures, strict=True):
        markup = markup.replace(tag, page.picture(bytes.fromhex(payload)), 1)
    if re.search(r'href="(?!(?:https?://|mailto:|#))', markup, re.I):
        raise ValueError("Review document links first.")
    return markup


def read_page(path: Path) -> Page:
    page = Page(path.stem)
    reader = {".docx": _docx, ".rtf": _rtf}[path.suffix.lower()]
    markup = reader(path, page)
    if markup:
        page.blocks = html_blocks.html_to_blocks(markup)
    if not page.blocks.strip() or any(
        page.blocks.count(token) != 1 for token, _, _ in page.pictures
    ):
        raise ValueError("Check the document layout.")
    return page
