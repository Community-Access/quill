"""An ordered, bounded live chain. A document supplies choices, never filter text."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from quill.core.media.dsp import EQ_PRESETS, DspSettings, Equalizer, build_audio_filters
from quill.core.quillins.player import checked_filter, is_player_id

# Stable identifiers and indices form the file format. Append new choices at the end.
_STRENGTH = ("light", "medium", "strong")
EQ_NAMES = tuple(EQ_PRESETS)
EFFECTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "equalizer": ("Equalizer", EQ_NAMES),
    "boost": ("Volume boost", ("3 dB", "6 dB")),
    "normalize": ("Normalize loudness", ("even levels", "broadcast")),
    "silence": ("Skip silence", ("one second", "half a second", "two seconds")),
    "compressor": ("Compressor", _STRENGTH),
    "speech": ("Speech clarity", ("clearer voice", "soften S sounds")),
    "bass": ("Bass boost", _STRENGTH),
    "width": ("Stereo width", ("narrow", "wide", "extra wide")),
    "mono": ("Mono", ("both channels", "left only", "right only")),
    "crossfeed": ("Headphone crossfeed", ("standard", "gentle", "strong")),
    "vocals": ("Vocal reduction", ("partial", "centre cancel")),
    "room": ("Reverb", ("small room", "hall", "large hall")),
    "balance": ("Balance", ("left 50%", "left 25%", "centre", "right 25%", "right 50%")),
}
DEFAULTS = {"equalizer": 1, "compressor": 1, "width": 1, "balance": 2}
_BAD = "The effects settings were not recognized."
_STEREO = "aformat=channel_layouts=stereo,"


@dataclass(frozen=True, slots=True)
class Effect:
    key: str
    choice: int = 0
    gains: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or (
            self.key not in EFFECTS and not is_player_id(self.key)
        ):
            raise ValueError(_BAD)
        if type(self.choice) is not int or not 0 <= self.choice < len(self.options):
            raise ValueError(_BAD)
        if self.gains and (
            self.key != "equalizer"
            or len(self.gains) != 10
            or any(type(g) is not int or not -12 <= g <= 12 for g in self.gains)
        ):
            raise ValueError(_BAD)

    @property
    def options(self) -> tuple[str, ...]:
        return EFFECTS[self.key][1] if self.key in EFFECTS else ("plugin",)

    def title(self, plugins: Mapping[str, str] | None = None) -> str:
        if self.key in EFFECTS:
            return EFFECTS[self.key][0]
        return (plugins or {}).get(self.key) or self.key.rsplit(".", 1)[-1] + " (plugin off)"

    @property
    def label(self) -> str:
        value = "custom" if self.gains else self.options[self.choice]
        return f"{self.title()}, {value}"

    def data(self) -> list[object]:
        return [self.key, self.choice, list(self.gains)]

    @classmethod
    def read(cls, data: Any) -> Effect:
        if not isinstance(data, list) or len(data) != 3 or not isinstance(data[2], list):
            raise ValueError(_BAD)
        return cls(data[0], data[1], tuple(data[2]))

    def equalizer(self) -> Equalizer:
        if self.gains:
            return Equalizer(tuple(float(v) for v in self.gains), "custom")
        return Equalizer.preset(EQ_NAMES[self.choice])

    def graph(self, *, bs2b: bool = True) -> str:
        """Compile only known recipes. Keep stereo operations useful for mono files too."""
        if self.key not in EFFECTS:
            return ""
        i = self.choice
        if self.key == "equalizer":
            return ",".join(build_audio_filters(DspSettings(equalizer=self.equalizer())))
        if self.key == "boost":
            return build_audio_filters(DspSettings(boost_db=(3, 6)[i]))[0]
        if self.key == "normalize":
            return ("dynaudnorm", "loudnorm=I=-18:TP=-2:LRA=11")[i]
        if self.key == "silence":
            return (
                f"silenceremove=stop_periods=-1:stop_duration={(1, 0.5, 2)[i]}:stop_threshold=-50dB"
            )
        if self.key == "compressor":
            return (
                f"acompressor=threshold=0.12:ratio={(2, 4, 6)[i]}:attack=10:release=125:makeup=1.5"
            )
        if self.key == "speech":
            from quill.core.audio.dsp import DspOptions, build_dsp_filters

            return ",".join(
                build_dsp_filters(
                    DspOptions(high_pass=True, voice_clarity=True, deesser=bool(i), limiter=True)
                )
            )
        if self.key == "bass":
            return f"bass=g={(3, 6, 9)[i]}:f=110"
        if self.key == "width":
            return _STEREO + f"stereotools=slev={(0.5, 1.25, 1.5)[i]}"
        if self.key == "mono":
            return _STEREO + "pan=mono|c0=" + ("0.5*c0+0.5*c1", "c0", "c1")[i]
        if self.key == "crossfeed":
            if bs2b:
                return _STEREO + f"bs2b=profile={('default', 'jmeier', 'cmoy')[i]}"
            return _STEREO + f"crossfeed=strength={(0.4, 0.2, 0.6)[i]}"
        if self.key == "vocals":
            factor = ("0.25", "0.5")[i]
            return _STEREO + f"pan=stereo|c0=0.5*c0-{factor}*c1|c1=0.5*c1-{factor}*c0"
        if self.key == "room":
            return f"aecho=0.8:0.8:{(28, 60, 100)[i]}:{(0.12, 0.2, 0.3)[i]}"
        if self.key == "balance":
            left, right = min(1, (4 - i) / 2), min(1, i / 2)
            return _STEREO + f"pan=stereo|c0={left:g}*c0|c1={right:g}*c1"
        raise ValueError(_BAD)


def preset_name(name: str) -> str:
    label = " ".join(name.split())
    if not label or len(label) > 64 or any(ord(c) < 32 for c in label):
        raise ValueError("Use a preset name of 1 to 64 characters.")
    return label


@dataclass(frozen=True, slots=True)
class Chain:
    rows: tuple[Effect, ...] = ()
    name: str = ""

    def __post_init__(self) -> None:
        if len(self.rows) > len(EFFECTS) + 8:
            raise ValueError("Remove an effect before adding another.")
        if len({e.key for e in self.rows}) != len(self.rows):
            raise ValueError("This effect is already in the list. Use Settings to change it.")
        if not isinstance(self.name, str) or (self.name and self.name != preset_name(self.name)):
            raise ValueError(_BAD)

    def data(self) -> dict[str, object]:
        return {"v": 1, "name": self.name, "rows": [e.data() for e in self.rows]}

    @classmethod
    def read(cls, data: Any) -> Chain:
        if not isinstance(data, dict) or type(data.get("v")) is not int or data["v"] != 1:
            raise ValueError(_BAD)
        rows = data.get("rows")
        if not isinstance(rows, list) or len(rows) > len(EFFECTS) + 8:
            raise ValueError(_BAD)
        return cls(tuple(Effect.read(e) for e in rows), data.get("name", ""))

    @classmethod
    def optional(cls, raw: Any) -> Chain | None:
        try:
            return cls.read(raw)
        except ValueError:
            return None

    def describe(self, plugins: Mapping[str, str] | None = None) -> str:
        items = ", ".join(e.title(plugins) for e in self.rows) or "off"
        return f"{self.name} ({items})" if self.name and items != self.name else items

    def move(self, index: int, delta: int) -> Chain:
        rows = list(self.rows)
        if not (0 <= index < len(rows) and 0 <= index + delta < len(rows)):
            return self
        rows.insert(index + delta, rows.pop(index))
        return Chain(tuple(rows))

    def set(self, key: str, value: Effect | None) -> Chain:
        rows = list(self.rows)
        if value is not None and key != value.key:
            raise ValueError(_BAD)
        for i, row in enumerate(rows):
            if row.key == key:
                if value == row:
                    return self
                if value:
                    rows[i] = value
                else:
                    rows.pop(i)
                return Chain(tuple(rows))
        return Chain((*self.rows, value)) if value else self

    def filters(self, *, bs2b: bool = True, plugins: Mapping[str, str] | None = None) -> list[str]:
        parts = []
        for row in self.rows:
            if row.key in EFFECTS:
                graph = row.graph(bs2b=bs2b)
            else:
                # Saved lists carry an inert id. Only the current host supplies a graph.
                graph = checked_filter((plugins or {}).get(row.key, ""))
            if graph:
                parts.append(graph)
        return ["lavfi=[" + ",".join(parts) + "]"] if parts else []

    def controls(self) -> DspSettings:
        options = {e.key: e for e in self.rows}
        return DspSettings(
            equalizer=options["equalizer"].equalizer() if "equalizer" in options else Equalizer(),
            boost_db=(3, 6)[options["boost"].choice] if "boost" in options else 0,
            normalize="normalize" in options,
            skip_silence="silence" in options,
        )

    def from_controls(self, settings: DspSettings) -> Chain:
        """A change in the Audio tab must keep row order and advanced settings."""
        was = self.controls()
        result = self
        eq = settings.equalizer or Equalizer()
        if was.equalizer and was.equalizer.gains != eq.gains:
            gains = tuple(int(g) for g in eq.gains)
            result = result.set("equalizer", None if eq.is_flat else Effect("equalizer", 0, gains))
        if was.boost_db != settings.boost_db:
            result = result.set(
                "boost", Effect("boost", int(settings.boost_db > 3)) if settings.boost_db else None
            )
        if was.normalize != settings.normalize:
            result = result.set("normalize", Effect("normalize") if settings.normalize else None)
        if was.skip_silence != settings.skip_silence:
            result = result.set("silence", Effect("silence") if settings.skip_silence else None)
        return result


PRESETS = {
    "Clear speech": Chain((Effect("speech", 1), Effect("compressor", 1)), "Clear speech"),
    "Late night": Chain(
        (Effect("equalizer", EQ_NAMES.index("night")), Effect("compressor", 1)), "Late night"
    ),
    "One ear": Chain((Effect("mono"),), "One ear"),
    "Headphones": Chain((Effect("crossfeed"),), "Headphones"),
}
