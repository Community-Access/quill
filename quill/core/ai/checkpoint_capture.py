"""Exact, bounded, regular-file reads for bound checkpoint capture.

The opened file descriptor must match the observed file before content is
read. Recheck the entry and descriptor afterwards. No mtime/size cache may
stand in for bytes in a restore-bound record.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path


def _identity(item: os.stat_result) -> tuple[int, int, int, int, int]:
    return item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns


_WINDOWS = os.name == "nt"


def _same_open_file(observed: os.stat_result, opened: os.stat_result) -> bool:
    # CPython on Windows may report creation time in path lstat and metadata
    # change time in fstat (python/cpython#157671). Compare the common file
    # identity across APIs, and check each API's full signature independently
    # before and after reading. Never relax the device/inode/size/mtime check.
    if not _WINDOWS:
        return _identity(observed) == _identity(opened)
    return _identity(observed)[:4] == _identity(opened)[:4] and getattr(
        observed, "st_birthtime_ns", None
    ) == getattr(opened, "st_birthtime_ns", None)


def read_exact_bytes(path: Path, limit: int) -> bytes:
    if path.resolve() != path:
        raise ValueError("Unsafe file path.")
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or not before.st_ino or before.st_size > limit:
        raise ValueError("Not a bounded regular file.")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        if (
            not stat.S_ISREG(opened.st_mode)
            or not _same_open_file(before, opened)
            or _identity(path.lstat()) != _identity(before)
            or path.resolve() != path
        ):
            raise ValueError("The file changed before opening.")
        chunks = bytearray()
        while len(chunks) <= limit:
            chunk = os.read(fd, min(65536, limit + 1 - len(chunks)))
            if not chunk:
                break
            chunks.extend(chunk)
        if (
            len(chunks) != before.st_size
            or len(chunks) > limit
            or _identity(os.fstat(fd)) != _identity(opened)
            or _identity(path.lstat()) != _identity(before)
            or path.resolve() != path
        ):
            raise ValueError("The file changed during capture.")
        return bytes(chunks)
    finally:
        os.close(fd)
