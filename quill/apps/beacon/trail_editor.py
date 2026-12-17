"""The Trail Editor: a trail's title, description and steps (PRD 16.3).

A trail is an ordered list of steps, each pointing at a bookmark by id with a
note and a done mark. Until 2026-12-14 the only way to add a step was "Add
Selected Beacon", which read the main window's selection -- but the editor is
modal, so the selection could not change while it was open and every trail
was one bookmark long. Now the editor has its own picker, the house list
pattern: a combo box of every bookmark (type part of a title to jump to it)
and Add Step, beside the reorderable step list with Up, Down and Remove. No
checkboxes, no dragging.

Moved out of ``dialogs.py``, which is at its size budget.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.beacon.dialogs import _context_help, _name
from quill.apps.beacon.list_keys import bind_list_keys
from quill.ui.dialog_contract import apply_modal_ids, show_message_box
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name


def bookmark_choices(store: Any) -> list[tuple[str, str]]:
    """``(label, beacon_id)`` for every bookmark outside the Trash, by title."""
    beacons = store.list_beacons(include_trashed=False, limit=100000)
    rows = [(b.title or b.beacon_id, b.beacon_id) for b in beacons]
    return sorted(rows, key=lambda row: row[0].casefold())


def match_choice(choices: list[tuple[str, str]], typed: str) -> int:
    """The choice *typed* names: an exact title (any case), else the first that
    starts with it, else the first containing it; -1 for none."""
    want = typed.strip().casefold()
    if not want:
        return -1
    labels = [label.casefold() for label, _id in choices]
    for test in (str.__eq__, str.startswith, str.__contains__):
        for index, label in enumerate(labels):
            if test(label, want):
                return index
    return -1


class TrailEditorDialog(wx.Dialog):
    """Create a trail, or edit the one given as *trail*."""

    def __init__(self, parent, store, *, trail=None):
        super().__init__(
            parent, title="Trail Editor", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._store = store
        self._result: dict | None = None
        editing = trail is not None
        # steps: list of {beacon_id, note, completed}
        self._steps = [dict(step) for step in trail.steps] if editing else []
        self._trail_id = trail.trail_id if editing else None
        self._choices = bookmark_choices(store)

        sizer = wx.BoxSizer(wx.VERTICAL)
        form = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        form.AddGrowableCol(1, proportion=1)
        form.Add(wx.StaticText(self, label="&Title:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.title = wx.TextCtrl(self, value=trail.title if editing else "")
        _name(self.title, "Title")
        self.title.SetHelpText(
            "The trail's name, shown in the sidebar with its progress count. Required."
        )
        form.Add(self.title, 1, wx.EXPAND)
        form.Add(wx.StaticText(self, label="&Description:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.description = wx.TextCtrl(
            self,
            value=trail.description if editing else "",
            style=wx.TE_MULTILINE,
            size=dip_size(None, 360, 60),
        )
        _name(self.description, "Description")
        self.description.SetHelpText(
            "Text shown at the top of the trail when you step through it. Optional."
        )
        form.Add(self.description, 1, wx.EXPAND)
        sizer.Add(form, 0, wx.EXPAND | wx.ALL, 10)

        # Add a step: the picker, the step's note, and Add Step.
        add = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        add.AddGrowableCol(1, proportion=1)
        add.Add(wx.StaticText(self, label="&Bookmark to add:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.picker = wx.ComboBox(
            self,
            choices=[label for label, _id in self._choices],
            style=wx.CB_DROPDOWN | wx.TE_PROCESS_ENTER,
        )
        self.picker.AutoComplete([label for label, _id in self._choices])
        _name(self.picker, "Bookmark to add")
        set_spoken_name(self.picker, "Bookmark to add")
        self.picker.SetHelpText(
            "Every bookmark in your library, by title. Arrow to one, or type "
            "part of its title, then press Add Step to put it at the end of "
            "the trail (Enter does the same). It starts on the bookmark "
            "selected in the main window."
        )
        add.Add(self.picker, 1, wx.EXPAND)
        add.Add(wx.StaticText(self, label="Step &note:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.step_note = wx.TextCtrl(self, size=dip_size(self, 240, -1), style=wx.TE_PROCESS_ENTER)
        _name(self.step_note, "Step note")
        self.step_note.SetHelpText(
            "The note for the step you are about to add, shown when you step "
            "through the trail. Optional; Enter adds the step, and the note clears after."
        )
        add.Add(self.step_note, 1, wx.EXPAND)
        sizer.Add(add, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        add_btn = wx.Button(self, label="&Add Step")
        _name(add_btn, "Add step")
        add_btn.SetHelpText(
            "Add the bookmark chosen above as the trail's last step, with the note above."
        )
        sizer.Add(add_btn, 0, wx.ALL, 10)
        self._preselect(parent)

        steps_label = wx.StaticText(self, label="St&eps:")
        sizer.Add(steps_label, 0, wx.LEFT | wx.RIGHT, 10)
        self.step_list = wx.ListBox(self, style=wx.LB_SINGLE, size=dip_size(self, -1, 140))
        _name(self.step_list, "Trail steps")
        set_spoken_name(self.step_list, "Trail steps")
        self.step_list.SetHelpText(
            "The trail's steps in order: each row shows its number, a [done] "
            "mark when completed, the bookmark and its note. Select a row, "
            "then use Up, Down or Remove; Delete removes it, Enter saves."
        )
        sizer.Add(self.step_list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        order = wx.BoxSizer(wx.HORIZONTAL)
        up_btn = wx.Button(self, label="&Up")
        _name(up_btn, "Move step up")
        up_btn.SetHelpText("Move the selected step one position earlier in the trail.")
        down_btn = wx.Button(self, label="Do&wn")
        _name(down_btn, "Move step down")
        down_btn.SetHelpText("Move the selected step one position later in the trail.")
        rm_btn = wx.Button(self, label="&Remove")
        _name(rm_btn, "Remove selected step")
        rm_btn.SetHelpText(
            "Remove the selected step from the trail. The bookmark itself is not touched."
        )
        for b in (up_btn, down_btn, rm_btn):
            order.Add(b, 0, wx.RIGHT, 6)
        sizer.Add(order, 0, wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        save = wx.Button(self, label="&Save")
        _name(save, "Save")
        save.SetHelpText("Save the trail with its steps in their shown order, and close.")
        save.SetDefault()
        cancel = wx.Button(self, label="Cancel", id=wx.ID_CANCEL)
        _name(cancel, "Cancel")
        cancel.SetHelpText("Close without saving.")
        buttons.Add(save, 0, wx.RIGHT, 8)
        buttons.Add(cancel, 0)
        sizer.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 10)

        self.SetSizer(sizer)
        sizer.Fit(self)
        self._refresh_step_list()
        self.title.SetFocus()

        add_btn.Bind(wx.EVT_BUTTON, self._on_add_step)
        self.picker.Bind(wx.EVT_TEXT_ENTER, self._on_add_step)
        self.step_note.Bind(wx.EVT_TEXT_ENTER, self._on_add_step)
        up_btn.Bind(wx.EVT_BUTTON, lambda _e: self._move(-1))
        down_btn.Bind(wx.EVT_BUTTON, lambda _e: self._move(1))
        rm_btn.Bind(wx.EVT_BUTTON, self._on_remove_step)
        save.Bind(wx.EVT_BUTTON, self._done)
        bind_list_keys(self, self.step_list, self._done, self._on_remove_step)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL)
        _context_help(self)

    def _preselect(self, parent) -> None:
        """Start the picker on the bookmark selected in the main window, if any."""
        selected = getattr(parent, "_selected_beacon", lambda: None)()
        ids = [beacon_id for _label, beacon_id in self._choices]
        if selected is not None and selected.beacon_id in ids:
            self.picker.SetSelection(ids.index(selected.beacon_id))

    def _label(self, beacon_id: str) -> str:
        b = self._store.get_beacon(beacon_id)
        return b.title if b else beacon_id or "?"

    def _refresh_step_list(self) -> None:
        self.step_list.Clear()
        for i, st in enumerate(self._steps):
            mark = "[done] " if st.get("completed") else ""
            note = f" -- {st['note']}" if st.get("note") else ""
            self.step_list.Append(f"{i + 1}. {mark}{self._label(st.get('beacon_id', ''))}{note}")

    def chosen_bookmark(self) -> str:
        """The beacon id the picker names, or "" when it names none."""
        index = self.picker.GetSelection()
        typed = self.picker.GetValue()
        if index < 0 or self._choices[index][0] != typed:
            index = match_choice(self._choices, typed)
        return self._choices[index][1] if index >= 0 else ""

    def _on_add_step(self, _e) -> None:
        beacon_id = self.chosen_bookmark()
        if not beacon_id:
            typed = self.picker.GetValue().strip()
            show_message_box(
                f"No bookmark is called {typed}." if typed else "Choose a bookmark to add first.",
                "Trail Editor",
                style=wx.ICON_INFORMATION,
            )
            self.picker.SetFocus()
            return
        self._steps.append({
            "beacon_id": beacon_id,
            "note": self.step_note.GetValue().strip(),
            "completed": False,
        })
        self.step_note.Clear()
        self._refresh_step_list()
        self.step_list.SetSelection(len(self._steps) - 1)

    def _move(self, delta: int) -> None:
        i = self.step_list.GetSelection()
        if i < 0:
            return
        j = i + delta
        if 0 <= j < len(self._steps):
            self._steps[i], self._steps[j] = self._steps[j], self._steps[i]
            self._refresh_step_list()
            self.step_list.SetSelection(j)

    def _on_remove_step(self, _e) -> None:
        i = self.step_list.GetSelection()
        if i < 0:
            return
        del self._steps[i]
        self._refresh_step_list()
        if self._steps:
            self.step_list.SetSelection(min(i, len(self._steps) - 1))

    def _done(self, _e) -> None:
        title = self.title.GetValue().strip()
        if not title:
            show_message_box("Enter a trail title.", "QuillBeacon", style=wx.ICON_WARNING)
            self.title.SetFocus()
            return
        self._result = {
            "trail_id": self._trail_id,
            "title": title,
            "description": self.description.GetValue().strip(),
            "steps": list(self._steps),
        }
        self.EndModal(wx.ID_OK)

    def result(self) -> dict | None:
        return self._result
