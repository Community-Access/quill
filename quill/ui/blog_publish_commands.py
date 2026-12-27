"""What the blog providers' commands share, in both editors: the host, threads, the result.

WriteFreely, Micropub and Ghost each have a commands mixin
(``quill/ui/writefreely_commands.py``, ``micropub_commands.py``,
``ghost_commands.py``) and every one of them is a :class:`BlogCommandsBase`, so
the host contract is written once. A host -- QUILL's main frame through
``quill/ui/main_frame_blogs.py``, a QUILL Lite window through
``quill/apps/lite_blogs.py`` -- provides ``frame``, ``_wx``, ``_safe_mode``,
``_task_manager``, ``_announce_result`` (the announcement service, so speech is
brailled too), ``_show_modal_dialog`` and ``_blog_post_source``: the document
as ``(title, markdown)``, or ``None`` after saying why not.

Every network call runs on the host's task manager and answers through
``wx.CallAfter`` (:meth:`BlogCommandsBase._blog_off_thread`).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.off_thread import run_off_thread

__all__ = ["BlogCommandsBase", "copy_to_clipboard", "split_title"]


def split_title(markdown: str, fallback: str) -> tuple[str, str]:
    """``(title, body)``: a leading ``# Heading`` becomes the title, else *fallback*.

    The heading leaves the body so the post does not show its title twice;
    every blog provider puts the title above the body itself.
    """
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("##"):
            body = "\n".join(lines[index + 1 :]).strip("\n")
            return stripped[2:].strip().rstrip("#").strip(), body
        break
    return fallback, markdown


def copy_to_clipboard(text: str) -> None:
    import wx

    if wx.TheClipboard.Open():
        try:
            wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()


class BlogCommandsBase:
    """The host contract and the two steps every provider's commands take."""

    frame: Any
    _wx: Any
    _safe_mode: bool
    _task_manager: Any

    def _announce_result(self, message: str) -> None: ...  # provided by host

    def _show_modal_dialog(self, dialog: Any, label: str) -> int: ...  # provided by host

    def _blog_post_source(self) -> tuple[str, str] | None: ...  # provided by host

    def _blog_off_thread(
        self,
        name: str,
        work: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[BaseException], None],
        busy: str = "",
    ) -> None:
        run_off_thread(
            work,
            done,
            failed=failed,
            name=name,
            announce=self._announce_result,
            busy=busy or None,
            submit=self._task_manager.submit,
            call_after=self._wx.CallAfter,
        )

    def _blog_source_or_say(self, safe_mode_sentence: str) -> tuple[str, str] | None:
        """The document to publish, or ``None`` after saying why not."""
        if self._safe_mode:
            self._announce_result(safe_mode_sentence)
            return None
        source = self._blog_post_source()
        if source is None:
            return None
        if not source[1].strip():
            self._announce_result("This document is empty, so there is nothing to publish.")
            return None
        return source

    def _blog_show_result(self, window: Any, message: str, url: str) -> None:
        """The result window (*window* is the provider's class), with Copy and Open."""
        import webbrowser

        from quill.ui.wordpress_host import open_checked

        window(
            self.frame,
            message=message,
            url=url,
            announce=self._announce_result,
            copy_text=copy_to_clipboard,
            open_url=lambda link: open_checked(link, self._announce_result, webbrowser.open),
        ).show(self._show_modal_dialog)
