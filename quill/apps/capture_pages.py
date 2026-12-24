"""QUILL Capture's tabs, and controls that appear only when they apply.

The owner, 2026-12-14: "that just feels really really busy and cluttered."
One scrolling page held 53 controls, most of them for a moment you were not
in. Now the window is a notebook of four short tabs (capture.md, "The window,
tab by tab"), each its own tab order: **What to Record**, **Mix and
Rehearse**, **Recordings** and **Options** (what is set once; View, Options,
Alt+O, goes straight there).

Ctrl+Tab and Ctrl+Shift+Tab (and Ctrl+Page Down and Ctrl+Page Up) change
tab, and focus lands on the new tab's first control. A command that sends
focus to a control on another tab turns to that tab first (:meth:`_reveal`),
so no key ever lands on a tab you cannot see.

A control for a mode you are not in is **hidden**, not merely disabled
(:meth:`_show_when`): Stop and save appears while recording, Stop rehearsal
while rehearsing. Hidden controls are out of the tab order; if focus was on
one, it moves to Stop or Record, or else the tab's first control.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.ui.spoken_name import set_spoken_name

__all__ = ["PAGES", "CapturePages"]

#: Page names, in order: short and unique, as the tabs read them.
PAGES = ("What to Record", "Mix and Rehearse", "Recordings", "Options")


class CapturePages:
    """The notebook, the current page while building, and mode-only controls."""

    def _init_pages(self, parent: wx.Window, sizer: wx.Sizer) -> None:
        self.pages = wx.Notebook(parent)
        self.pages.SetName("Capture tabs")
        set_spoken_name(self.pages, "Capture tabs")
        self.pages.SetHelpText(
            "Capture's tabs: What to Record, Mix and Rehearse, Recordings and Options. "
            "Ctrl+Tab moves to the next tab and Ctrl+Shift+Tab to the previous one; "
            "Alt+O goes to Options."
        )
        self._page_panels: dict[str, tuple[ScrolledPanel, wx.BoxSizer]] = {}
        self._captions: dict[wx.Window, wx.Window] = {}
        self._pending_caption: tuple[wx.Window, str] | None = None
        for name in PAGES:
            page = ScrolledPanel(self.pages)
            page.SetName(name)
            # Ctrl+Tab lands on the page's first control; the page's spoken name
            # is what tells the reader which tab that control is on.
            set_spoken_name(page, name)
            layout = wx.BoxSizer(wx.VERTICAL)
            page.SetSizer(layout)
            self._page_panels[name] = (page, layout)
            self.pages.AddPage(page, name)
        self._here = PAGES[0]
        sizer.Add(self.pages, 1, wx.EXPAND)
        self.pages.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._page_changed)
        self.pages.Bind(wx.EVT_CHAR_HOOK, self._page_keys)

    # -- building ---------------------------------------------------------------

    def _page(self, name: str) -> wx.Window:
        """Make *name* the page new controls go on; its panel, to parent them."""
        self._here = name
        return self._page_panels[name][0]

    def _place(self, widget: wx.Window) -> wx.Window:
        """Add *widget* to the end of its own page (the page it was made on)."""
        parent = widget.GetParent()
        layout = next(lay for page, lay in self._page_panels.values() if page is parent)
        layout.Add(widget, 0, wx.EXPAND | wx.ALL, 5)
        return widget

    def _label(
        self,
        text: str,
        widget: wx.Window | Callable[[wx.Window], wx.Window],
        help_text: str,
    ) -> Any:
        """A caption, then its control, on the current page.

        Pass the control as a factory (``lambda page: wx.SpinCtrl(page)``) so the
        caption is **created first**. Windows names a control from the static
        text just before it in z-order, which is creation order, and for a spin
        box that is the only name the reader hears: ``wx.SpinCtrl``'s window is
        its arrows, and the edit that takes focus is a sibling no
        ``SetAccessibleName`` reaches. Built the other way round, each of
        Capture's spin boxes spoke the *previous* control's caption (owner,
        under JAWS, 2026-12-14: "the capture spin buttons are not labeled
        properly"). An ``&`` in *text* is the caption's access key.
        """
        if isinstance(widget, wx.Window):
            parent = widget.GetParent()
            caption = self._place(wx.StaticText(parent, label=text))
        else:
            parent = self._page_panels[self._here][0]
            caption = self._place(wx.StaticText(parent, label=text))
            widget = widget(parent)
        self._captions[widget] = caption
        name = text.replace("&", "")
        widget.SetName(name)
        set_spoken_name(widget, name)
        widget.SetHelpText(help_text)
        return self._place(widget)

    def _caption(self, text: str) -> wx.Window:
        """Place *text*'s caption on the current page; the page, to parent its control.

        The inline form of :meth:`_label`, so F1's help is written where the
        control is made (GATE-CAPTURE-HELP): ``ctrl = wx.Choice(self._caption(
        "Camera"))``, ``ctrl.SetHelpText(...)``, then :meth:`_labelled`. The
        argument is evaluated first, so the caption still precedes its control.
        """
        parent = self._page_panels[self._here][0]
        self._pending_caption = (self._place(wx.StaticText(parent, label=text)), text)
        return parent

    def _labelled(self, widget: Any) -> Any:
        """Pair *widget* with the caption :meth:`_caption` just made, name it, place it."""
        if self._pending_caption is None:
            raise RuntimeError("_labelled needs _caption first")
        (caption, text), self._pending_caption = self._pending_caption, None
        self._captions[widget] = caption
        name = text.replace("&", "")
        widget.SetName(name)
        set_spoken_name(widget, name)
        return self._place(widget)

    def _captioned(self, caption: wx.StaticText, widget: Any) -> Any:
        """Place *caption*, then the spin box *widget* built just after it.

        A ``wx.SpinCtrl``'s edit is named only by the static text built right
        before it, never by ``set_spoken_name`` (GATE-CTLLABEL), so the caller
        builds both, in that order, and writes the help between.
        """
        self._place(caption)
        self._captions[widget] = caption
        widget.SetName(caption.GetLabel().replace("&", ""))
        return self._place(widget)

    def _button(self, text: str, action: Callable[[], Any], help_text: str) -> wx.Button:
        ctrl = wx.Button(self._page_panels[self._here][0], label=text)
        ctrl.SetHelpText(help_text)
        self._place(ctrl)
        ctrl.Bind(wx.EVT_BUTTON, lambda _evt: action())
        return ctrl

    def _finish_pages(self) -> None:
        for page, _layout in self._page_panels.values():
            page.SetupScrolling(scroll_x=False, scroll_y=True)

    # -- showing ----------------------------------------------------------------

    def _page_of(self, control: wx.Window) -> int:
        window = control
        while window is not None and window.GetParent() is not self.pages:
            window = window.GetParent()
        return self.pages.FindPage(window) if window is not None else wx.NOT_FOUND

    def _reveal(self, control: wx.Window) -> None:
        """Focus *control*, turning to its page first; never focus a hidden one."""
        page = self._page_of(control)
        if page != wx.NOT_FOUND and page != self.pages.GetSelection():
            self.pages.ChangeSelection(page)  # no page-changed focus jump
        if control.IsShown() and control.IsEnabled():
            control.SetFocus()
        else:
            self._focus_first(self.pages.GetCurrentPage())

    def _show_when(self, pairs: Iterable[tuple[wx.Window, bool]]) -> None:
        """Show or hide mode-only controls (and their captions) in one layout pass."""
        focus = wx.Window.FindFocus()
        changes = [(c, v) for c, v in pairs if c.IsShown() != v]
        # Shows first, then focus moves, then hides: focus is never, even for a
        # moment, on a hidden window (the reader would say "pane" or "unknown").
        shows = [c for c, v in changes if v]
        hides = [c for c, v in changes if not v]
        for control in shows:
            self._show_one(control, True)
        if focus is not None and focus in hides:
            fallback = getattr(self, "_fallback_focus", lambda _lost: None)(focus)
            if (
                fallback is not None
                and fallback not in hides
                and fallback.IsShown()
                and fallback.IsEnabled()
                and self._page_of(fallback) == self.pages.GetSelection()
            ):
                fallback.SetFocus()
            else:
                found = [c for c in self._focusable(self.pages.GetCurrentPage()) if c not in hides]
                (found[0] if found else self.pages).SetFocus()
        for control in hides:
            self._show_one(control, False)
        for page in {control.GetParent() for control, _visible in changes}:
            page.Layout()
            page.FitInside()

    def _show_one(self, control: wx.Window, visible: bool) -> None:
        control.Show(visible)
        caption = self._captions.get(control)
        if caption is not None:
            caption.Show(visible)

    @staticmethod
    def _focusable(page: wx.Window) -> list[wx.Window]:
        return [
            child
            for child in page.GetChildren()
            if child.IsShown() and child.IsEnabled() and child.AcceptsFocus()
        ]

    def _focus_first(self, page: wx.Window | None) -> None:
        if page is None:
            return
        found = self._focusable(page)
        (found[0] if found else self.pages).SetFocus()

    def _page_changed(self, event: wx.BookCtrlEvent) -> None:
        event.Skip()
        if wx.Window.FindFocus() is self.pages:
            return  # arrowing along the tabs: stay on them
        wx.CallAfter(self._focus_first, self.pages.GetCurrentPage())

    def _page_keys(self, event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if event.GetModifiers() == wx.MOD_CONTROL and code in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN):
            step = 1 if code == wx.WXK_PAGEDOWN else -1
            count = self.pages.GetPageCount()
            self.pages.SetSelection((self.pages.GetSelection() + step) % count)
            return
        event.Skip()
