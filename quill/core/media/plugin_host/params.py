"""The model under the accessible plugin parameter editor (``winamp.md`` 5.4).

Player never needs a plugin's own window: VST3 plugins publish every
parameter -- name, unit, range, step count and their own value text -- and
this model turns that list into what the editor shows. It is wx-free; the
dialog (Phase 1) builds one control per :class:`ParameterInfo` by its
:attr:`~ParameterInfo.kind`, names it with the plugin's own parameter name,
and shows the plugin's own value text.

The model talks to a :class:`ParameterSource` -- the helper process in
Player, a fake in tests -- and never to pedalboard directly.
"""

from __future__ import annotations

import enum
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Protocol

#: Small and big steps for a continuous parameter, as fractions of its range.
SMALL_STEP = 0.01
BIG_STEP = 0.10
#: A parameter with this many steps or fewer, and more than two, is a choice list.
MAX_CHOICE_STEPS = 64

# Names that mean "the plugin has nothing to say here" (OSARA hides the same).
_JUNK_NAME = re.compile(r"^\s*(?:-+|#?\d+|p\d+|param(?:eter)?\s*\d+|)\s*$", re.IGNORECASE)
# Host plumbing some wrappers publish as parameters; not a listener's setting.
_HOST_KEYS = frozenset({"buffer_size_frames", "sample_rate_frames"})


class ParameterKind(enum.Enum):
    """Which control the editor builds."""

    CONTINUOUS = "continuous"  # a slider, by small and big steps
    SWITCH = "switch"  # a checkbox
    CHOICE = "choice"  # a choice list of the plugin's own words


@dataclass(frozen=True)
class ParameterInfo:
    """One parameter as the plugin describes it, and its value now."""

    key: str
    name: str
    normalized: float
    text: str
    label: str = ""
    minimum: float | None = None
    maximum: float | None = None
    steps: int = 0
    choices: tuple[str, ...] = ()
    automatable: bool = True
    boolean: bool = False

    @property
    def kind(self) -> ParameterKind:
        if self.boolean or self.steps == 2:
            return ParameterKind.SWITCH
        if 2 < self.steps <= MAX_CHOICE_STEPS:
            return ParameterKind.CHOICE
        return ParameterKind.CONTINUOUS

    @property
    def hidden(self) -> bool:
        """Hidden unless "Show hidden parameters" is on (junk, or not automatable)."""
        return not self.automatable or self.key in _HOST_KEYS or bool(_JUNK_NAME.match(self.name))

    @property
    def value_words(self) -> str:
        """The plugin's own text for the value, with its unit: ``"-6.0 dB"``."""
        text = _tidy(self.text.strip()) or f"{round(self.normalized * 100)} percent"
        return _with_unit(text, self.label)

    @property
    def help_text(self) -> str:
        """Generated F1 help: the plugin supplies none of its own."""
        if self.kind is ParameterKind.SWITCH:
            return f"{self.name}: on or off, now {self.value_words}."
        if self.kind is ParameterKind.CHOICE and self.choices:
            return f"{self.name}: one of {len(self.choices)} choices, now {self.value_words}."
        low, high = _range_words(self.minimum, self.label), _range_words(self.maximum, self.label)
        if low and high:
            return f"{self.name}: {low} to {high}, now {self.value_words}."
        return f"{self.name}: now {self.value_words}."

    @classmethod
    def from_wire(cls, row: Mapping[str, object]) -> ParameterInfo:
        """Read one row of the helper's ``params`` event."""
        key = row.get("key")
        if not isinstance(key, str) or not key:
            raise ValueError("A parameter needs a key.")
        normalized = row.get("normalized", 0.0)
        steps = row.get("steps", 0)
        choices = row.get("choices", ())
        return cls(
            key=key,
            name=str(row.get("name") or key),
            normalized=clamp(float(normalized) if isinstance(normalized, (int, float)) else 0.0),
            text=str(row.get("text") or ""),
            label=str(row.get("label") or ""),
            minimum=_finite(row.get("min")),
            maximum=_finite(row.get("max")),
            steps=int(steps) if isinstance(steps, int) and steps >= 0 else 0,
            choices=tuple(str(c) for c in choices) if isinstance(choices, (list, tuple)) else (),
            automatable=bool(row.get("automatable", True)),
            boolean=bool(row.get("boolean", False)),
        )


class ParameterSource(Protocol):
    """Where the values live: the helper process, or a fake."""

    def describe(self) -> list[ParameterInfo]: ...

    def set_normalized(self, key: str, value: float) -> ParameterInfo:
        """Set *key* and return it as the plugin now reports it (its own text)."""
        ...


def clamp(value: float) -> float:
    if math.isnan(value):
        return 0.0
    return min(1.0, max(0.0, value))


def _finite(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def _range_words(value: float | None, label: str) -> str:
    return "" if value is None else _with_unit(f"{value:g}", label)


def _with_unit(text: str, label: str) -> str:
    """``"6 dB"``, ``"80%"``, ``"2.0:1"``: a word unit gets a space, a symbol does not."""
    unit = label.strip()
    if not unit or text.endswith(unit):
        return text
    return f"{text} {unit}" if unit[0].isalnum() else f"{text}{unit}"


_PADDED_NUMBER = re.compile(r"-?\d+\.\d{4,}")


def _tidy(text: str) -> str:
    """``"80.000000"`` -> ``"80"``: zero padding a reader would read out, digit by digit.

    Only four or more decimals are touched, so a plugin's deliberate ``"0.40"``
    stays, and a real ``"30.000002"`` keeps every digit.
    """
    if _PADDED_NUMBER.fullmatch(text) and text.endswith("0"):
        return text.rstrip("0").rstrip(".")
    return text


class ParameterEditorModel:
    """One plugin's parameters, as the editor sees and changes them."""

    def __init__(self, plugin_name: str, source: ParameterSource) -> None:
        self.plugin_name = plugin_name
        self._source = source
        self._params: dict[str, ParameterInfo] = {p.key: p for p in source.describe()}
        self._opened: dict[str, float] = self.snapshot()
        self.show_hidden = False

    # -- reading ----------------------------------------------------------
    @property
    def surface_help(self) -> str:
        """The editor's authored F1 help (5.4)."""
        return (
            f"Parameters of {self.plugin_name}, in the plugin's own words. Values change as you "
            "move; Escape restores the values from when you opened this."
        )

    def parameters(self, filter_text: str = "") -> list[ParameterInfo]:
        """Parameters in the plugin's order: visible ones, narrowed by *filter_text*."""
        words = filter_text.casefold().split()
        return [
            p
            for p in self._params.values()
            if (self.show_hidden or not p.hidden) and all(w in p.name.casefold() for w in words)
        ]

    def get(self, key: str) -> ParameterInfo:
        return self._params[key]

    def snapshot(self) -> dict[str, float]:
        """Every parameter's normalized value (a preset's ``values``)."""
        return {key: p.normalized for key, p in self._params.items()}

    @property
    def changed(self) -> bool:
        return self.snapshot() != self._opened

    # -- changing ---------------------------------------------------------
    def set_normalized(self, key: str, value: float) -> ParameterInfo:
        info = self._source.set_normalized(key, clamp(value))
        self._params[key] = info
        return info

    def step(self, key: str, direction: int, *, big: bool = False) -> ParameterInfo:
        """Arrow keys (and Page Up/Down with *big*): one step up or down."""
        p = self._params[key]
        sign = 1 if direction > 0 else -1
        if p.kind is ParameterKind.SWITCH:
            return self.set_normalized(key, 1.0 if sign > 0 else 0.0)
        if p.kind is ParameterKind.CHOICE:
            last = p.steps - 1
            index = round(p.normalized * last) + sign * (max(1, last // 4) if big else 1)
            return self.set_normalized(key, min(last, max(0, index)) / last)
        return self.set_normalized(key, p.normalized + sign * (BIG_STEP if big else SMALL_STEP))

    def to_end(self, key: str, *, high: bool) -> ParameterInfo:
        """Home and End: the ends of the range."""
        return self.set_normalized(key, 1.0 if high else 0.0)

    def choose(self, key: str, index: int) -> ParameterInfo:
        """Pick choice *index* of a choice (or switch) parameter."""
        p = self._params[key]
        last = max(1, (p.steps or 2) - 1)
        return self.set_normalized(key, min(last, max(0, index)) / last)

    def apply_values(self, values: Mapping[str, float]) -> list[str]:
        """Set every known key in *values* (a preset); return the keys skipped."""
        skipped = []
        for key, value in values.items():
            if key in self._params:
                self.set_normalized(key, value)
            else:
                skipped.append(key)
        return skipped

    def refresh(self, rows: Iterable[ParameterInfo]) -> None:
        """Take the plugin's word for every value in *rows* (after a state restore)."""
        for row in rows:
            if row.key in self._params:
                self._params[row.key] = row

    def revert(self) -> None:
        """Escape: put back every value from when the editor opened."""
        for key, value in self._opened.items():
            if self._params[key].normalized != value:
                self.set_normalized(key, value)

    def accept(self) -> None:
        """OK: the current values become the ones Escape would return to."""
        self._opened = self.snapshot()


def index_parameters(rows: Iterable[Mapping[str, object]]) -> list[ParameterInfo]:
    """Every row of a ``params`` event, skipping any the model cannot read."""
    out: list[ParameterInfo] = []
    for row in rows:
        try:
            out.append(ParameterInfo.from_wire(row))
        except (ValueError, TypeError):
            continue
    return out


def with_value(info: ParameterInfo, normalized: float, text: str) -> ParameterInfo:
    """*info* after a change, with the plugin's text for it."""
    return replace(info, normalized=clamp(normalized), text=text)


__all__ = [
    "BIG_STEP",
    "SMALL_STEP",
    "ParameterEditorModel",
    "ParameterInfo",
    "ParameterKind",
    "ParameterSource",
    "clamp",
    "index_parameters",
    "with_value",
]
