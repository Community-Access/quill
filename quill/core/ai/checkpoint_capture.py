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
        if not stat.S_ISREG(opened.st_mode) or _identity(before) != _identity(opened):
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
            or _identity(os.fstat(fd)) != _identity(before)
            or _identity(path.lstat()) != _identity(before)
            or path.resolve() != path
        ):
            raise ValueError("The file changed during capture.")
        return bytes(chunks)
    finally:
        os.close(fd)
