from __future__ import annotations

import logging
from datetime import UTC, datetime
from hashlib import sha1
from pathlib import Path
from uuid import UUID

from quill.core.document import Document
from quill.core.paths import app_data_dir

_log = logging.getLogger(__name__)


def autosave_document(document: Document, session_id: str, max_snapshots: int = 10) -> Path:
    UUID(session_id)
    autosave_root = app_data_dir() / "autosave" / session_id
    autosave_root.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    key = _document_key(document)
    # Always carry a zero-padded counter suffix so that, when two saves land in
    # the same microsecond stamp (the Windows clock is coarse), the filenames
    # still sort in write order. A bare "{key}-{stamp}.snap" would sort *after*
    # "{key}-{stamp}-000.snap" because '.' > '-', which previously made
    # latest_autosave return the older snapshot.
    counter = 0
    target = autosave_root / f"{key}-{stamp}-{counter:03d}.snap"
    while target.exists():
        counter += 1
        target = autosave_root / f"{key}-{stamp}-{counter:03d}.snap"
    # Write atomically (temp + os.replace) so a crash or interruption mid-write
    # can't leave a truncated snapshot at the final path — that partial file
    # would sort as the newest .snap and become the recovery source, so the
    # user would recover a half-written document instead of the last good one.
    from quill.core.storage import write_text_atomic

    # Always UTF-8, never document.encoding: a snapshot is a recovery-only
    # artifact with no round-trip-fidelity requirement (unlike the real save
    # path's BRF byte-for-byte contract), and recovery.read_recovery_snapshot
    # always decodes it as UTF-8. A narrower document.encoding (e.g. "ascii"
    # for a BRF read) would raise UnicodeEncodeError the moment the in-memory
    # text gained a character outside that range -- crashing autosave itself.
    write_text_atomic(target, document.text, encoding="utf-8", newline="")
    _note_source(autosave_root, key, document)

    snapshots = sorted(autosave_root.glob(f"{key}-*.snap"), reverse=True)
    _prune(snapshots[max_snapshots:])
    return target


def autosave_rich_document(
    document: Document, session_id: str, rtf_bytes: bytes, max_snapshots: int = 10
) -> Path:
    """Snapshot a rich-mode document's RTF bytes alongside the text snapshot.

    Rich mode (One Editor, Every Format) keeps real formatting in the native
    control; the plain-text ``.snap`` alone would recover the words but lose
    the formatting. The ``.rtfsnap`` carries the full RTF; recovery restores it
    through the surface's ``set_rtf`` when the recovered file is rich.
    Atomic for the same reason the text snapshot is: a truncated newest
    snapshot must never become the recovery source.
    """
    UUID(session_id)
    autosave_root = app_data_dir() / "autosave" / session_id
    autosave_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    key = _document_key(document)
    counter = 0
    target = autosave_root / f"{key}-{stamp}-{counter:03d}.rtfsnap"
    while target.exists():
        counter += 1
        target = autosave_root / f"{key}-{stamp}-{counter:03d}.rtfsnap"
    from quill.core.storage import write_bytes_atomic

    write_bytes_atomic(target, rtf_bytes)
    snapshots = sorted(autosave_root.glob(f"{key}-*.rtfsnap"), reverse=True)
    _prune(snapshots[max_snapshots:])
    return target


def _prune(stale: list[Path]) -> None:
    """Remove old snapshots. The new one is already safe on disk, so a file
    another program holds open (antivirus, backup) is left for the next prune
    rather than reported as a failed autosave (#2643)."""
    for path in stale:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            _log.debug("Could not remove old autosave %s: %s", path.name, exc)


def latest_rich_autosave(document: Document, session_id: str) -> Path | None:
    """The newest ``.rtfsnap`` for this document in this session, or None."""
    UUID(session_id)
    autosave_root = app_data_dir() / "autosave" / session_id
    if not autosave_root.exists():
        return None
    snapshots = sorted(autosave_root.glob(f"{_document_key(document)}-*.rtfsnap"), reverse=True)
    return snapshots[0] if snapshots else None


def latest_autosave(document: Document, session_id: str) -> Path | None:
    UUID(session_id)
    autosave_root = app_data_dir() / "autosave" / session_id
    if not autosave_root.exists():
        return None
    snapshots = sorted(autosave_root.glob(f"{_document_key(document)}-*.snap"), reverse=True)
    if not snapshots:
        return None
    return snapshots[0]


def _note_source(autosave_root: Path, key: str, document: Document) -> None:
    """Record which file a snapshot key stands for, once per session (FUX-05).

    The key is a hash of the path, so without this a recovery offer could only
    say "the latest autosave snapshot" -- never *which* document it was, and
    never compare it with the file on disk. Written once, beside the
    snapshots, and best-effort: a missing note costs a name, never a snapshot.
    """
    note = autosave_root / f"{key}.json"
    if note.exists():
        return
    from quill.core.storage import write_json_atomic

    try:
        original = str(document.path.resolve()) if document.path else ""
        write_json_atomic(note, {"original_path": original})
    except (OSError, ValueError):
        pass


def snapshot_source(snapshot: Path) -> str | None:
    """The file *snapshot* is a copy of: a path, "" for untitled, None if unknown.

    None means the snapshot was written by a build that kept no note, so
    nothing can be said about which document it was.
    """
    import json

    key = snapshot.name.split("-", 1)[0]
    note = snapshot.parent / f"{key}.json"
    try:
        payload = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    original = payload.get("original_path")
    return original if isinstance(original, str) else None


def _document_key(document: Document) -> str:
    seed = str(document.path.resolve()) if document.path else "untitled"
    return sha1(seed.encode("utf-8")).hexdigest()


#: The document key an untitled document snapshots under. A constant, because
#: :func:`_document_key` seeds on the literal ``"untitled"`` when a document has
#: no path -- which is what lets recovery tell a scratch window's snapshot from a
#: file's without opening either (``recover_untitled_documents``).
UNTITLED_KEY = sha1(b"untitled").hexdigest()


def is_untitled_snapshot(path: Path) -> bool:
    """Whether *path* is a snapshot of a document that never had a file."""
    return path.name.startswith(f"{UNTITLED_KEY}-")


def prune_stale_autosave(keep_days: int, now: float | None = None) -> int:
    """Delete autosave directories nobody can come back to. Returns how many.

    One directory per session, and nothing ever removed one: this machine had
    thirteen, the oldest eighty-six days old, holding snapshots of sessions that
    ended cleanly months ago. Only the *previous* session is ever offered back
    (:func:`quill.core.recovery.begin_session`), so every older directory is
    unreachable by design -- it is not a safety net, it is the lint left behind
    by one.

    ``keep_days`` of 0 or less keeps everything, which is what QUILL did until
    2026-09-21. Never raises: housekeeping that can fail a launch is worse than
    housekeeping that does not happen.
    """
    if keep_days <= 0:
        return 0
    import shutil
    import time as _time

    moment = _time.time() if now is None else now
    cutoff = moment - keep_days * 86400.0
    root = app_data_dir() / "autosave"
    removed = 0
    try:
        candidates = [entry for entry in root.iterdir() if entry.is_dir()]
    except OSError:
        return 0
    for directory in candidates:
        try:
            # The newest thing inside, not the directory's own mtime: on
            # Windows a directory's mtime moves when a file is *deleted* from
            # it, so a session pruned by max_snapshots would look freshly used.
            newest = max(
                (child.stat().st_mtime for child in directory.iterdir()),
                default=directory.stat().st_mtime,
            )
        except OSError:
            continue
        if newest >= cutoff:
            continue
        try:
            shutil.rmtree(directory)
        except OSError:
            continue
        removed += 1
    return removed
