"""Speed and Skip Silence for the Radio player (split out of bounded_playback_ui).

Steps by round speakable values, remembers a podcast episode's choice per show,
and says "Nothing is playing." on a modeless surface that has no player rather
than raising inside an accelerator handler (#3809).
"""

from __future__ import annotations

from typing import Any

#: The speed steps, so stepping up and down lands on round, speakable values
#: rather than drifting by a multiplier.
SPEED_STEPS: tuple[float, ...] = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0)


def _player(host: Any) -> Any:
    from quill.ui.radio.bounded_playback_ui import _controller

    return _controller(host)


def _player_or_say(host: Any) -> Any:
    """The player, or None after saying so: a modeless surface can have none, and
    ``_controller`` documents that, so a speed key must not raise on it."""
    controller = _player(host)
    if controller is None:
        host._announce("Nothing is playing.")
    return controller


def _step_speed(host: Any, direction: int) -> None:
    controller = _player_or_say(host)
    if controller is None:
        return
    current = controller.playback_rate()
    # Land on the neighbouring step rather than multiplying, so the spoken
    # value stays a round number the listener can predict.
    candidates = [s for s in SPEED_STEPS if (s > current if direction > 0 else s < current)]
    if not candidates:
        host._announce(f"Already at {current:g} times speed.")
        return
    target = min(candidates) if direction > 0 else max(candidates)
    applied = controller.set_playback_rate(target)
    if controller.is_seekable():
        # A podcast episode's chosen speed is remembered per show (Radio-side
        # store; see episode_profile). "" for everything else, so ordinary
        # videos and recordings speak exactly as before.
        from quill.ui.radio import episode_profile

        # announce-punctuation: exempt -- the sentence ends before the suffix,
        # and remember_speed_choice returns either "" or its own full sentence.
        host._announce(
            f"{applied:g} times speed.{episode_profile.remember_speed_choice(controller)}"
        )
    else:
        # Still remembered for the next video -- say so, rather than looking
        # like the key did nothing.
        host._announce(f"{applied:g} times speed, for videos. Live radio plays at normal speed.")


def speed_up(host: Any) -> None:
    """Next speed step up (0.25x-4x)."""
    _step_speed(host, 1)


def slow_down(host: Any) -> None:
    """Next speed step down (0.25x-4x)."""
    _step_speed(host, -1)


def reset_speed(host: Any) -> None:
    """Back to normal speed."""
    controller = _player_or_say(host)
    if controller is None:
        return
    controller.set_playback_rate(1.0)
    from quill.ui.radio import episode_profile

    # announce-punctuation: exempt -- see _step_speed.
    host._announce(f"Normal speed.{episode_profile.remember_speed_choice(controller)}")


def toggle_skip_silence(host: Any) -> None:
    """Skip Silence on or off, heard immediately (11.7).

    The engine has always been able to shorten long pauses -- it is the same
    Smart Speed clause Quill Cast passes -- so this is a flag on a filter
    graph that already exists, applied live on the mpv engine with no
    interruption. The state is remembered across sessions.
    """
    controller = _player_or_say(host)
    if controller is None:
        return
    from quill.core.radio import bounded_prefs

    enabled = controller.set_skip_silence(not controller.skip_silence())
    history = getattr(host, "_radio_history", None)
    if history is not None:
        history.skip_silence = enabled
        from quill.ui.radio.history_save import save_history_async

        save_history_async(host, history)
    station = getattr(getattr(controller, "_state", None), "station", None)
    host._announce(bounded_prefs.describe_skip_silence(enabled, bounded_prefs.kind_for(station)))
