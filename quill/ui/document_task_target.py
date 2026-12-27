"""The exact live document lease for editor agent tools, never a moving active tab."""

from __future__ import annotations

import hashlib
import weakref
from typing import Any

import wx

from quill.core.ai.tool_gateway import ToolError
from quill.ui.agent_origin_navigation import EditorOrigin

TARGET_CHANGED = (
    "The document task's original editor is no longer current. "
    "Return to the original document, or close this task and open one on the new document."
)

# The ordinary global catalogue remains unchanged. Only these existing synchronous
# document commands have a single current document target and no nested dialog.
# Mutating commands also need upstream vendor-approval revision receipts;
# until that exists, document edits use the existing explicit diff review.
DOCUMENT_COMMANDS = frozenset({
    "edit.select_all",
    "navigate.next_heading",
    "navigate.previous_heading",
})


def replace_lite_document(owner: Any) -> None:
    """Invalidate leases before replacing contents with an opened/recovered document."""
    owner._agent_document_generation = object()


class DocumentTaskTarget:
    def __init__(self, origin: EditorOrigin, lifetime: wx.Window, *, native: bool) -> None:
        self.origin = origin
        self.lifetime = weakref.ref(lifetime)
        self.native = native
        self.generation = getattr(origin.owner(), "_agent_document_generation", None)

    @classmethod
    def capture(cls, owner: Any) -> DocumentTaskTarget | None:
        origin = EditorOrigin.capture(owner)
        if origin is not None:
            return cls(origin, origin.control(), native=True)
        # Actual Full structured surfaces have a wrapper editor API over a native panel.
        from quill.ui.csv_grid import CsvGridSurface
        from quill.ui.word_view import WordDocumentSurface

        try:
            control, parent = owner._ai_control(), owner._ai_parent()
            if parent is not owner.frame or not isinstance(
                control, (CsvGridSurface, WordDocumentSurface)
            ):
                return None
            for tab in owner._document_tabs:
                if (
                    tab.editor is control
                    and tab.document is owner.document
                    and isinstance(control.panel, wx.Window)
                ):
                    return cls(
                        EditorOrigin(owner, control, parent, tab), control.panel, native=False
                    )
        except (AttributeError, RuntimeError, TypeError):
            pass
        return None

    def current(self) -> bool:
        try:
            origin = self.origin
            owner, widget, control = origin.owner(), self.lifetime(), origin.control()
            if origin.closed or owner is None or not widget or widget.IsBeingDeleted():
                return False
            if origin.tab is not None:
                return origin.current()
            # A Lite Save As keeps the same document/control. An actual file,
            # recovery or download replacement changes the generation even if
            # it reuses the same pathname or untitled native control.
            return bool(
                origin.parent() is owner
                and owner._ai_parent() is owner
                and owner._ai_control() is control
                and owner.control is control
                and any(frame is owner for frame in owner.app.frames)
                and owner.app.active_frame is owner
                and not owner._loading
                and getattr(owner, "_agent_document_generation", None) is self.generation
            )
        except (AttributeError, RuntimeError):
            return False

    def require(self) -> Any:
        if not self.current():
            raise ToolError(TARGET_CHANGED)
        return self.origin.control()

    def title(self) -> str:
        self.require()
        return str(self.origin.owner()._ai_document_title())

    def snapshot(self) -> tuple[Any, ...]:
        """Exact text/selection/caret and editor revision, no durable content."""
        control = self.require()
        owner = self.origin.owner()
        revision = (
            getattr(self.origin.document, "revision", None)
            if self.origin.tab is not None
            else getattr(getattr(owner, "doc_text", None), "revision", None)
        )
        return (
            revision,
            hashlib.sha256(control.GetValue().encode("utf-8", errors="surrogatepass")).digest(),
            tuple(control.GetSelection()),
            control.GetInsertionPoint(),
        )

    def unchanged(self, snapshot: tuple[Any, ...]) -> bool:
        try:
            return self.snapshot() == snapshot
        except (ToolError, AttributeError, RuntimeError):
            return False

    def prepare_command(self, command_id: str) -> tuple[Any, ...]:
        self.require()
        if command_id not in DOCUMENT_COMMANDS:
            raise ToolError(
                "This command is not scoped to the original document task. "
                "Use the editor's normal menu or keyboard command instead."
            )
        return self.snapshot()

    def run_command(self, command_id: str, snapshot: tuple[Any, ...] | None = None) -> None:
        if snapshot is None:
            snapshot = self.prepare_command(command_id)
        if command_id not in DOCUMENT_COMMANDS or not self.unchanged(snapshot):
            raise ToolError("The original document or its selection changed. No command was run.")
        self.origin.owner()._ai_run_command(command_id)
        self.require()
