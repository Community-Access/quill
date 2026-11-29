r"""The clip keys: ``[`` ``]`` and ``\`` in Now Playing (Podcast PR 8).

Mapped by the **character** the key types, not by key position, so they work on
layouts where a bracket needs AltGr (AltGr arrives as Ctrl+Alt, and is treated
as the plain key). Never taken from a text field, where they are just text.

* ``[`` / ``]``            mark the start / the end here.
* Shift+``[`` / ``]``      play the first / last two seconds of the clip.
* Ctrl+``[`` / ``]``       open the Clip Editor on that edge.
* Alt+``[`` / ``]``        move that edge a tenth of a second earlier;
                           with Shift, later.
* ``\``                   preview the clip; again stops it; Shift+``\`` loops it.
"""

from __future__ import annotations

from typing import Any

__all__ = ["handle"]

_NUDGE_MS = 100
_BRACKETS = {"[": "start", "{": "start", "]": "end", "}": "end"}


def _char(event: Any) -> str:
    getter = getattr(event, "GetUnicodeKey", None)
    code = int(getter() or 0) if callable(getter) else 0
    return chr(code) if 32 <= code < 0x110000 else ""


def handle(host: Any, event: Any) -> bool:
    """Run the clip key *event* stands for; True when it was one (and is consumed)."""
    char = _char(event)
    if char not in _BRACKETS and char not in ("\\", "|"):
        return False
    state = getattr(getattr(host, "_podcast_controller", None), "state", None)
    if getattr(state, "show_id", None) is None:
        return False  # nothing playing: a bracket is just typeahead
    focus = getattr(host, "_winamp_focus_is_text_entry", None)
    if callable(focus) and focus():
        return False
    ctrl, alt, shift = bool(event.ControlDown()), bool(event.AltDown()), bool(event.ShiftDown())
    if ctrl and alt:  # AltGr: the layout's own bracket, so treat it as plain
        ctrl = alt = False
    from quill.ui.podcasts import clip_host as ch

    if char in ("\\", "|"):
        ch.preview(host, loop=shift)
        return True
    edge = _BRACKETS[char]
    shifted = char in "{}" or shift
    if ctrl:
        ch.make_clip(host, edge=edge)
    elif alt:
        ch.nudge_from_player(host, edge, _NUDGE_MS if shifted else -_NUDGE_MS)
    elif shifted:
        ch.play_edge(host, edge)
    else:
        ch.mark(host, edge)
    return True
