"""Stream a call: the setup window that explains, in words, where every sound goes.

Opened from Broadcast live. The presenter says which program is a call (Zoom,
ClubDeck), which is their soundboard (TG Drop Deck), and what is left out; the
window then says, in plain sentences, what listeners and the presenter's own
headphones will hear, and gives the steps for this layout. No virtual cable is
needed to capture a program, and a sound is heard once. The logic is
``quill.core.stream_call``; this is only the window.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import wx

from quill.core.stream_call import (
    ROLE_CALL,
    ROLE_LABELS,
    ROLE_OUT,
    ROLE_SOUNDS,
    CallPlan,
    routing_report,
    setup_steps,
)
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size
from quill.ui.sync_guard import SyncGuard

# a11y: needs manual verification -- screen-reader/braille announcements,
# keyboard focus order, high contrast, and layout at increased Windows scaling.

_ROLES = (ROLE_CALL, ROLE_SOUNDS, ROLE_OUT)


class StreamCallDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        plan: CallPlan,
        *,
        refresh: Callable[[CallPlan], CallPlan],
        play_test: Callable[[], None],
    ) -> None:
        super().__init__(
            parent, title="Stream a call", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.plan = plan
        self._refresh = refresh
        self._play_test = play_test
        self._showing = SyncGuard()
        outer = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label=(
                "Say which program is your call and which is your soundboard. Studio takes each "
                "program's sound from the program itself, so no virtual cable is needed, and "
                "you hear each sound once."
            ),
        )
        intro.Wrap(dip_size(self, 560, -1)[0])
        outer.Add(intro, 0, wx.ALL, 10)

        outer.Add(wx.StaticText(self, label="&Programs"), 0, wx.LEFT, 10)
        self.list = wx.ListCtrl(
            self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, size=dip_size(self, -1, 120)
        )
        set_accessible_name(self.list, "Programs")
        self.list.SetHelpText(
            "The programs Windows lists as having made sound. Select one, then choose what it "
            "is below. A program appears here only after it has played a sound once."
        )
        for column, (title, width) in enumerate((("Program", 260), ("What it is", 260))):
            self.list.InsertColumn(column, title, width=self.FromDIP(width))
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._show_role())
        outer.Add(self.list, 0, wx.EXPAND | wx.ALL, 10)

        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(
            wx.StaticText(self, label="This program &is"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6
        )
        self.role = wx.Choice(self, choices=[ROLE_LABELS[r] for r in _ROLES])
        set_accessible_name(self.role, "This program is")
        self.role.SetHelpText(
            "A call program (Zoom, ClubDeck) is in the stream. My soundboard (such as TG Drop "
            "Deck) is in the stream too, once. Left out is not heard by listeners."
        )
        self.role.Bind(wx.EVT_CHOICE, self._role_changed)
        row.Add(self.role, 1)
        outer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        self.microphone = wx.CheckBox(self, label="My &microphone is in the stream")
        self.microphone.SetValue(plan.microphone)
        self.microphone.SetHelpText("Leave this on so listeners hear you as well as the call.")
        self.callers = wx.CheckBox(self, label="Callers hear my &sounds too (needs one cable)")
        self.callers.SetValue(plan.callers_hear_sounds)
        self.callers.SetHelpText(
            "Only if Zoom or ClubDeck participants must hear your disclaimers. That takes one "
            "virtual cable; the steps say how. Off means Studio needs no cable at all."
        )
        self.listen = wx.CheckBox(self, label="Windows' &Listen to this device is on for a cable")
        self.listen.SetValue(plan.listen_to_cable)
        self.listen.SetHelpText(
            "Turn this on here only if you have it on in Windows. It plays a cable into your "
            "headphones a second time, which is why a sound is heard twice."
        )
        for box in (self.microphone, self.callers, self.listen):
            box.Bind(wx.EVT_CHECKBOX, self._flags_changed)
            outer.Add(box, 0, wx.LEFT | wx.TOP, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        again = wx.Button(self, label="&Refresh programs")
        again.SetHelpText(
            "Look again for programs that have started or made sound since this window opened."
        )
        again.Bind(wx.EVT_BUTTON, self._on_refresh)
        buttons.Add(again, 0, wx.RIGHT, 8)
        test = wx.Button(self, label="Play a t&est sound")
        test.SetHelpText(
            "Plays one short tone from Studio. You should hear it once. It is Studio's own "
            "sound, which never reaches the stream."
        )
        test.Bind(wx.EVT_BUTTON, lambda _e: self._play_test())
        buttons.Add(test, 0)
        outer.Add(buttons, 0, wx.ALL, 10)

        outer.Add(wx.StaticText(self, label="What will &happen"), 0, wx.LEFT, 10)
        self.report = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, -1, 150)
        )
        set_accessible_name(self.report, "What will happen")
        self.report.SetHelpText(
            "Where each sound goes, in words, and anything that would make a sound reach "
            "listeners or you twice."
        )
        outer.Add(self.report, 1, wx.EXPAND | wx.ALL, 10)
        outer.Add(wx.StaticText(self, label="Step-&by-step"), 0, wx.LEFT, 10)
        self.steps = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, -1, 150)
        )
        set_accessible_name(self.steps, "Step-by-step")
        self.steps.SetHelpText("The numbered steps to set up this layout.")
        outer.Add(self.steps, 1, wx.EXPAND | wx.ALL, 10)

        outer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Use these settings",
            cancel_id=wx.ID_CANCEL,
        )
        use = self.FindWindow(wx.ID_OK)
        if use is not None:
            use.SetHelpText("Put the chosen programs in the stream and leave the rest out.")
        cancel = self.FindWindow(wx.ID_CANCEL)
        if cancel is not None:
            cancel.SetHelpText("Close without changing what goes into the stream.")
        self.SetSizer(outer)
        available = wx.GetClientDisplayRect()
        desired = dip_size(self, 640, 780)
        self.SetSize((min(desired.width, available.width), min(desired.height, available.height)))
        self._fill()
        self.list.SetFocus()

    # -- the list ---------------------------------------------------------------------

    def _fill(self, select: int = 0) -> None:
        self.list.DeleteAllItems()
        for index, program in enumerate(self.plan.programs):
            name = program.label if program.running else f"{program.label} (not running)"
            self.list.InsertItem(index, name)
            self.list.SetItem(index, 1, ROLE_LABELS[program.role])
        if self.plan.programs:
            self.list.Select(min(select, len(self.plan.programs) - 1))
            self._show_role()
        self.role.Enable(bool(self.plan.programs))
        self._update_text()

    def _row(self) -> int:
        row = self.list.GetFirstSelected()
        return row if 0 <= row < len(self.plan.programs) else -1

    def _show_role(self) -> None:
        row = self._row()
        if row >= 0:
            with self._showing:  # UX-014: showing the row is not changing it
                self.role.SetSelection(_ROLES.index(self.plan.programs[row].role))

    def _role_changed(self, _event: wx.Event) -> None:
        if self._showing:
            return
        row = self._row()
        if row < 0:
            return
        program = self.plan.programs[row]
        role = _ROLES[max(0, self.role.GetSelection())]
        self.plan = self.plan.with_role(program.source_id, role)
        self.list.SetItem(row, 1, ROLE_LABELS[role])
        self._update_text()

    def _flags_changed(self, _event: wx.Event) -> None:
        self._sync_flags()
        self._update_text()

    def _sync_flags(self) -> None:
        self.plan = replace(
            self.plan,
            microphone=self.microphone.GetValue(),
            callers_hear_sounds=self.callers.GetValue(),
            listen_to_cable=self.listen.GetValue(),
        )

    def _on_refresh(self, _event: wx.Event) -> None:
        self._sync_flags()
        row = max(0, self._row())
        self.plan = self._refresh(self.plan)
        self._fill(row)

    def _update_text(self) -> None:
        self.report.ChangeValue(routing_report(self.plan))
        self.steps.ChangeValue(setup_steps(self.plan))

    def chosen(self) -> CallPlan:
        """The plan as it stands when the window closes."""
        self._sync_flags()
        return self.plan
