"""Hand a file from one family app to another that may already be running.

QUILL Capture's **Edit in Studio** starts QUILL Studio with ``--open <file>``.
Studio allows one copy, so when it is already running the new launch posts the
file here and exits, and the running copy picks it up on its next poll. This is
QUILL Lite's inbox idea (``quill.core.lite.inbox``) for the other apps: a
folder of small request files, not a socket, so there is no listening port, a
request survives a busy reader, and a failed handover leaves evidence on disk.

Each request is written to a ``.tmp`` name and then ``os.replace``d to
``.req``, so a reader never sees half a request.
"""

from __future__ import annotations

import os
import time
import uuid
from pathlib import Path

from quill.core.paths import app_data_dir

__all__ = ["OPEN_FLAG", "handoff_dir", "open_argument", "open_arguments", "post", "take"]

#: The command-line switch a family app reads a file to open from.
OPEN_FLAG = "--open"


def handoff_dir(app_key: str, base: Path | None = None) -> Path:
    """The folder of requests waiting for *app_key*."""
    return (base or app_data_dir()) / "handoff" / app_key


def open_argument(argv: list[str]) -> Path | None:
    """The file after ``--open`` in *argv*, or ``None``."""
    for index, value in enumerate(argv[:-1]):
        if value == OPEN_FLAG:
            return Path(argv[index + 1])
    return None


def open_arguments(argv: list[str]) -> list[Path]:
    """Every file after an ``--open`` in *argv*, in order.

    Quill Converter hands QUILL Studio a compared frame pair as two ``--open``
    values (issue #4154); one launch, so the two arrive in the order chosen.
    """
    return [Path(argv[index + 1]) for index, value in enumerate(argv[:-1]) if value == OPEN_FLAG]


_last_stamp = 0


def post(app_key: str, path: Path, *, base: Path | None = None) -> bool:
    """Ask the running *app_key* to open *path*; False if it could not be written."""
    global _last_stamp
    folder = handoff_dir(app_key, base)
    # Two posts in one tick must still sort in the order they were made.
    _last_stamp = max(time.time_ns(), _last_stamp + 1)
    name = f"{_last_stamp:020d}-{uuid.uuid4().hex}"  # sorts oldest first
    temporary = folder / f"{name}.tmp"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        temporary.write_text(str(Path(path).resolve()), encoding="utf-8")
        os.replace(temporary, folder / f"{name}.req")
    except OSError:
        return False
    return True


def take(app_key: str, *, base: Path | None = None) -> list[Path]:
    """Every waiting request for *app_key*, oldest first, removed as it is read."""
    folder = handoff_dir(app_key, base)
    try:
        requests = sorted(folder.glob("*.req"))
    except OSError:
        return []
    paths: list[Path] = []
    for request in requests:
        try:
            text = request.read_text(encoding="utf-8").strip()
            request.unlink()
        except OSError:
            continue  # another reader took it, or it vanished; nothing to open
        if text:
            paths.append(Path(text))
    return paths
