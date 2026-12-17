"""Playback speed in QUILL Cast, and the scope every speed verb shares.

One scope rule, stated once: the speed commands act on the **playing show's
own override** when something is playing, and on the shared default
otherwise -- the same resolution Sound Enhancements uses, and the same one
:mod:`quill.ui.podcasts.skip_silence` follows, so "faster" and "skip the
pauses" never turn out to have meant different things.

Every step says the speed *and the scope*: "Speed 1.5x for The Daily" and
"Speed 1.5x for every podcast" are different facts, and a listener who cannot
see which show is loaded has no other way to tell them apart. The ends of the
range are announced rather than silently clamped, because a key that stops
doing anything is indistinguishable from a key that stopped working.

Extracted from ``main_frame_podcast_session.py`` under GATE-11.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.models_settings import SPEED_MIN, clamp_speed


def playing_episode(host: Any) -> Any:
    """The episode playing, or ``None``. Needed for per-file speed (R12)."""
    controller = getattr(host, "_podcast_controller", None)
    state = getattr(controller, "state", None)
    show_id = getattr(state, "show_id", None)
    guid = getattr(state, "episode_guid", None)
    if not show_id or not guid:
        return None
    show = host._podcast_library.find_show(show_id)
    return show.find_episode(guid) if show is not None else None


def speed_scope(host: Any) -> tuple[Any, Any, Any]:
    """``(show, episode, effective settings)`` -- what the speed commands act on.

    Three scopes, narrowest first, which is R12: an **imported file** keeps its own
    speed, then the **playing show's** override, then the shared default. A folder
    of lectures and an audiobook sit in the same local show, and they do not want
    the same speed; a subscribed episode has never wanted its own and does not get
    one, because a per-episode speed on a feed is a setting nobody can find again.
    """
    controller = getattr(host, "_podcast_controller", None)
    show_id = getattr(getattr(controller, "state", None), "show_id", None)
    show = host._podcast_library.find_show(show_id) if show_id else None
    episode = playing_episode(host)
    if episode is not None and not bool(getattr(show, "is_local", False)):
        episode = None  # only an imported file may carry its own speed
    settings = (
        host._podcast_library.effective_settings(show)
        if show is not None
        else host._podcast_library.settings
    )
    return show, episode, settings


def speed_context(host: Any) -> tuple[Any, Any]:
    """``(show, effective settings)``. Kept for callers that predate R12."""
    show, _episode, settings = speed_scope(host)
    return show, settings


def current_speed(host: Any) -> float:
    """The speed in force, reading the file's own first."""
    _show, episode, settings = speed_scope(host)
    own = float(getattr(episode, "speed_override", 0.0) or 0.0) if episode is not None else 0.0
    return own or float(getattr(settings, "speed", 1.0) or 1.0)


def prompt_speed(host: Any) -> float:
    """What the Custom Speed prompt starts at: the speed playing now, else normal.

    The chooser's own selection cannot say -- the Custom row is already selected
    when the prompt opens, and it used to pre-fill the top preset instead.
    """
    try:
        return float(current_speed(host))
    except Exception:  # noqa: BLE001 - nothing playing or no settings: normal speed
        return 1.0


def speed_not_in_force(host: Any, saved: float, show: Any = None) -> float | None:
    """The rate actually playing, when a speed just saved did not reach it (FUX-04).

    ``None`` when nothing is playing, when the change was not meant to reach
    what is playing (another show, or a show with a speed of its own under a
    shared-default change), or when the player is at *saved*. Otherwise the
    rate the player is really at -- a scan in progress, or an imported file
    with its own speed, keeps its rate, and the sentence that reports the save
    must say so rather than let the saved number stand for what is heard.
    Called after the save, which is when :mod:`quill.ui.podcasts.live_settings`
    has pushed whatever it could.
    """
    # The app frame and the Podcast Manager both call this; they name the two
    # things it needs differently.
    controller = getattr(host, "_podcast_controller", None) or getattr(host, "_controller", None)
    library = getattr(host, "_podcast_library", None) or getattr(host, "_library", None)
    playing_id = getattr(getattr(controller, "state", None), "show_id", None)
    if controller is None or library is None or not playing_id:
        return None
    if show is not None and getattr(show, "id", None) != playing_id:
        return None
    playing_show = library.find_show(playing_id)
    settings = (
        library.effective_settings(playing_show) if playing_show is not None else library.settings
    )
    if abs(float(getattr(settings, "speed", 1.0) or 1.0) - saved) >= 0.005:
        return None  # the playing show keeps a speed of its own; this change is not for it
    try:
        rate = float(controller.rate)
    except Exception:  # noqa: BLE001 - a controller that cannot say: claim nothing
        return None
    return rate if abs(rate - saved) >= 0.005 else None


def apply_speed(host: Any, speed: float) -> None:
    """Set the speed in whichever scope is in force, and say which.

    The scope is always announced, because "1.5x" alone does not say whether the
    listener has just changed one file, one show or everything -- and somebody who
    cannot see which row is loaded has no other way to find out.
    """
    from quill.ui import speed_prefs

    show, episode, _settings = speed_scope(host)
    # Never past the family's Fastest speed (5 unless the listener chose more).
    resolved = clamp_speed(speed, fastest=speed_prefs.fastest())
    if episode is not None:
        episode.speed_override = resolved
        target = "this file only"
    elif show is not None:
        host._podcast_library.apply_show_override(show, speed=resolved)
        target = show.title
    else:
        host._podcast_library.settings.speed = resolved
        target = "every podcast"
    host._save_podcast_library()
    controller = getattr(host, "_podcast_controller", None)
    note = ""
    if controller is not None and controller.state.show_id is not None:
        controller.set_rate(resolved)
        note = speed_prefs.engine_limit_note(getattr(controller, "_engine", None), resolved)
    host._announce(f"Speed {resolved:g}x for {target}{'.' if note else ''}{note}")


def speed_up(host: Any) -> None:
    """One step faster, by the family's Speed Steps (Fine, 0.05, for Cast's
    existing listeners; quarter steps for everyone else)."""
    from quill.ui import speed_prefs

    current = current_speed(host)
    top = speed_prefs.fastest()
    if current >= top:
        host._announce(f"Already at the fastest speed, {top:g}x")
        return
    apply_speed(host, speed_prefs.next_speed(current, 1))


def speed_down(host: Any) -> None:
    """One step slower, by the family's Speed Steps."""
    from quill.ui import speed_prefs

    current = current_speed(host)
    if current <= SPEED_MIN:
        host._announce(f"Already at the slowest speed, {SPEED_MIN:g}x")
        return
    apply_speed(host, speed_prefs.next_speed(current, -1))


def set_speed(host: Any) -> None:
    """Set Speed...: a typed speed or a formula -- x2, /2, +0.5, +20%, 150%.

    Read by the Calculator's safe evaluator; an unreadable answer is said back
    with its reason and nothing changes (:func:`quill.ui.speed_prefs.ask_speed`).
    """
    from quill.ui import speed_prefs

    shower = getattr(host, "_show_modal_dialog", None)
    chosen = speed_prefs.ask_speed(
        host,
        prompt_speed(host),
        show=(lambda dialog: shower(dialog, "Set Speed")) if callable(shower) else None,
    )
    if chosen is not None:
        apply_speed(host, chosen)


def speed_reset(host: Any) -> None:
    apply_speed(host, 1.0)
