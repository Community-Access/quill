from __future__ import annotations

import errno
import json
import logging
import os
import tempfile
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError

logger = logging.getLogger(__name__)

# On Windows os.replace can transiently fail with PermissionError when another
# process (an antivirus scanner, a backup agent, or a screen reader's file hook)
# briefly holds the destination open. Retry a few times with a short backoff
# before giving up so a normal save is not lost to a momentary lock.
_REPLACE_MAX_ATTEMPTS = 5
_REPLACE_RETRY_DELAY = 0.05

_TRANSIENT_LOCK_ERRNOS = frozenset({
    errno.EACCES,
    errno.EAGAIN,
    errno.EBUSY,
    getattr(errno, "EWOULDBLOCK", errno.EAGAIN),
})


def retry_on_transient_lock[T](
    action: Callable[[], T],
    *,
    max_attempts: int = _REPLACE_MAX_ATTEMPTS,
    delay: float = _REPLACE_RETRY_DELAY,
) -> T:
    """Run ``action``, retrying on a transient Windows file-lock error.

    Shared by :func:`_atomic_replace` (single-file saves) and
    ``core.data_location``'s directory-tree move, both of which can hit a
    destination momentarily held open by an antivirus scanner or backup
    agent.
    """
    last_error: OSError | None = None
    for attempt in range(max_attempts):
        try:
            return action()
        except OSError as error:
            if not isinstance(error, PermissionError) and error.errno not in _TRANSIENT_LOCK_ERRNOS:
                raise
            last_error = error
            if attempt + 1 < max_attempts:
                time.sleep(delay)
    assert last_error is not None
    raise last_error


class PathEscapeError(CodedError):
    """Raised when a write target resolves outside its permitted base directory."""

    code = "QUILL-STORAGE-PATH-ESCAPE"


def resolve_within(base: Path, candidate: Path) -> Path:
    """Resolve ``candidate`` and confirm it stays inside ``base``.

    Returns the resolved candidate path. Raises :class:`PathEscapeError` when the
    candidate would escape ``base`` (for example through a ``..`` segment or an
    absolute path), so persistence writers can never be tricked into writing
    outside the application data area.
    """

    base_resolved = base.resolve()
    candidate_resolved = candidate.resolve()
    if candidate_resolved != base_resolved and base_resolved not in candidate_resolved.parents:
        raise PathEscapeError(f"Refusing to write outside {base_resolved}: {candidate_resolved}")
    return candidate_resolved


def _atomic_replace(temp_path: Path, path: Path) -> None:
    """Replace ``path`` with ``temp_path``, retrying transient Windows locks.

    On Windows the destination can be briefly held open by an antivirus
    scanner, a backup agent, or a screen reader's file hook. We retry on
    ``PermissionError`` and on ``OSError`` with the transient sharing-
    violation / lock-violation errnos (ERROR_SHARING_VIOLATION,
    ERROR_LOCK_VIOLATION) so a normal save is not lost to a momentary lock.
    """
    retry_on_transient_lock(lambda: temp_path.replace(path))


def read_text_retrying(path: Path, encoding: str = "utf-8") -> str:
    """Read ``path`` as text, retrying a transient Windows lock like a save does.

    A scanner or backup agent can hold a file it just watched being replaced.
    Writes already ride that out (:func:`_atomic_replace`); a reader that gave
    up at once and treated the store as empty would then save that emptiness
    back over every entry the file held. A missing file still raises
    ``FileNotFoundError`` immediately.
    """
    return retry_on_transient_lock(lambda: path.read_text(encoding=encoding))


def read_json_or_default(path: Path, default: Any) -> Any:
    """Read a JSON file, returning ``default`` when it is missing or unreadable.

    A present-but-corrupt file (malformed JSON, bad encoding, or an I/O error)
    returns ``default`` rather than raising, so one bad config file can never
    crash a load path or startup. The corruption is logged. Callers that hold
    *important* user config (settings, keymap) additionally quarantine the bad
    file before resetting -- see ``quill.core.migration_backup.backup_corrupt_file``.
    """
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as file_handle:
            return json.load(file_handle)
    except (ValueError, OSError) as exc:
        logger.warning("read_json: %s is unreadable (%s); using default", path, exc)
        return default


def read_json(path: Path, default: Any) -> Any:
    """Backward-compatible name for :func:`read_json_or_default`.

    New read-modify-write callers should use :func:`read_json_strict` instead.
    """
    return read_json_or_default(path, default)


class StoreUnreadableError(CodedError):
    """A store file exists but cannot be read (locked, damaged, wrong shape).

    Raised by :func:`read_json_strict` so a read-modify-write caller stops
    instead of saving "nothing" over the user's real data (review #2799).
    ``damaged`` is True when the bytes were read but are not valid (the caller
    may quarantine the file); False for a read failure such as a sharing
    violation (the file is fine -- leave it exactly as it is).
    """

    code = "QUILL-STORAGE-UNREADABLE"

    def __init__(self, message: str, *, damaged: bool = False) -> None:
        super().__init__(message)
        self.damaged = damaged


def read_json_strict(
    path: Path,
    default: Any,
    *,
    expected_type: type[Any] | tuple[type[Any], ...] | None = None,
) -> Any:
    """Read JSON; *default* only when the file is absent.

    Unlike :func:`read_json` a file that exists but cannot be read or parsed
    raises :class:`StoreUnreadableError`, so the caller can refuse to write.
    Shape checking is opt-in: supply *expected_type* when the caller knows
    the required top-level JSON shape.
    Use this for every read that is followed by a save of the same store.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return default
    except UnicodeDecodeError as exc:
        raise StoreUnreadableError(
            f"{path.name} is not valid text; it was left as it is.", damaged=True
        ) from exc
    except OSError as exc:
        raise StoreUnreadableError(
            f"{path.name} could not be read right now ({exc.strerror or exc}); "
            "it was left as it is.",
        ) from exc
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise StoreUnreadableError(
            f"{path.name} is damaged; it was left as it is.", damaged=True
        ) from exc
    if expected_type is not None and not isinstance(data, expected_type):
        raise StoreUnreadableError(
            f"{path.name} has the wrong JSON shape; it was left as it is.",
            damaged=True,
        )
    return data


def quarantine_damaged(path: Path) -> Path | None:
    """Rename a damaged store to ``<name>.bad-<n>`` and return the new path.

    For a caller that decides to start fresh after :class:`StoreUnreadableError`
    with ``damaged=True``: the user's bytes are kept, never overwritten.
    """
    for number in range(1, 1000):
        target = path.with_name(f"{path.name}.bad-{number}")
        if not target.exists():
            try:
                path.replace(target)
            except OSError:
                return None
            return target
    return None


def update_json_atomic(path: Path, default: Any, change: Callable[[Any], Any]) -> Any:
    """Read strictly, apply *change* to the value, write it back atomically.

    Raises :class:`StoreUnreadableError` (nothing written) when the file exists
    but cannot be read. Returns the value written.
    """
    new = change(read_json_strict(path, default))
    write_json_atomic(path, new)
    return new


def write_json_atomic(
    path: Path, data: Any, *, base: Path | None = None, sort_keys: bool = True
) -> None:
    """Write *data* as JSON via a temp file and ``os.replace``.

    *sort_keys* is on by default so files diff cleanly; pass False when the
    order of the keys is itself the data (a least-recently-used list).
    """
    if base is not None:
        # Write to the *resolved* path, not the caller's original: validating one
        # path and then writing another leaves a TOCTOU gap (a symlink/``..`` in
        # the original could still point outside ``base``).
        path = resolve_within(base, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Use a UUID-named temp file in the same directory so concurrent writers
    # cannot collide on a fixed name like path.suffix + ".tmp".
    fd, raw_temp = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=f".{uuid.uuid4().hex}.tmp",
        dir=path.parent,
    )
    temp_path = Path(raw_temp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as file_handle:
            json.dump(data, file_handle, indent=2, sort_keys=sort_keys, ensure_ascii=False)
            file_handle.write("\n")
            file_handle.flush()
            os.fsync(file_handle.fileno())
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    from quill.core import custom_data_ownership

    receipt = custom_data_ownership.prepare(path, temp_path)
    try:
        _atomic_replace(temp_path, path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    custom_data_ownership.commit(receipt)


def write_text_atomic(
    path: Path,
    text: str,
    *,
    encoding: str = "utf-8",
    newline: str = "",
    base: Path | None = None,
) -> None:
    """Atomically write *text* to *path* (temp file + ``os.replace``).

    The text/binary-document counterpart to :func:`write_json_atomic`. A crash or
    interruption mid-write leaves the previous file intact rather than a
    truncated file at the final path — important both for the user's real
    document (``write_text_document``) and for the autosave snapshot that
    recovery scans as the newest ``.snap`` (``autosave_document``), where a
    partial write would otherwise become the recovery source.

    *newline* is passed straight to the open file (``""`` disables Python's
    universal-newline translation so the caller's already-normalized text is
    written byte-for-byte).
    """
    if base is not None:
        # Write to the resolved path (see write_json_atomic): closes the TOCTOU
        # gap between validating and writing.
        path = resolve_within(base, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=f".{uuid.uuid4().hex}.tmp",
        dir=path.parent,
    )
    temp_path = Path(raw_temp)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline=newline) as file_handle:
            file_handle.write(text)
            file_handle.flush()
            os.fsync(file_handle.fileno())
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    try:
        _atomic_replace(temp_path, path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise


def write_bytes_atomic(path: Path, data: bytes, *, base: Path | None = None) -> None:
    """Atomically write raw *data* to *path* (temp file + ``os.replace``).

    The binary counterpart to :func:`write_text_atomic`, added for rich-mode
    autosave snapshots (RTF bytes): a truncated newest snapshot must never
    become the recovery source.
    """
    if base is not None:
        # Write to the resolved path (see write_json_atomic): closes the TOCTOU
        # gap between validating and writing.
        path = resolve_within(base, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=f".{uuid.uuid4().hex}.tmp",
        dir=path.parent,
    )
    temp_path = Path(raw_temp)
    try:
        with os.fdopen(fd, "wb") as file_handle:
            file_handle.write(data)
            file_handle.flush()
            os.fsync(file_handle.fileno())
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    try:
        _atomic_replace(temp_path, path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
