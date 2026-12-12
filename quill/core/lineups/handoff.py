"""Quill Cast asking Quill Radio to play Lineup rows it cannot play itself.

Cast plays podcast episodes; a Lineup can also hold stations, YouTube, Local
Media and recordings, which only Radio plays. Cast writes a small request file
naming the Lineup and the rows, then queues it for Radio through the family's
open-request queue (``quill.core.ipc``) with the action :data:`ACTION`; Radio
reads the rows from the shared ``lineups.json`` and plays them. No URL or other
content travels in the request: only which Lineup and which rows, so Radio plays
exactly what its own copy of the Lineup says.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from quill.core.safe_paths import is_reparse_point

ACTION = "lineup_play"
FOLDER = "lineup-requests"
#: A request older than this is stale (Radio was not running for a long time).
MAX_AGE_SECONDS = 15 * 60


@dataclass(frozen=True, slots=True)
class PlayRequest:
    lineup_id: str
    tokens: tuple[str, ...]
    at: float


def write_request(
    data_dir: Path, lineup_id: str, tokens: list[str], *, now: float | None = None
) -> Path:
    """Write the request file and return its path (to hand to the open-request queue)."""
    from quill.core.storage import write_json_atomic

    folder = Path(data_dir) / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    if is_reparse_point(folder):
        raise OSError("The lineup request folder is redirected.")
    path = folder / f"play-{uuid.uuid4().hex[:12]}.json"
    at = time.time() if now is None else now
    write_json_atomic(path, {"lineup_id": lineup_id, "tokens": tokens, "at": at})
    return path


def read_request(
    path: Path, *, data_dir: Path | None = None, now: float | None = None
) -> PlayRequest | None:
    """Consume a Cast request in this profile only. A bad row must not abort Radio's poll."""
    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    # An open request can point anywhere. Only Cast's own disposable files
    # may be read and removed, even if a queued action or path is mixed up.
    folder = data_dir / FOLDER
    if path.parent != folder or not re.fullmatch(r"play-[0-9a-f]{12}\.json", path.name):
        return None
    if is_reparse_point(folder) or is_reparse_point(path) or not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    finally:
        try:
            path.unlink()
        except OSError:
            pass
    if not isinstance(raw, dict):
        return None
    stamp = raw.get("at")
    if isinstance(stamp, bool) or not isinstance(stamp, (float, int)):
        return None
    # Compare before converting so non-finite and oversized values fail closed.
    current = time.time() if now is None else now
    if not current - MAX_AGE_SECONDS <= stamp <= current:
        return None
    at = float(stamp)
    lineup_id = raw.get("lineup_id")
    tokens = raw.get("tokens")
    if not isinstance(lineup_id, str) or not lineup_id:
        return None
    if not isinstance(tokens, list) or not tokens or not all(isinstance(t, str) for t in tokens):
        return None
    return PlayRequest(lineup_id, tuple(tokens), at)


__all__ = ["ACTION", "FOLDER", "MAX_AGE_SECONDS", "PlayRequest", "read_request", "write_request"]
