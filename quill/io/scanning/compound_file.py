"""Reading Microsoft compound files (MS-CFB): the container of Word 97's .doc files and of
Kurzweil 1000 documents (:mod:`quill.io.scanning.kurzweil`).

Ported from Dotted Page (``dotted_page/kurzweil.py``). Read-only, standard library only, and
careful with damaged files: a file copied part way, or a chain of sectors that loops, raises
:class:`CompoundFileError` rather than returning short or hanging.
"""

from __future__ import annotations

import struct
from array import array
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Self

from quill.core.error_codes import CodedError


class CompoundFileError(CodedError):
    """A file that is not a compound file, or one too damaged to read."""

    code = "QUILL-IO-SCAN-CFB-DAMAGED"


# The values a sector number can have that are not sector numbers (MS-CFB, section 2.1)
FREE = 0xFFFFFFFF
END_OF_CHAIN = 0xFFFFFFFE
FAT_SECTOR = 0xFFFFFFFD
DIFAT_SECTOR = 0xFFFFFFFC
NO_STREAM = 0xFFFFFFFF  # an empty sibling or child in the directory
LAST_SECTOR = 0xFFFFFFFA  # sector numbers are below this

SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
STORAGE, STREAM, ROOT = 1, 2, 5  # the kinds of directory entry
#: A stream larger than this is refused rather than read into memory.
MAXIMUM_STREAM = 256 * 1024 * 1024


@dataclass
class Entry:
    """One entry of a compound file's directory: a storage, a stream, or the root storage."""

    name: str
    kind: int
    left: int
    right: int
    child: int
    start: int  # the first sector of its stream
    size: int  # its stream's size in bytes
    children: dict[str, int] = field(default_factory=dict)  # by name in lowercase


class CompoundFile:
    """A Microsoft compound file opened for reading (MS-CFB, which Microsoft publishes).

    The file is a set of equal sectors. The FAT (file allocation table) says, for each sector,
    which sector comes next in the same stream, so a stream is a chain of sectors. Streams smaller
    than the cutoff (4096 bytes) are kept instead in 64-byte "mini sectors" inside one stream of
    the root's, chained by the mini FAT. The directory, itself a stream, is a list of entries;
    each storage's entries form a tree through their left and right siblings.

    Only what the directory names is ever read, and a stream only when asked for, so a large file
    costs little to open. A file that ends early (copied only part way) or whose chains loop
    raises :class:`CompoundFileError`. Use it in a with statement, or call close().
    """

    def __init__(self, path: Path) -> None:
        self.file: BinaryIO = path.open("rb")
        try:
            self.length = self.file.seek(0, 2)
            self._read_header()
            self.fat = self._read_fat()
            self.entries = self._read_directory()
            self.mini_fat: array[int] | None = None
            self.mini_stream: bytes | None = None
        except (struct.error, OSError, IndexError) as error:
            self.file.close()
            raise CompoundFileError(f"damaged compound file: {error}") from error
        except CompoundFileError:
            self.file.close()
            raise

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
        self.file.close()

    def _read_header(self) -> None:
        """Read the 512-byte header: sector sizes, and where the FAT, directory and
        mini FAT start."""
        header = self._read_at(0, 512)
        if header[:8] != SIGNATURE:
            raise CompoundFileError("not a compound file")
        (major,) = struct.unpack_from("<H", header, 0x1A)
        self.sector_shift, self.mini_shift = struct.unpack_from("<HH", header, 0x1E)
        if (major, self.sector_shift) not in ((3, 9), (4, 12)) or self.mini_shift != 6:
            raise CompoundFileError(
                f"unknown compound file version {major} with sectors of 2^{self.sector_shift} bytes"
            )
        self.sector_size = 1 << self.sector_shift
        self.version = major
        (
            self.fat_sectors,
            self.directory_start,
            _transaction,
            self.cutoff,
            self.mini_fat_start,
            self.mini_fat_sectors,
            self.difat_start,
            self.difat_sectors,
        ) = struct.unpack_from("<8I", header, 0x2C)
        # the first 109 FAT sector numbers are in the header itself
        self.header_difat = struct.unpack_from("<109I", header, 0x4C)

    def _read_at(self, offset: int, size: int, short: bool = False) -> bytes:
        """Read *size* bytes at *offset*, or raise CompoundFileError if the file ends before them.

        With *short*, fewer are returned when the file ends first: the file's last sector, which
        Kurzweil may leave incomplete.
        """
        self.file.seek(offset)
        data = self.file.read(size)
        if len(data) != size and not short:
            raise CompoundFileError("the file ends too soon: it may have been copied only part way")
        return data

    def _sector(self, number: int) -> bytes:
        """One sector's bytes. Sector 0 comes straight after the header, a sector of its own."""
        if number >= LAST_SECTOR:
            raise CompoundFileError(f"a chain names sector {number:#x}")
        return self._read_at((number + 1) << self.sector_shift, self.sector_size)

    def _read_fat(self) -> array[int]:
        """The FAT, as one array of sector numbers.

        Its own sectors are listed by the DIFAT: the header's 109 entries, then a chain of DIFAT
        sectors, each ending in the number of the next one.
        """
        per_sector = self.sector_size // 4
        numbers = [number for number in self.header_difat if number < LAST_SECTOR]
        difat, seen = self.difat_start, 0
        while difat < LAST_SECTOR and len(numbers) < self.fat_sectors:
            seen += 1
            if seen > self.length // self.sector_size:
                raise CompoundFileError("the DIFAT's chain goes round in a circle")
            entries = struct.unpack(f"<{per_sector}I", self._sector(difat))
            numbers += [number for number in entries[:-1] if number < LAST_SECTOR]
            difat = entries[-1]
        fat: array[int] = array("I")
        if fat.itemsize != 4:
            raise CompoundFileError("this platform's unsigned int is not 4 bytes")
        for number in numbers[: self.fat_sectors]:
            fat.frombytes(self._sector(number))
        return fat

    def _chain(self, start: int, table: array[int]) -> list[int]:
        """The sectors of the chain from *start*, following *table* (the FAT or the mini FAT)."""
        chain: list[int] = []
        number = start
        while number != END_OF_CHAIN:
            if number >= len(table):
                raise CompoundFileError(
                    f"a chain leads to sector {number:#x}, past the end of its table"
                )
            chain.append(number)
            if len(chain) > len(table):
                raise CompoundFileError("a chain of sectors goes round in a circle")
            number = table[number]
        return chain

    def _read_chain(self, start: int, size: int | None = None) -> bytes:
        """The bytes of a chain of ordinary sectors, cut to *size* if given.

        Sectors that follow each other in the file are read together, so a large stream takes
        few reads.
        """
        chain = self._chain(start, self.fat) if start != END_OF_CHAIN else []
        if size is not None:
            chain = chain[: -(-size // self.sector_size)]  # size / sector size, rounded up
        parts: list[bytes] = []
        index = 0
        while index < len(chain):
            run = 1
            while index + run < len(chain) and chain[index + run] == chain[index] + run:
                run += 1
            # Only the chain's last run may come up short (at the end of the file): the size
            # check below then says whether what the stream needs is all there.
            last = index + run == len(chain)
            offset = (chain[index] + 1) << self.sector_shift
            parts.append(self._read_at(offset, run * self.sector_size, short=last))
            index += run
        data = b"".join(parts)
        if size is not None:
            if len(data) < size:
                raise CompoundFileError("a stream is shorter than the directory says")
            data = data[:size]
        return data

    def _read_directory(self) -> list[Entry]:
        """Read every directory entry, then give each storage its children from its sibling tree."""
        data = self._read_chain(self.directory_start)
        entries: list[Entry] = []
        for offset in range(0, len(data) - 127, 128):
            name_length, kind = struct.unpack_from("<HB", data, offset + 64)
            left, right, child = struct.unpack_from("<3I", data, offset + 68)
            start, size = struct.unpack_from("<IQ", data, offset + 116)
            if self.version == 3:
                size &= 0xFFFFFFFF  # version 3's upper half may hold anything
            raw = data[offset : offset + max(0, min(name_length, 64) - 2)]
            entries.append(
                Entry(raw.decode("utf-16-le", "replace"), kind, left, right, child, start, size)
            )
        if not entries or entries[0].kind != ROOT:
            raise CompoundFileError("the compound file has no root storage")
        for entry in entries:
            if entry.kind not in (STORAGE, ROOT) or entry.child == NO_STREAM:
                continue
            # Walked with a stack rather than by recursion, so a deep or circular tree cannot
            # exhaust Python's recursion limit.
            stack, visited = [entry.child], set()
            while stack:
                index = stack.pop()
                if index == NO_STREAM or index in visited or index >= len(entries):
                    continue
                visited.add(index)
                sibling = entries[index]
                if sibling.kind in (STORAGE, STREAM):
                    entry.children[sibling.name.lower()] = index
                stack += [sibling.left, sibling.right]
        return entries

    def _entry(self, path: str) -> Entry | None:
        """The entry at a path such as "Page 3/RTF Text", or None.

        Names ignore case, as MS-CFB says.
        """
        entry = self.entries[0]
        for name in path.split("/"):
            index = entry.children.get(name.lower())
            if index is None:
                return None
            entry = self.entries[index]
        return entry

    def storages(self) -> list[str]:
        """The names of the storages at the top of the file."""
        return [
            self.entries[index].name
            for index in self.entries[0].children.values()
            if self.entries[index].kind == STORAGE
        ]

    def exists(self, path: str) -> bool:
        """Whether a stream is at this path."""
        entry = self._entry(path)
        return entry is not None and entry.kind == STREAM

    def read(self, path: str) -> bytes:
        """The whole stream at *path*.

        Raises CompoundFileError if there is none, or it is damaged or too large.
        """
        entry = self._entry(path)
        if entry is None or entry.kind != STREAM:
            raise CompoundFileError(f"there is no stream called {path}")
        if entry.size > MAXIMUM_STREAM:
            raise CompoundFileError(f"the stream {path} is too large ({entry.size} bytes)")
        if entry.size == 0:
            return b""
        try:
            if entry.size >= self.cutoff:
                return self._read_chain(entry.start, entry.size)
            return self._read_mini(entry.start, entry.size)
        except (struct.error, OSError, IndexError) as error:
            raise CompoundFileError(f"the stream {path} could not be read: {error}") from error

    def _read_mini(self, start: int, size: int) -> bytes:
        """A small stream's bytes, from the mini stream, which is read once and kept."""
        if self.mini_fat is None or self.mini_stream is None:
            root = self.entries[0]
            if root.size > MAXIMUM_STREAM:
                raise CompoundFileError("the mini stream is too large")
            self.mini_stream = self._read_chain(root.start, root.size)
            self.mini_fat = array("I")
            self.mini_fat.frombytes(
                self._read_chain(self.mini_fat_start, self.mini_fat_sectors * self.sector_size)
            )
        mini = 1 << self.mini_shift
        stream = self.mini_stream
        data = b"".join(
            stream[number * mini : (number + 1) * mini]
            for number in self._chain(start, self.mini_fat)[: -(-size // mini)]
        )
        if len(data) < size:
            raise CompoundFileError("a small stream is shorter than the directory says")
        return data[:size]
