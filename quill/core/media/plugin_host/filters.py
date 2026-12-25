"""Player's own effects, carried into the helper while plugins are on.

Player hands its engine one ``lavfi=[a,b,c]`` string
(:func:`quill.core.media.dsp.lavfi_chain`). libmpv reads it as one graph; the
helper builds the same filters into a PyAV ``av.filter.Graph`` on its decode
thread, so the equalizer, Volume boost and every effect sound the same with
plugins on as off.

One change on the way: **the limiter leaves the chain.** The helper runs its
own safety limiter *after* the plugins, so nothing a plugin does can clip the
output -- the limiter stays last (``winamp.md`` 5.3), and Player's own limiter
filter would otherwise sit before the plugins, where it protects nothing.

**Speed** is one more filter, on the end: :func:`tempo_filters` stretches the
time and keeps the pitch with ``atempo``, as libmpv does with its own filter.

wx-free, pure, strict-typed; the helper imports it, and so does Player.
"""

from __future__ import annotations

import math

from quill.core.media.sound_effects import LIMITER_FILTER

_PREFIX = "lavfi=["


def split_chain(chain: str) -> list[str]:
    """``"lavfi=[a,b]"`` (or a bare ``"a,b"``) as ``["a", "b"]``.

    A comma inside brackets, or escaped with a backslash, belongs to a filter's
    own arguments and does not split.
    """
    text = chain.strip()
    if text.startswith(_PREFIX) and text.endswith("]"):
        text = text[len(_PREFIX) : -1]
    filters: list[str] = []
    depth = 0
    current: list[str] = []
    escaped = False
    for char in text:
        if escaped:
            current.append(char)
            escaped = False
            continue
        if char == "\\":
            current.append(char)
            escaped = True
            continue
        if char == "[":
            depth += 1
        elif char == "]":
            depth = max(0, depth - 1)
        if char == "," and depth == 0:
            filters.append("".join(current).strip())
            current = []
            continue
        current.append(char)
    filters.append("".join(current).strip())
    return [f for f in filters if f]


def helper_filters(chain: str) -> list[str]:
    """The filters the helper runs before the plugins: Player's, less its limiter."""
    return [f for f in split_chain(chain) if f != LIMITER_FILTER]


def filter_name_and_args(spec: str) -> tuple[str, str]:
    """``"volume=3dB"`` -> ``("volume", "3dB")``; a bare name has no arguments."""
    name, _sep, args = spec.partition("=")
    return name.strip(), args.strip()


def tempo_filters(rate: float) -> list[str]:
    """The filters that play *rate* times as fast with the pitch kept; none at normal speed.

    One ``atempo`` blends smoothly between half and double speed; outside that
    it drops or repeats whole pieces, which is heard as roughness. So a bigger
    change is a chain of steps, each inside that range: 5 is 2, 2 and 1.25.
    """
    try:
        speed = float(rate)
    except (TypeError, ValueError):
        return []
    if not math.isfinite(speed) or speed <= 0 or abs(speed - 1.0) < 0.001:
        return []
    speed = min(100.0, max(0.1, speed))
    steps: list[float] = []
    while speed > 2.0:
        steps.append(2.0)
        speed /= 2.0
    while speed < 0.5:
        steps.append(0.5)
        speed /= 0.5
    if abs(speed - 1.0) > 1e-6:
        steps.append(speed)
    return [f"atempo={step:.6f}" for step in steps]


__all__ = ["filter_name_and_args", "helper_filters", "split_chain", "tempo_filters"]
