"""Cast-only private random identity for collection metadata sync."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import stat
from pathlib import Path
from typing import Any

from quill.core.file_lock import serialized_write
from quill.core.storage import write_json_atomic

_ID_FILE = "cast_collections_device.json"


def _machine() -> str:
    return hashlib.sha256(socket.gethostname().encode()).hexdigest()


def _read(data_dir: Path) -> dict[str, Any]:
    path = data_dir / _ID_FILE
    try:
        info = path.lstat()
    except FileNotFoundError:
        return {}
    if not stat.S_ISREG(info.st_mode) or info.st_size > 4096 or path.resolve() != path.absolute():
        raise ValueError("Cast collection device identity is not an ordinary bounded file.")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (
            info.st_dev,
            info.st_ino,
        ):
            raise ValueError("Cast collection device identity changed.")
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError("Cast collection device identity is too large.")
    saved = json.loads(raw)
    if not isinstance(saved, dict) or set(saved) != {"id", "machine"}:
        raise ValueError("Cast collection device identity is invalid.")
    return saved


def device_identity(data_dir: Path) -> str:
    """Read local identity, or propose a new one without writing before approval."""
    saved = _read(data_dir)
    identity = saved.get("id")
    if (
        saved.get("machine") == _machine()
        and isinstance(identity, str)
        and len(identity) == 16
        and all(c in "0123456789abcdef" for c in identity)
    ):
        return identity
    return secrets.token_hex(8)


def claim_device_identity(data_dir: Path, device: str) -> None:
    target = data_dir / _ID_FILE
    with serialized_write(target):
        current = _read(data_dir)
        if current.get("machine") == _machine() and current.get("id") not in (None, device):
            raise ValueError("This device identity changed. Review again before syncing.")
        proposed = {"id": device, "machine": _machine()}
        if current != proposed:
            write_json_atomic(target, proposed)
