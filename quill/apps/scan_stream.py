"""Review the selected page's corrected text before preparing a Stream copy."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

from quill.apps.scan_ask_page import sensitive_page
from quill.apps.scan_online import review_dialog
from quill.core.devices.vr_stream import SendItem, Shelf
from quill.io.scanning.headings import heading_spans
from quill.ui.send_to_vr_stream import send_local


def blocked(window: Any) -> str:
    page = window.current
    if window.busy or page is None or not any(p is page for p in window.pages):
        return "Select one page when Scan is ready."
    if sensitive_page(page) or page.connect_job:
        return "Card sides, sensitive pages and Connect job pages stay in Scan."
    mask = getattr(window, "share_mask", None)
    if mask and mask[0] == page.page_id:
        return "A picture mask does not hide page text. This page cannot be sent."
    if page.candidate is not None:
        return "Review the second reading before sending this page."
    if (
        "\x00" in page.corrected
        or not page.corrected.strip()
        or window.editor.GetValue() != page.corrected
    ):
        return "Review the selected page's text before sending."
    return ""


def render_page(
    folder: Path, text: str, number: int, headings: tuple[tuple[int, int], ...]
) -> SendItem:
    """Use only ranges in the approved text. Never include OCR alternatives or source paths."""
    title = f"Scan page {number}"
    blocks = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        f"<title>{title}</title></head><body><main><h1>{title}</h1>",
    ]
    cursor = 0
    for start, end in headings:
        blocks.append(f"<pre>{escape(text[cursor:start])}</pre>")
        blocks.append(f"<h2>{escape(text[start:end])}</h2>")
        cursor = end
    blocks.append(f"<pre>{escape(text[cursor:])}</pre></main></body></html>")
    target = folder / "scan.html"
    with target.open("x", encoding="utf-8") as out:
        out.write("".join(blocks))
    return SendItem(target, title, published=datetime.now(), shelf=Shelf.TEXT, category="Scans")


def send(window: Any) -> None:
    problem = blocked(window)
    if problem:
        window.say(problem)
        return
    page = window.current
    number = next(i for i, p in enumerate(window.pages, 1) if p is page)
    text = page.corrected
    headings = tuple(
        (start, end)
        for start, end, _ in heading_spans(text, page.reading.lines if page.reading else [])
    )

    def eligible() -> bool:
        return (
            window.current is page
            and not blocked(window)
            and page.corrected == text
            and len(window.pages) >= number
            and window.pages[number - 1] is page
        )

    if not review_dialog(
        window,
        "Review text for Victor Reader Stream",
        "Only this page's corrected text will go to Text, Scans. Check for private details.\n"
        "Picture masks do not remove words. No picture or other pages will be copied.",
        comparison=[(f"Page {number} text", text)],
        require_consent=True,
        consent_label="I reviewed this text and it contains nothing private.",
        send_label="Choose card...",
    ):
        window.say("Cancelled. Nothing sent.")
        return
    if not eligible():
        window.say("The page changed. Review it again. Nothing sent.")
        return
    send_local(
        window,
        window._announce,
        lambda folder: render_page(folder, text, number, headings),
        eligible,
    )
