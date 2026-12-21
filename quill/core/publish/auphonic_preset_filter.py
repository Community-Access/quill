"""Show only my presets (Accessible Auphonic parity, #2200).

Auphonic's own presets and the ones a person saved arrive in one list. This
module tells them apart and filters, without a network or a window: the
client (:func:`quill.core.publish.auphonic.list_presets`) reads each row's
marker with :func:`supplied_flag`, and the window calls :func:`only_mine`.

UNVERIFIED against a live account: the public API pages name no marker, so
the keys tried in :data:`_SUPPLIED_KEYS` are guesses. A row that carries none
counts as the person's own, so nothing of theirs is ever hidden by a guess.
"""

from __future__ import annotations

from typing import Any

#: Keys a presets.json row may carry to say a preset is Auphonic's own, in order.
_SUPPLIED_KEYS = ("is_supplied", "supplied", "is_default_preset")


def supplied_flag(entry: dict[str, object]) -> bool | None:
    """``True`` for a supplied preset, ``False`` for one of theirs, ``None`` unsaid."""
    for key in _SUPPLIED_KEYS:
        if isinstance(entry.get(key), bool):
            return bool(entry[key])
    kind = entry.get("preset_type")
    if isinstance(kind, str) and kind:
        return kind.lower() in {"supplied", "default", "gallery", "auphonic"}
    return None


def only_mine(presets: list[Any], keep: str = "") -> tuple[list[Any], str]:
    """The presets the person saved, with a sentence saying what was left out.

    *keep* is a preset already chosen: it stays in the list even when supplied,
    so a filter never changes the selection (the sentence says so). When no row
    says which presets are supplied, nothing can be told apart and all are shown.
    """
    if not any(p.supplied is not None for p in presets):
        return list(presets), (
            "Auphonic did not say which presets are its own, so all of them are shown."
            if presets
            else ""
        )
    shown = [p for p in presets if p.supplied is not True or p.uuid == keep]
    hidden = len(presets) - len(shown)
    outside = next((p for p in shown if p.uuid == keep and p.supplied is True), None)
    note = f"{hidden} supplied preset{'s' if hidden != 1 else ''} hidden." if hidden else ""
    if outside is not None:
        note = f"{note} {outside.name} is shown because it is chosen, though it is not yours."
    return shown, note.strip()
