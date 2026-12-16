"""Player's named Quillin contributions and the native audio filter boundary.

The host registers inert names. A worker may supply a small linear chain of
numeric audio effects. It never receives a decoder, graph handle or audio.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

KINDS = {
    "effect": "add an audio effect",
    "command": "read track details and request playback actions",
    "announcer": "describe track details on request",
    "source": "suggest tracks for you to open",
}
PLAYER_CAPABILITIES = frozenset("player." + kind for kind in KINDS)
RESULT_KEY = "__quill_player_result__"
_ID = re.compile(r"ext\.[a-z0-9]+(?:[._-][a-z0-9]+)*")
_HANDLER = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]{0,79}")


@dataclass(frozen=True, slots=True)
class PlayerContribution:
    id: str
    kind: str
    handler: str
    display_name: str
    description: str

    @property
    def capability(self) -> str:
        return "player." + self.kind


def is_player_id(value: str) -> bool:
    return len(value) <= 160 and bool(_ID.fullmatch(value))


def _label(value: object, limit: int) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= limit
        and value.isprintable()
        and value == value.strip()
    )


def parse_player(raw: object, errors: list[str]) -> tuple[PlayerContribution, ...]:
    """Reject ambiguous handlers, injected accelerators and duplicate ids."""
    if not isinstance(raw, list) or not 1 <= len(raw) <= 32:
        errors.append("contributes.player must be an array of 1 to 32 entries")
        return ()
    result: list[PlayerContribution] = []
    seen: set[str] = set()
    for i, row in enumerate(raw):
        label = f"contributes.player[{i}]"
        if not isinstance(row, dict) or set(row) != {
            "id",
            "kind",
            "handler",
            "display_name",
            "description",
        }:
            errors.append(f"{label} requires only id, kind, handler, display_name and description")
            continue
        key = row["id"]
        kind = row["kind"]
        handler = row["handler"]
        if not isinstance(key, str) or not is_player_id(key) or key in seen:
            errors.append(f"{label}.id must be a unique ext. id")
        elif not isinstance(kind, str) or kind not in KINDS:
            errors.append(f"{label}.kind must be effect, source, command or announcer")
        elif not isinstance(handler, str) or not _HANDLER.fullmatch(handler):
            errors.append(f"{label}.handler must be a function name")
        elif not _label(row["display_name"], 80) or not _label(row["description"], 400):
            errors.append(f"{label} requires a short printable display_name and description")
        else:
            seen.add(key)
            result.append(PlayerContribution(**row))
    return tuple(result)


# No string-valued expressions, sources, labels, split graphs, metadata,
# dynamic commands, filenames or URLs. Each row is reconstructed from
# validated tokens. Require explicit bounded values, including width in Q.
_PARAMS: dict[str, dict[str, tuple[float, float]]] = {
    "acompressor": {
        "threshold": (0.001, 1),
        "ratio": (1, 12),
        "attack": (1, 100),
        "release": (10, 1000),
        "makeup": (1, 3),
    },
    "highpass": {"f": (20, 500)},
    "lowpass": {"f": (500, 20000)},
    "deesser": {"i": (0, 1), "m": (0, 1), "f": (0, 1)},
    "equalizer": {"f": (20, 20000), "w": (0.2, 5), "g": (-12, 12)},
    "alimiter": {"limit": (0.5, 1), "attack": (1, 20), "release": (10, 500)},
}
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]{0,4})(?:\.[0-9]{1,6})?")


def checked_filter(fragment: str) -> str:
    """Return a bounded native graph, or an empty string to bypass the effect."""
    if not isinstance(fragment, str) or not 1 <= len(fragment) <= 1024:
        return ""
    rows = fragment.split(",")
    if len(rows) > 8:
        return ""
    result = []
    for row in rows:
        name, _, options = row.partition("=")
        limits = _PARAMS.get(name)
        if limits is None:
            return ""
        pairs: dict[str, str] = {}
        for field in options.split(":"):
            param, _, value = field.partition("=")
            if param in pairs:
                return ""
            if name == "equalizer" and field == "t=q":
                pairs["t"] = "q"
                continue
            if param not in limits or not _NUMBER.fullmatch(value):
                return ""
            low, high = limits[param]
            if not low <= float(value) <= high:
                return ""
            pairs[param] = value
        if not limits.keys() <= pairs.keys() or (name == "equalizer" and "t" not in pairs):
            return ""
        result.append(name + "=" + ":".join(f"{key}={val}" for key, val in pairs.items()))
    return ",".join(result)
