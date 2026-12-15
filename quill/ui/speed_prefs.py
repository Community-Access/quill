"""Speed Steps, Fastest Speed and Set Speed: the family's speed choices, in every app.

The choices live in :mod:`quill.core.media.speed_prefs` (one small file in the
shared data folder), so each app's Preferences offers the same two buttons and
changing either in one Quill app changes it in every other at the next key
press -- the Slider Keys pattern (:mod:`quill.ui.slider_keys`).

Set Speed asks for a number or a formula (:func:`ask_speed`), read only by the
Calculator's safe evaluator through :func:`quill.core.media.speed_scale.parse_speed`.

The players read the Fastest speed here too (:func:`fastest`), so an engine can
let the pitch-keeping filter reach it, and a player whose engine cannot play
that fast can say so (:func:`engine_limit_note`).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.media import speed_prefs, speed_scale

__all__ = [
    "FASTEST_BUTTON_HELP",
    "FASTEST_BUTTON_LABEL",
    "FASTEST_SETTING_KEY",
    "SET_SPEED_HELP",
    "STEPS_BUTTON_HELP",
    "STEPS_BUTTON_LABEL",
    "STEPS_SETTING_KEY",
    "ask_speed",
    "choose_fastest",
    "choose_steps",
    "current",
    "engine_limit_note",
    "fastest",
    "next_speed",
    "preference_actions",
]


def _data_dir() -> Any:
    from quill.core.paths import app_data_dir

    return app_data_dir()


def current() -> speed_prefs.SpeedPrefs:
    """The family's speed choices; the defaults when they cannot be read."""
    try:
        return speed_prefs.current(_data_dir())
    except Exception:  # noqa: BLE001 - an unreadable choice is the default
        return speed_prefs.SpeedPrefs()


def fastest() -> float:
    """The family's Fastest speed (5 unless the listener chose another)."""
    return current().normalized().fastest


def next_speed(current_speed: float, direction: int) -> float:
    """Where one press of Speed Up (*direction* > 0) or Speed Down goes."""
    return speed_prefs.next_speed(current(), current_speed, direction)


def engine_limit_note(engine: Any, wanted: float) -> str:
    """ " The Windows playback engine plays up to N times; ..." or "".

    For the Windows engines a player falls back to when libmpv is missing: they
    play fewer speeds than the family's scale, and a speed key that silently
    stopped short would sound like a key that does nothing.
    """
    ceiling = getattr(engine, "max_speed", None)  # a method, or a number on the class
    try:
        limit = float(ceiling() if callable(ceiling) else ceiling or 0.0)
    except Exception:  # noqa: BLE001 - an engine that cannot say claims nothing
        return ""
    if limit <= 0 or wanted <= limit + 1e-9:
        return ""
    return (
        f" The Windows playback engine plays up to {limit:g} times; the mpv "
        "playback engine goes faster."
    )


# -- Preferences ---------------------------------------------------------------------

#: The Preferences buttons, the same in every app with a player. No access keys,
#: as Slider Keys: they join windows whose letters are spent (GATE-14).
STEPS_BUTTON_LABEL = "Speed Steps..."
STEPS_BUTTON_HELP = (
    "How far Speed Up and Speed Down move, in every Quill app at once: quarter "
    "steps of 0.25, the default; fine steps of 0.05; a step of your own from "
    "0.01 to 1; or a percentage of the current speed, so each press feels the "
    "same at 1 times and at 8. The speed lists always offer quarter steps; this "
    "does not change the speed playing now."
)
STEPS_SETTING_KEY = "app.speed_steps"

FASTEST_BUTTON_LABEL = "Fastest Speed..."
FASTEST_BUTTON_HELP = (
    "The fastest speed any Quill app plays, from 1 to 100 times; 5 is the "
    "default. The speed lists go up in quarter steps to 5 and then in whole "
    "numbers to this, the keys stop here, and the pitch is kept all the way up. "
    "The Windows playback engine, used when mpv is not installed, does not go "
    "past 4 times."
)
FASTEST_SETTING_KEY = "app.fastest_speed"

#: What Set Speed's box says it takes.
SET_SPEED_HELP = (
    "A speed, such as 1.5 or 10; or a change from the current speed: x2 or "
    "double, /2 or half, +0.5 or -0.25, +20% or -10%. 150% means 1.5 times."
)


def preference_actions(host: Any) -> list[Any]:
    """The Speed Steps and Fastest Speed buttons for an app's Preferences window."""
    from quill.ui.app_preferences_dialog import PreferenceAction

    return [
        PreferenceAction(
            STEPS_BUTTON_LABEL,
            STEPS_BUTTON_HELP,
            lambda: choose_steps(host),
            key=STEPS_SETTING_KEY,
        ),
        PreferenceAction(
            FASTEST_BUTTON_LABEL,
            FASTEST_BUTTON_HELP,
            lambda: choose_fastest(host),
            key=FASTEST_SETTING_KEY,
        ),
    ]


def _announce(host: Any) -> Callable[[str], None]:
    return getattr(host, "_announce", None) or (lambda _text: None)


def _parent(host: Any) -> Any:
    from quill.ui import modal_stack

    return modal_stack.parent_window(getattr(host, "frame", None) or host)


def _ask_text(host: Any, prompt: str, title: str, value: str) -> str | None:
    """A one-line answer, or None when cancelled."""
    with wx.TextEntryDialog(_parent(host), prompt, title, value=value) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return None
        return str(dialog.GetValue())


def _number(text: str) -> float | None:
    try:
        return float(text.strip().rstrip("%").strip())
    except ValueError:
        return None


def choose_steps(host: Any) -> None:
    """Ask how far the speed keys move, for the whole family, and say so."""
    announce = _announce(host)
    saved = current().normalized()
    labels = [label for _value, label in speed_prefs.STEP_MODES]
    values = [value for value, _label in speed_prefs.STEP_MODES]
    with wx.SingleChoiceDialog(
        _parent(host),
        "How far should Speed Up and Speed Down move, in every Quill app?",
        "Speed Steps",
        labels,
    ) as dialog:
        dialog.SetSelection(values.index(saved.step_mode) if saved.step_mode in values else 0)
        if dialog.ShowModal() != wx.ID_OK:
            return
        mode = values[dialog.GetSelection()]
    amount: float | None = None
    if mode == speed_prefs.CUSTOM:
        answer = _ask_text(host, "Step, from 0.01 to 1:", "Speed Steps", f"{saved.custom_step:g}")
        if answer is None:
            return
        amount = _number(answer)
        if amount is None:
            announce("That is not a number. The speed steps are unchanged.")
            return
    elif mode == speed_prefs.PERCENT:
        answer = _ask_text(
            host,
            "Percentage of the current speed, from 1 to 100:",
            "Speed Steps",
            f"{saved.percent:g}",
        )
        if answer is None:
            return
        amount = _number(answer)
        if amount is None:
            announce("That is not a number. The speed steps are unchanged.")
            return
    chosen = speed_prefs.with_steps(saved, mode, amount)
    if chosen == saved:
        announce("Speed steps unchanged.")
        return
    try:
        speed_prefs.save(_data_dir(), chosen)
    except OSError as exc:
        announce(f"Could not save the speed steps: {exc}")
        return
    announce(speed_prefs.describe_steps(chosen))


def choose_fastest(host: Any) -> None:
    """Ask for the family's Fastest speed, and say so."""
    announce = _announce(host)
    saved = current().normalized()
    answer = _ask_text(
        host,
        "Fastest speed, from 1 to 100 times (5 is the default):",
        "Fastest Speed",
        f"{saved.fastest:g}",
    )
    if answer is None:
        return
    value = _number(answer.rstrip("xX"))
    if value is None:
        announce("That is not a number. The fastest speed is unchanged.")
        return
    from dataclasses import replace

    chosen = replace(saved, fastest=speed_scale.clamp_fastest(value)).normalized()
    if chosen == saved:
        announce("Fastest speed unchanged.")
        return
    try:
        speed_prefs.save(_data_dir(), chosen)
    except OSError as exc:
        announce(f"Could not save the fastest speed: {exc}")
        return
    announce(speed_prefs.describe_fastest(chosen))


# -- Set Speed -----------------------------------------------------------------------


def ask_speed(
    host: Any,
    current_speed: float,
    *,
    show: Callable[[Any], int] | None = None,
) -> float | None:
    """Ask for a speed or a formula; the clamped speed, or None (cancelled or unreadable).

    An unreadable answer is said back with the Calculator's reason, and nothing
    changes. A speed past the Fastest speed is set to the Fastest speed, and the
    caller's announcement of the speed set says what was really set. *show*
    shows the dialog (an app's own modal helper); ``ShowModal`` when omitted.
    """
    announce = _announce(host)
    top = fastest()
    with wx.TextEntryDialog(
        _parent(host),
        f"Speed, from {speed_scale.SPEED_MIN:g} to {top:g}, or a change such as "
        "x2, /2, +0.5 or +20%:",
        "Set Speed",
        value=f"{speed_scale.clamp_speed(current_speed):g}",
    ) as dialog:
        dialog.SetHelpText(SET_SPEED_HELP)
        answer = show(dialog) if show is not None else dialog.ShowModal()
        if answer != wx.ID_OK:
            return None
        text = str(dialog.GetValue())
    from quill.core.calc.evaluator import CalculatorError

    try:
        wanted = speed_scale.parse_speed(text, current_speed)
    except CalculatorError as error:
        announce(f"{speed_scale.formula_error_text(error)} The speed is unchanged.")
        return None
    return speed_scale.clamp_speed(wanted, fastest=top)
