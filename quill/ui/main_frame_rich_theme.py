"""The theme's text colour on a rich document, kept off the author's colours.

Split out of ``main_frame_rich_mode.py`` (GATE-11) when #4514 gave it a third
job. A theme is presentation: it colours the automatic text so it is readable
on the theme's background, it is taken off for every Save so it never reaches
a file, and -- since #4514 -- it never touches a run the author coloured,
neither on a theme switch nor around a Save. The run-level work is in
:mod:`quill.ui.richedit_runs`, shared with QUILL Lite through the wrapper.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any


class RichThemeMixin:
    @contextmanager
    def _theme_colour_off(self, wrapper: object) -> Iterator[None]:
        """Take the theme's colour off the story for the duration of a save.

        A dark theme calls ``SetForegroundColour`` on the rich control, and
        wxMSW applies that as an ``SCF_ALL`` character colour -- so it is not a
        view setting at all, it is **on every run in the document**, and the TOM
        writes it into the file. Confirmed live on 2026-09-17
        (``scripts/probe_rich_edits.py``): the saved ``.rtf`` carried a
        ``\\colortbl`` with the theme grey in it, so anybody working in dark mode
        had been sending grey-on-white documents to everybody they shared with,
        and would never see it themselves (bad.md R4).

        ``tomAutoColor`` for every rich save (.rtf, and the RTF that .docx, .md
        and .html read), the theme back in a ``finally`` -- a save that raises
        must not leave the window unreadable, the one failure worse than the bug.
        """
        restore = False
        try:
            wrapper.set_document_color(None)
            restore = True
        except Exception:  # noqa: BLE001 - no TOM means no colour to strip
            restore = False
        try:
            yield
        finally:
            if restore:
                try:
                    self._apply_rich_theme_colour()
                except Exception:  # noqa: BLE001 - never leave a save half-failed
                    pass

    def _apply_rich_theme_colour(self) -> None:
        """Put the theme's text colour back on the story after a save."""
        wrapper = self._active_richedit()
        if wrapper is None:
            return
        colour = self.editor.GetForegroundColour()
        wrapper.set_document_color((colour.Red(), colour.Green(), colour.Blue()))

    @contextmanager
    def _rich_author_colours_kept(self, foreground: Any) -> Iterator[None]:
        """Around ``SetForegroundColour`` on the editor: keep the author's colours.

        wxMSW applies a rich control's foreground to every run in the document
        (``SCF_ALL``), so a theme switch painted over every colour the author
        had chosen (#4514). Nothing to keep in a plain document.
        """
        wrapper = self._active_richedit() if self._current_editor_mode() == "rich" else None
        if wrapper is None:
            yield
            return
        from quill.ui.richedit_runs import author_colours_kept

        rgb = (foreground.Red(), foreground.Green(), foreground.Blue())
        with author_colours_kept(wrapper, rgb):
            yield
