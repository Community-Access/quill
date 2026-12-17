"""Speed, and the pitch-keeping filter that lets a high speed be heard, on libmpv.

Shared by both libmpv engines (:class:`quill.ui.audio.mpv_engine.MpvAudioEngine`
and :class:`quill.ui.radio.mpv_radio_engine.MpvRadioEngine`). libmpv keeps the
pitch with ``scaletempo2``, which goes silent above its own ceiling unless it
is told otherwise, so the filter is named with ``max-speed`` whenever the
family's Fastest speed passes that ceiling
(:func:`quill.core.media.speed_scale.tempo_filter`). Both engines used to clamp
at 4, under a player that offered 5: Speed Up past 4 announced a speed the
engine never played.

An engine keeps two attributes here: ``_af_chain``, the audio-filter chain the
player asked for, and ``_tempo_top``, the Fastest speed the filter on the end of
it was built for (0 or absent: none yet).
"""

from __future__ import annotations

from typing import Any

from quill.core.media.speed_scale import clamp_speed, with_tempo_filter

__all__ = ["family_fastest", "set_chain", "set_rate"]


def family_fastest() -> float:
    """The family's Fastest speed (:mod:`quill.core.media.speed_prefs`)."""
    from quill.ui.speed_prefs import fastest

    return fastest()


def set_chain(engine: Any, chain: str) -> None:
    """Set *chain* as the engine's audio filters, the pitch filter on the end."""
    engine._af_chain = chain
    top = getattr(engine, "_tempo_top", 0.0) or family_fastest()
    engine._mpv.set_str("af", with_tempo_filter(chain, top))


def set_rate(engine: Any, rate: float) -> None:
    """Play at *rate*, up to the family's Fastest speed, and keep it audible."""
    top = family_fastest()
    if top != getattr(engine, "_tempo_top", 0.0):
        engine._tempo_top = top
        engine._mpv.set_str("af", with_tempo_filter(getattr(engine, "_af_chain", ""), top))
    engine._mpv.set_str("speed", f"{clamp_speed(rate, fastest=top):.2f}")
