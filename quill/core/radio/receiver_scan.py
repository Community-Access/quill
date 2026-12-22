"""Scanning a receiver and finding a station on other receivers (#5028 phase 3).

wx-free and network-free: this module decides *what* to look at and *how to
say what was found*; the sessions that connect live in
``quill.ui.radio.receiver_scan``.

**How scanning meets slots and the opens-per-minute backstop** (the decision
the Phase 2 hand-off asked for):

* **Scan** moves along one receiver the listener is already connected to.  It
  holds the one slot already held, opens no connection of its own, and sends at
  most one tune per :data:`SCAN_DWELL_SECONDS`, so the six-opens-a-minute
  backstop in the relay is untouched.  It steps through saved presets or
  explicitly requested mode-grid
  positions in the current band, at most
  :data:`SCAN_MAX_STEPS` of them, stops on the first signal at or above the
  threshold, and stops at once when the listener tunes by hand, stops
  listening or presses Stop Scan.
* **Find a station elsewhere** is the only feature that opens connections on
  its own.  It looks only at receivers the listener already said yes to
  (remembered consent), strictly one at a time, at most
  :data:`FIND_MAX_RECEIVERS` per run, holding each for a short settle and
  closing it before the next; a receiver is not looked at again for
  :data:`PROBE_COOLDOWN_SECONDS`, so repeated runs cannot hammer an operator.
  It never runs in parallel, never auto-connects to the best one (it only says
  which is best), is off in Safe Mode, and a shared-tuner receiver (FM-DX) is
  never probed because moving it disturbs every other listener.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal

from quill.core.radio.hf_dial import format_khz, mode_profile, parse_tune_text
from quill.core.radio.receiver_adapter import ReceiverAdapter
from quill.core.radio.receiver_dial import FrequencyDial
from quill.core.radio.receiver_presets import StoredReceiverPreset
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverType,
    RemoteReceiver,
)

__all__ = [
    "FIND_MAX_RECEIVERS",
    "PROBE_COOLDOWN_SECONDS",
    "SCAN_DWELL_SECONDS",
    "SCAN_MAX_STEPS",
    "Reading",
    "Sighting",
    "CooldownLedger",
    "find_candidates",
    "find_sentences",
    "parse_find_query",
    "scan_signal_threshold",
    "scan_targets",
    "band_scan_targets",
]

#: Seconds on each preset while scanning: long enough for the AGC and S-meter to
#: settle, and it caps the tune rate at about thirty a minute.
SCAN_DWELL_SECONDS = 2.0
SCAN_MAX_STEPS = 32
FIND_MAX_RECEIVERS = 6
PROBE_COOLDOWN_SECONDS = 60.0
#: How many results are spoken; the rest are counted.
FIND_SPOKEN = 3

#: A scan stops on a signal at or above these, by the unit the receiver reports.
#: S9 is -73 dBm on shortwave, so -85 is a clearly audible signal.  The OpenWebRX
#: figure is unverified (its S-meter scale is the receiver's own), so it is the
#: more conservative of the two.
_THRESHOLDS: dict[str, Decimal] = {"dBm": Decimal(-85), "dB": Decimal(-60)}


def scan_signal_threshold(unit: str) -> Decimal | None:
    """The level a scan stops at for *unit*, or None when the unit is not understood."""
    return _THRESHOLDS.get(unit)


@dataclass(frozen=True, slots=True)
class Reading:
    """Where one receiver was looked at and what it heard."""

    frequency_mhz: Decimal
    mode: str
    signal: Decimal
    unit: str


@dataclass(frozen=True, slots=True)
class Sighting:
    receiver: RemoteReceiver
    reading: Reading


def scan_targets(
    presets: Iterable[StoredReceiverPreset],
    receiver_identity: str,
    band: ReceiverBand | None,
    *,
    limit: int = SCAN_MAX_STEPS,
) -> tuple[StoredReceiverPreset, ...]:
    """The presets saved for this receiver that lie inside its band, in saved order."""
    chosen: list[StoredReceiverPreset] = []
    for preset in presets:
        if preset.receiver_identity != receiver_identity:
            continue
        if band is not None and not band.minimum_mhz <= preset.frequency_mhz <= band.maximum_mhz:
            continue
        chosen.append(preset)
        if len(chosen) >= limit:
            break
    return tuple(chosen)


def band_scan_targets(
    dial: FrequencyDial,
    receiver_identity: str,
    mode: str,
    *,
    limit: int = SCAN_MAX_STEPS,
) -> tuple[StoredReceiverPreset, ...]:
    """Sweep upward from the next mode-grid position; never wrap or exceed the cap."""
    if (
        not all(
            value.is_finite()
            for value in (dial.frequency_mhz, dial.minimum_mhz, dial.maximum_mhz, dial.step_mhz)
        )
        or dial.step_mhz <= 0
        or not dial.within_band(dial.frequency_mhz)
    ):
        return ()
    chosen: list[StoredReceiverPreset] = []
    for _ in range(max(0, min(limit, SCAN_MAX_STEPS))):
        moved, edge = dial.moved(1)
        if moved == dial:
            break
        dial = moved
        chosen.append(
            StoredReceiverPreset(receiver_identity, "band sweep", dial.frequency_mhz, mode)
        )
        if edge:
            break
    return tuple(chosen)


class CooldownLedger:
    """Remembers when a receiver was last probed, in memory, so runs cannot hammer one."""

    def __init__(
        self,
        seconds: float = PROBE_COOLDOWN_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._seconds = seconds
        self._clock = clock
        self._last: dict[str, float] = {}

    def _now(self) -> float:
        return float(self._clock())

    def allowed(self, identity: str) -> bool:
        last = self._last.get(identity)
        return last is None or self._now() - last >= self._seconds

    def mark(self, identity: str) -> None:
        self._last[identity] = self._now()


def find_candidates(
    receivers: Iterable[RemoteReceiver],
    *,
    consented: Iterable[str],
    adapter_for: Callable[[ReceiverType], ReceiverAdapter | None],
    frequency_mhz: Decimal,
    mode: str,
    exclude: str = "",
    ledger: CooldownLedger | None = None,
    limit: int = FIND_MAX_RECEIVERS,
) -> tuple[RemoteReceiver, ...]:
    """Receivers worth a short look: consented, per-listener, covering the frequency.

    A receiver whose protocol has a shared tuner (FM-DX) or no audio protocol
    Radio speaks (WebSDR) is never a candidate.  Offline or tuning-denied
    receivers are left out.  Order is the caller's order; the result is capped.
    """
    wanted = {key.casefold() for key in consented}
    found: list[RemoteReceiver] = []
    for receiver in receivers:
        if receiver.identity == exclude or receiver.identity.casefold() not in wanted:
            continue
        if receiver.offline or receiver.access is ReceiverAccess.DENIED:
            continue
        adapter = adapter_for(receiver.receiver_type)
        if adapter is None or not adapter.playable or not adapter.per_listener:
            continue
        if receiver.receiver_type is ReceiverType.FM_DX:
            continue
        if adapter.modes and mode.upper() not in {item.upper() for item in adapter.modes}:
            continue
        band = receiver.band
        if band is not None and not band.minimum_mhz <= frequency_mhz <= band.maximum_mhz:
            continue
        if ledger is not None and not ledger.allowed(receiver.identity):
            continue
        found.append(receiver)
        if len(found) >= limit:
            break
    return tuple(found)


def parse_find_query(
    text: str,
    presets: Iterable[StoredReceiverPreset],
    *,
    default_mode: str = "am",
) -> tuple[Decimal, str, str] | None:
    """A station name or a frequency -> ``(MHz, mode key, label)``, or None.

    A name is matched against the listener's own saved presets (case-blind,
    whole text first, then as a part); anything else is read as a frequency, in
    kHz unless a unit is given, with an optional trailing mode (``5975 am``).
    """
    query = " ".join(str(text or "").split())
    if not query:
        return None
    needle = query.casefold()
    saved = list(presets)
    for preset in saved:
        if preset.name.casefold() == needle:
            return preset.frequency_mhz, _mode_key(preset.mode, default_mode), preset.name
    for preset in saved:
        if needle in preset.name.casefold():
            return preset.frequency_mhz, _mode_key(preset.mode, default_mode), preset.name
    mhz, mode = parse_tune_text(query, khz_dial=True)
    if mhz is None or mhz <= 0:
        return None
    return mhz, mode or _mode_key("", default_mode), ""


def _mode_key(mode: str, default: str) -> str:
    profile = mode_profile(mode) or mode_profile(default)
    return profile.key if profile is not None else default


def _level(value: Decimal, unit: str) -> str:
    text = f"{value.normalize():f}".replace("-", "minus ")
    return f"{text} {unit}".strip()


def find_sentences(
    sightings: Iterable[Sighting],
    *,
    here: Reading | None,
    spoken: int = FIND_SPOKEN,
) -> list[str]:
    """One sentence per best candidate, strongest first; a closing count if more.

    Only a reading in the same unit as *here* is called better or worse than
    it: dBm and OpenWebRX's dB are different scales, and comparing them would
    be inventing a number.
    """
    ranked = sorted(
        sightings,
        key=lambda item: (item.reading.unit != "dBm", -item.reading.signal),
    )
    if not ranked:
        return []
    sentences: list[str] = []
    for sighting in ranked[:spoken]:
        reading = sighting.reading
        profile = mode_profile(reading.mode)
        label = profile.label if profile is not None else reading.mode
        text = (
            f"{sighting.receiver.name}: {format_khz(reading.frequency_mhz)} {label}, "
            f"{_level(reading.signal, reading.unit)}"
        )
        if here is not None and here.unit == reading.unit:
            delta = reading.signal - here.signal
            if delta > 0:
                text += f", {delta.normalize():f} better than here"
            elif delta < 0:
                text += f", {(-delta).normalize():f} weaker than here"
            else:
                text += ", the same as here"
        sentences.append(text + ".")
    extra = len(ranked) - len(sentences)
    if extra > 0:
        sentences.append(f"{extra} more heard it too.")
    return sentences
