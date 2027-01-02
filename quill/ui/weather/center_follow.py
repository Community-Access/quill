"""The Weather Center's four lists keep the reader's row (FUX-06).

Every fetch used to ``Set()`` all four lists, which drops the selection and
puts a list box back at the top, and then forced each details box to the
first row while nothing was selected. Reading tomorrow's forecast and pressing
Refresh lost your place in all four lists at once.

Now each list changes row by row and keeps the reader on their own row by
identity: an alert by its id, a forecast period by its name, an hour by its
time, a day by its date. When the alert the reader was on has gone (it
expired, or was cancelled), the caller says so once and the reader is on the
alert that took its place. Kept out of ``weather_center_dialog`` so that
module stays under its size budget (GATE-11).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from quill.ui.list_stay_still import refill_listbox

__all__ = [
    "fill_list",
    "reading_style",
    "say_closed",
    "set_text",
    "size_for_reading",
    "sync_choice",
    "sync_place",
]


def sync_choice(choice: Any, labels: list[str], index: int) -> None:
    """The place box, written only where it differs: it usually has focus right
    after a place is picked, and setting it again makes it be read again."""
    if labels != [choice.GetString(i) for i in range(choice.GetCount())]:
        choice.Set(labels)
    if index >= 0 and choice.GetSelection() != index:
        choice.SetSelection(index)


def sync_place(center: Any) -> None:
    """Show the place the window was opened on or last moved to, else the primary."""
    store = center._store
    place = store.find(center._place_id) or store.primary()
    index = store.locations.index(place) if place is not None else -1
    sync_choice(center._location_choice, [loc.label for loc in store.locations], index)


def set_text(box: Any, text: str) -> None:
    """Write a read-only box only when its words change: writing it again moves
    the caret to the start and refreshes braille for nothing."""
    if box.GetValue() != text:
        box.SetValue(text)


def fill_list(
    dialog: Any, name: str, listbox: Any, rows: Sequence[tuple[str, str]], empty: str
) -> tuple[int, str | None]:
    """Show *rows* (key, label) in *listbox*, keeping the reader's row.

    *empty* is the one row shown when there are none. Returns the row whose
    details to show (the reader's, else the first; -1 when there are none)
    and the key of the reader's row when it has gone (else ``None``).
    """
    attr = f"_follow_keys_{name}"
    old = getattr(dialog, attr, None)
    count = int(listbox.GetCount())
    if old is None or len(old) != count:
        old = []  # the placeholder row, or never filled
    index = int(listbox.GetSelection())
    wanted = old[index] if 0 <= index < len(old) else None
    if not rows:
        setattr(dialog, attr, [])
        if [listbox.GetString(i) for i in range(count)] != [empty]:
            listbox.Set([empty])
        return -1, wanted
    if not old and count:
        listbox.Clear()
    keys = [key for key, _label in rows]
    kept = refill_listbox(listbox, old, keys, [label for _key, label in rows], wanted)
    setattr(dialog, attr, keys)
    selection = int(listbox.GetSelection())
    return (selection if selection >= 0 else 0), (None if kept else wanted)


def confirm_remove(wx: Any, parent: Any, label: str, announce: Any) -> bool:
    """Ask before deleting a saved place: Delete is one stray key on a drop-down.

    The default answer is No, so Enter and Escape both keep the place; keeping it
    is said, because a dialog that closes and changes nothing sounds like a fault.
    """
    from quill.ui.dialog_contract import show_message_box

    answer = show_message_box(
        f"Remove {label} from your saved locations?",
        "Remove Location",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        parent,
        announce=announce,
    )
    if answer != wx.YES:
        announce("Kept the location.")
        return False
    return True


def say_closed(announce: Any) -> None:
    """Closing the Weather Center: "Exited Weather Center." only for a listener
    who turned the transition cues on. It was said every time, and the screen
    reader already says where focus lands, so it was heard as noise on close."""
    from quill.ui.dialog_contract import announce_surface_exit

    announce_surface_exit("Weather Center", announce)


def reading_style(wx: Any) -> int:
    """The Weather Center's read-only boxes: plain and word-wrapped (``reading_box``)."""
    from quill.ui.weather import reading_box

    return reading_box.style(wx)


def size_for_reading(center: Any) -> None:
    """Size the Weather Center's detail boxes by their font, and the window to
    three quarters of the screen, so a box shows its text rather than a slot.

    The lines each box gets follow what it holds: an alert's official text is
    long, a period or an hour is a sentence or two.
    """
    from quill.ui.weather import reading_box

    for box, lines in (
        (center._alert_detail, 10),
        (center._current, 8),
        (center._period_detail, 5),
        (center._hourly_detail, 3),
        (center._daily_detail, 3),
    ):
        reading_box.fit(box, lines=lines)
    reading_box.size_window(center._win)
