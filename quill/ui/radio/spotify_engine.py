"""Spotify engine construction and playback-state reflection for Radio."""

from __future__ import annotations

from typing import Any

from quill.ui.radio.playback_state import RadioPlayerState


def ensure_spotify_engine(controller: Any) -> object | None:
    if controller._spotify_engine is not None:
        return controller._spotify_engine
    if controller._spotify_token_provider is None:
        return None
    from quill.ui.spotify.web_player import SpotifyWebEngine

    controller._spotify_engine = SpotifyWebEngine(
        controller._parent,
        token_provider=controller._spotify_token_provider,
        on_playback=controller._on_spotify_playback,
        on_error=controller._on_error,
    )
    return controller._spotify_engine


def reflect_spotify_playback(controller: Any, snapshot: object) -> None:
    if controller._engine is not controller._spotify_engine:
        return
    is_playing = bool(getattr(snapshot, "is_playing", False))
    if is_playing and controller._state.state is not RadioPlayerState.PLAYING:
        controller._set_state(RadioPlayerState.PLAYING, message="")
    elif not is_playing and controller._state.state is RadioPlayerState.PLAYING:
        controller._set_state(RadioPlayerState.PAUSED, message="")
