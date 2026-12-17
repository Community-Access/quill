"""How far a speed key goes, and how fast the family may play -- for every app at once.

Two family-wide choices, kept in one small file (``playback_speed.json``) in
the shared data folder, the way Slider Keys is (:mod:`quill.core.slider_key_layout`):
they are choices about how a listener likes speed to behave, not about one
app, so changing them in Quill Radio changes them in QUILL Cast at the next key
press. Read with a modification-time check, so a key press costs a ``stat``.

* **Speed steps** -- how far Speed Up and Speed Down move:
  quarter steps (0.25, the default), "Fine speed steps (0.05)", a step of the
  listener's own (0.01 to 1), or a percentage of the current speed.
* **Fastest speed** -- the top of the scale: 5 by default, anything up to 100.

**Who starts on fine steps.** QUILL Cast's keys have always moved by 0.05; the
rest of the family moved by quarters or by a list. So when no choice has been
written yet, somebody whose data folder already holds Cast's library
(``podcasts_library.json``) starts on Fine and keeps exactly the steps they
know; everybody else starts on Quarter. The library file is the signal because
it is the one thing only listening in Cast (or in QUILL's podcasts, which is
the same player) creates and keeps; a Cast speed off the quarter grid would
miss everybody still at 1x. The decision is written down the first time it is
made, so installing Cast later never moves anybody's keys.

wx-free, strict-typed.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.media import speed_scale

__all__ = [
    "CAST_LIBRARY_FILE",
    "CUSTOM",
    "FILE_NAME",
    "FINE",
    "PERCENT",
    "QUARTER",
    "STEP_MODES",
    "SpeedPrefs",
    "clamp_custom_step",
    "clamp_percent",
    "current",
    "describe_fastest",
    "describe_steps",
    "next_speed",
    "save",
    "step_label",
    "with_steps",
]

FILE_NAME = "playback_speed.json"

#: QUILL Cast's library: present means this person already listens in Cast.
CAST_LIBRARY_FILE = "podcasts_library.json"

QUARTER = "quarter"
FINE = "fine"
CUSTOM = "custom"
PERCENT = "percent"

#: ``(value, what a chooser lists)``, the default first. The one table every app's
#: Speed Steps chooser reads, so the wording is never retyped.
STEP_MODES: tuple[tuple[str, str], ...] = (
    (QUARTER, "Quarter steps (0.25), the default"),
    (FINE, "Fine speed steps (0.05)"),
    (CUSTOM, "A step of your own, from 0.01 to 1"),
    (PERCENT, "A percentage of the current speed, such as 10 percent"),
)

_MODES = frozenset(value for value, _label in STEP_MODES)


def clamp_custom_step(value: object) -> float:
    """A step of the listener's own: from 0.01 to 1, two decimals (0.1 if unreadable)."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.1
    if number != number:  # NaN
        return 0.1
    return round(max(0.01, min(1.0, number)), 2)


def clamp_percent(value: object) -> float:
    """A percentage step: from 1 to 100, one decimal (10 if unreadable)."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 10.0
    if number != number:  # NaN
        return 10.0
    return round(max(1.0, min(100.0, number)), 1)


@dataclass(frozen=True, slots=True)
class SpeedPrefs:
    """The family's two speed choices (and the amounts the step modes use)."""

    step_mode: str = QUARTER
    custom_step: float = 0.1
    percent: float = 10.0
    fastest: float = speed_scale.SPEED_MAX

    def normalized(self) -> SpeedPrefs:
        return SpeedPrefs(
            step_mode=self.step_mode if self.step_mode in _MODES else QUARTER,
            custom_step=clamp_custom_step(self.custom_step),
            percent=clamp_percent(self.percent),
            fastest=speed_scale.clamp_fastest(self.fastest),
        )

    def step(self) -> float:
        """How far one key press moves the speed (0 in percent mode)."""
        if self.step_mode == FINE:
            return speed_scale.FINE_STEP
        if self.step_mode == CUSTOM:
            return clamp_custom_step(self.custom_step)
        if self.step_mode == PERCENT:
            return 0.0
        return speed_scale.LIST_STEP


_cache: dict[Path, tuple[float, SpeedPrefs]] = {}


def _from_raw(raw: object) -> SpeedPrefs:
    if not isinstance(raw, dict):
        return SpeedPrefs()
    return SpeedPrefs(
        step_mode=str(raw.get("step_mode", QUARTER)),
        custom_step=raw.get("custom_step", 0.1),  # type: ignore[arg-type]
        percent=raw.get("percent", 10.0),  # type: ignore[arg-type]
        fastest=raw.get("fastest", speed_scale.SPEED_MAX),  # type: ignore[arg-type]
    ).normalized()


def _first_choice(data_dir: Path) -> SpeedPrefs:
    """The choice for somebody who has never made one (see the module docstring)."""
    cast_listener = (data_dir / CAST_LIBRARY_FILE).is_file()
    return SpeedPrefs(step_mode=FINE if cast_listener else QUARTER)


def current(data_dir: Path) -> SpeedPrefs:
    """The family's choices; the first-run choice, written down, when none exists."""
    path = data_dir / FILE_NAME
    try:
        stamp = path.stat().st_mtime
    except OSError:
        prefs = _first_choice(data_dir)
        try:
            save(data_dir, prefs)
        except OSError:
            pass  # a read-only folder: decide again next time, the same way
        return prefs
    cached = _cache.get(path)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return SpeedPrefs()
    prefs = _from_raw(raw)
    _cache[path] = (stamp, prefs)
    return prefs


def save(data_dir: Path, prefs: SpeedPrefs) -> None:
    """Record *prefs* for every app. Raises ``OSError``."""
    from quill.core.storage import write_json_atomic

    clean = prefs.normalized()
    write_json_atomic(
        data_dir / FILE_NAME,
        {
            "version": 1,
            "step_mode": clean.step_mode,
            "custom_step": clean.custom_step,
            "percent": clean.percent,
            "fastest": clean.fastest,
        },
    )
    _cache.pop(data_dir / FILE_NAME, None)


def with_steps(prefs: SpeedPrefs, mode: str, amount: float | None = None) -> SpeedPrefs:
    """*prefs* with a new step mode (and its amount, for Custom and Percent)."""
    if mode == CUSTOM and amount is not None:
        return replace(prefs, step_mode=mode, custom_step=clamp_custom_step(amount)).normalized()
    if mode == PERCENT and amount is not None:
        return replace(prefs, step_mode=mode, percent=clamp_percent(amount)).normalized()
    return replace(prefs, step_mode=mode).normalized()


def next_speed(prefs: SpeedPrefs, current_speed: float, direction: int) -> float:
    """Where one press of Speed Up (*direction* > 0) or Speed Down goes from here."""
    clean = prefs.normalized()
    return speed_scale.step_speed(
        current_speed,
        direction,
        step=clean.step() or speed_scale.LIST_STEP,
        percent=clean.percent if clean.step_mode == PERCENT else 0.0,
        fastest=clean.fastest,
    )


def step_label(prefs: SpeedPrefs) -> str:
    """The step in force, as words: "0.25", "0.05", "0.1", "10 percent"."""
    clean = prefs.normalized()
    if clean.step_mode == PERCENT:
        return f"{clean.percent:g} percent"
    return f"{clean.step():g}"


def describe_steps(prefs: SpeedPrefs) -> str:
    """The sentence said when the speed steps are chosen."""
    clean = prefs.normalized()
    if clean.step_mode == PERCENT:
        return f"Speed keys now move by {clean.percent:g} percent of the current speed."
    return f"Speed keys now move by {clean.step():g}."


def describe_fastest(prefs: SpeedPrefs) -> str:
    """The sentence said when the Fastest speed is chosen."""
    return f"Fastest speed is now {prefs.normalized().fastest:g} times."
