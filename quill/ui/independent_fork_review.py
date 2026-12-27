"""Select and compare actual same-owner live fork replies without any new AI request."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai import agent_release_scope
from quill.core.ai.fork_comparison import (
    IndependentForkReply,
    independent_fork_reply,
    independent_fork_text,
)
from quill.core.ai.fork_text_draft import ForkConnection, ready_fork_connections
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, agent_window_is_live, live_agent_windows
from quill.ui.conversation_read_privacy import ReadReviewScope, owner_protected

TITLE = "Compare Two Independent Fork Replies"
UNAVAILABLE = (
    "Open two settled forks from the same reviewed answer, using distinct ready text-only "
    "AIs. Send the exact same first message in each, with no later messages or unsent draft. "
    "Nothing was sent or compared."
)


@dataclass(frozen=True, slots=True)
class LiveReply:
    window: Any
    source: Any
    lease: Any
    lineage: Any
    model: Any
    choice: ForkConnection
    reply: IndependentForkReply


def _capture(window: Any, parent: Any) -> LiveReply | None:
    # Import only at call time: the actual frame also owns the entry button.
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame

    try:
        if (
            not isinstance(window, ForkDraftFrame)
            or not agent_window_is_live(window)
            or window.GetParent() is not parent
            or owner_protected(window)
            or owner_protected(parent)
            or window._busy
            or window.message_box.GetValue().strip()
        ):
            return None
        model = window._conversation.model
        source = window._fork_source
        lineage = window._lineage
        choice = window._relay_choice
        if (
            source is None
            or lineage is None
            or source.reviewed != lineage.source
            or window._comparison_model is not model
            or LIVE_AGENT_VIEWS.get(model.session.id) is not window._views
            or window._views.model is not model
            or model.session.engine != choice.name
            or window._service is not window._fork_service
            or window._fork_service.connection_in_use != choice.connection
            or not window._relay_consent()
            or choice not in ready_fork_connections(window._relay_route)
            or window._conversation.excerpts
        ):
            return None
        original = source.source_for(window)
        if original is None:
            return None
        return LiveReply(
            window,
            original,
            source,
            lineage,
            model,
            choice,
            independent_fork_reply(original, model, lineage),
        )
    except Exception:  # noqa: BLE001 - uncertain owner, route or view cannot compare
        return None


def _eligible(first: LiveReply, other: LiveReply) -> bool:
    return (
        first.window is not other.window
        and first.model is not other.model
        and first.reply.session_id != other.reply.session_id
        and first.source is other.source
        and first.reply.reviewed == other.reply.reviewed
        and first.choice.connection != other.choice.connection
        and first.reply.prompt_digest == other.reply.prompt_digest
    )


def _choose(window: Any, labels: list[str]) -> int | None:
    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

    dialog = wx.SingleChoiceDialog(
        window, "Choose the other completed first reply. Nothing will be sent.", TITLE, labels
    )
    try:
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        if show_modal_dialog(dialog, TITLE) == wx.ID_OK:
            return int(dialog.GetSelection())
        return None
    finally:
        dialog.Destroy()


def compare_live_forks(
    window: Any,
    *,
    announce: Callable[[str], None],
    choose: Callable[[Any, list[str]], int | None] = _choose,
    show: Callable[[str], None],
) -> None:
    """Offer only eligible native peers and revalidate exact selection after the modal."""
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        announce("Independent fork comparison is not available in this release.")
        return
    from quill.ui.agent_text_relay_dialog import _owner_service
    from quill.ui.external_change_timer import modal_window_open

    try:
        if modal_window_open(window):
            announce(UNAVAILABLE)
            return
        parent = window.GetParent()
        service = _owner_service(window, announce)
        epoch = service.presentation_epoch if service else None
        scope = ReadReviewScope(window)

        def current() -> bool:
            return (
                not scope.protected
                and scope.valid
                and _owner_service(window, announce) is service
                and (
                    service is None
                    or (service.presentation_epoch == epoch and not service.presentation_active)
                )
                and not presenting(window)
                and not presenting(parent)
            )

        first = _capture(window, parent) if current() else None
        if first is None:
            announce(UNAVAILABLE)
            return
        candidates = [
            item
            for candidate in live_agent_windows()
            if (item := _capture(candidate, parent)) is not None and _eligible(first, item)
        ]
        if not candidates:
            announce(UNAVAILABLE)
            return
        labels = [
            f"Reply {index}: {item.choice.name}, {item.choice.model or 'configured model'}"
            for index, item in enumerate(candidates, 1)
        ]
        index = choose(window, labels)
        if index is None:
            return
        if not 0 <= index < len(candidates) or not current():
            announce(UNAVAILABLE)
            return
        selected = candidates[index]
        now_first = _capture(window, parent)
        now_other = _capture(selected.window, parent)
        if (
            now_first is None
            or now_other is None
            or now_first != first
            or now_first.lease is not first.lease
            or now_first.lineage is not first.lineage
            or now_other != selected
            or now_other.lease is not selected.lease
            or now_other.lineage is not selected.lineage
            or not _eligible(now_first, now_other)
            or not current()
        ):
            announce(UNAVAILABLE)
            return
        text = independent_fork_text(now_first.reply, now_other.reply)
    except Exception:  # noqa: BLE001 - stale windows and selection cannot disclose
        announce(UNAVAILABLE)
        return
    if current():
        show(text)
