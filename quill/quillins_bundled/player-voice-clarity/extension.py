"""Voice Clarity for QUILL Player. Bring speech forward and soften sharp S sounds."""

from __future__ import annotations


def audio_filter(api, event: dict) -> None:
    """Only a bounded filter recipe crosses back to the host."""
    soften = "deesser=i=0.4:m=0.5:f=0.5," if api.get_setting("soften", True) else ""
    graph = (
        f"highpass=f=30,{soften}equalizer=f=250:t=q:w=1:g=-2,"
        "equalizer=f=3000:t=q:w=1.2:g=4,alimiter=limit=0.8913:attack=5:release=50"
    )
    api.set_storage("__quill_player_result__", graph)


def register(api) -> None:
    api.register_command("audio_filter", audio_filter)
