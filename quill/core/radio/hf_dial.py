"""The dial of a shortwave receiver: modes, steps, bands and what is said.

Phase 2 of #5028 (KiwiSDR).  wx-free, no network.  The FM dial in
:mod:`quill.core.radio.receiver_dial` steps 0.1 MHz and knows one mode; a
shortwave receiver has a *mode* (AM, single sideband, CW, narrow FM), and the
right step depends on it: broadcast AM sits on a 9 kHz grid in most of the
world and 10 kHz in the Americas, single sideband is tuned in 1 kHz steps, and
CW by 100 Hz.  This module is that table, plus the ordinary band plan a
listener jumps around by (the shortwave broadcast bands and the amateur bands)
and the one sentence said when a tune has settled.

The passbands are the defaults the public ``kiwiclient`` source uses for each
mode (``low_cut`` and ``high_cut`` in Hz relative to the carrier).  Band
edges are the usual published allocations; they are a convenience for jumping
about, never a limit, because the receiver's own advertised range is what
bounds the dial.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from quill.core.radio.receiver_dial import FrequencyDial
from quill.core.radio.receivers import ReceiverBand

__all__ = [
    "AM_STEPS_KHZ",
    "DEFAULT_AM_STEP_KHZ",
    "HF_BANDS",
    "HF_MODES",
    "HfBand",
    "ModeProfile",
    "bands_for",
    "dial_for",
    "format_khz",
    "mode_profile",
    "parse_tune_text",
    "next_mode",
    "start_frequency",
    "step_band",
]

_KHZ = Decimal("0.001")
AM_STEPS_KHZ: tuple[int, ...] = (9, 10)
DEFAULT_AM_STEP_KHZ = 9


@dataclass(frozen=True, slots=True)
class ModeProfile:
    """One receive mode: its Kiwi name, how it is said, its grid and passband."""

    key: str
    label: str
    step_khz: Decimal
    big_step_khz: Decimal
    low_hz: int
    high_hz: int
    #: Broadcast AM follows the regional 9 or 10 kHz grid rather than ``step_khz``.
    broadcast_grid: bool = False


HF_MODES: tuple[ModeProfile, ...] = (
    ModeProfile("am", "AM", Decimal(5), Decimal(50), -4900, 4900, broadcast_grid=True),
    ModeProfile("amn", "AM narrow", Decimal(5), Decimal(50), -2500, 2500, broadcast_grid=True),
    ModeProfile("sam", "synchronous AM", Decimal(5), Decimal(50), -4900, 4900, broadcast_grid=True),
    ModeProfile("usb", "USB", Decimal(1), Decimal(10), 300, 2700),
    ModeProfile("lsb", "LSB", Decimal(1), Decimal(10), -2700, -300),
    ModeProfile("cw", "CW", Decimal("0.1"), Decimal(1), 300, 700),
    ModeProfile("cwn", "CW narrow", Decimal("0.1"), Decimal(1), 470, 530),
    ModeProfile("nbfm", "narrow FM", Decimal(5), Decimal(25), -6000, 6000),
)
_BY_KEY = {profile.key: profile for profile in HF_MODES}
_BY_KEY["nfm"] = _BY_KEY["nbfm"]  # the receiver dialog and the directory both say NFM


def mode_profile(mode: str) -> ModeProfile | None:
    """The profile for a mode named in any case (``"USB"``, ``"usb"``), or None."""
    return _BY_KEY.get(str(mode).strip().lower())


def next_mode(mode: str, direction: int) -> str:
    """The next (``direction > 0``) or previous mode key; wraps, because a mode list is a ring."""
    keys = [profile.key for profile in HF_MODES]
    current = str(mode).strip().lower()
    index = keys.index(current) if current in keys else 0
    return keys[(index + (1 if direction > 0 else -1)) % len(keys)]


def dial_for(
    frequency_mhz: Decimal,
    band: ReceiverBand,
    mode: str,
    *,
    am_step_khz: int = DEFAULT_AM_STEP_KHZ,
) -> FrequencyDial:
    """A dial at *frequency_mhz* with *mode*'s step grid, inside *band*."""
    profile = mode_profile(mode) or HF_MODES[0]
    step = Decimal(am_step_khz) if profile.broadcast_grid else profile.step_khz
    big = Decimal(am_step_khz) * 10 if profile.broadcast_grid else profile.big_step_khz
    return FrequencyDial(
        frequency_mhz,
        band.minimum_mhz,
        band.maximum_mhz,
        step * _KHZ,
        big * _KHZ,
    )


def format_khz(mhz: Decimal) -> str:
    """``7.2`` MHz -> ``"7200 kHz"``; whole kHz stay whole, never an exponent."""
    khz = (mhz * 1000).normalize()
    return f"{khz:f} kHz"


@dataclass(frozen=True, slots=True)
class HfBand:
    name: str
    low_khz: Decimal
    high_khz: Decimal
    mode: str
    kind: str


def _b(name: str, low: str, high: str, mode: str, kind: str) -> HfBand:
    return HfBand(name, Decimal(low), Decimal(high), mode, kind)


#: Broadcast bands (AM) and amateur bands (the conventional sideband), by start.
HF_BANDS: tuple[HfBand, ...] = tuple(
    sorted(
        (
            _b("longwave broadcast", "153", "279", "am", "broadcast"),
            _b("medium wave broadcast", "531", "1701", "am", "broadcast"),
            _b("160 metre amateur", "1800", "2000", "lsb", "amateur"),
            _b("120 metre broadcast", "2300", "2495", "am", "broadcast"),
            _b("90 metre broadcast", "3200", "3400", "am", "broadcast"),
            _b("80 metre amateur", "3500", "4000", "lsb", "amateur"),
            _b("75 metre broadcast", "3900", "4000", "am", "broadcast"),
            _b("60 metre broadcast", "4750", "5060", "am", "broadcast"),
            _b("60 metre amateur", "5351.5", "5366.5", "usb", "amateur"),
            _b("49 metre broadcast", "5900", "6200", "am", "broadcast"),
            _b("41 metre broadcast", "7200", "7450", "am", "broadcast"),
            _b("40 metre amateur", "7000", "7300", "lsb", "amateur"),
            _b("31 metre broadcast", "9400", "9900", "am", "broadcast"),
            _b("30 metre amateur", "10100", "10150", "cw", "amateur"),
            _b("25 metre broadcast", "11600", "12100", "am", "broadcast"),
            _b("22 metre broadcast", "13570", "13870", "am", "broadcast"),
            _b("20 metre amateur", "14000", "14350", "usb", "amateur"),
            _b("19 metre broadcast", "15100", "15800", "am", "broadcast"),
            _b("17 metre amateur", "18068", "18168", "usb", "amateur"),
            _b("16 metre broadcast", "17480", "17900", "am", "broadcast"),
            _b("15 metre amateur", "21000", "21450", "usb", "amateur"),
            _b("13 metre broadcast", "21450", "21850", "am", "broadcast"),
            _b("12 metre amateur", "24890", "24990", "usb", "amateur"),
            _b("11 metre broadcast", "25670", "26100", "am", "broadcast"),
            _b("10 metre amateur", "28000", "29700", "usb", "amateur"),
        ),
        key=lambda band: (band.low_khz, band.name),
    )
)


def bands_for(receiver_band: ReceiverBand | None) -> tuple[HfBand, ...]:
    """The bands that lie wholly inside the receiver's advertised range."""
    if receiver_band is None:
        return HF_BANDS
    low = receiver_band.minimum_mhz * 1000
    high = receiver_band.maximum_mhz * 1000
    return tuple(band for band in HF_BANDS if band.low_khz >= low and band.high_khz <= high)


def step_band(frequency_mhz: Decimal, direction: int, bands: tuple[HfBand, ...]) -> HfBand | None:
    """The next band start above, or the previous below, the current frequency.

    Inside a band, "previous" returns to that band's own start first.  None at
    either end of the plan, so the dial never wraps silently.
    """
    khz = frequency_mhz * 1000
    if direction > 0:
        ahead = [band for band in bands if band.low_khz > khz]
        return min(ahead, key=lambda band: (band.low_khz, band.name)) if ahead else None
    behind = [band for band in bands if band.low_khz < khz]
    return max(behind, key=lambda band: (band.low_khz, band.name)) if behind else None


def start_frequency(receiver_band: ReceiverBand | None) -> tuple[Decimal, str]:
    """Where a fresh listen starts: ``(MHz, mode key)``.

    The 41 metre broadcast band when the receiver covers it, else the first
    band of the plan it does cover, else the bottom of its range in AM.
    """
    bands = bands_for(receiver_band)
    for band in bands:
        if band.name == "41 metre broadcast":
            return band.low_khz / 1000, band.mode
    if bands:
        return bands[0].low_khz / 1000, bands[0].mode
    if receiver_band is not None:
        return receiver_band.minimum_mhz, "am"
    return Decimal("7.2"), "am"


def parse_tune_text(text: str, *, khz_dial: bool) -> tuple[Decimal | None, str | None]:
    """A typed tune, ``(MHz or None, mode key or None)``.

    ``"7200"`` is kHz on a shortwave dial and MHz on an FM one; a unit
    (``9.7 MHz``) always wins; a trailing mode word (``7200 lsb``) selects the
    mode.  None for the frequency means it could not be read.
    """
    from quill.core.radio.receivers import parse_frequency

    words = str(text or "").split()
    mode: str | None = None
    if khz_dial and len(words) > 1:
        profile = mode_profile(words[-1])
        if profile is not None:
            mode = profile.key
            words = words[:-1]
    return parse_frequency(" ".join(words), default_khz=khz_dial), mode
