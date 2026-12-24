"""Preferences rows for the Deck: its steps, the crossfade, and what the keys say.

Three boxes in QUILL Player's Preferences (Ctrl+,), each saved for next time in
the Player's own settings file:

* **Deck keys** -- how far Left and Right seek, how far Ctrl+Left and
  Ctrl+Right jump, and how much Up and Down change the volume.
* **Crossfade** -- on or off, its length, and whether a skip fades in too
  (:mod:`quill.apps.player_crossfade` says what the engine can and cannot do).
* **What the keys say** -- one check box per kind of key result, every one on
  to start with (:data:`quill.core.media.deck_settings.SPOKEN_KINDS`).

Kept out of :mod:`quill.apps.player_preferences`, which builds the dialog and
hands this module its share of the rows and of the result.
"""

from __future__ import annotations

from typing import Any

from quill.apps.player_transport import deck_pref, save_deck_pref
from quill.core.media import deck_settings as ds
from quill.core.media import readouts

__all__ = ["CROSSFADE_GROUP", "KEYS_GROUP", "SAY_GROUP", "DeckRows", "apply_deck_rows", "deck_rows"]

KEYS_GROUP = "Deck keys"
CROSSFADE_GROUP = "Crossfade"
SAY_GROUP = "What the keys say"

#: (setting, choices, default, label maker, row label, settings-index key, help).
_STEPS: tuple[tuple[str, tuple[int, ...], int, Any, str, str, str], ...] = (
    (
        ds.SEEK_STEP_KEY,
        ds.SEEK_STEP_CHOICES,
        ds.DEFAULT_SEEK_STEP_SECONDS,
        ds.seconds_label,
        "Left and Right seek:",
        "player.seek_step",
        "Left and Right seek: how far each press moves back or forward along "
        "the track, anywhere in the window but a list, a slider or text. Shift "
        "with them is always 30 seconds. Saved for next time.",
    ),
    (
        ds.LONG_JUMP_KEY,
        ds.LONG_JUMP_CHOICES,
        ds.DEFAULT_LONG_JUMP_SECONDS,
        ds.long_jump_label,
        "Ctrl+Left and Ctrl+Right jump:",
        "player.long_jump",
        "Ctrl+Left and Ctrl+Right jump: the long jump, back or forward, for "
        "getting across a long book quickly. Saved for next time.",
    ),
    (
        ds.VOLUME_STEP_KEY,
        ds.VOLUME_STEP_CHOICES,
        ds.DEFAULT_VOLUME_STEP,
        lambda value: f"{value} percent",
        "Up and Down change the volume by:",
        "player.volume_step",
        "Up and Down change the volume by: how much each press of Up or Down "
        "(or Ctrl+Up and Ctrl+Down) raises or lowers the Player's volume. "
        "Saved for next time.",
    ),
    (
        ds.REVIEW_KEY,
        readouts.REVIEW_SECONDS,
        readouts.REVIEW_DEFAULT,
        ds.seconds_label,
        "Shift+R reviews the last:",
        "player.review_seconds",
        "Shift+R reviews the last: how much of the end Shift+R plays, from "
        "anywhere in the window. In an item with chapters it is the end of the "
        "chapter you are in; otherwise the end of the track. Saved for next time.",
    ),
)


class DeckRows:
    """The rows this module adds, and how many of each the result carries."""

    def __init__(self, checkboxes: list[Any], choices: list[Any]) -> None:
        self.checkboxes = checkboxes
        self.choices = choices


def deck_rows() -> DeckRows:
    """The Deck's Preferences rows, set to what is saved."""
    from quill.ui.app_preferences_dialog import PreferenceCheckbox, PreferenceChoice

    choices = []
    for key, values, default, label, row, setting, help_text in _STEPS:
        current = ds.choice_value(deck_pref(key), values, default)
        choices.append(
            PreferenceChoice(
                row,
                help_text,
                [label(value) for value in values],
                values.index(current),
                group=KEYS_GROUP,
                key=setting,
            )
        )
    fade_values = ds.CROSSFADE_SECONDS_CHOICES
    fade = ds.choice_value(
        deck_pref(ds.CROSSFADE_SECONDS_KEY), fade_values, ds.DEFAULT_CROSSFADE_SECONDS
    )
    choices.append(
        PreferenceChoice(
            "Crossfade length:",
            "Crossfade length: how long the ending track and the next one "
            "overlap, the first fading out as the second fades in. Saved for "
            "next time.",
            [ds.seconds_label(value) for value in fade_values],
            fade_values.index(fade),
            group=CROSSFADE_GROUP,
            key="player.crossfade_seconds",
        )
    )
    checkboxes = [
        PreferenceCheckbox(
            "Crossfade between tracks",
            "Crossfade between tracks: over the last seconds of a track the "
            "next one starts beside it, and the two blend, one fading out as "
            "the other fades in, with your sound effects on both. Not between "
            "the chapters of one file. On the Windows Media engine, which plays "
            "one track at a time, the end fades out and the next track fades "
            "in instead. Off, one track follows the next straight away. Saved "
            "for next time.",
            ds.flag_value(deck_pref(ds.CROSSFADE_KEY), False),
            group=CROSSFADE_GROUP,
            key="player.crossfade",
        ),
        PreferenceCheckbox(
            "Crossfade when I skip with B or Z too",
            "Crossfade when I skip with B or Z too: a track you skip to with B, "
            "Z or Enter in the Playlist fades in as well. The one you leave "
            "stops at once, because you asked to move now. Off, a skip starts "
            "the next track at full volume. Saved for next time.",
            ds.flag_value(deck_pref(ds.CROSSFADE_MANUAL_KEY), False),
            group=CROSSFADE_GROUP,
            key="player.crossfade_manual",
        ),
        *(
            PreferenceCheckbox(
                spoken.label,
                spoken.help_text + " Saved for next time.",
                ds.flag_value(deck_pref(ds.spoken_key(spoken.kind)), True),
                group=SAY_GROUP,
                key=f"player.say_{spoken.kind}",
            )
            for spoken in ds.SPOKEN_KINDS
        ),
    ]
    return DeckRows(checkboxes, choices)


def apply_deck_rows(host: Any, checks: list[bool], indexes: list[int]) -> None:
    """Save what Preferences chose for the Deck's rows, in :func:`deck_rows` order."""
    for (key, values, _default, _label, *_rest), index in zip(_STEPS, indexes, strict=False):
        save_deck_pref(key, str(values[max(0, index)]))
    if len(indexes) > len(_STEPS):
        fade_index = indexes[len(_STEPS)]
        save_deck_pref(
            ds.CROSSFADE_SECONDS_KEY, str(ds.CROSSFADE_SECONDS_CHOICES[max(0, fade_index)])
        )
    flags = [ds.CROSSFADE_KEY, ds.CROSSFADE_MANUAL_KEY] + [
        ds.spoken_key(spoken.kind) for spoken in ds.SPOKEN_KINDS
    ]
    for key, on in zip(flags, checks, strict=False):
        save_deck_pref(key, "on" if on else "off")
    reload = getattr(host, "_reload_crossfade", None)
    if callable(reload):
        reload()
