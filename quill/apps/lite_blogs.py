"""QUILL Lite's adapter for the blog providers: QUILL's commands over one of its windows.

Every command is a provider's commands mixin -- :mod:`quill.ui.writefreely_commands`,
:mod:`quill.ui.micropub_commands`, :mod:`quill.ui.ghost_commands` -- the classes
QUILL's main frame mixes in
(``quill/ui/main_frame_blogs.py``). This adapter only names what a QUILL Lite
window calls the things those classes ask their host for, and it has no
commands of its own (``tests/unit/ui/test_blog_shared_commands.py``). Each
sign-in is the one QUILL keeps, so signing in from either editor signs in both.
"""

from __future__ import annotations

from typing import Any

from quill.ui.ghost_commands import GhostCommandsMixin
from quill.ui.micropub_commands import MicropubCommandsMixin
from quill.ui.writefreely_commands import WriteFreelyCommandsMixin

__all__ = ["LiteBlogs"]


class LiteBlogs(WriteFreelyCommandsMixin, MicropubCommandsMixin, GhostCommandsMixin):
    """The shared blog commands, hosted by one QUILL Lite window."""

    def __init__(self, window: Any) -> None:
        import os
        import sys

        import wx

        from quill.apps.lite_window_open import app_task_manager
        from quill.stability.safe_mode import should_enable_safe_mode

        self.frame = window
        self._wx = wx
        self._safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
        self._task_manager = app_task_manager(window.app)

    def _announce_result(self, message: str) -> None:
        self.frame._announce(message)

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, label))

    def _blog_post_source(self) -> tuple[str, str] | None:
        """``(title, Markdown)``: rich text through RTF, HTML through its reader."""
        from quill.core.format_transitions import convert_text
        from quill.ui.blog_publish_commands import split_title
        from quill.ui.richedit_editing import RICH

        window = self.frame
        markdown = ""
        if getattr(window.editor, "mode", "") == RICH:
            rtf = window._current_rtf()
            if rtf is not None:
                from quill.io.rtf import rtf_to_markdown

                markdown = rtf_to_markdown(rtf)
        if not markdown.strip():
            text = str(window.control.GetValue())
            language = str(window.document_language() or "plain")
            markdown = convert_text(text, language, "markdown") if language != "markdown" else text
        path = getattr(window, "path", None)
        return split_title(markdown, path.stem if path is not None else "")
