"""QUILL's Progress status cell, and the Background Tasks cell counting it (plan 6).

"Transcribing Episode 212, 42%, 6 minutes left; 1 download queued": the same words
every QuillVille app shows (:func:`quill.ui.work_progress_commands.cell_text`),
read from the shared queue, so a job QUILL Transcribe runs is on QUILL's bar
too. Enter on the cell opens the Progress window. QUILL Lite has the same cell.

**When it is there.** It is in ``STATUS_BAR_ITEMS`` and hidden by default, and
comes onto the bar by itself while anything is running or waiting, before the
message (which stays last, for the reason in ``StatusBarMixin._statusbar_items``);
idle, it leaves again. Somebody who shows it in Customize Status Bar keeps it,
blank when idle. F6 reaches it like any other cell, and it is never announced
(GATE-13): its text is read when somebody arrives on it, and Say Progress
(Ctrl+Shift+PageDown) speaks it from anywhere.

**Keeping current.** Nothing in the editor changes when a job moves on in the
background, so a one-second tick re-reads the shared state (at most once a
second, :func:`~quill.ui.work_progress_commands.items_for`) and rebuilds the
bar only when the cell comes or goes, refreshing labels otherwise. A rebuild
destroys every cell button, so the cell that had focus gets it back afterwards
-- or, when it was the Progress cell that left, the cell now in its place.

**Background Tasks** counts a transcription or download another app is running
beside QUILL's own background tasks; one QUILL runs itself is already among
them, and is not counted twice.

A base of :class:`quill.ui.main_frame_ai_status.AiStatusCellMixin`, so it sits
ahead of ``StatusBarMixin`` without ``main_frame.py`` gaining a base, and it
adds its label and width to ``MainFrame``'s tables as the class is made
(``__init_subclass__``) rather than growing ``main_frame.py`` (GATE-11).
"""

from __future__ import annotations

import os
from typing import Any

from quill.core.work_progress import RUNNING

__all__ = ["ProgressStatusCellMixin"]

_KEY = "progress"
_TICK_MS = 1000


class ProgressStatusCellMixin:
    """The ``progress`` cell: there while work runs, its text, its Enter."""

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        for table, value in (("_STATUS_BAR_LABELS", "Progress"), ("_STATUS_BAR_WIDTHS", 260)):
            found = cls.__dict__.get(table)
            if isinstance(found, dict):
                found.setdefault(_KEY, value)

    def _progress_cell_text(self) -> str:
        """Live, but held still while focused (``work_progress_commands.held_text``)."""
        from quill.ui.work_progress_commands import held_text

        try:
            find = self._wx.Window.FindFocus  # type: ignore[attr-defined]
            focus = find() if callable(find) else None
            focused = focus is not None and any(
                cell.item == _KEY and cell.button is focus
                for cell in getattr(self, "_statusbar_cells", ())
            )
            return held_text(self, focused=focused)
        except Exception:  # noqa: BLE001 - a status cell never takes the bar down
            return ""

    def _statusbar_items(self) -> list[str]:
        items: list[str] = list(super()._statusbar_items())  # type: ignore[misc]
        self._start_progress_tick()
        hidden = _KEY in set(getattr(getattr(self, "settings", None), "status_bar_hidden", ()))
        if not hidden:
            return items  # shown on purpose: it stays, blank when idle
        if not self._progress_cell_text():
            return [item for item in items if item != _KEY]
        if _KEY not in items:
            at = items.index("message") if "message" in items else len(items)
            items.insert(at, _KEY)
        return items

    def _statusbar_text_for_item(self, item: str) -> str:
        if item == _KEY:
            return self._progress_cell_text()
        text = str(super()._statusbar_text_for_item(item))  # type: ignore[misc]
        if item == "background_tasks":
            from quill.ui.work_progress_commands import items_for

            here = os.getpid()  # QUILL's own run is a background task already
            running = sum(
                1 for entry in items_for(self) if entry.state == RUNNING and entry.pid != here
            )
            if running:
                return f"{int(getattr(self, '_background_task_count', 0) or 0) + running} active"
        return text

    def _activate_statusbar_cell(self, item: str) -> None:
        if item == _KEY:
            from quill.ui.work_progress_commands import open_progress_window

            open_progress_window(self)
            return
        super()._activate_statusbar_cell(item)  # type: ignore[misc]

    def _rebuild_keeping_focus(self, before: list[str]) -> None:
        """Rebuild the bar for the Progress cell coming or going, keeping focus.

        The rebuild deletes every cell button, the focused one included, and
        Windows would otherwise put focus wherever it chose.
        """
        focused = ""
        wx = getattr(self, "_wx", None)
        find = getattr(getattr(wx, "Window", None), "FindFocus", None)
        if callable(find):
            now = find()
            for cell in getattr(self, "_statusbar_cells", ()):
                if cell.button is now:
                    focused = cell.item
                    break
        self._apply_statusbar_layout()  # type: ignore[attr-defined]
        if not focused:
            return
        after = [cell.item for cell in getattr(self, "_statusbar_cells", ())]
        if focused in after:
            index = after.index(focused)
        else:  # the Progress cell left: the cell that took its place
            index = min(before.index(focused), len(after) - 1)
        self._focus_statusbar_cell(index)  # type: ignore[attr-defined]

    def _start_progress_tick(self) -> None:
        if getattr(self, "_progress_tick_started", False):
            return
        call_later = getattr(getattr(self, "_wx", None), "CallLater", None)
        if not callable(call_later):
            return
        self._progress_tick_started = True
        self._progress_cell_shown = ""

        def tick() -> None:
            if getattr(self, "_closing", False) or not getattr(self, "statusbar", None):
                return
            try:
                text = self._progress_cell_text()
                cells = [cell.item for cell in getattr(self, "_statusbar_cells", ())]
                if (_KEY in cells) != (_KEY in self._statusbar_items()):
                    self._rebuild_keeping_focus(cells)
                elif text != self._progress_cell_shown:
                    self._refresh_statusbar()  # type: ignore[attr-defined]
                self._progress_cell_shown = text
                call_later(_TICK_MS, tick)
            except RuntimeError:
                return  # the frame is gone

        try:
            call_later(_TICK_MS, tick)
        except Exception:  # noqa: BLE001 - a tick is optional in headless hosts
            self._progress_tick_started = False
