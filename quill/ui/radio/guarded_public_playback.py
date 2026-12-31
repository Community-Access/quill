"""Enter the existing native Radio player through one checked local capability."""

from __future__ import annotations

import os
import sys
from typing import Any

from quill.core.radio.models import RadioStation
from quill.core.radio.public_audio_session import SOURCE, is_followed_row, is_guarded_session
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.radio.playback_state import RadioPlayerState


def release(host: Any) -> None:
    relay = getattr(host, "_guarded_public_relay", None)
    host._guarded_public_relay = None
    host._guarded_public_capability = ""
    if relay is not None:
        relay.stop()


def dispatch(host: Any, station: RadioStation) -> bool:
    """Consume original followed rows. Never hand the original URL to the player.

    Ordinary playback may start only with the local capability we just created.
    A stale historical/decoded capability and a forged marker fail closed.
    """
    if is_guarded_session(station):
        if (
            station.stream_url == getattr(host, "_guarded_public_capability", None)
            and getattr(host, "_guarded_public_relay", None) is not None
        ):
            return False
        host.stop()
        host._set_state(
            RadioPlayerState.ERROR,
            station=None,
            message="Open the followed playlist again to play this station.",
        )
        return True
    if not is_followed_row(station):
        release(host)
        return False
    from quill.io.public_radio_audio import GuardedPublicAudioRelay, PublicAudioError

    if should_enable_safe_mode(sys.argv[1:], os.environ):
        host.stop()
        host._set_state(
            RadioPlayerState.ERROR,
            station=None,
            message="Guarded public playback is unavailable in Safe Mode.",
        )
        return True
    if not station.playlist_source_url:
        host.stop()
        host._set_state(
            RadioPlayerState.ERROR,
            station=None,
            message="Choose a station from a followed public playlist first.",
        )
        return True
    try:
        relay = GuardedPublicAudioRelay(station.stream_url)
        path = relay.start()
    except (PublicAudioError, OSError, ValueError):
        host.stop()
        host._set_state(
            RadioPlayerState.ERROR,
            station=None,
            message="This station cannot use guarded public audio or HLS playback.",
        )
        return True
    try:
        host.stop()
        host._guarded_public_relay = relay
        host._guarded_public_capability = path
        # No original public stream URL is kept on the controller, or sent to
        # a recording, history, metadata, fallback or engine. Those ordinary
        # paths can see at most a single-use local decoder capability.
        local = RadioStation(name=station.name, stream_url=path, source=SOURCE)
        host.play_station(local)
    except Exception:  # noqa: BLE001 - close a capability if native setup fails
        relay.stop()
        release(host)
        host._set_state(
            RadioPlayerState.ERROR, message="The guarded public stream could not be started."
        )
    return True


def fail(host: Any, message: str) -> bool:
    """No automatic device/decoder rescue or raw URL retry for a guarded source."""
    if not is_guarded_session(getattr(host._state, "station", None)):
        return False
    problem = getattr(getattr(host, "_guarded_public_relay", None), "last_problem", "")
    release(host)
    host._set_state(RadioPlayerState.ERROR, message=problem or message)
    return True


def finished(host: Any) -> None:
    if not fail(host, "The guarded public stream ended. Open the playlist to try again."):
        from quill.ui.radio import track_end

        track_end.handle(host)


def attempt_fallback(host: Any) -> bool:
    if fail(host, "Guarded public playback could not start."):
        return False
    from quill.ui.radio import engine_selection

    return engine_selection.attempt_fallback(host)


def on_error(host: Any, message: str) -> None:
    if not fail(host, "The guarded public stream could not be played."):
        from quill.ui.radio import engine_selection

        engine_selection.on_load_error(host, message)
