"""Versioned presentation metadata on real saved writing-session files only.

No engine/task state, approvals or worker resume. Raw placement on disk is
preserved by normal conversation saves, even when an older/future metadata
version cannot be interpreted. Explicit placement edits refuse such metadata.
The lock serializes the existing in-process session writer and these edits;
this is not a cross-process transaction or exactly-once external notifier.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock
from typing import Any

from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

PLACEMENT_KEY = "task_placement"
_VERSION = 1
_LOCK = RLock()
_FIELDS = {"version", "pinned", "settled", "snoozed_until"}


@dataclass(frozen=True, slots=True)
class SavedTaskPlacement:
    pinned: bool = False
    settled: bool = False
    snoozed_until: datetime | None = None

    def __post_init__(self) -> None:
        if type(self.pinned) is not bool or type(self.settled) is not bool:
            raise ValueError("Placement flags must be booleans.")
        until = self.snoozed_until
        if until is not None and (
            not isinstance(until, datetime) or until.utcoffset() is None or self.settled
        ):
            raise ValueError("A snoozed conversation needs a time zone and cannot be settled.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": _VERSION,
            "pinned": self.pinned,
            "settled": self.settled,
            "snoozed_until": (
                self.snoozed_until.astimezone(UTC).isoformat() if self.snoozed_until else None
            ),
        }

    @classmethod
    def from_dict(cls, raw: Any) -> SavedTaskPlacement:
        if (
            not isinstance(raw, dict)
            or set(raw) != _FIELDS
            or type(raw["version"]) is not int
            or raw["version"] != _VERSION
        ):
            raise ValueError("Unsupported saved placement; the original metadata was retained.")
        stamp = raw["snoozed_until"]
        if stamp is not None and not isinstance(stamp, str):
            raise ValueError("Invalid snooze time.")
        return cls(
            pinned=raw["pinned"],
            settled=raw["settled"],
            snoozed_until=datetime.fromisoformat(stamp) if stamp is not None else None,
        )

    def label(self) -> str:
        if self.snoozed_until is not None:
            return "Snoozed until " + self.snoozed_until.astimezone().strftime("%Y-%m-%d %H:%M %Z")
        if self.settled:
            return "Settled"
        return "Pinned" if self.pinned else ""


def placement_from_payload(payload: dict[str, Any]) -> SavedTaskPlacement | None:
    """Unknown/damaged metadata is not applied to the saved list or deleted."""
    if PLACEMENT_KEY not in payload:
        return SavedTaskPlacement()
    try:
        return SavedTaskPlacement.from_dict(payload[PLACEMENT_KEY])
    except (ValueError, TypeError, OverflowError):
        return None


def save_conversation_payload(path: Path, payload: dict[str, Any]) -> None:
    """The existing conversation writer must not overwrite a newer placement."""
    with _LOCK:
        if path.is_symlink():
            raise OSError("The saved conversation is a symbolic link; it was left as is.")
        try:
            current = read_json_strict(path, default=None, expected_type=dict)
        except StoreUnreadableError as error:
            raise OSError(str(error)) from error  # existing writer callers catch OSError
        if current is not None and current.get("schema_version", 1) != 1:
            raise OSError("Unsupported conversation version; it was left as is.")
        if current is not None and PLACEMENT_KEY in current:
            if current.get("session_id") != payload.get("session_id"):
                raise OSError("Copied placement belongs to another saved conversation; left as is.")
            payload = {**payload, PLACEMENT_KEY: current[PLACEMENT_KEY]}
        write_json_atomic(path, payload)


def delete_conversation_payload(path: Path) -> bool:
    with _LOCK:
        try:
            path.unlink()
        except FileNotFoundError:
            return False
        return True


def _existing(path: Path, session_id: str) -> tuple[dict[str, Any], SavedTaskPlacement]:
    from quill.core.ai.sessions import WritingSession

    if path.is_symlink() or path.name != f"{session_id}.json":
        raise ValueError("The saved conversation identity changed.")
    payload = read_json_strict(path, default=None, expected_type=dict)
    if (
        payload is None
        or type(payload.get("schema_version")) is not int
        or payload["schema_version"] != 1
        or payload.get("session_id") != session_id
    ):
        raise ValueError("This exact saved conversation is missing or unsupported.")
    # Reject a malformed history before writing presentation metadata over it.
    # Existing loader can repair/default fields for reading; an edit needs a
    # lossless original snapshot. Top-level extensions remain untouched.
    session = WritingSession.from_dict(payload)
    original = session.to_dict()
    if any(key not in payload or payload[key] != value for key, value in original.items()):
        raise ValueError("Saved conversation needs repair; it was left as is.")
    placement = placement_from_payload(payload)
    if placement is None:
        raise ValueError("Unsupported saved placement; the original metadata was retained.")
    return payload, placement


def edit_placement(
    path: Path,
    session_id: str,
    placement: SavedTaskPlacement,
    *,
    now: datetime,
    approved: bool,
    open_ids: frozenset[str],
) -> None:
    """Explicit owner edit of a closed, exact existing saved conversation only."""
    if not approved or session_id in open_ids:
        raise PermissionError("Select and explicitly edit a closed saved conversation.")
    if now.utcoffset() is None:
        raise ValueError("Current time needs a time zone.")
    if placement.snoozed_until is not None and placement.snoozed_until <= now:
        raise ValueError("Snooze until a future date and time.")
    with _LOCK:
        payload, _ = _existing(path, session_id)
        payload[PLACEMENT_KEY] = placement.to_dict()
        write_json_atomic(path, payload, base=path.parent)


def take_due_snooze(
    path: Path,
    session_id: str,
    *,
    now: datetime,
    notifications_enabled: bool,
    open_ids: frozenset[str],
) -> bool:
    """Claim a due reminder once, durably before notification; never resume work."""
    if not notifications_enabled or session_id in open_ids:
        return False
    if now.utcoffset() is None:
        raise ValueError("Current time needs a time zone.")
    with _LOCK:
        payload, placement = _existing(path, session_id)
        if placement.snoozed_until is None or placement.snoozed_until > now:
            return False
        payload[PLACEMENT_KEY] = replace(placement, snoozed_until=None).to_dict()
        write_json_atomic(path, payload, base=path.parent)
        return True
