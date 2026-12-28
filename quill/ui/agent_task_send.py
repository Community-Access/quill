"""One existing native Send ingress: local actions, queue, context and runner."""

from __future__ import annotations

from typing import Any

from quill.ui.agent_native_draft import draft_lease, refuse_draft
from quill.ui.agent_runtime_window import AgentRuntimeMixin
from quill.ui.agent_voice_host import notify_composer_changed


def send_task_instruction(window: Any) -> None:
    if window._plan_review_waiting():
        window._hooks.announce("Review or dismiss the proposed plan first. Your draft is kept.")
        return
    lease = draft_lease(window)
    if lease is None or not lease.begin_send():
        refuse_draft(window)
        return
    try:
        receipt = lease.capture()
        if receipt is None:
            refuse_draft(window)
            return
        raw = receipt.text
        views = getattr(window, "_views", None)
        notify_composer_changed(views)
        if not lease.unchanged(receipt):
            refuse_draft(window)
            return
        if views is not None and views.handle_terminal_command(raw):
            return
        if not AgentRuntimeMixin._task_authorized(window):
            return
        if not AgentRuntimeMixin._document_target_ready(window):
            return
        text = raw.strip()
        if not text:
            return
        owner = getattr(window, "_context_owner", None)
        prepared = None
        if owner is not None and owner.draft.items:
            # Attachment review is still the actual one-Send authority.
            prepared = owner.review(raw)
            if prepared is None or window._running or window._plan_review_waiting():
                return
        if not lease.unchanged(receipt):
            refuse_draft(window)
            return
        if not AgentRuntimeMixin._task_authorized(window):
            return
        if not AgentRuntimeMixin._document_target_ready(window):
            return
        if window._running and window._runner is not None:
            window._send_while_running(text, receipt=receipt)
            return
        if not lease.consume(receipt):
            refuse_draft(window)
            return
        AgentRuntimeMixin._authorization_remember(window, raw, receipt=receipt)
        if prepared is None:
            record = window._write_message("You", text)
        else:
            record = window._write_message("You", text, attachments=prepared.labels)
        window._release_hold()
        window._last_instruction = text
        if prepared is None:
            start_direct = getattr(window, "_start_direct_restore", None)
            if callable(start_direct) and record is not None:
                start_direct(text, record)
            else:
                window._start(text)
        else:
            window._start(text, reviewed_context=prepared)
        if prepared is not None and window._running:
            owner.submitted(prepared)
        elif prepared is not None:
            lease.restore_if_empty(raw, prior=receipt)
    finally:
        lease.end_send()
