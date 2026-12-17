"""Small Kurzweil 1000 documents, written for the tests (ported from Dotted Page's tests).

Real .kes files are books, which cannot be kept in the repository, so ``compound_file`` writes
small ones: a Microsoft compound file (MS-CFB, version 3) holding the streams a Kurzweil document
has. Streams under 4096 bytes go in the mini stream, as in a real file, so both of the reader's
ways of reading a stream are tried.
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

from quill.io.scanning import kurzweil

SECTOR = 512
MINI = 64
END, FREE, FAT = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD


def compound_file(streams: dict[str, bytes]) -> bytes:
    """A compound file holding *streams*, named by path ("Page 1/RTF Text"), a storage per folder.

    The sectors are: the FAT, the directory, the mini FAT, the mini stream, then each large
    stream, every chain running straight on. Each storage's children are linked through their
    right siblings only, which is a valid (if unbalanced) tree.
    """
    names: list[str] = ["Root Entry"]
    kinds: list[int] = [5]
    children: dict[int, list[int]] = {0: []}
    storages: dict[str, int] = {}
    stream_entry: dict[str, int] = {}
    for path in streams:
        parent = 0
        *folders, leaf = path.split("/")
        for folder in folders:
            if folder not in storages:
                storages[folder] = len(names)
                names.append(folder)
                kinds.append(1)
                children[storages[folder]] = []
                children[parent].append(storages[folder])
            parent = storages[folder]
        stream_entry[path] = len(names)
        names.append(leaf)
        kinds.append(2)
        children[parent].append(stream_entry[path])
    start = [END] * len(names)
    size = [0] * len(names)

    mini_data, mini_fat = b"", []
    big: list[tuple[int, bytes]] = []
    for path, data in streams.items():
        index = stream_entry[path]
        size[index] = len(data)
        if len(data) < 4096:
            if data:
                first, count = len(mini_data) // MINI, -(-len(data) // MINI)
                start[index] = first
                mini_fat += [first + step + 1 for step in range(count - 1)] + [END]
                mini_data += data.ljust(count * MINI, b"\x00")
        else:
            big.append((index, data))

    def sectors(length: int) -> int:
        return -(-length // SECTOR)

    directory_sectors = sectors(len(names) * 128)
    mini_fat_sectors = sectors(len(mini_fat) * 4)
    mini_stream_sectors = sectors(len(mini_data))
    others = (
        directory_sectors
        + mini_fat_sectors
        + mini_stream_sectors
        + sum(sectors(len(data)) for _, data in big)
    )
    fat_sectors = 1
    while fat_sectors * (SECTOR // 4) < others + fat_sectors:
        fat_sectors += 1
    fat = [FAT] * fat_sectors
    body = b""

    def chain(data: bytes) -> int:
        """Append *data* as a chain of sectors and return its first sector."""
        nonlocal body
        first, count = len(fat), sectors(len(data))
        fat.extend([first + step + 1 for step in range(count - 1)] + [END])
        body += data.ljust(count * SECTOR, b"\x00")
        return first

    directory_start = len(fat)
    fat.extend([directory_start + step + 1 for step in range(directory_sectors - 1)] + [END])
    directory_at = len(body)
    body += bytes(directory_sectors * SECTOR)  # written once the starts below are known
    packed_mini_fat = b"".join(struct.pack("<I", value) for value in mini_fat)
    mini_fat_start = chain(packed_mini_fat) if mini_fat else END
    if mini_data:
        start[0], size[0] = chain(mini_data), len(mini_data)
    for index, data in big:
        start[index] = chain(data)

    directory = bytearray()
    for index, name in enumerate(names):
        encoded = (name + "\x00").encode("utf-16-le")
        kids = children.get(index, [])
        child = kids[0] if kids else FREE
        right = FREE
        for siblings in children.values():
            if index in siblings and siblings.index(index) + 1 < len(siblings):
                right = siblings[siblings.index(index) + 1]
        directory += encoded.ljust(64, b"\x00") + struct.pack(
            "<HBB3I", len(encoded), kinds[index], 1, FREE, right, child
        )
        directory += bytes(16 + 4 + 16) + struct.pack("<IQ", start[index], size[index])
    body = (
        body[:directory_at]
        + bytes(directory).ljust(directory_sectors * SECTOR, b"\x00")
        + body[directory_at + directory_sectors * SECTOR :]
    )

    fat_bytes = b"".join(struct.pack("<I", value) for value in fat)
    fat_bytes = fat_bytes.ljust(fat_sectors * SECTOR, b"\xff")
    header = bytearray(SECTOR)
    header[:8] = bytes.fromhex("D0CF11E0A1B11AE1")
    struct.pack_into("<HHHHH", header, 0x18, 0x3E, 3, 0xFFFE, 9, 6)
    struct.pack_into(
        "<8I",
        header,
        0x2C,
        fat_sectors,
        directory_start,
        0,
        4096,
        mini_fat_start,
        mini_fat_sectors,
        END,
        0,
    )
    difat = list(range(fat_sectors)) + [FREE] * (109 - fat_sectors)
    struct.pack_into("<109I", header, 0x4C, *difat)
    return bytes(header) + fat_bytes + body


def values(**entries: int | str) -> bytes:
    """A KESI value stream holding these values, in order (underscores become spaces)."""
    data = kurzweil.VALUES_MAGIC
    for name, value in entries.items():
        key = name.replace("_", " ").encode("cp1252") + b"\x00"
        data += struct.pack("<H", len(key)) + key
        if isinstance(value, int):
            data += struct.pack("<Hi", kurzweil.NUMBER, value)
        else:
            text = value.encode("cp1252") + b"\x00"
            data += struct.pack("<HI", kurzweil.TEXT, len(text)) + text
    return data


RTF_HEAD = (
    rb"{\rtf1\ansi\deff0\deflang1033 {\fonttbl{\f0\fswiss\fcharset0 ARIAL;}"
    rb"{\f1\fnil\fcharset238 ARIAL CE;}}"
    rb"{\colortbl\red0\green0\blue0;}\paperw12240\paperh15840 \plain \fs20 "
)


def rtf(body: bytes) -> bytes:
    return RTF_HEAD + body + b"}"


def scan(boxes: list[tuple[int, int, int, int]], size: tuple[int, int] = (850, 1100)) -> bytes:
    """A black-and-white page, a Group 4 TIFF as Kurzweil keeps it, with ink in each word's box."""
    picture = Image.new("1", size, 1)
    draw = ImageDraw.Draw(picture)
    for x0, y0, x1, y1 in boxes:
        for x in range(x0, x1, 6):
            draw.rectangle((x, y0, min(x + 2, x1), y1), fill=0)
    output = io.BytesIO()
    picture.save(output, format="TIFF", compression="group4", dpi=(100, 100))
    return output.getvalue()


def boxed(words: list[tuple[str, tuple[int, int, int, int]]]) -> bytes:
    """RTF for words with kesr boxes, each followed by a space."""
    return b"".join(b"{\\*\\kesr %d,%d,%d,%d}%s " % (*box, word.encode()) for word, box in words)


HEADING = [("Chapter", (100, 100, 300, 150)), ("One", (320, 100, 420, 150))]
BODY = [
    ("The", (100, 200, 160, 225)),
    ("first", (170, 200, 250, 225)),
    ("line.", (260, 200, 340, 225)),
]


def book(path: Path, order: str = "0;1;2;3;", extra: dict[str, bytes] | None = None) -> Path:
    """A Kurzweil document of four pages: a scan with a heading and a line, a page of typed text
    with no scan, an empty scan, and an empty page with no scan. *order* is its section's list of
    pages (numbered from 0)."""
    first = values(
        KESI_Cookie="Kesi Compound File",
        Main_Page_Count=2,
        Main_Section_Count=1,
        Section_0_Pages="0;1;",
        FileTag="K1Even=F;K1000Version=8.0",
    )
    later = values(Main_Page_Count=4, Section_0_Pages=order)[len(kurzweil.VALUES_MAGIC) :]
    streams = {
        "File Data": first + later,  # the later values count
        "Page 1/Text Bitmap": scan([box for _, box in HEADING + BODY]),
        "Page 1/RTF Text": rtf(
            b"\\fs40 "
            + boxed(HEADING)
            + b"\\softline \r\n\\par \\fs20 "
            + boxed(BODY)
            + b"\\softline \r\n\\par "
        ),
        "Page 1/Data Leaf": values(ASCII_Text="", Tag="K1Conf=97.5;K1Res=100"),
        "Page 2/RTF Text": rtf(b"Typed in Kurzweil.\\par Second paragraph.\\par "),
        "Page 3/Text Bitmap": scan([]),
        "Page 3/RTF Text": rtf(b"\\par "),
        "Page 4/RTF Text": rtf(b""),
    }
    streams.update(extra or {})
    path.write_bytes(compound_file(streams))
    return path
