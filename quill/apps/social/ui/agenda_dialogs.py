"""Social agenda dialogs."""

from __future__ import annotations

import wx

from quill.apps.social.model import now_ms
from quill.apps.social.services import calendar as calendar_svc
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_message_box
from quill.ui.dpi import dip, dip_size
from quill.ui.spin_value import spin_value

_WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

_AGENDA_VIEWS = ("Agenda", "Day", "Week", "Month")


def _add_row(ctrl: wx.ListCtrl, values: list[str]) -> int:
    """Append one row of column strings to a report ``ListCtrl``; return index."""
    idx = ctrl.InsertItem(ctrl.GetItemCount(), values[0])
    for col, text in enumerate(values[1:], start=1):
        ctrl.SetItem(idx, col, text)
    return idx


# -- drafts -------------------------------------------------------------------


class DraftsDialog(wx.Dialog):
    """List and manage saved drafts (PRD 15, 16).

    Exposes :attr:`chosen_draft_id`: when the user picks Edit it is set to the
    selected draft id so the caller can open the composer on it.
    """

    def __init__(self, parent, store):
        super().__init__(
            parent,
            title="Drafts",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._store = store
        self.chosen_draft_id: str = ""

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(wx.StaticText(self, label="Saved drafts:"), 0, wx.LEFT | wx.TOP, 8)

        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetHelpText("Select a draft to edit or delete.")
        self.list.SetName("Drafts")
        self.list.InsertColumn(0, "Name", width=dip(self.list, 160))
        self.list.InsertColumn(1, "Preview", width=dip(self.list, 320))
        self.list.InsertColumn(2, "Targets", width=dip(self.list, 80))
        self.list.InsertColumn(3, "Updated", width=dip(self.list, 140))
        outer.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        self.edit_btn = wx.Button(self, label="&Edit")
        self.edit_btn.SetHelpText("Open the selected draft in the composer.")
        self.edit_btn.SetName("Edit draft")
        self.delete_btn = wx.Button(self, label="&Delete")
        self.delete_btn.SetHelpText("Delete the selected draft.")
        self.delete_btn.SetName("Delete draft")
        close_btn = wx.Button(self, wx.ID_CANCEL, label="Close")
        bind_close_button(self, close_btn, modeless=False)
        close_btn.SetHelpText("Return to the timeline.")
        close_btn.SetName("Close")
        for b in (self.edit_btn, self.delete_btn, close_btn):
            btns.Add(b, 0, wx.RIGHT, 6)
        outer.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)

        self.SetSizer(outer)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 760, 420))

        self.edit_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_edit())
        self.delete_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_delete())
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self._on_edit())

        self._drafts: list = []
        self._reload()

    def _reload(self) -> None:
        self._drafts = self._store.list_drafts()
        self.list.DeleteAllItems()
        for draft in self._drafts:
            name = draft.name or "(untitled)"
            preview = draft.text.strip().replace("\n", " ")[:80] or "(empty)"
            updated = _fmt_ms_utc(draft.updated)
            _add_row(self.list, [name, preview, str(len(draft.targets)), updated])
        if self._drafts:
            self.list.Select(0)
            self.list.Focus(0)

    def _selected_draft(self):
        idx = self.list.GetFirstSelected()
        if idx < 0 or idx >= len(self._drafts):
            return None
        return self._drafts[idx]

    def _on_edit(self) -> None:
        draft = self._selected_draft()
        if draft is None:
            show_message_box("Select a draft first.", "Drafts", wx.OK | wx.ICON_INFORMATION, self)
            return
        self.chosen_draft_id = draft.draft_id
        if self.IsModal():
            self.EndModal(wx.ID_OK)

    def _on_delete(self) -> None:
        draft = self._selected_draft()
        if draft is None:
            show_message_box("Select a draft first.", "Drafts", wx.OK | wx.ICON_INFORMATION, self)
            return
        self._store.delete_draft(draft.draft_id)
        self._reload()


# -- agenda / calendar --------------------------------------------------------


class AgendaDialog(wx.Dialog):
    """Accessible publishing calendar over publication plans (PRD 18.5).

    The agenda list is the accessibility baseline; a view selector switches
    between the flat agenda and day/week/month groupings, and scheduling
    conflicts are surfaced as plain text.
    """

    def __init__(self, parent, store):
        super().__init__(
            parent,
            title="Publishing calendar",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._store = store

        outer = wx.BoxSizer(wx.VERTICAL)

        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(
            wx.StaticText(self, label="View:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.view = wx.Choice(self, choices=list(_AGENDA_VIEWS))
        self.view.SetHelpText("Choose which part of the calendar to review.")
        self.view.SetName("Calendar view")
        self.view.SetSelection(0)
        top.Add(self.view, 0, wx.RIGHT, 12)
        top.Add(
            wx.StaticText(self, label="Minimum spacing (minutes):"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.spacing = wx.SpinCtrl(self, min=0, max=1440, initial=30)
        self.spacing.SetHelpText(
            "Set the minimum minutes between posts when checking for conflicts."
        )
        self.spacing.SetName("Minimum spacing minutes")
        top.Add(self.spacing, 0)
        outer.Add(top, 0, wx.ALL, 8)

        outer.Add(wx.StaticText(self, label="Agenda:"), 0, wx.LEFT, 8)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetHelpText("Review scheduled posts in time order.")
        self.list.SetName("Agenda")
        self.list.InsertColumn(0, "Group", width=dip(self.list, 110))
        self.list.InsertColumn(1, "When", width=dip(self.list, 170))
        self.list.InsertColumn(2, "Account", width=dip(self.list, 110))
        self.list.InsertColumn(3, "Network", width=dip(self.list, 80))
        self.list.InsertColumn(4, "Campaign", width=dip(self.list, 110))
        self.list.InsertColumn(5, "State", width=dip(self.list, 90))
        self.list.InsertColumn(6, "Approval", width=dip(self.list, 90))
        self.list.InsertColumn(7, "Preview", width=dip(self.list, 220))
        outer.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(self, label="Conflicts:"), 0, wx.LEFT, 8)
        self.conflicts = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, -1, 90),
        )
        self.conflicts.SetHelpText("Review potential scheduling conflicts before changing a post.")
        self.conflicts.SetName("Scheduling conflicts")
        outer.Add(self.conflicts, 0, wx.EXPAND | wx.ALL, 8)

        close_btn = wx.Button(self, wx.ID_CANCEL, label="Close")
        bind_close_button(self, close_btn, modeless=False)
        close_btn.SetHelpText("Close the calendar.")
        close_btn.SetName("Close")
        outer.Add(close_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 8)

        self.SetSizer(outer)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 900, 520))

        self.view.Bind(wx.EVT_CHOICE, lambda _e: self._refresh())
        self.spacing.Bind(wx.EVT_SPINCTRL, lambda _e: self._refresh())

        self._refresh()

    def set_view(self, name: str) -> None:
        """Programmatically select a view by name and refresh (test hook)."""
        if name in _AGENDA_VIEWS:
            self.view.SetSelection(_AGENDA_VIEWS.index(name))
            self._refresh()

    def _refresh(self) -> None:
        plans = self._store.list_plans()
        drafts = {d.draft_id: d for d in self._store.list_drafts()}
        campaigns = {c.campaign_id: c for c in self._store.list_campaigns()}
        spacing = spin_value(self.spacing)
        entries = calendar_svc.agenda(
            plans,
            now=now_ms(),
            drafts=drafts,
            campaigns=campaigns,
            min_spacing_min=spacing,
        )
        by_id = {e.plan_id: e for e in entries}

        view = _AGENDA_VIEWS[self.view.GetSelection()]
        if view == "Day":
            groups = calendar_svc.group_by_day(plans)
        elif view == "Week":
            groups = calendar_svc.group_by_week(plans)
        elif view == "Month":
            groups = calendar_svc.group_by_month(plans)
        else:
            groups = None

        self.list.DeleteAllItems()
        if groups is None:
            for entry in entries:
                self._add_entry("", entry)
        else:
            for key, group_plans in groups.items():
                for plan in group_plans:
                    entry = by_id.get(plan.plan_id)
                    if entry is not None:
                        self._add_entry(key, entry)

        pairs = calendar_svc.conflicts(plans, spacing)
        if not pairs:
            self.conflicts.SetValue("No scheduling conflicts.")
        else:
            lines = [f"{len(pairs)} conflict(s) at minimum spacing {spacing} minutes:"]
            for pair in pairs:
                lines.append(
                    f"account {pair.first.account_id}: plans "
                    f"{pair.first.plan_id} and {pair.second.plan_id}, "
                    f"gap {pair.gap_min} minutes"
                )
            self.conflicts.SetValue("\n".join(lines))

    def _add_entry(self, group: str, entry) -> None:
        _add_row(
            self.list,
            [
                group,
                entry.when_text,
                entry.account_id or "(none)",
                entry.network or "(unknown)",
                entry.campaign or "(none)",
                entry.state,
                entry.approval_state,
                entry.preview,
            ],
        )


# -- queue schedule -----------------------------------------------------------


def _fmt_ms_utc(ms: int | None) -> str:
    """Format epoch milliseconds as a plain UTC ``YYYY-MM-DD HH:MM`` string."""
    if not ms:
        return "unscheduled"
    from datetime import UTC, datetime

    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    return dt.strftime("%Y-%m-%d %H:%M")
