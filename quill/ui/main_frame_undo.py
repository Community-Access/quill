"""Persistent undo: a deeper, per-document Undo history kept in memory.

Extracted from ``main_frame.py`` under GATE-11 (x.md item 12).

The history holds the newest ``MAX_UNDO_STEPS`` (200) document snapshots for
each open document, and **never touches the disk** (#4713 Row 30, Jeff's
decision): a copy of what you typed outlives the document it came from, so
nothing here writes to the data folder, to recovery or session files, or to a
diagnostics bundle. Each tab keeps its own history (``tab.undo_stash``), so
switching tabs does not lose or mix steps; closing a document drops its steps.
An earlier build saved this history to ``undo/<hash>.json``; opening a file
removes any such leftover.

``bound_history`` caps the count (and, as a memory safety net, the total size);
``reanchor`` keeps the undo cursor pointing at the same snapshot after the
oldest entries are dropped.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.undo_store import bound_history, purge_legacy_undo_file, reanchor


class PersistentUndoMixin:
    """Undo history that outlives the editing session."""

    # Provided by MainFrame.
    settings: Any
    document: Any
    editor: Any
    _persistent_undo_history: list[str]
    _persistent_undo_index: int
    _suspend_persistent_undo: bool

    def _undo_tab_for(self, path: Path | None) -> Any:
        """The tab whose document is *path*, else the active tab (or None)."""
        tabs = getattr(self, "_document_tabs", None) or []
        if path is not None:
            for tab in tabs:
                if getattr(getattr(tab, "document", None), "path", None) == path:
                    return tab
        index = getattr(self, "_active_tab_index", -1)
        return tabs[index] if 0 <= index < len(tabs) else None

    def _load_persistent_undo_state(self, path: Path, text: str) -> None:
        purge_legacy_undo_file(path)
        tab = self._undo_tab_for(path)
        stash = getattr(tab, "undo_stash", None)
        history = list(stash[0]) if stash else []
        if not history:
            history = [text]
        elif history[-1] != text:
            history.append(text)
        history = bound_history(history)
        index = len(history) - 1
        active = self._undo_tab_for(None)
        if tab is not None and tab is not active:
            tab.undo_stash = (history, index)  # another tab: seed it, leave the live one alone
            return
        self._persistent_undo_history = history
        self._persistent_undo_index = index
        self._stash_persistent_undo()

    def _stash_persistent_undo(self) -> None:
        tab = self._undo_tab_for(None)
        if tab is not None:
            tab.undo_stash = (self._persistent_undo_history, self._persistent_undo_index)

    def _record_persistent_undo_state(self, text: str) -> None:
        if not self.settings.persistent_undo or self.document.path is None:
            return
        if (
            self._persistent_undo_history
            and self._persistent_undo_history[self._persistent_undo_index] == text
        ):
            return
        if self._persistent_undo_index < len(self._persistent_undo_history) - 1:
            self._persistent_undo_history = self._persistent_undo_history[
                : self._persistent_undo_index + 1
            ]
        self._persistent_undo_history.append(text)
        # Newest MAX_UNDO_STEPS only; the cursor follows the dropped front.
        self._persistent_undo_history, self._persistent_undo_index = reanchor(
            self._persistent_undo_history, len(self._persistent_undo_history) - 1
        )
        self._stash_persistent_undo()

    def flush_persistent_undo(self) -> None:
        """Keep this tab's history with the tab. In memory only: nothing is written."""
        self._stash_persistent_undo()

    def _step_persistent_undo(self, direction: int) -> None:
        if not self._persistent_undo_history:
            self._set_status("Nothing to undo")
            return
        target = self._persistent_undo_index + direction
        if target < 0 or target >= len(self._persistent_undo_history):
            self._set_status("Nothing to redo" if direction > 0 else "Nothing to undo")
            return
        text = self._persistent_undo_history[target]
        self._persistent_undo_index = target
        self._suspend_persistent_undo = True
        try:
            self.editor.ChangeValue(text)
        finally:
            self._suspend_persistent_undo = False
        self.document.set_text(text)
        reanchor = getattr(self, "reanchor_numbered_bookmarks", None)
        if callable(reanchor):
            reanchor(text)
        self._refresh_title()
        self._set_status("Redo" if direction > 0 else "Undo")
