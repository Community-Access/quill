"""Accessible studio dialogs over the publishing services (PRD section 18).

These wx.Dialog surfaces expose already-built, already-tested services -- the
publishing calendar (PRD 18.5), queue schedules (PRD 18.2, 18.4), the approval
workflow (PRD 18.8), and the local draft store (PRD 15, 16) -- without adding any
new domain logic. Every control carries a visible label and an accessible name,
data tables are ``wx.ListCtrl`` report lists with named columns, and every action
is reachable from the keyboard. The dialogs are thin: they read and write the
store and call into ``quill.apps.social.services`` for all reasoning.
"""

from __future__ import annotations

import wx

from quill.apps.social.model import now_ms
from quill.apps.social.services import approvals as approvals_svc
from quill.apps.social.services import queue_schedule as qsched_svc
from quill.apps.social.services.approvals import ApprovalError, ApprovalRecord
from quill.apps.social.services.queue_schedule import (
    BlackoutWindow,
    QueueSchedule,
    Slot,
)
from quill.apps.social.ui.agenda_dialogs import _AGENDA_VIEWS as _AGENDA_VIEWS
from quill.apps.social.ui.agenda_dialogs import _WEEKDAYS as _WEEKDAYS
from quill.apps.social.ui.agenda_dialogs import AgendaDialog as AgendaDialog
from quill.apps.social.ui.agenda_dialogs import DraftsDialog as DraftsDialog
from quill.apps.social.ui.agenda_dialogs import _add_row as _add_row
from quill.apps.social.ui.agenda_dialogs import _fmt_ms_utc as _fmt_ms_utc
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_message_box
from quill.ui.dpi import dip, dip_size
from quill.ui.spin_value import spin_value


class QueueScheduleDialog(wx.Dialog):
    """Create or edit a posting queue schedule (PRD 18.2, 18.4).

    Captures the weekly slots, spacing, daily limit, and blackout windows, then
    persists the schedule to the document store and previews the next computed
    posting slots as confirmation.
    """

    def __init__(self, parent, store, schedule: QueueSchedule | None = None):
        super().__init__(
            parent,
            title="Queue schedule",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._store = store
        self.schedule: QueueSchedule = schedule or QueueSchedule(name="New queue")

        outer = wx.BoxSizer(wx.VERTICAL)

        name_row = wx.BoxSizer(wx.HORIZONTAL)
        name_row.Add(
            wx.StaticText(self, label="Name:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.name = wx.TextCtrl(self, value=self.schedule.name)
        self.name.SetHelpText("Name this queue schedule.")
        self.name.SetName("Schedule name")
        name_row.Add(self.name, 1, wx.RIGHT, 12)
        name_row.Add(
            wx.StaticText(self, label="Time zone (IANA):"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.timezone = wx.TextCtrl(self, value=self.schedule.timezone or "UTC")
        self.timezone.SetHelpText("Choose the time zone used for this schedule.")
        self.timezone.SetName("Time zone")
        name_row.Add(self.timezone, 1)
        outer.Add(name_row, 0, wx.EXPAND | wx.ALL, 8)

        limits = wx.BoxSizer(wx.HORIZONTAL)
        limits.Add(
            wx.StaticText(self, label="Minimum spacing (minutes):"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.min_spacing = wx.SpinCtrl(
            self, min=0, max=10080, initial=self.schedule.min_spacing_min
        )
        self.min_spacing.SetHelpText("Set the minimum minutes between scheduled posts.")
        self.min_spacing.SetName("Minimum spacing minutes")
        limits.Add(self.min_spacing, 0, wx.RIGHT, 12)
        limits.Add(
            wx.StaticText(self, label="Daily limit:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.daily_limit = wx.SpinCtrl(self, min=0, max=100, initial=self.schedule.daily_limit)
        self.daily_limit.SetHelpText("Set the maximum number of posts in a day.")
        self.daily_limit.SetName("Daily limit")
        limits.Add(self.daily_limit, 0)
        outer.Add(limits, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Slots.
        outer.Add(wx.StaticText(self, label="Weekly slots:"), 0, wx.LEFT, 8)
        self.slots_list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.slots_list.SetHelpText("Review the weekly posting times.")
        self.slots_list.SetName("Weekly slots")
        self.slots_list.InsertColumn(0, "Weekday", width=dip(self.slots_list, 120))
        self.slots_list.InsertColumn(1, "Time", width=dip(self.slots_list, 100))
        outer.Add(self.slots_list, 1, wx.EXPAND | wx.ALL, 8)

        slot_row = wx.BoxSizer(wx.HORIZONTAL)
        slot_row.Add(
            wx.StaticText(self, label="Weekday:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.slot_weekday = wx.Choice(self, choices=list(_WEEKDAYS))
        self.slot_weekday.SetHelpText("Choose the day for a posting time.")
        self.slot_weekday.SetName("Slot weekday")
        self.slot_weekday.SetSelection(0)
        slot_row.Add(self.slot_weekday, 0, wx.RIGHT, 12)
        slot_row.Add(
            wx.StaticText(self, label="Hour:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.slot_hour = wx.SpinCtrl(self, min=0, max=23, initial=9)
        self.slot_hour.SetHelpText("Enter an hour from zero to 23.")
        self.slot_hour.SetName("Slot hour")
        slot_row.Add(self.slot_hour, 0, wx.RIGHT, 12)
        slot_row.Add(
            wx.StaticText(self, label="Minute:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.slot_minute = wx.SpinCtrl(self, min=0, max=59, initial=0)
        self.slot_minute.SetHelpText("Enter a minute from zero to 59.")
        self.slot_minute.SetName("Slot minute")
        slot_row.Add(self.slot_minute, 0, wx.RIGHT, 12)
        self.add_slot_btn = wx.Button(self, label="&Add slot")
        self.add_slot_btn.SetHelpText("Add this weekday and time to the schedule.")
        self.add_slot_btn.SetName("Add slot")
        slot_row.Add(self.add_slot_btn, 0, wx.RIGHT, 6)
        self.remove_slot_btn = wx.Button(self, label="&Remove slot")
        self.remove_slot_btn.SetHelpText("Delete the selected posting time.")
        self.remove_slot_btn.SetName("Remove slot")
        slot_row.Add(self.remove_slot_btn, 0)
        outer.Add(slot_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Blackout windows.
        outer.Add(wx.StaticText(self, label="Blackout windows:"), 0, wx.LEFT, 8)
        self.blackout_list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.blackout_list.SetHelpText("Review periods when posts should be held back.")
        self.blackout_list.SetName("Blackout windows")
        self.blackout_list.InsertColumn(0, "Start (ms UTC)", width=dip(self.blackout_list, 140))
        self.blackout_list.InsertColumn(1, "End (ms UTC)", width=dip(self.blackout_list, 140))
        self.blackout_list.InsertColumn(2, "Reason", width=dip(self.blackout_list, 200))
        outer.Add(self.blackout_list, 0, wx.EXPAND | wx.ALL, 8)

        bo_row = wx.BoxSizer(wx.HORIZONTAL)
        bo_row.Add(
            wx.StaticText(self, label="Start ms:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.bo_start = wx.TextCtrl(self, value="0")
        self.bo_start.SetHelpText("Enter the start timestamp in milliseconds.")
        self.bo_start.SetName("Blackout start ms")
        bo_row.Add(self.bo_start, 0, wx.RIGHT, 12)
        bo_row.Add(
            wx.StaticText(self, label="End ms:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.bo_end = wx.TextCtrl(self, value="0")
        self.bo_end.SetHelpText("Enter the end timestamp in milliseconds.")
        self.bo_end.SetName("Blackout end ms")
        bo_row.Add(self.bo_end, 0, wx.RIGHT, 12)
        bo_row.Add(
            wx.StaticText(self, label="Reason:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.bo_reason = wx.TextCtrl(self)
        self.bo_reason.SetHelpText("Record why posts should be held during this period.")
        self.bo_reason.SetName("Blackout reason")
        bo_row.Add(self.bo_reason, 1, wx.RIGHT, 12)
        self.add_bo_btn = wx.Button(self, label="Add &blackout")
        self.add_bo_btn.SetHelpText("Add this period to the blackout list.")
        self.add_bo_btn.SetName("Add blackout")
        bo_row.Add(self.add_bo_btn, 0, wx.RIGHT, 6)
        self.remove_bo_btn = wx.Button(self, label="Remove blac&kout")
        self.remove_bo_btn.SetHelpText("Delete the selected blackout period.")
        self.remove_bo_btn.SetName("Remove blackout")
        bo_row.Add(self.remove_bo_btn, 0)
        outer.Add(bo_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Preview + save.
        outer.Add(wx.StaticText(self, label="Next slots preview:"), 0, wx.LEFT, 8)
        self.preview = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, -1, 90),
        )
        self.preview.SetHelpText("Check the proposed posting times before saving.")
        self.preview.SetName("Next slots preview")
        outer.Add(self.preview, 0, wx.EXPAND | wx.ALL, 8)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        self.save_btn = wx.Button(self, label="&Save schedule")
        self.save_btn.SetHelpText("Save this queue schedule.")
        self.save_btn.SetName("Save schedule")
        close_btn = wx.Button(self, wx.ID_CANCEL, label="Close")
        bind_close_button(self, close_btn, modeless=False)
        close_btn.SetHelpText("Close the schedule editor.")
        close_btn.SetName("Close")
        btns.Add(self.save_btn, 0, wx.RIGHT, 6)
        btns.Add(close_btn, 0)
        outer.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)

        self.SetSizer(outer)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 820, 720))

        self.add_slot_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_add_slot())
        self.remove_slot_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_remove_slot())
        self.add_bo_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_add_blackout())
        self.remove_bo_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_remove_blackout())
        self.save_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_save())

        self._reload_slots()
        self._reload_blackouts()
        self._refresh_preview()

    # -- slots ---------------------------------------------------------------

    def _reload_slots(self) -> None:
        self.slots_list.DeleteAllItems()
        for slot in self.schedule.slots:
            weekday = _WEEKDAYS[slot.weekday % 7]
            _add_row(self.slots_list, [weekday, f"{slot.hour:02d}:{slot.minute:02d}"])

    def _on_add_slot(self) -> None:
        slot = Slot(
            weekday=self.slot_weekday.GetSelection(),
            hour=spin_value(self.slot_hour),
            minute=spin_value(self.slot_minute),
        )
        self.schedule.slots.append(slot)
        self._reload_slots()
        self._refresh_preview()

    def _on_remove_slot(self) -> None:
        idx = self.slots_list.GetFirstSelected()
        if 0 <= idx < len(self.schedule.slots):
            del self.schedule.slots[idx]
            self._reload_slots()
            self._refresh_preview()

    # -- blackout windows ----------------------------------------------------

    def _reload_blackouts(self) -> None:
        self.blackout_list.DeleteAllItems()
        for window in self.schedule.blackout_windows:
            _add_row(
                self.blackout_list,
                [str(window.start_ms), str(window.end_ms), window.reason],
            )

    def _on_add_blackout(self) -> None:
        try:
            start = int(self.bo_start.GetValue().strip() or "0")
            end = int(self.bo_end.GetValue().strip() or "0")
        except ValueError:
            show_message_box(
                "Blackout start and end must be integer milliseconds.",
                "Queue schedule",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        self.schedule.blackout_windows.append(
            BlackoutWindow(start_ms=start, end_ms=end, reason=self.bo_reason.GetValue())
        )
        self._reload_blackouts()
        self._refresh_preview()

    def _on_remove_blackout(self) -> None:
        idx = self.blackout_list.GetFirstSelected()
        if 0 <= idx < len(self.schedule.blackout_windows):
            del self.schedule.blackout_windows[idx]
            self._reload_blackouts()
            self._refresh_preview()

    # -- build / persist -----------------------------------------------------

    def _apply_fields(self) -> None:
        self.schedule.name = self.name.GetValue().strip() or "New queue"
        self.schedule.timezone = self.timezone.GetValue().strip() or "UTC"
        self.schedule.min_spacing_min = spin_value(self.min_spacing)
        self.schedule.daily_limit = spin_value(self.daily_limit)

    def _refresh_preview(self) -> None:
        self._apply_fields()
        if not self.schedule.slots:
            self.preview.SetValue("Add at least one slot to preview posting times.")
            return
        now = now_ms()
        horizon = now + 14 * 86_400_000
        slots = qsched_svc.slots_between(self.schedule, now, horizon)
        first = qsched_svc.next_slot(self.schedule, now, [], now=now)
        lines: list[str] = []
        if first is None:
            lines.append("No available slot in the next 366 days.")
        else:
            lines.append(f"Next available slot: {_fmt_ms_utc(first)} UTC")
        lines.append(f"{len(slots)} slot(s) in the next 14 days:")
        for ms in slots[:6]:
            lines.append(f"  {_fmt_ms_utc(ms)} UTC")
        self.preview.SetValue("\n".join(lines))

    def _on_save(self) -> None:
        self._apply_fields()
        qsched_svc.save(self._store, self.schedule)
        self._refresh_preview()
        show_message_box(
            f"Saved schedule '{self.schedule.name}'.",
            "Queue schedule",
            wx.OK | wx.ICON_INFORMATION,
            self,
        )


# -- approvals ----------------------------------------------------------------


class ApprovalsDialog(wx.Dialog):
    """Review approval records and drive review-side transitions (PRD 18.8).

    Lists persisted approval records with their state and audit trail. The
    Request approval, Approve, and Request changes actions are gated by the
    selected role via ``approvals.can_perform`` and append audit entries.
    """

    def __init__(self, parent, store):
        super().__init__(
            parent,
            title="Approvals",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._store = store
        self._records: list[ApprovalRecord] = []

        outer = wx.BoxSizer(wx.VERTICAL)

        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(
            wx.StaticText(self, label="Acting as role:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.role = wx.Choice(self, choices=list(approvals_svc.ROLES))
        self.role.SetHelpText("Choose the role for reviewing drafts.")
        self.role.SetName("Acting role")
        self.role.SetSelection(0)
        top.Add(self.role, 0, wx.RIGHT, 12)
        top.Add(
            wx.StaticText(self, label="Draft:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.draft = wx.Choice(self, choices=[])
        self.draft.SetHelpText("Choose a draft to submit for approval.")
        self.draft.SetName("Draft")
        top.Add(self.draft, 1)
        outer.Add(top, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(self, label="Approval records:"), 0, wx.LEFT, 8)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetHelpText("Select a request to check its status and history.")
        self.list.SetName("Approval records")
        self.list.InsertColumn(0, "Record", width=dip(self.list, 160))
        self.list.InsertColumn(1, "Draft", width=dip(self.list, 160))
        self.list.InsertColumn(2, "State", width=dip(self.list, 140))
        self.list.InsertColumn(3, "Audit steps", width=dip(self.list, 100))
        outer.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(self, label="Audit trail:"), 0, wx.LEFT, 8)
        self.audit = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, -1, 120),
        )
        self.audit.SetHelpText("Read the history of the selected approval request.")
        self.audit.SetName("Audit trail")
        outer.Add(self.audit, 0, wx.EXPAND | wx.ALL, 8)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        self.request_btn = wx.Button(self, label="&Request approval")
        self.request_btn.SetHelpText("Submit the selected draft for review.")
        self.request_btn.SetName("Request approval")
        self.approve_btn = wx.Button(self, label="&Approve")
        self.approve_btn.SetHelpText("Approve the selected request.")
        self.approve_btn.SetName("Approve")
        self.changes_btn = wx.Button(self, label="Request c&hanges")
        self.changes_btn.SetHelpText("Return the request for changes.")
        self.changes_btn.SetName("Request changes")
        close_btn = wx.Button(self, wx.ID_CANCEL, label="Close")
        bind_close_button(self, close_btn, modeless=False)
        close_btn.SetHelpText("Close the approvals window.")
        close_btn.SetName("Close")
        for b in (self.request_btn, self.approve_btn, self.changes_btn, close_btn):
            btns.Add(b, 0, wx.RIGHT, 6)
        outer.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)

        self.SetSizer(outer)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 820, 560))

        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._show_audit())
        self.request_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_request())
        self.approve_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_approve())
        self.changes_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_changes())

        self._reload_drafts()
        self._reload_records()

    # -- data ----------------------------------------------------------------

    def _reload_drafts(self) -> None:
        self._drafts = self._store.list_drafts()
        labels = [f"{d.name or '(untitled)'} [{d.draft_id}]" for d in self._drafts]
        self.draft.Set(labels)
        if self._drafts:
            self.draft.SetSelection(0)

    def _reload_records(self) -> None:
        self._records = approvals_svc.load_all(self._store)
        self.list.DeleteAllItems()
        for record in self._records:
            _add_row(
                self.list,
                [
                    record.record_id,
                    record.draft_id or "(none)",
                    record.state,
                    str(len(record.audit)),
                ],
            )
        if self._records:
            self.list.Select(0)
            self.list.Focus(0)
        self._show_audit()

    def _selected_record(self) -> ApprovalRecord | None:
        idx = self.list.GetFirstSelected()
        if idx < 0 or idx >= len(self._records):
            return None
        return self._records[idx]

    def _selected_draft_id(self) -> str:
        idx = self.draft.GetSelection()
        if idx < 0 or idx >= len(self._drafts):
            return ""
        return self._drafts[idx].draft_id

    def _current_role(self) -> str:
        return approvals_svc.ROLES[self.role.GetSelection()]

    def _show_audit(self) -> None:
        record = self._selected_record()
        if record is None:
            self.audit.SetValue("No record selected.")
            return
        lines = [f"State: {record.state}"]
        for entry in record.audit:
            lines.append(
                f"{_fmt_ms_utc(entry.at_ms)} UTC -- {entry.actor} ({entry.role}) "
                f"{entry.action}: {entry.from_state} to {entry.to_state}"
                + (f" -- {entry.note}" if entry.note else "")
            )
        if not record.audit:
            lines.append("No audit steps yet.")
        self.audit.SetValue("\n".join(lines))

    # -- actions -------------------------------------------------------------

    def _record_for_selected_draft(self) -> ApprovalRecord:
        draft_id = self._selected_draft_id()
        for record in self._records:
            if record.draft_id == draft_id and draft_id:
                return record
        return ApprovalRecord(draft_id=draft_id)

    def _guard(self, action: str) -> bool:
        role = self._current_role()
        if not approvals_svc.can_perform(role, action):
            show_message_box(
                f"Role {role} may not {action}.",
                "Approvals",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return False
        return True

    def _apply(self, record: ApprovalRecord, mover) -> None:
        role = self._current_role()
        try:
            mover(record, actor=self._store.path.stem or "me", role=role)
        except ApprovalError as exc:
            show_message_box(str(exc), "Approvals", wx.OK | wx.ICON_INFORMATION, self)
            return
        approvals_svc.save(self._store, record)
        self._reload_records()

    def _on_request(self) -> None:
        if not self._guard("submit"):
            return
        record = self._record_for_selected_draft()
        role = self._current_role()
        # Move an untouched idea to draft first so it can be submitted for review.
        if record.state == "idea":
            try:
                approvals_svc.transition(
                    record, "draft", actor=self._store.path.stem or "me", role=role
                )
            except ApprovalError as exc:
                show_message_box(str(exc), "Approvals", wx.OK | wx.ICON_INFORMATION, self)
                return
        self._apply(record, approvals_svc.request_approval)

    def _on_approve(self) -> None:
        if not self._guard("approve"):
            return
        record = self._selected_record()
        if record is None:
            show_message_box(
                "Select a record to approve.",
                "Approvals",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        self._apply(record, approvals_svc.approve)

    def _on_changes(self) -> None:
        if not self._guard("request_changes"):
            return
        record = self._selected_record()
        if record is None:
            show_message_box(
                "Select a record to send back.",
                "Approvals",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        self._apply(record, approvals_svc.request_changes)


# -- shared helpers -----------------------------------------------------------
