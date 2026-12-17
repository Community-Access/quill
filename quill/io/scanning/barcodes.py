"""Barcodes and QR codes on a scanned page, read on this computer.

The reading models read letters; a barcode is not letters, so a QR code on a
bill or the tracking barcode on a shipping label used to be skipped without a
word. :func:`read_codes` finds and decodes them with zxing-cpp (Apache 2.0,
offline), and :func:`spoken` / :func:`note` say what was found in plain words.
Nothing here sends anything anywhere or opens what a code holds: a web
address is reported, never followed (QUILL Scan 1.0.0, 2026-12-09).
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

_log = logging.getLogger(__name__)

__all__ = ["Code", "kind_of", "note", "read_codes", "spoken", "what_it_holds"]

#: At most this many codes are reported for one page.
MOST = 8
#: A note is at most this long (a session keeps notes of up to 200 characters).
NOTE_LIMIT = 190

_PRODUCT = {"EAN13", "EAN8", "EAN2", "EAN5", "UPCA", "UPCE", "ISBN", "EANUPC"}
_KINDS = {
    "QRCode": "QR code",
    "MicroQRCode": "QR code",
    "RMQRCode": "QR code",
    "DataMatrix": "Data Matrix code",
    "Aztec": "Aztec code",
    "AztecCode": "Aztec code",
    "AztecRune": "Aztec code",
    "PDF417": "PDF417 code",
    "CompactPDF417": "PDF417 code",
    "MicroPDF417": "PDF417 code",
    "MaxiCode": "MaxiCode",
}


@dataclass(frozen=True, slots=True)
class Code:
    """One code on the page: what kind it is, in plain words, and what it holds.

    *text* is empty when the code holds binary data rather than words.
    """

    kind: str
    text: str


def kind_of(format_name: str) -> str:
    """A zxing format name ("QRCode", "EAN13", "Code128") in plain words."""
    if format_name in _PRODUCT:
        return "product barcode"
    return _KINDS.get(format_name, "barcode")


def _plain(text: str) -> str:
    """One line, no invisible or control characters, as a screen reader should hear it."""
    visible = "".join(
        " " if ch in "\t\r\n\f\v\x1d\x1e" else ch
        for ch in text
        if ch in "\t\r\n\f\v\x1d\x1e" or unicodedata.category(ch) not in ("Cc", "Cf")
    )
    return " ".join(visible.split())


#: A USPS Intelligent Mail package barcode, as zxing writes its GS1 elements:
#: (420) and the destination ZIP code, then the tracking number, which starts
#: with 92 to 95 (the label on the first real page tried, 2026-12-09).
_USPS = re.compile(r"\(420\)(\d{5})(?:\d{4})?\((9[2-5])\)(\d{18,32})")
#: What a code holds when it is not words: binary data, said as such.
NOT_WORDS = "data that is not words"


def is_words(text: str) -> bool:
    """Whether *text* reads as words or numbers, not binary data shown as characters."""
    if not text or "\N{REPLACEMENT CHARACTER}" in text:
        return False
    plain = sum(1 for ch in text if ch.isprintable() and ord(ch) < 0x2500)
    return plain / len(text) >= 0.9


def tracking(text: str) -> tuple[str, str] | None:
    """(tracking number, ZIP code) for a USPS package barcode, else None."""
    match = _USPS.fullmatch(text.replace(" ", ""))
    if match is None:
        return None
    return (match.group(2) + match.group(3), match.group(1))


def what_it_holds(text: str) -> str:
    """What a code's contents are, in a few words: "a web address", "a number"."""
    if not is_words(text):
        return NOT_WORDS
    if tracking(text) is not None:
        return "a USPS tracking number"
    low = text.strip().lower()
    if re.match(r"(https?://|www\.)", low):
        return "a web address"
    if low.startswith("mailto:") or re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", low):
        return "an email address"
    if low.startswith("tel:"):
        return "a phone number"
    if low.startswith("wifi:"):
        return "Wi-Fi details"
    if low.startswith(("begin:vcard", "mecard:")):
        return "contact details"
    if low.startswith("begin:vevent"):
        return "an event"
    if re.fullmatch(r"[\d\s-]+", low):
        return "a number"
    return "text"


def read_codes(picture: Path | str) -> tuple[Code, ...]:
    """Every barcode and QR code in *picture*, in reading order, each once.

    Empty when there are none, when the picture cannot be read, or when the
    decoder is not installed: a page is never failed for want of a barcode.
    """
    try:
        import zxingcpp
        from PIL import Image
    except ImportError:
        return ()
    try:
        with Image.open(picture) as image:
            found = zxingcpp.read_barcodes(image.convert("L"))
    except Exception:  # noqa: BLE001 - a code we cannot read is no code
        _log.exception("Could not look for barcodes on a page.")
        return ()
    codes: list[Code] = []
    seen: set[tuple[str, str]] = set()
    for result in sorted(found, key=_position):
        raw = getattr(result, "text", "") or ""
        # Binary content (a shipping label's PDF417, a licence's) is written by
        # zxing as markers such as "<NUL>": never read out as if it were words.
        binary = getattr(getattr(result, "content_type", None), "name", "") == "Binary"
        text = "" if binary or not is_words(_plain(raw)) else _plain(raw)
        name = getattr(getattr(result, "format", None), "name", "") or ""
        if not raw.strip():
            continue
        code = Code(kind_of(name), text)
        # One code printed twice (a label's Data Matrix and its linear barcode
        # carry the same tracking number) is one code.
        key = (code.kind if not text else "", text)
        if key in seen:
            continue
        seen.add(key)
        codes.append(code)
        if len(codes) == MOST:
            break
    return tuple(codes)


def _position(result: object) -> tuple[int, int]:
    """Top to bottom, then left to right."""
    try:
        corner = result.position.top_left  # type: ignore[attr-defined]
        return (int(corner.y), int(corner.x))
    except AttributeError:
        return (0, 0)


def spoken(codes: tuple[Code, ...]) -> str:
    """The one sentence said when a page has codes: how many, and what each holds.

    "1 QR code: a web address." -- what it holds is in Page information,
    never read out here, because a long address said aloud is noise.
    """
    if not codes:
        return ""
    if len(codes) == 1:
        code = codes[0]
        return f"1 {code.kind}: {what_it_holds(code.text)}. Alt+Enter shows it."
    parts = "; ".join(f"{c.kind}, {what_it_holds(c.text)}" for c in codes)
    return f"{len(codes)} codes: {parts}. Alt+Enter shows them."


def note(code: Code) -> str:
    """The page note for *code*: its kind and what it holds, within a note's length."""
    kind = f"{code.kind[0].upper()}{code.kind[1:]}"
    shipped = tracking(code.text)
    if not code.text:
        text = f"{kind}: {NOT_WORDS}"
    elif shipped is not None:
        text = f"{kind}: USPS tracking number {shipped[0]}, to ZIP code {shipped[1]}"
    else:
        text = f"{kind}: {code.text}"
    if len(text) <= NOTE_LIMIT:
        return text
    return text[: NOTE_LIMIT - 1].rstrip() + "…"
