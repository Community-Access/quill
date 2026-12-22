"""Bounded read-only access to a Microsoft compound-file container."""

from __future__ import annotations

from pathlib import Path
from types import TracebackType
from typing import Protocol, Self, cast

try:
    from olefile import OleFileIO  # type: ignore[import-untyped]
except ImportError:  # KES import is optional; other Scan inputs continue to work.
    OleFileIO = None  # type: ignore[assignment,misc]

from quill.core.error_codes import CodedError


class CompoundFileError(CodedError):
    """A file that is not a usable compound file, or one that cannot be read safely."""

    code = "QUILL-IO-SCAN-CFB-DAMAGED"


MAXIMUM_STREAM = 256 * 1024 * 1024
_END_OF_CHAIN = 0xFFFFFFFE


class _OleEntry(Protocol):
    entry_type: int
    size: int
    is_minifat: bool
    isectStart: int


class CompoundFile:
    """A small, validated interface around the third-party CFB parser."""

    def __init__(self, path: Path) -> None:
        if OleFileIO is None:
            raise CompoundFileError(
                "the olefile dependency is unavailable; Microsoft compound files cannot be read"
            )
        try:
            self._ole = OleFileIO(str(path))
            self._closed = False
        except Exception as error:
            ole = getattr(self, "_ole", None)
            if ole is not None:
                ole.close()
            if isinstance(error, CompoundFileError):
                raise
            raise CompoundFileError(f"damaged compound file: {error}") from error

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
        if not self._closed:
            self._ole.close()
            self._closed = True

    def storages(self) -> list[str]:
        """Return the names of root-level storage directories."""
        return [
            parts[0] for parts in self._ole.listdir(streams=False, storages=True) if len(parts) == 1
        ]

    def exists(self, path: str) -> bool:
        """Return whether *path* names a stream, using CFB's case-insensitive names."""
        return self._entry(path) is not None

    def read(self, path: str) -> bytes:
        """Read one bounded stream and reject a result shorter than its directory size."""
        entry = self._entry(path)
        if entry is None:
            raise CompoundFileError(f"there is no stream called {path}")
        self._validate_stream_chain(entry, path)
        if entry.size > MAXIMUM_STREAM:
            raise CompoundFileError(f"the stream {path} is too large ({entry.size} bytes)")
        try:
            data = bytes(self._ole.openstream(path.split("/")).read(entry.size))
        except Exception as error:
            raise CompoundFileError(f"the stream {path} could not be read: {error}") from error
        if len(data) != entry.size:
            raise CompoundFileError(f"the stream {path} is shorter than the directory says")
        return data

    def _entry(self, path: str) -> _OleEntry | None:
        parts = [part for part in path.split("/") if part]
        if not parts:
            return None
        try:
            index = self._ole._find(parts)
        except OSError:
            return None
        if index is None:
            return None
        entry = self._ole.direntries[index]
        return cast(_OleEntry, entry) if entry is not None and entry.entry_type == 2 else None

    def _validate_stream_chain(self, entry: _OleEntry, path: str) -> None:
        if entry.size > MAXIMUM_STREAM:
            raise CompoundFileError(f"the stream {path} is too large ({entry.size} bytes)")
        if entry.size == 0:
            return
        if entry.is_minifat:
            if self._ole.minifat is None:
                self._ole.loadminifat()
            table = self._ole.minifat
            element_size = self._ole.minisectorsize
        else:
            table = self._ole.fat
            element_size = self._ole.sectorsize
        if table is None:
            raise CompoundFileError(f"the stream {path} has no allocation table")

        number = entry.isectStart
        seen: set[int] = set()
        while number != _END_OF_CHAIN:
            if number in seen:
                raise CompoundFileError(f"the stream {path} has a cyclic sector chain")
            if number >= len(table):
                raise CompoundFileError(f"the stream {path} names an invalid sector")
            seen.add(number)
            if len(seen) > len(table):
                raise CompoundFileError(f"the stream {path} has a cyclic sector chain")
            number = table[number]
        required = (entry.size + element_size - 1) // element_size
        if len(seen) < required:
            raise CompoundFileError(f"the stream {path} is shorter than the directory says")
