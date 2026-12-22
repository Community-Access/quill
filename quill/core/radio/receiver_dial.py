"""The dial of a remote receiver: steps, band edges, and what is said.

Phase 1 of #5028 (FM-DX).  This module is wx-free and makes no network calls.
It is the whole *policy* of tuning a receiver from the keyboard, and none of
the plumbing:

* **Steps.**  The arrow keys move by the band's real increment (0.1 MHz on
  FM, so 98.5 goes to 98.6), a bigger step takes a whole megahertz, and the
  band edges are one key away.  A frequency that is not on the grid snaps to
  the next grid point in the direction of travel, so the dial never skips a
  station by stepping over it.
* **Band limits** come from the server's own ``/static_data`` when it states
  them, and from the standard FM broadcast band when it does not.
* **What is allowed** follows :class:`~quill.core.radio.receivers.ReceiverAccess`:
  a receiver whose guest tuning is allowed plays *and* tunes; any other
  receiver that is not marked denied plays and never receives a tune command.
* **What is said** is one sentence per *settled* tune -- frequency, then the
  station name when the receiver reports one, then signal -- and never what the
  screen reader already says (GATE-13).
* **Consent** is remembered per receiver, only when the listener ticks the box,
  in ``radio_receiver_consent.json``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path

from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverLiveState,
    RemoteReceiver,
)
from quill.core.storage import read_json_strict, write_json_atomic

__all__ = [
    "BIG_STEP_MHZ",
    "FM_BAND",
    "FM_STEP_MHZ",
    "SETTLE_MS",
    "FrequencyDial",
    "band_from_static_data",
    "consent_path",
    "forget_consent",
    "format_frequency",
    "is_consent_remembered",
    "listen_policy",
    "remember_consent",
    "tuned_sentence",
]

#: Standard FM broadcast band, used when the server states no limits.
FM_BAND = ReceiverBand(Decimal("87.5"), Decimal("108.0"), ("FM",))
FM_STEP_MHZ = Decimal("0.1")
BIG_STEP_MHZ = Decimal("1")
#: How long a key must be left alone before a tune is sent.  Holding an arrow
#: moves the dial on screen and in speech-free silence, and sends one command
#: when it stops, so a held key never floods an operator's server.
SETTLE_MS = 450


def format_frequency(mhz: Decimal) -> str:
    """``98.5`` -> ``"98.5 MHz"``; always at least one decimal, never exponent."""
    text = f"{mhz.normalize():f}"
    if "." not in text:
        text += ".0"
    return f"{text} MHz"


@dataclass(frozen=True, slots=True)
class FrequencyDial:
    """An immutable dial position; every move returns a new one."""

    frequency_mhz: Decimal
    minimum_mhz: Decimal = FM_BAND.minimum_mhz
    maximum_mhz: Decimal = FM_BAND.maximum_mhz
    step_mhz: Decimal = FM_STEP_MHZ
    big_step_mhz: Decimal = BIG_STEP_MHZ

    def clamp(self, value: Decimal) -> Decimal:
        return max(self.minimum_mhz, min(self.maximum_mhz, value))

    def within_band(self, value: Decimal) -> bool:
        return self.minimum_mhz <= value <= self.maximum_mhz

    def moved(self, direction: int, *, big: bool = False) -> tuple[FrequencyDial, bool]:
        """Step up (``direction > 0``) or down; the bool is True at a band edge.

        At an edge the dial stays where it is: it never wraps, because a wrap
        would be a long silent jump nobody asked for.
        """
        step = self.big_step_mhz if big else self.step_mhz
        current = self.frequency_mhz
        if direction > 0:
            target = (current // step + 1) * step
        else:
            remainder = current % step
            target = current - (remainder if remainder else step)
        clamped = self.clamp(target)
        at_edge = clamped != target or clamped == (
            self.maximum_mhz if direction > 0 else self.minimum_mhz
        )
        if clamped == current:
            return self, True
        return replace(self, frequency_mhz=clamped), at_edge

    def edge(self, *, high: bool) -> FrequencyDial:
        return replace(self, frequency_mhz=self.maximum_mhz if high else self.minimum_mhz)

    def refusal(self, value: Decimal) -> str:
        """Why *value* cannot be set, or ``""`` when it can."""
        if self.within_band(value):
            return ""
        return (
            f"{format_frequency(value)} is outside this receiver's band, "
            f"{format_frequency(self.minimum_mhz)} to {format_frequency(self.maximum_mhz)}."
        )


def band_from_static_data(payload: object) -> ReceiverBand | None:
    """The server's own tuning limits from its ``/static_data`` JSON, if stated.

    FM-DX webservers report ``tuningLimit`` with ``tuningLowerLimit`` and
    ``tuningUpperLimit`` in MHz.  Anything absent, malformed, inverted or
    outside 1 kHz to 300 MHz is ignored -- a receiver is untrusted, so the
    caller falls back to the standard FM band rather than believing nonsense.
    """
    if not isinstance(payload, Mapping):
        return None
    if payload.get("tuningLimit") not in (True, 1, "1", "true"):
        return None
    try:
        low = Decimal(str(payload["tuningLowerLimit"]))
        high = Decimal(str(payload["tuningUpperLimit"]))
    except (KeyError, InvalidOperation, ValueError, TypeError):
        return None
    if not (Decimal("0.001") <= low < high <= Decimal("300")):
        return None
    return ReceiverBand(low.normalize(), high.normalize(), ("FM",))


def listen_policy(receiver: RemoteReceiver) -> tuple[bool, bool, str]:
    """``(can_listen, can_tune, reason)`` for a receiver's access state.

    Denied receivers do neither.  Unknown and listen-only receivers play but
    never receive a tune command; only ``ALLOWED`` tunes.
    """
    if receiver.access is ReceiverAccess.DENIED:
        return False, False, "This operator does not permit guests. Choose another receiver."
    if receiver.offline:
        return False, False, "This receiver is offline."
    if receiver.access is ReceiverAccess.ALLOWED:
        return True, True, ""
    if receiver.access is ReceiverAccess.LISTEN_ONLY:
        return True, False, "This operator only permits listening, so tuning is unavailable."
    return True, False, "Tuning permission could not be confirmed, so this receiver only plays."


def tuned_sentence(state: ReceiverLiveState, *, receiver_name: str = "") -> str:
    """One spoken sentence for a settled tune: frequency, station, signal.

    The receiver's name is not repeated on a retune (the person chose it); pass
    it only for the first announcement after Listen.
    """
    if state.frequency_mhz is None:
        return "The receiver did not report a frequency."
    if state.mode:
        # A shortwave receiver: kHz and the mode, which is half of what a tune is.
        from quill.core.radio.hf_dial import format_khz, mode_profile

        profile = mode_profile(state.mode)
        parts = [format_khz(state.frequency_mhz), profile.label if profile else state.mode]
    else:
        parts = [format_frequency(state.frequency_mhz)]
    if state.station_name:
        parts.append(state.station_name)
    if state.signal_dbm is not None:
        # FM-DX's unit (dBf or dBuV) varies and is not reported, so none is
        # claimed; a receiver that does state one (Kiwi: dBm) says it.
        unit = f" {state.signal_unit}" if state.signal_unit else ""
        parts.append(f"signal strength {state.signal_dbm.normalize():f}{unit}")
    sentence = ", ".join(parts)
    if receiver_name:
        return f"Listening to {receiver_name}. {sentence}."
    return f"{sentence}."


# --- consent ---------------------------------------------------------------


def consent_path(data_dir: Path) -> Path:
    return data_dir / "radio_receiver_consent.json"


def _load_consent(data_dir: Path) -> list[str]:
    try:
        raw = read_json_strict(consent_path(data_dir), [], expected_type=list)
    except Exception:  # noqa: BLE001 - an unreadable file is simply "no consent"
        return []
    return [item for item in raw if isinstance(item, str) and item]


def is_consent_remembered(data_dir: Path, identity: str) -> bool:
    return bool(identity) and identity in _load_consent(data_dir)


def remembered_identities(data_dir: Path) -> tuple[str, ...]:
    """Every receiver the listener ticked Remember for (what Find Elsewhere may look at)."""
    return tuple(_load_consent(data_dir))


def remember_consent(data_dir: Path, identity: str) -> bool:
    if not identity:
        return False
    kept = _load_consent(data_dir)
    if identity not in kept:
        kept.append(identity)
    try:
        write_json_atomic(consent_path(data_dir), sorted(kept))
    except (OSError, TypeError, ValueError):
        return False
    return True


def forget_consent(data_dir: Path, identity: str) -> bool:
    kept = [item for item in _load_consent(data_dir) if item != identity]
    try:
        write_json_atomic(consent_path(data_dir), sorted(kept))
    except (OSError, TypeError, ValueError):
        return False
    return True
