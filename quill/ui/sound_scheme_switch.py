"""Switching schemes in the Sound Scheme window without losing unsaved work.

Choosing another scheme reloads the draft over that scheme's pack, which drops
every per-event override and removal: they were chosen against a pack that is
no longer the base. That is a discard, so it is asked for rather than done
silently (#4489). Per-event choices count as unsaved only when they differ from
the snapshot taken when the window opened, last switched, or last saved.
"""

from __future__ import annotations

from pathlib import Path

import wx

from quill.core.sound_scheme import SchemeDraft
from quill.ui.dialog_contract import show_message_box

__all__ = ["ChoicesSnapshot", "choices_snapshot", "confirm_switch"]

ChoicesSnapshot = tuple[dict[str, Path], frozenset[str]]


def choices_snapshot(draft: SchemeDraft) -> ChoicesSnapshot:
    """The draft's per-event choices, frozen for a later comparison."""
    return dict(draft.overrides), frozenset(draft.removed)


def confirm_switch(parent: object, draft: SchemeDraft, kept: ChoicesSnapshot, name: str) -> bool:
    """Whether switching to *name* may go ahead; asks when it would lose work.

    No (the default) keeps everything as it is: the caller leaves the scheme in
    use, the draft and focus where they were.
    """
    if choices_snapshot(draft) == kept:
        return True
    unsaved = len(set(draft.overrides) | draft.removed)
    if not unsaved:
        return True
    events = "event" if unsaved == 1 else "events"
    answer = show_message_box(
        f"Switch to {name}? Your unsaved sound choices for {unsaved} {events} "
        "will be lost. To keep them, choose No and use Save As first.",
        "Switch Scheme",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        parent,
    )
    return bool(answer == wx.YES)
