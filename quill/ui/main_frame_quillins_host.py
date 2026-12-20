"""Editor host-services adapter for Quillins (extracted from the menu mixin).

Holds :class:`_EditorHostServices`, which adapts :class:`MainFrame`'s editor to
the Quillins host ``HostServices`` protocol. It lives in its own module so
``main_frame_quillins.py`` stays within the GATE-11 module-size budget; the
runtime wiring and Manager UI remain in that mixin.

``core``/``io`` stay wx-free; like its sibling module this UI file owns all
``wx`` use, marshalling editor effects on the UI thread per the host services
contract.

Note for the no-silent-network gate (GATE-9): the ``fetch`` method below is the
single reviewed egress site for Quillins, registered in
``quill/tools/network_egress_audit.py`` as
``ui/main_frame_quillins_host.py::fetch``. It is reached only after the host's
capability + consent check passes.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from quill.core.net import context_for
from quill.core.quillins.fetch_guard import pinned_handlers
from quill.ui.modal_stack import parent_window
from quill.ui.quillin_ui_bridge import UI_DIALOG_TIMEOUT, call_on_ui_thread, is_ui_thread

#: Hard cap on a Quillin fetch response body (mirrors host.FETCH_MAX_BYTES).
_FETCH_MAX_BYTES = 10 * 1024 * 1024  # 10 MiB


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


class _EditorHostServices:
    """Adapt :class:`MainFrame`'s editor to the host ``HostServices`` protocol.

    Editor writes go through the same ``wx.TextCtrl`` the user edits, so they
    participate in normal undo. Filesystem/network/clipboard methods are only
    ever reached after the host's capability + consent gate has approved them.
    """

    def __init__(self, frame: Any) -> None:
        self._frame = frame

    def _on_ui_thread(self, func: Any, *args: Any) -> None:
        """Run *func* on the wx UI thread.

        Quillin event handlers are dispatched into daemon threads by
        ``main_frame_quillins._run_quillin_event_handler_async``, so a service
        that ends up touching a widget -- ``_announce`` and ``_set_status_quiet``
        both repaint the status bar -- was doing wx work off the UI thread.
        Falls back to a direct call when wx is unavailable (tests, headless).
        """
        wx = getattr(self._frame, "_wx", None)
        call_after = getattr(wx, "CallAfter", None)
        if callable(call_after):
            call_after(func, *args)
            return
        func(*args)

    def _ui(self, func: Any, *args: Any, dialog: bool = False, default: Any = None) -> Any:
        """Run *func* on the UI thread and return its result (#2654, #2648).

        Handlers run on daemon threads, and every service below that touches the
        editor, the clipboard or a dialog must run where the widgets live. A
        dialog waits long for the user and answers *default* (cancel) if the UI
        never gets to it; anything else raises rather than hang the worker.
        """
        wx = getattr(self._frame, "_wx", None)
        if dialog:
            return call_on_ui_thread(wx, func, *args, timeout=UI_DIALOG_TIMEOUT, default=default)
        return call_on_ui_thread(wx, func, *args)

    def get_text(self) -> str:
        return str(self._ui(lambda: self._frame.editor.GetValue()))

    def get_selection(self) -> str:
        return str(self._ui(lambda: self._frame.editor.GetStringSelection()))

    def get_cursor(self) -> dict[str, int]:
        return dict(self._ui(self._get_cursor_now))

    def _get_cursor_now(self) -> dict[str, int]:
        editor = self._frame.editor
        position = int(editor.GetInsertionPoint())
        text = str(editor.GetValue())
        line = text.count("\n", 0, position) + 1
        column = position - (text.rfind("\n", 0, position) + 1) + 1
        percent = int((position / len(text)) * 100) if text else 0
        return {"line": line, "column": column, "percent": percent}

    def get_cursor_offset(self) -> int:
        return int(self._ui(lambda: self._frame.editor.GetInsertionPoint()))

    def get_selection_range(self) -> dict[str, int]:
        start, end = self._ui(lambda: self._frame.editor.GetSelection())
        return {"start": int(start), "end": int(end)}

    def insert_text(self, text: str) -> None:
        self._ui(lambda: self._frame.editor.WriteText(text))

    def replace_selection(self, text: str) -> None:
        self._ui(self._replace_selection_now, text)

    def _replace_selection_now(self, text: str) -> None:
        editor = self._frame.editor
        start, end = editor.GetSelection()
        if start == end:
            editor.WriteText(text)
        else:
            editor.Replace(start, end, text)

    def set_text(self, text: str) -> None:
        """Replace the whole document as one undoable edit and sync the model."""

        self._ui(self._set_text_now, text)

    def _set_text_now(self, text: str) -> None:
        self._frame._replace_document_text(text)
        self._frame.document.set_text(text)

    def set_cursor(self, offset: int) -> None:
        self._ui(lambda: self._frame.editor.SetInsertionPoint(int(offset)))

    def replace_range(self, start: int, end: int, text: str) -> None:
        self._ui(lambda: self._frame.editor.Replace(int(start), int(end), text))

    def open_buffer(self, text: str, title: str) -> None:
        """Open ``text`` in a new editor tab, leaving the current one untouched."""

        self._ui(
            self._frame._power_tools_open_text_in_new_buffer,
            text,
            title or "Opened Quillin result",
        )

    def announce(self, message: str) -> None:
        self._on_ui_thread(self._frame._announce, message)

    def is_verbosity_speech_enabled(self) -> bool:
        settings = getattr(self._frame, "settings", None)
        if settings is None:
            return True
        return bool(getattr(settings, "verbosity_speech_enabled", True))

    def prompt(self, title: str, label: str, default: str) -> str | None:
        return self._ui(self._frame._power_tools_prompt_single, title, label, default, dialog=True)

    def set_status(self, message: str) -> None:
        """Display *message* in the status bar. Display only -- never spoken.

        ``api.set_status`` is documented as "set the editor status bar text",
        but it used to land on ``MainFrame._set_status``, which also speaks.
        A Quillin refreshing a status cell therefore hijacked the screen
        reader: Status Scribe pushed its word count after every save and QUILL
        said "Words: 386" even though the Quillin's own "speak count after
        save" preference was off. Routing to ``_set_status_quiet`` gives
        Quillins a way to update a cell silently; ``api.announce`` remains the
        one way a Quillin speaks, which is what its capability set implies.
        """
        quiet = getattr(self._frame, "_set_status_quiet", None)
        target = quiet if callable(quiet) else self._frame._set_status
        self._on_ui_thread(target, message)

    def show_choices(self, title: str, items: list[str]) -> str | None:
        wx = self._frame._wx if hasattr(self._frame, "_wx") else None
        if wx is None:
            return None
        if not is_ui_thread(wx):  # build and show the dialog where the widgets live
            return self._ui(self.show_choices, title, items, dialog=True)
        dialog = wx.SingleChoiceDialog(parent_window(self._frame), title, title, items)
        try:
            if self._frame._show_modal_dialog(dialog, title) == wx.ID_OK:
                return dialog.GetStringSelection()
            return None
        finally:
            dialog.Destroy()

    def read_file(self, path: str) -> str:
        return Path(path).read_text(encoding="utf-8")

    def write_file(self, path: str, text: str) -> None:
        Path(path).write_text(text, encoding="utf-8")

    def fetch(self, url: str, method: str, body: str | None) -> dict[str, Any]:
        # URL scheme/host safety (https-only for non-loopback, private/link-local
        # blocking) is enforced by the host dispatcher before this runs; here we
        # keep the bounded timeout and add a hard response-size cap so a hostile
        # endpoint cannot stream an unbounded body into memory.
        data = body.encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, method=method)  # noqa: S310
        # No redirects: the allowlist and the SSRF guard judged this URL, not wherever
        # the server points next. A 3xx is returned to the Quillin as it is.
        # The connection goes to the address vetted as it was resolved, so a DNS
        # answer that changes before connect cannot reach a private host (#2708).
        opener = urllib.request.build_opener(_NoRedirect, *pinned_handlers(url, context_for(url)))
        try:
            response = opener.open(request, timeout=15)  # noqa: S310
        except urllib.error.HTTPError as redirected:
            if not 300 <= redirected.code < 400:
                raise
            response = redirected
        with response:
            raw = response.read(_FETCH_MAX_BYTES + 1)
            if len(raw) > _FETCH_MAX_BYTES:
                raise ValueError(f"fetch response exceeds the {_FETCH_MAX_BYTES} byte cap")
            payload = raw.decode("utf-8", errors="replace")
            return {"status": int(getattr(response, "status", 200)), "body": payload}

    def get_clipboard(self) -> str:
        return str(self._ui(self._frame._read_clipboard_text))

    def set_clipboard(self, text: str) -> None:
        self._ui(self._frame._write_clipboard_text, text)
