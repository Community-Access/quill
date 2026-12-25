"""``document.before_close`` and ``document.before_save``: the two events whose
whole meaning is *when* they run and *which* document they are about (#2703).

Every Quillin document event is fired onto a daemon thread, which starts a
worker (hundreds of milliseconds) and only then runs the handler. For an
"after" event that is right. For the two "before" events it was wrong twice:

* **before_close** ran after the tab was already gone. The handler's
  ``api.get_text()`` read whichever editor was current by then -- the
  neighbouring document, or a destroyed control -- so Document Guardian warned
  about the wrong document, or not at all.
* **before_save** was never fired by anything. "Stamp last-updated line before
  save" was a setting that could not do what it said; fired the same
  non-blocking way it would have stamped the document *after* the write and
  left every save modified again.

So here:

* before_close stays non-blocking (it warns, it never holds a close up), but
  the handler talks to a **snapshot** of the closing document taken before the
  tab is touched. It reads that, whatever is in front by the time it runs; and
  what it writes goes nowhere, because the document it meant is gone and the
  one in front is somebody else's.
* before_save runs **to completion on the UI thread before the write**, with a
  short budget, so what the handler changes is what gets saved. Only a Quillin
  whose before_save event is switched on costs the save anything. A handler
  that fails or runs out of time is said in one sentence and the save goes on:
  a Quillin must never be the reason a document was not saved.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from quill.core.error_codes import user_facing_message
from quill.core.quillins.loader import is_event_enabled
from quill.ui import quillin_event_runner
from quill.ui.main_frame_quillins_host import _EditorHostServices

__all__ = [
    "BEFORE_SAVE_BUDGET_SECONDS",
    "ClosingDocumentServices",
    "fire_before_close",
    "matching_handlers",
    "run_before_save",
]

#: How long a save waits for one before_save handler to load, and to run.
BEFORE_SAVE_BUDGET_SECONDS = 5.0


def matching_handlers(
    frame: Any, event_name: str, context: dict
) -> Iterator[tuple[Any, Path, str]]:
    """Every (manifest, directory, handler) subscribed to *event_name*, enabled, in scope."""
    index = getattr(frame, "_quillin_event_index", None)
    if not index:
        return
    for quillin_id, (manifest, directory) in list(index.items()):
        for entry in manifest.contributes.document_events:
            if not isinstance(entry, dict) or entry.get("event") != event_name:
                continue
            handler = entry.get("handler")
            if not isinstance(handler, str) or not handler:
                continue
            if not is_event_enabled(quillin_id, event_name):
                continue
            filter_extensions = entry.get("filter_extensions")
            if isinstance(filter_extensions, list) and filter_extensions:
                if context.get("extension", "") not in filter_extensions:
                    continue
            yield manifest, directory, handler


class ClosingDocumentServices(_EditorHostServices):
    """Host services for a handler whose document is closing.

    Reads answer from the document as it was when Close was pressed. Writes are
    dropped: there is no longer an editor they could honestly land in.
    """

    def __init__(self, frame: Any, editor: Any) -> None:
        super().__init__(frame)
        self._text = str(editor.GetValue())
        try:
            self._selection = str(editor.GetStringSelection())
            start, end = editor.GetSelection()
            self._range = (int(start), int(end))
            self._caret = int(editor.GetInsertionPoint())
        except Exception:  # noqa: BLE001 - a surface without a selection has none
            self._selection, self._range, self._caret = "", (0, 0), 0

    def get_text(self) -> str:
        return self._text

    def get_selection(self) -> str:
        return self._selection

    def get_cursor(self) -> dict[str, int]:
        text, position = self._text, self._caret
        line = text.count("\n", 0, position) + 1
        column = position - (text.rfind("\n", 0, position) + 1) + 1
        percent = int((position / len(text)) * 100) if text else 0
        return {"line": line, "column": column, "percent": percent}

    def get_cursor_offset(self) -> int:
        return self._caret

    def get_selection_range(self) -> dict[str, int]:
        return {"start": self._range[0], "end": self._range[1]}

    def insert_text(self, text: str) -> None:
        """Dropped: the document this was meant for has closed."""

    def replace_selection(self, text: str) -> None:
        """Dropped: the document this was meant for has closed."""

    def set_text(self, text: str) -> None:
        """Dropped: the document this was meant for has closed."""

    def set_cursor(self, offset: int) -> None:
        """Dropped: the document this was meant for has closed."""

    def replace_range(self, start: int, end: int, text: str) -> None:
        """Dropped: the document this was meant for has closed."""


def fire_before_close(frame: Any, context: dict, editor: Any) -> None:
    """Fire document.before_close for the tab whose editor is *editor*.

    Called before the tab is touched. The snapshot is taken only when a handler
    is actually listening, so an ordinary close reads nothing.
    """
    services: ClosingDocumentServices | None = None
    for manifest, directory, handler in matching_handlers(frame, "document.before_close", context):
        if services is None:
            services = ClosingDocumentServices(frame, editor)
        quillin_event_runner.run_event_handler_async(
            frame, manifest, directory, handler, context, services=services
        )


def run_before_save(frame: Any, context: dict) -> None:
    """Run every document.before_save handler now, before the write.

    On the UI thread, where the host's editor services run inline, so a
    handler's ``set_text`` is in the editor and the document by the time this
    returns.
    """
    for manifest, directory, handler in matching_handlers(frame, "document.before_save", context):
        if not hasattr(frame, "_quillin_storage_data"):
            frame._quillin_storage_data = {}
        storage = frame._quillin_storage_data.setdefault(manifest.id, {})
        host = quillin_event_runner.make_editor_host(
            frame,
            manifest,
            directory,
            storage,
            load_timeout=BEFORE_SAVE_BUDGET_SECONDS,
            invoke_timeout=BEFORE_SAVE_BUDGET_SECONDS,
        )
        try:
            host.start()
            host.load()
            host.invoke_event(handler, dict(context))
        except Exception as error:  # noqa: BLE001 - never the reason a save fails
            name = getattr(manifest, "name", "") or getattr(manifest, "id", "A Quillin")
            frame._set_status(
                f"{name} could not run before the save: "
                f"{user_facing_message(error).rstrip('.')}. The document is saved without it."
            )
        finally:
            host.close()
