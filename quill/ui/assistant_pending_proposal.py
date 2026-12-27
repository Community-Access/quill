"""Legacy Ask's actual native proposal bar and typed pending identity.

Only its existing approve/discard handlers can settle a proposal; readers
display the model record but cannot execute an action or fabricate approval.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)

WAITING_APPROVAL = "Review or discard the proposed change before sending another question."


@dataclass(frozen=True, slots=True)
class PendingProposal:
    model: ConversationModel
    record_id: str
    action: str
    text: str
    tool: str

    def payload(self) -> tuple[str, str, str]:
        return self.action, self.text, self.tool

    def valid(self, model: ConversationModel, pending: Any) -> bool:
        if (
            self.model is not model
            or self.payload() != pending
            or self.action not in ("run", "insert", "replace")
        ):
            return False
        try:
            record = model.record(self.record_id)
        except KeyError:
            return False
        return record.kind == RecordKind.APPROVAL and record.state == RecordState.PENDING


class AssistantPendingProposalMixin:
    _pending: tuple[str, str, str] | None = None
    _pending_proposal: PendingProposal | None = None

    def _park_proposal(self, action: str, text: str, tool: str, description: str) -> bool:
        """Record the exact current native proposal, not a guessed match on text."""
        if self._pending is not None or self._pending_proposal is not None:
            return False
        model = self._model
        record = model.append(
            RecordKind.APPROVAL,
            description,
            speaker="Quill",
            classic_text=description,
            state=RecordState.PENDING,
        )
        self._pending = (action, text, tool)
        self._pending_proposal = PendingProposal(model, record.id, action, text, tool)
        model.set_state(SessionState.NEEDS_YOU)
        return True

    def _take_proposal(self, *, accepted: bool) -> tuple[str, str, str] | None:
        pending = self._pending
        if getattr(self, "_legacy_review_active", False):
            self._announce("Close the read-only review to answer the original approval.")
            return None
        if pending is None:
            return None
        proposal = self._pending_proposal
        valid = proposal is not None and proposal.valid(self._model, pending)
        if accepted and not valid:
            self._announce("That proposal is no longer current. Discard it instead.")
            return None
        # Discard is always safe, even when a stale or already-settled
        # proposal must be withdrawn. Never use a missing record as authority.
        self._pending = self._pending_proposal = None
        if proposal is not None:
            if valid:
                proposal.model.resolve_request(proposal.record_id, accepted=accepted)
            else:
                self._withdraw_exact(proposal)
        self._show_approval(False)
        return pending

    def _withdraw_exact(self, proposal: PendingProposal) -> None:
        try:
            if proposal.model.record(proposal.record_id).state == RecordState.PENDING:
                proposal.model.resolve_request(proposal.record_id, accepted=False)
        except KeyError:
            pass

    def _withdraw_proposal(self) -> None:
        proposal = self._pending_proposal
        self._pending = self._pending_proposal = None
        if proposal is not None:
            self._withdraw_exact(proposal)
            proposal.model.set_state(SessionState.STOPPED)

    def _show_approval(self, show: bool, label: str = "") -> None:
        self.approval_label.SetLabel(label)
        self.approve_button.Show(show)
        self.discard_button.Show(show)
        self.approve_button.Enable(show)
        self.discard_button.Enable(show)
        self.dialog.Layout()

    def _on_approve(self, _event: object) -> None:
        pending = self._take_proposal(accepted=True)
        if pending is None:
            return
        action, text, tool = pending
        self._turn_in_flight = True
        opened_review = False
        applied = False
        try:
            if action == "run":
                title = self._tool_titles.get(tool, tool)
                self._run_command(tool)
                self._append("Quill", f"Ran: {title}")
            elif action == "insert":
                self._insert_text(text)
                self._append("Quill", "Inserted into the document.")
            elif action == "replace":
                if self._get_selection():
                    selection = self._get_selection()
                    if self._review_changes is not None and selection != text:
                        self._review_changes(selection, text, self._apply_reviewed_replace)
                        self._append("Quill", "Opened the change review.")
                        opened_review = True
                    else:
                        self._replace_selection(text)
                        self._append("Quill", "Replaced the selection.")
                else:
                    self._insert_text(text)
                    self._append("Quill", "No selection — inserted at the cursor.")
            applied = not opened_review
        except Exception as exc:  # noqa: BLE001
            self._append("Quill", f"Couldn't apply that: {exc}")
            self._announce("Could not apply the proposal.")
        finally:
            self._turn_in_flight = False
            self._set_busy(False)
        if applied:
            self._announce("Applied")
        self._focus_composer()

    def _apply_reviewed_replace(self, reviewed_text: str) -> None:
        self._replace_selection(reviewed_text)
        self._append("Quill", "Applied the reviewed changes.")
        self._announce("Applied reviewed changes")

    def _on_discard(self, _event: object) -> None:
        if self._take_proposal(accepted=False) is None:
            return
        self._append("Quill", "Discarded — nothing was changed.")
        self._announce("Discarded")
        self._set_busy(False)
        self._focus_composer()
