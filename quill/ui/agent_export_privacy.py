"""One Save As opening, bound to the current conversation and owner epoch."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from quill.core.ai.chat_export import export_conversation
from quill.core.ai.conversation_model import ConversationModel
from quill.core.announce.presentation_transition import ReplayLease
from quill.core.announce.service import AnnouncementService
from quill.core.error_codes import user_facing_message
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import agent_window_is_live

EXPORT_HELD = (
    "Conversation privacy context changed or is unavailable. Reopen the conversation to export."
)


class ConversationExportLease:
    """One irreversible owner-service transition lease, including a model snapshot."""

    def __init__(
        self,
        service: AnnouncementService,
        window: Any,
        owner: Any,
        current: Callable[[], bool],
    ) -> None:
        self._service = service
        self._window = window
        self._owner = owner
        self._current = current
        self._lease = ReplayLease(service, service.presentation_epoch, lambda: None)

    @property
    def valid(self) -> bool:
        try:
            return (
                self._lease.valid
                and not self._service.presentation_active
                and not presenting(self._window)
                and not presenting(self._owner)
                and self._current()
            )
        except (AttributeError, RuntimeError):
            return False

    def close(self) -> None:
        self._lease.close()


def hosted_export_lease(window: Any) -> ConversationExportLease | None:
    """Use the actual shared Full/Lite binding, not a guessed global service."""
    try:
        view = window._views
        binding = view._voice
        hooks = binding.hooks
        owner, settings, service = hooks.owner, hooks.settings, hooks.announcements
        conversation = window._conversation
        model = conversation.model
    except (AttributeError, RuntimeError):
        return None
    if (
        owner is None
        or not isinstance(service, AnnouncementService)
        or not isinstance(model, ConversationModel)
    ):
        return None
    # Full owns its cached announcement service on the actual editor frame.
    # Lite owns the per-binding service; its future global transaction must
    # advance that exact service as well.
    owner_frame = getattr(owner, "_frame", None) if hooks.app == "quill" else None
    records = model.records
    turns = tuple((turn.speaker, turn.text) for turn in conversation.turns)

    def current() -> bool:
        return (
            agent_window_is_live(window, view)
            and window._views is view
            and view._voice is binding
            and not binding.closed
            and binding.hooks is hooks
            and hooks.owner is owner
            and hooks.settings is settings
            and hooks.announcements is service
            and owner.settings is settings
            and (
                hooks.app == "lite"
                or (
                    hooks.app == "quill"
                    and owner_frame is not None
                    and owner._frame is owner_frame
                    and owner_frame._announcement_service is service
                    and agent_window_is_live(owner_frame.frame)
                    and not presenting(owner_frame)
                )
            )
            and window._conversation is conversation
            and conversation.model is model
            and view.model is model
            and model.records == records
            and tuple((turn.speaker, turn.text) for turn in conversation.turns) == turns
        )

    return ConversationExportLease(service, window, owner, current)


def legacy_export_lease(chat: Any) -> ConversationExportLease | None:
    """Legacy Ask has an explicit owning Full frame, never an inferred callback."""
    try:
        owner = chat._presentation_owner
        if owner._ask_quill_dialog is not chat:
            return None
        service = owner._announce_service()
        settings = owner.settings
        window, model = chat.dialog, chat._model
    except (AttributeError, RuntimeError):
        return None
    if not isinstance(service, AnnouncementService) or not isinstance(model, ConversationModel):
        return None
    records, transcript = model.records, tuple(chat._transcript)

    def current() -> bool:
        return (
            agent_window_is_live(window)
            and not getattr(chat, "_closed", False)
            and chat.dialog is window
            and chat._presentation_owner is owner
            and owner._ask_quill_dialog is chat
            and agent_window_is_live(owner.frame)
            and owner._announcement_service is service
            and owner.settings is settings
            and chat._model is model
            and model.records == records
            and tuple(chat._transcript) == transcript
        )

    return ConversationExportLease(service, window, owner, current)


def export_reviewed_conversation(
    pairs: Sequence[tuple[str, str]],
    choose: Callable[[], Path | None],
    announce: Callable[[str], None],
    *,
    default_name: str,
    lease: ConversationExportLease | None,
) -> Path | None:
    """No modal return can revive raw text from an older owner/policy epoch."""
    snapshot = tuple((speaker, text) for speaker, text in pairs)
    try:
        if not snapshot:
            announce("There is nothing in this conversation to export yet.")
            return None
        if lease is None or not lease.valid:
            announce(EXPORT_HELD)
            return None
        target = choose()
        if target is None:
            return None
        if not lease.valid:
            announce(EXPORT_HELD)
            return None
        return write_export_snapshot(snapshot, target, announce, default_name, lambda: lease.valid)
    finally:
        if lease is not None:
            lease.close()


def write_export_snapshot(
    snapshot: tuple[tuple[str, str], ...],
    target: Path,
    announce: Callable[[str], None],
    default_name: str,
    current: Callable[[], bool],
) -> Path | None:
    """Only write previously reviewed, immutable pairs after the route's guard."""
    if not current():
        announce(EXPORT_HELD)
        return None
    try:
        written = export_conversation(list(snapshot), target, title=default_name)
    except Exception as error:  # noqa: BLE001 - ordinary writer failures never crash UI
        if current():
            announce(f"Could not export the conversation. {user_facing_message(error)}")
        else:
            announce(EXPORT_HELD)
        return None
    if current():
        count = len(snapshot)
        noun = "message" if count == 1 else "messages"
        announce(f"Exported {count} {noun} to {written.name}.")
    return written
