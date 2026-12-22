"""Read Kurzweil 1000 ``.kes`` documents with QUILL's own implementation.

The file uses Microsoft Compound File storage, small KESI value records and RTF.
The KES names and behavior were documented from format fixtures so QUILL can
retain another application's page order, image and recognized text. This module
does not reuse Dotted Page implementation code. Stephen (Steve) Clower and the
Dotted Page project are acknowledged for format research and behavioral
comparison.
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
VALUES_MAGIC = b"KESI Value Stream 1.0\x00"
NUMBER = 3
TEXT = 8
SOFT_HYPHEN = "\u00ad"


class KesError(CompoundFileError):
    """A compound file is not a Kurzweil document or a KES page is unreadable."""

    code = "QUILL-IO-SCAN-KES-UNREADABLE"


def read_values(data: bytes) -> dict[str, int | str]:
    """Decode one KESI record sequence, retaining the last occurrence of a name."""
    if not data.startswith(VALUES_MAGIC):
        raise KesError("not a KESI value stream")
    position = len(VALUES_MAGIC)
    result: dict[str, int | str] = {}
    while position + 2 <= len(data):
        name_size = struct.unpack_from("<H", data, position)[0]
        position += 2
        name_end = position + name_size
        if name_end + 2 > len(data):
            break
        name = data[position:name_end].rstrip(b"\x00").decode("cp1252", "replace")
        position = name_end
        kind = struct.unpack_from("<H", data, position)[0]
        position += 2
        if kind == NUMBER:
            if position + 4 > len(data):
                break
            result[name] = struct.unpack_from("<i", data, position)[0]
            position += 4
            continue
        if kind == TEXT:
            if position + 4 > len(data):
                break
            text_size = struct.unpack_from("<I", data, position)[0]
            position += 4
            text_end = position + text_size
            if text_end > len(data):
                break
            text = data[position:text_end].rstrip(b"\x00")
            result[name] = text.decode("cp1252", "replace")
            position = text_end
            continue
        break
    return result


def tags(values: dict[str, int | str]) -> dict[str, str]:
    """Split a KES ``Tag`` value into name/value fields."""
    result: dict[str, str] = {}
    for item in str(values.get("Tag", "")).split(";"):
        name, separator, value = item.partition("=")
        if separator:
            result[name.strip()] = value.strip()
    return result


@dataclass
class KesPage:
    """One saved page image, RTF reading, confidence and capture resolution."""

    number: int
    image: bytes | None
    rtf: bytes | None
    confidence: float | None
    dpi: int


class KesFile:
    """Open a Kurzweil document for page access."""

    def __init__(self, path: Path) -> None:
        self.cfb = CompoundFile(path)
        try:
            if not self.cfb.exists("File Data"):
                raise KesError("no File Data: not a Kurzweil 1000 document")
            self.values = read_values(self.cfb.read("File Data"))
        except CompoundFileError:
            self.cfb.close()
            raise
        file_tag = tags({"Tag": self.values.get("FileTag", "")})
        self.version = file_tag.get("K1000Version", "")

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
        """Return storage numbers in the section-defined reading order."""
        available = sorted(
            int(match.group(1))
            for name in self.cfb.storages()
            if (match := re.fullmatch(r"Page (\d+)", name))
        )
        available_set = set(available)
        ordered: list[int] = []
        raw_count = self.values.get("Main Section Count", 0)
        section_count = raw_count if isinstance(raw_count, int) and 0 < raw_count < 10_000 else 0
        for section in range(section_count):
            page_list = str(self.values.get(f"Section {section} Pages", ""))
            for item in page_list.split(";"):
                zero_based = item.strip()
                if not zero_based.isdecimal():
                    continue
                page_number = int(zero_based) + 1
                if page_number in available_set and page_number not in ordered:
                    ordered.append(page_number)
        return ordered or available

    def page(self, number: int) -> KesPage:
        """Read one page's optional image, text and capture metadata."""
        prefix = f"Page {number}"
        image_path = f"{prefix}/Text Bitmap"
        text_path = f"{prefix}/RTF Text"
        leaf_path = f"{prefix}/Data Leaf"
        image = self.cfb.read(image_path) if self.cfb.exists(image_path) else None
        rtf = self.cfb.read(text_path) if self.cfb.exists(text_path) else None

        confidence: float | None = None
        dpi = 300
        if self.cfb.exists(leaf_path):
            try:
                leaf = tags(read_values(self.cfb.read(leaf_path)))
            except CompoundFileError:
                leaf = {}
            try:
                candidate = float(leaf.get("K1Conf", ""))
            except ValueError:
                candidate = -1
            if 0 <= candidate <= 100:
                confidence = candidate
            resolution = leaf.get("K1Res", "")
            if resolution.isdecimal() and 30 < int(resolution) <= 2400:
                dpi = int(resolution)
        return KesPage(number, image or None, rtf or None, confidence, dpi)


@dataclass(frozen=True)
class Box:
    """A word's left, top, right and bottom pixel coordinates."""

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
        return max(0, min(self.y1, other.y1) - max(self.y0, other.y0))


@dataclass
class Token:
    """One parsed word and its source location when available."""

    text: str
    box: Box | None = None


@dataclass
class TextLine:
    """A line of tokens in one paragraph."""

    tokens: list[Token] = field(default_factory=list)
    paragraph: int = 0


@dataclass
class PageText:
    """The recognized RTF content, ordered by paragraph and line."""

    lines: list[TextLine] = field(default_factory=list)
    language: int = 0

    @property
    def text(self) -> str:
        paragraphs: dict[int, str] = {}
        for line in self.lines:
            words = [token.text for token in line.tokens if token.text.strip()]
            if not words:
                continue
            line_text = " ".join(words)
            previous = paragraphs.get(line.paragraph)
            if previous is None:
                paragraphs[line.paragraph] = line_text
            elif previous.endswith(SOFT_HYPHEN):
                paragraphs[line.paragraph] = previous[:-1] + line_text
            else:
                paragraphs[line.paragraph] = f"{previous}\n{line_text}"
        return "\n\n".join(value.replace(SOFT_HYPHEN, "") for value in paragraphs.values())


_IGNORED_DESTINATIONS = frozenset({
    "colortbl",
    "stylesheet",
    "info",
    "pict",
    "object",
    "fldinst",
    "header",
    "footer",
    "headerl",
    "headerr",
    "footerl",
    "footerr",
    "listtable",
    "listoverridetable",
})
_CONTROL_TEXT = {
    "emdash": "\u2014",
    "endash": "\u2013",
    "bullet": "\u2022",
    "lquote": "\u2018",
    "rquote": "\u2019",
    "ldblquote": "\u201c",
    "rdblquote": "\u201d",
    "emspace": " ",
    "enspace": " ",
    "qmspace": " ",
}
_LINE_CONTROLS = frozenset({"line", "softline"})
_PARAGRAPH_CONTROLS = frozenset({"par", "sect", "page", "row", "cell"})
_CHARSETS = {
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


@dataclass
class _RtfState:
    ignore: bool = False
    fonts: bool = False
    font: int = 0
    fallback_count: int = 1
    box_values: str | None = None


def read_rtf(data: bytes) -> PageText:
    """Parse the text, paragraph and source-box subset emitted by KES files."""
    builder = _TextBuilder()
    state_stack = [_RtfState()]
    ansi_codepage = 1252
    font_charsets: dict[int, int] = {}
    skip_fallback = 0
    star_pending = False
    position = 0

    while position < len(data):
        byte = data[position]
        state = state_stack[-1]
        if byte == ord("{"):
            state_stack.append(
                _RtfState(
                    ignore=state.ignore,
                    fonts=state.fonts,
                    font=state.font,
                    fallback_count=state.fallback_count,
                )
            )
            star_pending = False
            position += 1
            continue
        if byte == ord("}"):
            if state.box_values is not None:
                builder.use_box(state.box_values)
            if len(state_stack) > 1:
                state_stack.pop()
            position += 1
            continue
        if byte == ord("\\"):
            position += 1
            if position >= len(data):
                break
            marker = data[position]
            if marker == ord("'"):
                if position + 2 >= len(data):
                    break
                try:
                    encoded = bytes([int(data[position + 1 : position + 3], 16)])
                except ValueError:
                    encoded = b""
                position += 3
                if encoded and not (state.ignore or state.fonts or state.box_values is not None):
                    if skip_fallback:
                        skip_fallback -= 1
                    else:
                        builder.add_text(
                            _decode_bytes(encoded, font_charsets, state, ansi_codepage)
                        )
                continue
            if marker not in range(ord("A"), ord("Z") + 1) and marker not in range(
                ord("a"), ord("z") + 1
            ):
                position += 1
                if marker == ord("*"):
                    star_pending = True
                elif marker in (ord("\r"), ord("\n")):
                    if not state.ignore and state.box_values is None:
                        builder.end_paragraph()
                    star_pending = False
                elif not state.ignore and not state.fonts and state.box_values is None:
                    if marker == ord("~"):
                        builder.add_text("\u00a0")
                    elif marker == ord("_"):
                        builder.add_text("\u2011")
                    elif marker in (ord("\\"), ord("{"), ord("}")):
                        builder.add_text(chr(marker))
                    elif marker == ord("-"):
                        builder.add_text(SOFT_HYPHEN)
                    star_pending = False
                continue

            word_start = position
            while position < len(data) and (
                ord("A") <= data[position] <= ord("Z") or ord("a") <= data[position] <= ord("z")
            ):
                position += 1
            word = data[word_start:position].decode("ascii")
            negative = position < len(data) and data[position] == ord("-")
            if negative:
                position += 1
            digit_start = position
            while position < len(data) and ord("0") <= data[position] <= ord("9"):
                position += 1
            parameter: int | None = None
            if position > digit_start:
                parameter = int(data[digit_start:position].decode("ascii"))
                if negative:
                    parameter = -parameter
            if position < len(data) and data[position] == ord(" "):
                position += 1

            if star_pending:
                star_pending = False
                if word == "kesr":
                    state.box_values = ""
                else:
                    state.ignore = True
                continue
            if word == "bin" and parameter:
                position = min(len(data), position + max(0, parameter))
                continue
            if word == "fonttbl":
                state.fonts = True
                continue
            if word in _IGNORED_DESTINATIONS:
                state.ignore = True
                continue
            if word == "ansicpg" and parameter:
                ansi_codepage = parameter
                continue
            if word == "deflang" and parameter and not builder.language:
                builder.language = parameter
                continue
            if word == "f" and parameter is not None:
                state.font = parameter
                continue
            if word == "fcharset" and parameter is not None and state.fonts:
                font_charsets[state.font] = parameter
                continue
            if word == "uc" and parameter is not None:
                state.fallback_count = max(0, parameter)
                continue
            if state.ignore or state.fonts or state.box_values is not None:
                continue
            if word == "u" and parameter is not None:
                builder.add_text(chr(parameter % 65536))
                skip_fallback = state.fallback_count
            elif word in _LINE_CONTROLS:
                builder.end_line()
            elif word in _PARAGRAPH_CONTROLS:
                builder.end_paragraph()
            elif word == "tab":
                builder.add_text(" ")
            elif word in _CONTROL_TEXT:
                builder.add_text(_CONTROL_TEXT[word])
            continue

        text_start = position
        while position < len(data) and data[position] not in b"\\{}\r\n":
            position += 1
        raw = data[text_start:position]
        if state.box_values is not None:
            state.box_values += raw.decode("ascii", "replace")
            continue
        if raw and not state.ignore and not state.fonts:
            if skip_fallback:
                skipped = min(skip_fallback, len(raw))
                raw = raw[skipped:]
                skip_fallback -= skipped
            if raw:
                builder.add_text(_decode_bytes(raw, font_charsets, state, ansi_codepage))
        if position < len(data) and data[position] in b"\r\n":
            while position < len(data) and data[position] in b"\r\n":
                position += 1

    builder.end_paragraph()
    return builder.page


def _decode_bytes(
    raw: bytes,
    charsets: dict[int, int],
    state: _RtfState,
    fallback: int,
) -> str:
    charset_code = charsets.get(state.font)
    codepage = fallback if charset_code is None else _CHARSETS.get(charset_code, fallback)
    try:
        return raw.decode(f"cp{codepage}", "replace")
    except LookupError:
        return raw.decode("cp1252", "replace")


class _TextBuilder:
    """Assemble RTF words while retaining KES word rectangles."""

    def __init__(self) -> None:
        self.page = PageText()
        self.language = 0
        self.line = TextLine()
        self.paragraph = 0
        self.paragraph_has_line = False
        self.pending = ""
        self.current_box: Box | None = None

    def add_text(self, text: str) -> None:
        self.pending += text

    def use_box(self, values: str) -> None:
        self._flush_pending()
        coordinates = [int(value) for value in re.findall(r"-?\d+", values)]
        if (
            len(coordinates) == 4
            and 0 <= coordinates[0] <= coordinates[2]
            and 0 <= coordinates[1] <= coordinates[3]
        ):
            self.current_box = Box(*coordinates)
        else:
            self.current_box = None

    def end_line(self) -> None:
        self._flush_pending()
        self._finish_line()
        self.current_box = None

    def end_paragraph(self) -> None:
        self.end_line()
        if self.paragraph_has_line:
            self.paragraph += 1
            self.paragraph_has_line = False
        self.page.language = self.language

    def _finish_line(self) -> None:
        if not self.line.tokens:
            return
        self.line.paragraph = self.paragraph
        self.page.lines.append(self.line)
        self.line = TextLine()
        self.paragraph_has_line = True

    def _flush_pending(self) -> None:
        words = self.pending.split()
        self.pending = ""
        if not words:
            return
        source = self.current_box
        if source is None or len(words) == 1:
            tokens = [Token(word, source) for word in words]
        else:
            unit_count = sum(len(word) for word in words) + len(words) - 1
            consumed = 0
            tokens = []
            for word in words:
                left = source.x0 + source.width * consumed // unit_count
                consumed += len(word)
                right = source.x0 + source.width * consumed // unit_count
                tokens.append(Token(word, Box(left, source.y0, right, source.y1)))
                consumed += 1
        for token in tokens:
            self._append_token(token)

    def _append_token(self, token: Token) -> None:
        previous = next(
            (item.box for item in reversed(self.line.tokens) if item.box is not None),
            None,
        )
        if token.box is not None and previous is not None:
            vertical_overlap = token.box.overlap_y(previous)
            different_line = vertical_overlap < min(token.box.height, previous.height) / 3
            moved_left = token.box.x0 < previous.x0
            if different_line or moved_left:
                self._finish_line()
        self.line.tokens.append(token)
