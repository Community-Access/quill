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

    # -- every tab, not only the one in front (#2676) ------------------------ #

    def _theme_colours(self, theme: str) -> tuple[Any, Any, Any]:
        """``(text, editor background, chrome background)`` for *theme*."""
        wx = self._wx
        if theme == "dark":
            return wx.Colour(230, 230, 230), wx.Colour(30, 30, 30), wx.Colour(45, 45, 45)
        # System colours, which under a Windows high contrast theme ARE that
        # theme. This used to force black on white with a yellow frame
        # whenever high contrast was on, which overrode a person who chose
        # a dark high contrast theme (white or yellow on black) with the
        # opposite of what they picked.
        return (
            wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT),
            wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW),
            wx.SystemSettings.GetColour(wx.SYS_COLOUR_3DFACE),
        )

    def _theme_tab_editors(self, foreground: Any, background: Any) -> None:
        """Put the theme's colours on every open tab's editor.

        Every tab, for the reason ``apply_editor_font`` gives: this used to
        colour only the editor in front, so switching to a document that was
        open when the theme changed showed the old theme inside the new chrome
        -- bright white in a dark window, or the reverse (#2676). Colour is all
        that is touched: no tab is selected, no focus moves, and the text, the
        caret and the unsaved-changes state of every document stay as they are.
        """
        for editor, rich in self._editors_with_mode():
            self._theme_editor(editor, foreground, background, rich=rich)

    def _theme_new_tab_editor(self, editor: Any) -> None:
        """A tab created after the theme was chosen starts in it (#2676).

        Called while the control is still empty, so there is no text whose
        colour could be changed and nothing of the author's to keep.
        """
        try:
            theme = str(getattr(getattr(self, "settings", None), "theme", "") or "system")
            foreground, background, _chrome = self._theme_colours(theme)
            self._theme_editor(editor, foreground, background, rich=False)
        except Exception:  # noqa: BLE001 - the editor must never fail to build
            return

    def _theme_editor(self, editor: Any, foreground: Any, background: Any, *, rich: bool) -> None:
        """Colour one editor. Never raises: a theme is not worth a lost window.

        A surface that is not a text control (the CSV grid, the structured
        Word view) has no colour to set and is left alone -- which this used
        not to check, so changing the theme with one in front raised.
        """
        if not callable(getattr(editor, "SetForegroundColour", None)):
            return
        wrapper = getattr(editor, "quill_richedit", None) if rich else None
        try:
            # A rich control counts a colour as an edit and raises its own
            # modified flag (measured). A theme is not an edit: a clean
            # control is handed back clean.
            is_modified = getattr(editor, "IsModified", None)
            was_clean = callable(is_modified) and not is_modified()
            # It also reports the colour as a text change (measured), which
            # would run the typing path -- "Modified" in the status bar, for
            # a document nobody touched. Held off until the colours are on.
            blocker = getattr(self._wx, "EventBlocker", None)
            _quiet = blocker(editor, self._wx.wxEVT_TEXT) if callable(blocker) else None
            if wrapper is None:
                editor.SetForegroundColour(foreground)
            else:
                from quill.ui.richedit_runs import author_colours_kept

                rgb = (foreground.Red(), foreground.Green(), foreground.Blue())
                with author_colours_kept(wrapper, rgb):  # #4514: SCF_ALL otherwise
                    editor.SetForegroundColour(foreground)
            editor.SetBackgroundColour(background)
            if was_clean and is_modified() and callable(getattr(editor, "DiscardEdits", None)):
                editor.DiscardEdits()
            editor.Refresh()
            del _quiet
        except RuntimeError:  # a tab mid-teardown: its C++ control has gone
            return
