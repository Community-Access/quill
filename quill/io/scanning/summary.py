"""What a scanned page is, in one sentence, before its text (qs.md Part 5, items 4, 5, 9).

Plain patterns, on this computer, no model: a letter, bill, receipt or invoice
usually says who it is from near the top, a date, and an amount with a word like
"due" or "total" beside it. When Scan finds enough of that it says it first --
"Bill from Consumers Energy, December 1, 2026. Amount due $84.12 by December 20."
-- and the same facts suggest a file name. When it is unsure it says nothing:
a wrong summary read first is worse than none.

Also here, because it works on the same lines: putting a two-column page back
into reading order, and the hint that a page may be handwriting.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.layout_text import reflow

_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
)
_DATE = re.compile(
    rf"\b(?:{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}"
    rf"|\d{{1,2}}\s+{_MONTH}\s+\d{{4}}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}"
    r"|\d{4}-\d{2}-\d{2})\b",
    re.IGNORECASE,
)
_MONEY = r"[$£€]\s?\d{1,3}(?:,\d{3})*(?:\.\d{2})?"
_AMOUNT = re.compile(
    r"(amount due|total due|balance due|please pay|total|balance|amount)\b"
    rf"[^\n$£€]{{0,30}}({_MONEY})",
    re.IGNORECASE,
)
_DUE = re.compile(
    rf"\b(?:due(?: date| by| on)?|pay by|payable by)\b[:\s]*({_DATE.pattern[2:-2]})", re.IGNORECASE
)
_FROM = re.compile(r"^\s*from:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
_TO = re.compile(r"^\s*(?:to|recipient|bill to)\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
_MINIMUM = re.compile(
    rf"\bminimum\s+(?:payment|amount)(?:\s+due)?\b[^\n$£€]{{0,30}}({_MONEY})",
    re.IGNORECASE,
)
_CLOSING = re.compile(
    r"^\s*(?:(?:yours\s+)?(?:sincerely|faithfully|truly)"
    r"|(?:kind|best|warm)\s+regards|regards|respectfully|cordially)\s*,?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_KINDS = (
    (
        "receipt",
        re.compile(
            r"\b(receipt|thank you for your (?:purchase|order)|change due|subtotal)\b", re.I
        ),
    ),
    ("invoice", re.compile(r"\binvoice\b", re.I)),
    (
        "bill",
        re.compile(r"\b(amount due|account number|billing (?:date|period)|statement)\b", re.I),
    ),
    (
        "letter",
        re.compile(
            r"^\s*(dear\b|to whom it may concern|yours sincerely|sincerely|regards)",
            re.I | re.M,
        ),
    ),
)
#: Words that make a top line an address, a heading or a greeting rather than a name.
_NOT_A_NAME = re.compile(
    r"(\d{3,}|@|www\.|https?:"
    r"|\b(dear|invoice|receipt|statement|page|account|date|bill|to|re|p\.?o\.? box)\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Summary:
    kind: str = ""  # "letter", "bill", "receipt", "invoice" or ""
    sender: str = ""
    dated: str = ""
    amount: str = ""
    due: str = ""
    signed: str = ""
    recipient: str = ""
    minimum: str = ""

    def __bool__(self) -> bool:
        return bool(self.kind and (self.sender or self.amount))

    def sentence(self) -> str:
        """ "Bill from X, December 1, 2026. Amount due $84.12 by December 20." or ""."""
        if not self:
            return ""
        head = self.kind.capitalize()
        if self.sender:
            head += f" from {self.sender}"
        if self.dated:
            head += f", {self.dated}"
        parts = [head + "."]
        if self.amount:
            label = "Total" if self.kind == "receipt" else "Amount due"
            parts.append(f"{label} {self.amount}" + (f" by {self.due}." if self.due else "."))
        if self.minimum and self.minimum != self.amount:
            parts.append(f"Minimum payment {self.minimum}.")
        return " ".join(parts)


def _sender(text: str) -> str:
    found = _FROM.search(text)
    if found:
        return found.group(1).strip()[:60]
    for line in text.splitlines()[:6]:
        words = line.strip()
        if (
            3 <= len(words) <= 50
            and not _NOT_A_NAME.search(words)
            and re.search(r"[A-Za-z]{3}", words)
        ):
            return words
    return ""


def summarize(text: str) -> Summary:
    """The page's kind, sender, date, amount and due date, or an empty Summary."""
    kind = next((name for name, pattern in _KINDS if pattern.search(text)), "")
    if not kind:
        return Summary()
    amount = _AMOUNT.search(text)
    due = _DUE.search(text)
    dated = _DATE.search(text)
    minimum = _MINIMUM.search(text)
    recipient = _TO.search(text)
    signed = ""
    closing = _CLOSING.search(text)
    if closing:
        after = text[closing.end() :].splitlines()
        for line in after:
            candidate = line.strip()
            if candidate and 3 <= len(candidate) <= 60 and re.search(r"[A-Za-z]{3}", candidate):
                signed = candidate
                break
    return Summary(
        kind=kind,
        sender=_sender(text),
        dated=dated.group(0) if dated else "",
        amount=re.sub(r"\s", "", amount.group(2)) if amount else "",
        due=due.group(1) if due else "",
        signed=signed,
        recipient=recipient.group(1).strip()[:60] if recipient else "",
        minimum=re.sub(r"\s", "", minimum.group(1)) if minimum else "",
    )


def _safe(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text)).strip(" .")


def suggested_name(summary: Summary, today: date, fallback: str = "Scanned page") -> str:
    """A file name without extension: "2026-12-07 Consumers Energy bill"."""
    stamp = today.isoformat()
    if not summary:
        return f"{stamp} {fallback}"
    parts = [stamp, _safe(summary.sender)[:50], summary.kind]
    return " ".join(part for part in parts if part)


# -- reading order ----------------------------------------------------------

#: The empty band between two columns, as a share of the page's text width.
COLUMN_GAP = 0.06


def reading_order(lines: Sequence[ScanRecognitionLine]) -> str | None:
    """The text of a two-column page, left column first, or None to leave it.

    Bounds are (left, top, right, bottom), as RapidOCR and Windows OCR give
    them; Tesseract gives none and already keeps columns apart itself. Only
    when every line has bounds and they split cleanly: an empty vertical
    band down the middle with several lines on each side. Lines that cross the
    band (a heading across both columns) stay where they are, between the
    columns' runs, so a page's title still comes first.
    """
    boxed = [line for line in lines if line.text.strip()]
    if len(boxed) < 6 or any(line.bounds is None for line in boxed):
        return None
    lefts = [line.bounds[0] for line in boxed if line.bounds]
    rights = [line.bounds[2] for line in boxed if line.bounds]
    page_left, page_right = min(lefts), max(rights)
    width = page_right - page_left
    if width <= 0:
        return None
    # A line wider than most of the page spans both columns: a title, a rule.
    narrow = [
        line for line in boxed if line.bounds and line.bounds[2] - line.bounds[0] < width * 0.6
    ]
    split = _empty_band(narrow, page_left, width)
    if split is None:
        return None

    def side(line: ScanRecognitionLine) -> str:
        left_edge, _top_edge, right_edge, _bottom = line.bounds or (0, 0, 0, 0)
        if right_edge <= split:
            return "left"
        if left_edge >= split:
            return "right"
        return "both"

    sides = [side(line) for line in boxed]
    if sides.count("left") < 3 or sides.count("right") < 3:
        return None
    blocks: list[str] = []
    left: list[ScanRecognitionLine] = []
    right: list[ScanRecognitionLine] = []

    def flush() -> None:
        # Each column reads as its own paragraphs (layout_text.reflow).
        for column in (sorted(left, key=_top), sorted(right, key=_top)):
            if column:
                blocks.append(reflow(column))
        left.clear()
        right.clear()

    for line, where in sorted(zip(boxed, sides, strict=True), key=lambda pair: _top(pair[0])):
        if where == "both":
            flush()
            blocks.append(line.text)
        else:
            (left if where == "left" else right).append(line)
    flush()
    return "\n".join(block for block in blocks if block)


def _empty_band(lines: Sequence[ScanRecognitionLine], page_left: int, width: int) -> float | None:
    """The middle of the widest empty vertical band in the page's middle, or None."""
    steps = 100
    covered = [False] * steps
    for line in lines:
        if line.bounds is None:
            continue
        first = int((line.bounds[0] - page_left) * steps / width)
        last = int((line.bounds[2] - page_left) * steps / width)
        for index in range(max(first, 0), min(last, steps - 1) + 1):
            covered[index] = True
    best: tuple[int, int] | None = None
    run_start = None
    for index in range(int(steps * 0.25), int(steps * 0.75) + 1):
        if not covered[index]:
            run_start = index if run_start is None else run_start
            if best is None or index - run_start > best[1] - best[0]:
                best = (run_start, index)
        else:
            run_start = None
    if best is None or (best[1] - best[0] + 1) < steps * COLUMN_GAP:
        return None
    return page_left + (best[0] + best[1] + 1) / 2 * width / steps


def _top(line: ScanRecognitionLine) -> int:
    return line.bounds[1] if line.bounds else 0


# -- handwriting --------------------------------------------------------------

#: Average confidence below which many lines of short fragments suggest handwriting.
HANDWRITING_AVERAGE = 55.0


def may_be_handwriting(reading: ScanRecognition) -> bool:
    """A hint, not a finding: most lines unsure and the words broken up.

    Printed text a model reads poorly still makes mostly whole words; script
    comes back as fragments. Both together, over several lines, is worth one
    sentence suggesting the AI menu.
    """
    average = reading.average_confidence
    lines = [line.text for line in reading.lines if line.text.strip()]
    if average is None or average >= HANDWRITING_AVERAGE or len(lines) < 3:
        return False
    words = [word for text in lines for word in text.split()]
    if not words:
        return False
    fragments = sum(1 for word in words if len(re.sub(r"\W", "", word)) <= 2)
    return fragments / len(words) >= 0.35


HANDWRITING_SENTENCE = (
    "This page may be handwriting, which the built-in readers do poorly. "
    "AI, Ask About This Page can read it, and asks before sending anything."
)

__all__ = [
    "HANDWRITING_SENTENCE",
    "Summary",
    "may_be_handwriting",
    "reading_order",
    "summarize",
    "suggested_name",
]
