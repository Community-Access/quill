"""The categorized layout of the shared Preferences dialog.

Split from :mod:`quill.ui.app_preferences_dialog` (GATE-11) when QUILL Player's
Preferences moved into categories (2026-12-24). An app passes
:class:`PreferenceCategory` pages; the dialog then draws a ``wx.Listbook``
named "Preferences categories" and one page at a time beside it, with focus
starting in Find a setting above them (Tab reaches the category list next),
the layout of Weather's settings and Capture's Preferences. Ctrl+Tab and
Ctrl+Shift+Tab, or Ctrl+Page Down and Ctrl+Page Up, move between pages from
anywhere in the window; focus lands on the page's first control and nothing is
announced (GATE-13), because the reader says the control and its box.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

__all__ = ["CategoryPages", "PreferenceCategory"]


@dataclass(slots=True)
class PreferenceCategory:
    """One page of a categorized Preferences dialog (Weather's and Capture's
    pattern): its name in the category list, what F1 says about it, and an
    optional *build* for controls no spec describes. ``build(page, sizer)``
    runs after the page's spec rows are drawn, so a later feature (QUILL
    Player's Plugins page) adds a page without touching anyone's positional
    results. A category with no rows and no *build* is not drawn at all:
    an empty page is a placeholder, and a placeholder is a lie."""

    name: str
    help_text: str = ""
    build: Callable[[Any, Any], None] | None = None
    #: The page's boxes in this order, before any it does not name; without
    #: it they follow first appearance in the spec lists, as on a plain page.
    groups: tuple[str, ...] = ()


class CategoryPages:
    """What :class:`~quill.ui.app_preferences_dialog.PreferencesDialog` does
    with categories. Mixed in; it relies on the dialog's ``_wx``, ``dialog``
    and ``_add_rows``."""

    _wx: Any
    dialog: Any
    book: Any
    category: str
    _category_names: list[str]
    _add_rows: Callable[..., int]

    def _build_categories(
        self, root: Any, categories: list[PreferenceCategory], initial: str, *specs: Any
    ) -> None:
        """A category list on the left and one page at a time on the right.

        A row naming no category (or one not listed) goes on the first page,
        so nothing is ever dropped. The pages are a ``wx.Listbook``, so Find a
        setting brings the right page forward before it focuses a control
        (:meth:`quill.ui.preferences_search.PreferencesSearch._navigate`).
        """
        wx = self._wx
        from quill.ui.spoken_name import set_spoken_name

        names = [category.name for category in categories]
        first = names[0]
        for spec_list in specs:
            for spec in spec_list or []:
                if str(getattr(spec, "category", "") or "") not in names:
                    spec.category = first
        book = wx.Listbook(self.dialog, style=wx.BK_LEFT)
        help_text = (
            "Preferences categories. Arrow up or down to choose one; its settings "
            "appear beside the list, and Tab moves into them. Ctrl+Tab and "
            "Ctrl+Shift+Tab, or Ctrl+Page Down and Ctrl+Page Up, move between "
            "categories from anywhere in this window."
        )
        for window in (book, getattr(book, "GetListView", lambda: None)()):
            if window is not None:
                window.SetName("Preferences categories")
                set_spoken_name(window, "Preferences categories")
                window.SetHelpText(help_text)
        self.book = book
        for category in categories:
            page = wx.Panel(book, style=wx.TAB_TRAVERSAL)
            sizer = wx.BoxSizer(wx.VERTICAL)
            page.SetSizer(sizer)
            page.SetHelpText(category.help_text or f"The {category.name} settings.")
            drawn = self._add_rows(sizer, page, category.name, *specs, order=category.groups)
            if category.build is not None:
                category.build(page, sizer)
                drawn += 1
            if not drawn:
                page.Destroy()
                continue
            book.AddPage(page, category.name)
            self._category_names.append(category.name)
        root.Add(book, 1, wx.EXPAND | wx.ALL, 8)
        if not self._category_names:
            return
        start = initial if initial in self._category_names else self._category_names[0]
        book.SetSelection(self._category_names.index(start))
        self.category = start
        book.Bind(wx.EVT_LISTBOOK_PAGE_CHANGED, self._on_category_changed)

    def _on_category_changed(self, event: Any) -> None:
        index = self.book.GetSelection()
        if 0 <= index < len(self._category_names):
            self.category = self._category_names[index]
        event.Skip()

    def go_to_category(self, index: int) -> None:
        """Show category *index* and put focus on its first control.

        Nothing is announced (GATE-13): the reader says the control, and the
        box it is in, which is where you are.
        """
        if self.book is None or not self._category_names:
            return
        index %= len(self._category_names)
        self.book.SetSelection(index)
        self.category = self._category_names[index]
        page = self.book.GetPage(index)
        for control in self._focusable(page):
            control.SetFocus()
            return

    def _focusable(self, window: Any) -> list[Any]:
        found = []
        for child in window.GetChildren():
            if isinstance(child, self._wx.StaticBox):
                found.extend(self._focusable(child))
            elif child.IsShown() and child.IsEnabled() and child.AcceptsFocus():
                found.append(child)
            else:
                found.extend(self._focusable(child))
        return found

    def _category_step(self, event: Any) -> int:
        """+1 or -1 for Ctrl+Tab / Ctrl+Page Down and their reverses, else 0."""
        wx = self._wx
        if not self._category_names or not event.ControlDown() or event.AltDown():
            return 0
        key = event.GetKeyCode()
        if key == wx.WXK_TAB:
            return -1 if event.ShiftDown() else 1
        if event.ShiftDown():
            return 0
        if key in (wx.WXK_PAGEDOWN, wx.WXK_NUMPAD_PAGEDOWN):
            return 1
        if key in (wx.WXK_PAGEUP, wx.WXK_NUMPAD_PAGEUP):
            return -1
        return 0

    def first_focus(self) -> Any:
        """Find a setting, where focus starts (None without categories).

        Typing finds a setting on any page at once; Tab goes on to the
        category list, whose last page is still the one showing (Jeff,
        2026-12-24: focus had started on the category list). Without the
        search field, the category list.
        """
        if self.book is None:
            return None
        search = getattr(self.dialog, "_quill_preferences_search", None)
        field = getattr(search, "search", None)
        if field is not None:
            return field
        return getattr(self.book, "GetListView", lambda: None)() or self.book
