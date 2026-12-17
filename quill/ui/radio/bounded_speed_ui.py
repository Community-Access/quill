"""Speed and Skip Silence for the Radio player (split out of bounded_playback_ui).

Steps by the family's Speed Steps choice (quarter steps by default; see
:mod:`quill.core.media.speed_prefs`), takes a typed speed or formula with Set
Speed, remembers a podcast episode's choice per show, and says "Nothing is
playing." on a modeless surface that has no player rather than raising inside
an accelerator handler (#3809).
"""

from __future__ import annotations

from typing import Any

from quill.core.media.speed_scale import list_speeds

#: The speeds of the family's list, for anything that offers a choice of them.
#: The keys no longer walk this list: they move by the family's Speed Steps.
SPEED_STEPS: tuple[float, ...] = list_speeds()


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
    from quill.ui import speed_prefs

    current = controller.playback_rate()
    # One press of the family's step (quarter steps unless the listener chose
    # otherwise), landing back on the grid from a speed that is off it, so the
    # spoken value stays a number the listener can predict.
    target = speed_prefs.next_speed(current, direction)
    if abs(target - current) < 1e-9:
        host._announce(f"Already at {current:g} times speed.")
        return
    _apply(host, controller, target)


def _apply(host: Any, controller: Any, target: float) -> None:
    """Set *target* and say it -- with the remembered-per-show sentence for an episode."""
    from quill.ui import speed_prefs

    applied = controller.set_playback_rate(target)
    engine = getattr(controller, "_engine", None)
    note = speed_prefs.engine_limit_note(engine, applied) if engine is not None else ""
    if controller.is_seekable():
        # A podcast episode's chosen speed is remembered per show (Radio-side
        # store; see episode_profile). "" for everything else, so ordinary
        # videos and recordings speak exactly as before.
        from quill.ui.radio import episode_profile

        # announce-punctuation: exempt -- the sentence ends before the suffix,
        # and remember_speed_choice returns either "" or its own full sentence.
        host._announce(
            f"{applied:g} times speed.{note}{episode_profile.remember_speed_choice(controller)}"
        )
    else:
        # Still remembered for the next video -- say so, rather than looking
        # like the key did nothing.
        host._announce(f"{applied:g} times speed, for videos. Live radio plays at normal speed.")


def speed_up(host: Any) -> None:
    """One step faster, by the family's Speed Steps."""
    _step_speed(host, 1)


def slow_down(host: Any) -> None:
    """One step slower, by the family's Speed Steps."""
    _step_speed(host, -1)


def set_speed(host: Any) -> None:
    """Set Speed...: type a speed or a formula (x2, /2, +0.5, +20%, 150%)."""
    controller = _player_or_say(host)
    if controller is None:
        return
    from quill.ui import speed_prefs

    shower = getattr(host, "_show_modal_dialog", None)
    chosen = speed_prefs.ask_speed(
        host,
        controller.playback_rate(),
        show=(lambda dialog: shower(dialog, "Set Speed")) if callable(shower) else None,
    )
    if chosen is None:
        return
    _apply(host, controller, chosen)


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
