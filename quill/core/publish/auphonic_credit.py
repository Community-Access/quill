"""Credit check before an Auphonic upload (#2180): pure, wx-free, no network.

Auphonic bills processing time, and a production costs at least three minutes
(:data:`MINIMUM_SECONDS`). Before anything is uploaded the run compares the
balance with what the file will cost, so a person is told *before* a long
upload that it would be refused -- and a batch stops at the first shortfall
rather than uploading the rest into the same refusal.

Rules, each from the Accessible Auphonic comparison (#2200):

* The estimate is the file's length; for a multitrack production it is the
  **longest** track, because the tracks are mixed, not added.
* A balance Auphonic did not report is *unknown*, never zero: unknown never
  blocks (the service itself still decides), and the words say so.
* Credits are hours, as :class:`quill.core.publish.auphonic_account.AccountDetails`
  already treats them (unverified against the live service, see the PRD).
* Audio a preset adds (intro, outro) is not in the estimate; the words say
  "at least".
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

#: Auphonic bills every production for at least this long.
MINIMUM_SECONDS = 180.0


@dataclass(frozen=True, slots=True)
class CreditCheck:
    """The verdict for one production."""

    enough: bool
    message: str
    needed_hours: float = 0.0
    balance_hours: float | None = None


def estimate_seconds(durations: Iterable[float | None], *, multitrack: bool) -> float | None:
    """What a production will cost in seconds; ``None`` when no length is known.

    Separate files are one production each and are estimated one at a time, so
    this takes the lengths of **one production's** inputs: the longest for a
    multitrack mix, the only one otherwise. Unreadable lengths (``None`` or
    not positive) are ignored; if none is readable the estimate is unknown.
    """
    known = [float(d) for d in durations if d is not None and math.isfinite(d) and d > 0]
    if not known:
        return None
    return max(known) if multitrack else sum(known)


def billed_seconds(estimate: float | None) -> float:
    """The estimate raised to Auphonic's three-minute minimum."""
    return max(
        estimate if estimate is not None and math.isfinite(estimate) else 0.0, MINIMUM_SECONDS
    )


def _minutes(seconds: float) -> str:
    whole = max(1, round(seconds / 60))
    return f"{whole} minute{'s' if whole != 1 else ''}"


def _hours_words(hours: float) -> str:
    return _minutes(hours * 3600) if hours < 1 else f"{hours:.1f} hours"


def check_credit(
    balance_hours: float | None, estimate: float | None, *, name: str = "this production"
) -> CreditCheck:
    """May *name* be sent? An unknown balance is allowed, and says so."""
    needed = billed_seconds(estimate)
    needed_hours = needed / 3600
    if balance_hours is None or not math.isfinite(balance_hours):
        return CreditCheck(
            True,
            "Auphonic did not say how many credits are left, so QUILL cannot check; "
            "Auphonic will refuse it if there are too few.",
            needed_hours,
            None,
        )
    if balance_hours * 3600 + 1e-6 >= needed:
        return CreditCheck(True, "", needed_hours, balance_hours)
    basis = "its length" if estimate else "Auphonic's three-minute minimum"
    return CreditCheck(
        False,
        f"{name} needs at least {_minutes(needed)} of Auphonic credit ({basis}), and your "
        f"account has {_hours_words(max(balance_hours, 0.0))} left. Nothing was uploaded, "
        "so nothing was used.",
        needed_hours,
        balance_hours,
    )


def probe_seconds(path: Path) -> float | None:
    """A file's length through ffprobe (any format, unlike WAV-only estimates)."""
    from quill.core.audio.media_probe import probe

    try:
        length = probe(path).duration_s
    except Exception:  # noqa: BLE001 - an unreadable file simply has no estimate
        return None
    return length if math.isfinite(length) and length > 0 else None


def seconds_for(
    paths: Iterable[Path],
    *,
    multitrack: bool,
    measure: Callable[[Path], float | None] = probe_seconds,
) -> float | None:
    """:func:`estimate_seconds` over files, measured with *measure*."""
    return estimate_seconds([measure(p) for p in paths], multitrack=multitrack)
