"""Read ``features.json`` without ever saving over a file that failed to read (#2643).

:class:`quill.core.features.FeatureManager` used to load with the lenient
``read_json``, so a file held by a backup agent for a moment -- or one that was
damaged -- loaded as the defaults, and the next ``save()`` replaced the user's
profile with them. Here a damaged file is moved aside first (its bytes kept as
``features.json.bad-<n>``), and a file that could not be *read* is left exactly
as it is and marks the session as unable to save. Kept out of ``features.py``
so that module stays inside its size budget.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.storage import StoreUnreadableError, quarantine_damaged, read_json_strict

logger = logging.getLogger(__name__)

_TRUE_WORDS = frozenset({"true", "1", "yes", "on"})
_FALSE_WORDS = frozenset({"false", "0", "no", "off", ""})
_MISSING = object()


class FeatureStoreUnavailableError(CodedError, OSError):
    """``save()`` refused: ``features.json`` could not be read at load time.

    An ``OSError`` so the callers that already absorb a failed write absorb
    this too, instead of a refusal reaching the user as a crash.
    """

    code = "QUILL-CORE-FEATURES-STORE-UNAVAILABLE"


class FeatureProfileReadError(CodedError, OSError):
    """A feature profile file that could not be read at all (not a format error)."""

    code = "QUILL-CORE-FEATURES-PROFILE-UNREADABLE"


def read_features_store(path: Path) -> tuple[dict[str, Any], bool]:
    """Return ``(raw, savable)`` for ``features.json``.

    ``savable`` is False only when the file exists and could not be read (a
    sharing violation, a permissions error) or was damaged and could not be
    moved aside: saving the defaults then would destroy the user's profile.
    """

    try:
        raw = read_json_strict(path, default={})
    except StoreUnreadableError as exc:
        if exc.damaged:
            return _start_fresh(path, str(exc))
        logger.warning("features: %s Using defaults and not saving over it.", exc)
        return {}, False
    if not isinstance(raw, dict):
        return _start_fresh(path, f"{path.name} is not a JSON object.")
    return raw, True


def _start_fresh(path: Path, why: str) -> tuple[dict[str, Any], bool]:
    moved = quarantine_damaged(path)
    if moved is None:
        logger.warning("features: %s It could not be moved aside, so it is not saved over.", why)
        return {}, False
    logger.warning("features: %s Kept it as %s and started from defaults.", why, moved.name)
    return {}, True


def refused_save(path: Path) -> FeatureStoreUnavailableError:
    """Log and return the error ``save()`` raises after a failed load."""

    message = (
        f"{path.name} could not be read when QUILL started, so it was not saved "
        "over; the feature settings in it are unchanged. Restart QUILL to try again."
    )
    logger.warning("features: %s", message)
    return FeatureStoreUnavailableError(message)


def coerce_bool(value: object, default: bool) -> bool:
    """A JSON flag as a bool: ``"false"`` is False, an unknown value is ``default``."""

    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in _TRUE_WORDS:
            return True
        if text in _FALSE_WORDS:
            return False
    return default


def read_profile_file(path: Path) -> object:
    """Read a ``.qpf`` profile; an I/O failure raises :class:`FeatureProfileReadError`.

    Damaged content returns None, which the importer reports as "not a feature
    profile" -- a different problem from a file that could not be opened.
    """

    try:
        raw = read_json_strict(path, default=_MISSING)
    except StoreUnreadableError as exc:
        if exc.damaged:
            return None
        raise FeatureProfileReadError(str(exc)) from exc
    if raw is _MISSING:
        raise FeatureProfileReadError(f"{path.name} was not found.")
    return raw


def profile_import_failure(error: Exception, name: str) -> str:
    """The status line for a failed profile import: says which kind of failure."""

    if isinstance(error, OSError):
        return (
            f"Could not open {name}: the file could not be read. "
            "Check that it is not open in another program, then try again."
        )
    return f"Could not read a feature profile from {name}"
