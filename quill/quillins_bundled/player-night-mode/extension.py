"""Night Mode for QUILL Player. Even out loud and quiet passages, with a gentle lift for voices."""

from __future__ import annotations


def audio_filter(api, event: dict) -> None:
    """Only a bounded filter recipe crosses back to the host."""
    ratio = 6 if api.get_setting("strong", False) else 4
    graph = (
        f"acompressor=threshold=0.12:ratio={ratio}:attack=10:release=125:makeup=1.5,"
        "equalizer=f=2000:t=q:w=1:g=2"
    )
    api.set_storage("__quill_player_result__", graph)


def register(api) -> None:
    api.register_command("audio_filter", audio_filter)
