"""Explicitly reviewed text-only relay in a separate, owner-scoped native dialog."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai import agent_release_scope
from quill.core.ai.agent_text_relay import MAX_REQUESTS, RelayDraft, RelaySource, TextRelay
from quill.core.ai.conversation_model import RecordKind, RecordState
from quill.core.ai.fork_text_draft import ForkConnection, NamedTextRoute, ready_fork_connections
from quill.core.announce import AnnouncementService
from quill.core.announce.presentation_transition import ReplayLease
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_presenting_output import presenting
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size, fit_to_work_area
from quill.ui.external_change_timer import modal_window_open
from quill.ui.hosted_ai_dialogs import _PAD, _read_only
from quill.ui.project_task_layout import ProjectTaskPanel
from quill.ui.read_only_text import size_window_for_reading

TITLE = "Send Last Answer to Another Agent"


class RelayStatusDelivery:
    """One semantic status through the exact existing owner's announcement path."""

    def __init__(
        self,
        service: AnnouncementService,
        allowed: Callable[[], bool],
        announce: Callable[[str], None],
    ) -> None:
        self.service = service
        self.epoch = service.presentation_epoch
        self._allowed = allowed
        self._announce = announce
        self._last = ""

    @property
    def valid(self) -> bool:
        return (
            self.epoch == self.service.presentation_epoch and not self.service.presentation_active
        )

    def __call__(self, status: str) -> None:
        if status == self._last:
            return
        self._last = status
        # Consume changes even when protected; never replay after an entry/exit.
        if self.valid and self._allowed():
            self._announce(status)


def _owner_service(window: Any, announce: Callable[[str], None]) -> AnnouncementService | None:
    """Only a verified bound Full editor callback, not an inferred app/voice owner."""
    owner = getattr(announce, "__self__", None)
    service = getattr(owner, "_announcement_service", None)
    if (
        isinstance(service, AnnouncementService)
        and getattr(owner, "frame", None) is window.GetParent()
    ):
        return service
    return None


class TextRelayDialog(wx.Dialog):
    """No task commands, links, clipboard automation or inherited tools."""

    def __init__(
        self,
        parent: wx.Window | None,
        relay: TextRelay,
        allowed: Callable[[], bool],
        choices: tuple[ForkConnection, ForkConnection],
        announce: Callable[[str], None] = lambda _text: None,
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._relay = relay
        self._allowed = allowed
        self._shown: RelayDraft | None = None
        self._announce = announce
        self._last_status = relay.status
        root = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(root)
        self.body = ProjectTaskPanel(self)
        body = wx.BoxSizer(wx.VERTICAL)
        self.body.SetSizer(body)
        root.Add(self.body, 1, wx.EXPAND)
        self.about = _read_only(
            self.body,
            body,
            "About this text relay",
            f"At most {MAX_REQUESTS} additional requests, one to {choices[0].name} "
            f"({choices[0].destination}) and one to {choices[1].name} "
            f"({choices[1].destination}). Each can use your plan or billing. "
            "You must review and send each request separately. No other history, "
            "context, files, tools, or automatic follow-up. Review the text privately; "
            "recognized sensitive details are masked, but personal prose may remain.",
            "The two configured AIs, destinations, request ceiling and what is sent.",
            grow=False,
        )
        self.transcript = _read_only(
            self.body,
            body,
            "Reviewed exchange",
            "",
            "The selected excerpt and actual replies, labelled by the AI that wrote each.",
            lines=6,
        )
        self.destination = _read_only(
            self.body,
            body,
            "Next request",
            "",
            "Which named AI would receive the next explicit request and how many remain.",
            grow=False,
        )
        body.Add(
            wx.StaticText(self.body, label="Review or edit the exact outgoing text"),
            0,
            wx.LEFT | wx.TOP,
            _PAD,
        )
        self.outgoing = wx.TextCtrl(self.body, style=wx.TE_MULTILINE | wx.TE_WORDWRAP)
        set_accessible_name(self.outgoing, "Review or edit the exact outgoing text")
        self.outgoing.SetHelpText(
            "Only this displayed text goes to the named AI when you press Send Reviewed Text. "
            "Nothing goes automatically. Edit or shorten it before sending."
        )
        self.outgoing.SetMinSize(dip_size(self.outgoing, -1, 120))
        body.Add(self.outgoing, 1, wx.EXPAND | wx.ALL, _PAD)
        self.status = _read_only(
            self.body,
            body,
            "Relay status",
            "",
            "Request outcome and whether another send is possible.",
            grow=False,
        )
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.send_button = wx.Button(self, label="Send Reviewed Text")
        self.send_button.SetHelpText(
            "Sends only the reviewed text to the named AI. Never retries elsewhere."
        )
        self.send_button.Bind(wx.EVT_BUTTON, lambda _event: self._send())
        self.stop_button = wx.Button(self, label="Stop Relay")
        self.stop_button.SetHelpText(
            "Cancels this relay's pending request and prevents any further send."
        )
        self.stop_button.Bind(wx.EVT_BUTTON, lambda _event: self._relay.stop())
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this private exchange and stops any pending request.")
        close.SetDefault()
        close.Bind(wx.EVT_BUTTON, lambda _event: self.EndModal(wx.ID_CANCEL))
        for button in (self.send_button, self.stop_button, close):
            row.Add(button, 0, wx.RIGHT, _PAD)
        root.Add(row, 0, wx.EXPAND | wx.ALL, _PAD)
        apply_modal_ids(self, affirmative_id=wx.ID_NONE, escape_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, self._closing)
        self.Bind(wx.EVT_ACTIVATE, self._activated)
        self.body.enable_scrolling()
        size_window_for_reading(self, largest=(720, 720))
        fit_to_work_area(self)
        self.Layout()
        self.body.Layout()
        self.refresh()
        self.outgoing.SetFocus()

    def refresh(self) -> None:
        if not self or self.IsBeingDeleted():
            return
        if not self._allowed():
            self.transcript.ChangeValue("")
            self.outgoing.ChangeValue("")
            self.destination.ChangeValue("")
            self.status.ChangeValue("The source or permission changed. Relay unavailable.")
            self.send_button.Disable()
            self.stop_button.Disable()
            if self._relay.busy:
                self._relay.stop()
            return
        text = "\n\n".join(
            f"{speaker}:\n{words}" for speaker, words in self._relay.model.messages()
        )
        if text != self.transcript.GetValue():
            selection = self.transcript.GetSelection()
            self.transcript.ChangeValue(text)
            self.transcript.SetSelection(*selection)
        draft = self._relay.draft
        if draft is not self._shown:
            self._shown = draft
            self.outgoing.ChangeValue(draft.text if draft else "")
        self.destination.ChangeValue(
            f"Request {draft.number} of {MAX_REQUESTS}: {draft.recipient.name}, "
            f"destination {draft.recipient.destination}."
            if draft
            else "No further request ready."
        )
        status = self._relay.status
        self.status.ChangeValue(status)
        # Native text controls do not speak asynchronous changes when unfocused.
        # Announce only a new semantic outcome, not every working-state update or raw reply.
        if status != self._last_status:
            self._last_status = status
            if status.startswith(("Reply from ", "The chosen AI", "The reply", "Review a shorter")):
                self._announce(status)
        self.outgoing.SetEditable(draft is not None)
        self.send_button.Enable(draft is not None and not self._relay.busy)
        self.stop_button.Enable(draft is not None or self._relay.busy)

    def _send(self) -> None:
        if self._shown is not None:
            self._relay.send(self._shown, self.outgoing.GetValue())
        self.refresh()

    def _closing(self, event: wx.CloseEvent) -> None:
        self._relay.stop()
        event.Skip()

    def _activated(self, event: wx.ActivateEvent) -> None:
        self.refresh()
        event.Skip()


def open_text_relay(
    window: Any,
    service: NamedTextRoute,
    choice: ForkConnection,
    consent: Callable[[], bool],
    announce: Callable[[str], None],
) -> None:
    """The existing actual fork frame, last settled answer and weak owner lease."""
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        announce("External agent exchange is not available in this release.")
        return
    source = window._fork_source
    lineage = window._lineage
    model = window._conversation.model
    if source is None or lineage is None or modal_window_open(window):
        announce("Choose the original settled fork before opening a relay. Nothing was sent.")
        return
    original = source.source_for(window)
    if original is None:
        announce("The original task owner is no longer available. Nothing was sent.")
        return

    selected: RelaySource | None = None
    owner_service = _owner_service(window, announce)
    owner_epoch = owner_service.presentation_epoch if owner_service else None

    def allowed() -> bool:
        try:
            return bool(
                window
                and not window.IsBeingDeleted()
                and not presenting(window)
                and (
                    owner_service is None
                    or (
                        _owner_service(window, announce) is owner_service
                        and owner_service.presentation_epoch == owner_epoch
                        and not owner_service.presentation_active
                    )
                )
                and not window._busy
                and window._fork_source is source
                and window._lineage is lineage
                and window._conversation.model is model
                and model.session.engine == choice.name
                and source.source_for(window) is original
                and (selected is None or selected.current(model))
                and consent()
                and not window.message_box.GetValue().strip()
            )
        except Exception:  # noqa: BLE001 - stale native owner cannot send
            return False

    dialog: TextRelayDialog | None = None
    try:
        if not allowed():
            raise ValueError
        answers = [
            row
            for row in model.records
            if row.kind is RecordKind.ANSWER and row.state is RecordState.DONE
        ]
        if not answers or not model.turns or answers[-1].turn != model.turns[-1].number:
            raise ValueError
        selected = RelaySource.capture(model, answers[-1].id)
        others = [c for c in ready_fork_connections(service) if c.connection != choice.connection]
        if len(others) != 1:
            raise ValueError
        other = others[0]
        relay = TextRelay(
            service,
            model,
            selected,
            choice,
            other,
            allowed=allowed,
            changed=lambda: dialog.refresh() if dialog is not None else None,
        )
    except Exception:  # noqa: BLE001 - do not expose provider/owner error details
        announce(
            "Relay needs a settled fork with no unsent draft and two ready text-only AIs. "
            "Nothing sent."
        )
        return
    # Lite's existing direct speech path is not an AnnouncementService. Do not
    # create an unverified new speech path; its semantic status remains readable.
    delivery = RelayStatusDelivery(owner_service, allowed, announce) if owner_service else None
    dialog = TextRelayDialog(
        window, relay, allowed, (other, choice), delivery or (lambda _text: None)
    )
    lease = (
        ReplayLease(owner_service, owner_epoch, dialog.refresh)
        if owner_service is not None and owner_epoch is not None
        else None
    )
    try:
        show_modal_dialog(dialog, TITLE)
    finally:
        if lease is not None:
            lease.close()
        relay.stop()
        dialog.Destroy()
