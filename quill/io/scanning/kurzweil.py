"""Reading Kurzweil 1000 documents (.kes files): each page's scan and the text Kurzweil read on it.

Ported from Dotted Page (``dotted_page/kurzweil.py``), where the format was worked out from Kurzweil
1000 version 8 files; nothing published describes it. Dotted Page also lays a page's words out by
their boxes for its own layout analysis; QUILL Scan has no word boxes, so only the text is kept
here, and the boxes are read only to find where Kurzweil's lines end.

- A .kes file is a Microsoft compound file (the container of Word 97's .doc files, "CFB"),
  read by :mod:`quill.io.scanning.compound_file`. It holds one storage (a folder, in effect)
  per page, named "Page 1", "Page 2"..., and a stream called "File Data".
- "File Data" is a "KESI Value Stream": a list of named numbers and strings (:func:`read_values`).
  It is written by adding to the end, so a name can appear many times, and the last value counts.
  "Section 0 Pages" lists the pages in reading order, by number from 0 (0 is the storage
  "Page 1"), and a page deleted in Kurzweil stays in the file but out of that list.
- In a page's storage, "Text Bitmap" is the scan, as a TIFF (black and white, CCITT Group 4, or
  8-bit grayscale), "RTF Text" is the recognized text, as RTF, and "Data Leaf", another value
  stream, holds Kurzweil's confidence in the page ("K1Conf=98.74") and the scan's resolution
  ("K1Res=300"). A page typed or imported in Kurzweil has text and no scan.
- Before each recognized word the RTF has a group ``{\\*\\kesr left,top,right,bottom}``: the
  word's box in the scan's pixels.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import Self

from quill.io.scanning.compound_file import CompoundFile, CompoundFileError

KES_SUFFIX = ".kes"


class KesError(CompoundFileError):
    """A compound file that is not a Kurzweil 1000 document, or a page too damaged to read.

    Catch :class:`CompoundFileError` to catch both this and a damaged container.
    """

    code = "QUILL-IO-SCAN-KES-UNREADABLE"


# ============================================================ value streams

VALUES_MAGIC = b"KESI Value Stream 1.0\x00"
NUMBER, TEXT = 3, 8  # the kinds of value


def read_values(data: bytes) -> dict[str, int | str]:
    """The values of a "KESI Value Stream", by name, the last of any name winning.

    After the magic string, each value is a 16-bit length and a name ending in a zero byte, a
    16-bit kind, and then either a 32-bit signed number (kind 3), or a 32-bit length and that many
    bytes of Windows-1252 text ending in a zero byte (kind 8). Reading stops at a kind it does not
    know, keeping what came before.
    """
    if not data.startswith(VALUES_MAGIC):
        raise KesError("not a KESI value stream")
    values: dict[str, int | str] = {}
    offset = len(VALUES_MAGIC)
    try:
        while offset + 4 <= len(data):
            (length,) = struct.unpack_from("<H", data, offset)
            name = (
                data[offset + 2 : offset + 2 + length].rstrip(b"\x00").decode("cp1252", "replace")
            )
            offset += 2 + length
            (kind,) = struct.unpack_from("<H", data, offset)
            offset += 2
            if kind == NUMBER:
                (values[name],) = struct.unpack_from("<i", data, offset)
                offset += 4
            elif kind == TEXT:
                (length,) = struct.unpack_from("<I", data, offset)
                text = data[offset + 4 : offset + 4 + length].rstrip(b"\x00")
                values[name] = text.decode("cp1252", "replace")
                offset += 4 + length
            else:
                break
    except struct.error:
        pass  # a stream cut short keeps the values before the cut
    return values


def tags(values: dict[str, int | str]) -> dict[str, str]:
    """A Data Leaf's "Tag" value ("K1Conf=98.74;K1Res=300;...") as a dictionary."""
    tag = values.get("Tag", "")
    pairs = (part.split("=", 1) for part in str(tag).split(";") if "=" in part)
    return {name.strip(): value.strip() for name, value in pairs}


# ============================================================ the document


@dataclass
class KesPage:
    """One page: its scan (TIFF bytes, or None), its RTF (or None), Kurzweil's confidence in its
    text (0 to 100, or None) and its scan's resolution."""

    number: int  # the number in its storage's name, "Page 12"
    image: bytes | None
    rtf: bytes | None
    confidence: float | None
    dpi: int


class KesFile:
    """A Kurzweil 1000 document opened for reading. Raises KesError if it is not one."""

    def __init__(self, path: Path) -> None:
        self.cfb = CompoundFile(path)
        try:
            if not self.cfb.exists("File Data"):
                raise KesError("no File Data: not a Kurzweil 1000 document")
            self.values = read_values(self.cfb.read("File Data"))
        except CompoundFileError:
            self.cfb.close()
            raise
        # "K1Even=F;...;K1000Version=8.0": the version of Kurzweil 1000 that last saved it
        self.version = tags({"Tag": self.values.get("FileTag", "")}).get("K1000Version", "")

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self.cfb.close()

    def page_numbers(self) -> list[int]:
        """The pages in reading order, as the numbers of their storages.

        The order is the sections' lists of pages, one section after another, each page given
        once. Those lists number pages from 0, so 0 is "Page 1". A list naming a page the file
        does not hold is passed over. If no section lists any page (an older or damaged file),
        every page storage is taken in the order of its number.
        """
        held = sorted(
            int(match.group(1))
            for name in self.cfb.storages()
            if (match := re.fullmatch(r"Page (\d+)", name))
        )
        present = set(held)
        order: list[int] = []
        sections = self.values.get("Main Section Count", 0)
        count = sections if isinstance(sections, int) and 0 < sections < 10_000 else 0
        for section in range(count):
            listed = str(self.values.get(f"Section {section} Pages", ""))
            for part in listed.split(";"):
                if part.strip().isdigit():
                    number = int(part) + 1
                    if number in present and number not in order:
                        order.append(number)
        return order or held

    def page(self, number: int) -> KesPage:
        """One page's scan, text and details. Raises KesError if its streams cannot be read."""
        storage = f"Page {number}"
        bitmap, text, leaf_path = (
            f"{storage}/Text Bitmap",
            f"{storage}/RTF Text",
            f"{storage}/Data Leaf",
        )
        image = self.cfb.read(bitmap) if self.cfb.exists(bitmap) else None
        rtf = self.cfb.read(text) if self.cfb.exists(text) else None
        confidence: float | None = None
        dpi = 300
        if self.cfb.exists(leaf_path):
            try:
                leaf = tags(read_values(self.cfb.read(leaf_path)))
            except CompoundFileError:
                leaf = {}
            try:
                confidence = float(leaf.get("K1Conf", ""))
            except ValueError:
                confidence = None
            if confidence is not None and not 0 <= confidence <= 100:
                confidence = None
            resolution = leaf.get("K1Res", "")
            if resolution.isdigit() and 30 < int(resolution) <= 2400:
                dpi = int(resolution)
        return KesPage(number, image or None, rtf or None, confidence, dpi)


# ============================================================ RTF

SOFT_HYPHEN = "\u00ad"


@dataclass(frozen=True)
class Box:
    """A word's box in the scan's pixels: left, top, right and bottom."""

    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def width(self) -> int:
        return self.x1 - self.x0

    @property
    def height(self) -> int:
        return self.y1 - self.y0

    def overlap_y(self, other: Box) -> int:
        """How far the two boxes share the same rows."""
        return max(0, min(self.y1, other.y1) - max(self.y0, other.y0))


@dataclass
class Token:
    """A word of a page's text, with its box in the scan, or None where Kurzweil gave none.

    Kurzweil writes a word broken at the end of a line in one of two ways: joined up again, in one
    token, or as two tokens, the first ending in an optional hyphen (RTF's \\-, kept here as
    SOFT_HYPHEN), "con\\-" at the end of one line and "tract" at the start of the next.
    """

    text: str
    box: Box | None = None


@dataclass
class TextLine:
    """A line of a page's text, and the number of the paragraph it is in, counting from 0."""

    tokens: list[Token] = field(default_factory=list)
    paragraph: int = 0


@dataclass
class PageText:
    """The text of a page's RTF: its lines in order, and Windows' code for its language (1033 is
    English, United States), or 0 if the RTF does not say."""

    lines: list[TextLine] = field(default_factory=list)
    language: int = 0

    @property
    def text(self) -> str:
        """Paragraphs separated by blank lines, a paragraph's lines by line breaks. A word broken
        at the end of a line is joined up again, on the line it starts on."""
        paragraphs: dict[int, str] = {}
        for line in self.lines:
            words = [token.text for token in line.tokens if token.text.strip()]
            if not words:
                continue
            text = " ".join(word.replace(SOFT_HYPHEN, "") for word in words[:-1])
            text = f"{text} {words[-1]}" if text else words[-1]
            before = paragraphs.get(line.paragraph)
            if before is None:
                paragraphs[line.paragraph] = text
            elif before.endswith(SOFT_HYPHEN):
                paragraphs[line.paragraph] = before[:-1] + text
            else:
                paragraphs[line.paragraph] = f"{before}\n{text}"
        return "\n\n".join(text.replace(SOFT_HYPHEN, "") for text in paragraphs.values())


# A token of RTF: a control word with its number, a character in hex, a control symbol, a brace,
# or plain text
RTF_TOKEN = re.compile(
    rb"\\([a-zA-Z]{1,32})(-?\d{1,10})? ?|\\'([0-9a-fA-F]{2})|\\(.)|([{}])|([^\\{}\r\n]+)|[\r\n]+",
    re.DOTALL,
)
# groups whose text is not part of the page: tables of fonts, colors and styles, pictures...
SKIPPED = frozenset({
    b"colortbl",
    b"stylesheet",
    b"info",
    b"pict",
    b"object",
    b"fldinst",
    b"header",
    b"footer",
    b"headerl",
    b"headerr",
    b"footerl",
    b"footerr",
    b"listtable",
    b"listoverridetable",
})
# characters RTF writes as control words
SYMBOLS = {
    b"emdash": "\u2014",
    b"endash": "\u2013",
    b"bullet": "\u2022",
    b"lquote": "\u2018",
    b"rquote": "\u2019",
    b"ldblquote": "\u201c",
    b"rdblquote": "\u201d",
    b"emspace": " ",
    b"enspace": " ",
    b"qmspace": " ",
}
# Windows code pages for RTF's font character sets (\fcharset); others use the document's own
CHARSETS = {
    0: 1252,
    161: 1253,
    162: 1254,
    163: 1258,
    177: 1255,
    178: 1256,
    186: 1257,
    204: 1251,
    238: 1250,
}
LINE_ENDS = frozenset({b"line", b"softline"})
PARAGRAPH_ENDS = frozenset({b"par", b"sect", b"page", b"row", b"cell"})


@dataclass
class _Group:
    """What applies inside one RTF group ({...}): carried into the groups inside it."""

    skip: bool = False  # its text is not part of the page
    fonts: bool = False  # it is the table of fonts, or one font's entry in it
    kesr: bool = False  # it is a word's box: {\*\kesr left,top,right,bottom}
    font: int = 0  # the font in use (\f)
    skip_after_unicode: int = 1  # characters standing in for each \u character (\uc)


def read_rtf(data: bytes) -> PageText:
    """The words of a page's RTF, with their boxes, in lines and paragraphs.

    Only what Kurzweil writes needs to be understood: plain text, characters in hex (\\'e9) or as
    Unicode (\\u), paragraph and line ends, tabs, table cells, the fonts' character sets, the kesr
    groups that give each word's box, and groups to leave out. Every other control word
    (formatting, and Kurzweil's own \\ATX words) is passed over.
    """
    builder = _Builder()
    codepage = 1252
    charsets: dict[int, int] = {}
    stack: list[_Group] = [_Group()]
    star = False  # the last thing was \*: skip the group unless it is known
    box_text = ""  # the text of the kesr group being read
    skip = 0  # characters still to skip after a \u character
    position = 0
    while position < len(data):
        match = RTF_TOKEN.match(data, position)
        if match is None:  # a lone backslash at the very end
            break
        position = match.end()
        word, number, hexadecimal, symbol, brace, text = match.groups()
        group = stack[-1]
        if brace == b"{":
            stack.append(
                _Group(group.skip, group.fonts, False, group.font, group.skip_after_unicode)
            )
            star = False
            continue
        if brace == b"}":
            if group.kesr:
                builder.box(box_text)
            if len(stack) > 1:
                stack.pop()
            continue
        if word is not None:
            value = int(number) if number else None
            if star:
                star = False
                if word == b"kesr":
                    group.kesr, box_text = True, ""
                else:
                    group.skip = True
                continue
            if word == b"bin" and value:
                position += value  # binary data, never text
            elif word == b"fonttbl":
                group.fonts = True
            elif word in SKIPPED:
                group.skip = True
            elif word == b"ansicpg" and value:
                codepage = value
            elif word == b"deflang" and value and not builder.language:
                builder.language = value
            elif word == b"f" and value is not None:
                group.font = value
            elif word == b"fcharset" and value is not None and group.fonts:
                charsets[group.font] = value
            elif word == b"uc" and value is not None:
                group.skip_after_unicode = max(0, value)
            elif group.skip or group.fonts or group.kesr:
                continue
            elif word == b"u" and value is not None:
                builder.text(chr(value % 65536))
                skip = group.skip_after_unicode
            elif word in LINE_ENDS:
                builder.end_line()
            elif word in PARAGRAPH_ENDS:
                builder.end_paragraph()
            elif word == b"tab":
                builder.text(" ")
            elif word in SYMBOLS:
                builder.text(SYMBOLS[word])
            continue
        if symbol is not None:
            if symbol == b"*":
                star = True
            elif not (group.skip or group.fonts or group.kesr):
                if symbol in (b"\n", b"\r"):
                    builder.end_paragraph()
                elif symbol == b"~":
                    builder.text("\u00a0")
                elif symbol == b"_":
                    builder.text("\u2011")
                elif symbol in (b"\\", b"{", b"}"):
                    builder.text(symbol.decode())
                elif symbol == b"-":
                    builder.text(SOFT_HYPHEN)  # a word broken at the end of a line (see Token)
                # \: is not text
            continue
        if group.kesr:
            box_text += (text or b"").decode("ascii", "replace")
            continue
        if group.skip or group.fonts:
            continue
        if hexadecimal is not None:
            raw = bytes([int(hexadecimal, 16)])
        elif text:
            raw = text
        else:
            continue  # a line break in the RTF itself, which is not text
        if skip:
            dropped = min(skip, len(raw))
            raw, skip = raw[dropped:], skip - dropped
        if raw:
            page = CHARSETS.get(charsets.get(group.font, -1), codepage)
            builder.text(raw.decode(f"cp{page}" if _known_codepage(page) else "cp1252", "replace"))
    builder.end_paragraph()
    return builder.page


def _known_codepage(page: int) -> bool:
    """Whether Python can decode this Windows code page."""
    try:
        "".encode(f"cp{page}")
    except LookupError:
        return False
    return True


class _Builder:
    """Gathers the words of read_rtf into lines and paragraphs as the RTF is read."""

    def __init__(self) -> None:
        self.page = PageText()
        self.language = 0
        self.line = TextLine()
        self.paragraph = 0
        self.in_paragraph = False  # a line of the current paragraph has been finished
        self.pending = ""  # text since the last box, a space or the end of a line
        self.current: Box | None = None  # the box that text belongs to

    def box(self, text: str) -> None:
        """A kesr group ended: the text after it is the word in this box."""
        self._flush()
        numbers = [int(part) for part in re.findall(r"-?\d+", text)]
        if (
            len(numbers) == 4
            and numbers[0] <= numbers[2]
            and numbers[1] <= numbers[3]
            and min(numbers) >= 0
        ):
            self.current = Box(*numbers)
        else:
            self.current = None

    def text(self, text: str) -> None:
        self.pending += text

    def end_line(self) -> None:
        self._flush()
        self._finish_line()
        self.current = None  # text on the next line without a box of its own is not in this one's

    def end_paragraph(self) -> None:
        """End the line and the paragraph.

        An empty paragraph (Kurzweil writes many) takes no number.
        """
        self.end_line()
        if self.in_paragraph:
            self.paragraph += 1
            self.in_paragraph = False
        self.page.language = self.language

    def _finish_line(self) -> None:
        """Keep the current line, if it has words, and start another."""
        if self.line.tokens:
            self.line.paragraph = self.paragraph
            self.page.lines.append(self.line)
            self.line = TextLine()
            self.in_paragraph = True

    def _flush(self) -> None:
        """Make words of the text gathered since the last box. When one box holds several words,
        it is shared out among them by their lengths, as a line of print shares out its width."""
        # An optional hyphen counts only at a word's end (see Token): elsewhere it is not printed.
        words = [
            word.replace(SOFT_HYPHEN, "") + (SOFT_HYPHEN if word.endswith(SOFT_HYPHEN) else "")
            for word in self.pending.split()
        ]
        words = [word for word in words if word != SOFT_HYPHEN]
        self.pending = ""
        if not words:
            return
        box = self.current
        if box is None or len(words) == 1:
            tokens = [Token(word, box) for word in words]
        else:
            total = sum(len(word) for word in words) + len(words) - 1
            tokens, used = [], 0
            for word in words:
                left = box.x0 + box.width * used // total
                used += len(word)
                right = box.x0 + box.width * used // total
                tokens.append(Token(word, Box(left, box.y0, right, box.y1)))
                used += 1
        for token in tokens:
            self._add(token)

    def _add(self, token: Token) -> None:
        """Put a word on the current line, or start a new line of the same paragraph if it is
        lower on the page, or further left, than the line's last word: Kurzweil sometimes ends a
        line with neither of its line ends."""
        last = next(
            (earlier.box for earlier in reversed(self.line.tokens) if earlier.box is not None),
            None,
        )
        if (
            token.box is not None
            and last is not None
            and (
                token.box.overlap_y(last) < min(token.box.height, last.height) / 3
                or token.box.x0 < last.x0
            )
        ):
            self._finish_line()
        self.line.tokens.append(token)
