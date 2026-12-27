"""Rebuild only registered conversation reader controls at the Presenting boundary.

The native host continues owning subscriptions, actual tasks, composer, and
authority. Before calling this adapter it must suspend raw callbacks, close
all review dialogs, route session/diagnostics/clipboard/export/announcement
sources through the appropriate protections, and freeze or hide the window.
Until the entire boundary is wired the host must not expose a Presenting
toggle or claim that presenting is safe.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Protocol

from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent
from quill.core.ai.presented_conversation import ConversationReader, presented_reader
from quill.ui.agent_views_host import ViewPosition


class ReadPanel(Protocol):
    def reset(self, model: ConversationReader) -> None: ...
    def on_model_event(self, event: ModelEvent) -> None: ...


class ClassicControl(Protocol):
    def ChangeValue(self, value: str) -> None: ...


def rebuild_readers(
    model: ConversationModel,
    *,
    presenting: bool,
    classic: ClassicControl,
    panels: Iterable[ReadPanel],
) -> ConversationReader:
    """Wipe then rebuild the existing Classic and panel caches, including hidden panels.

    All model events remain authoritative. No call to model mutation, restore,
    approval, or composer; no automatic focus or announcement. Unexpected
    exceptions propagate so the owner can keep the protected window hidden.
    """
    reader = presented_reader(model, enabled=presenting)
    panel_refs = tuple(panels)
    classic.ChangeValue("")
    for panel in panel_refs:
        panel.reset(reader)
    classic.ChangeValue(
        "\n\n".join(
            record.classic_text or ""
            for record in reader.records
            if record.classic_text is not None
        )
    )
    replay = ModelEvent(EventKind.APPENDED, tuple(record.id for record in reader.records))
    for panel in panel_refs:
        panel.on_model_event(replay)
        panel.on_model_event(ModelEvent(EventKind.STATE_CHANGED))
    return reader


def safe_view_position(position: ViewPosition) -> ViewPosition:
    """Restore stable record/pane identity, not a possibly secret-bearing old offset."""
    return replace(position, caret=0, selection=(0, 0))
