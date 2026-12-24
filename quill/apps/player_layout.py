"""QUILL Player opens minimal, and remembers what you showed (owner, 2026-12-23).

The window used to open with everything at once: the Deck, Now Playing, the
Playlist, the transport, and a tab control holding Chapters, Bookmarks and the
equalizer. For a listener that is a long Tab ring before the thing they came
for. Now it opens with the essentials -- the Deck (what is playing; the title
is also the window title and the status bar's first field) and the transport
row -- and the two big panes are a key away:

* **View > Playlist** (Alt+E, Winamp's key), and
* **View > Tabs (Chapters, Bookmarks and Audio)** (Ctrl+Alt+T).

Each is off until you turn it on, and stays the way you leave it, in the
Player's own small settings file
(:data:`~quill.ui.media.output_device_apps.MEDIA_PLAYER_PREFS`). A command that
needs a hidden pane shows it first -- Alt+G opens the Audio tab, Ctrl+Alt+M the
Bookmarks list -- rather than doing nothing.

Kept out of :mod:`quill.apps.player`, which is at its GATE-11 budget.
"""

from __future__ import annotations

from typing import Any

__all__ = ["PLAYLIST_SHOWN_KEY", "TABS_SHOWN_KEY", "PlayerLayoutMixin", "pane_shown"]

PLAYLIST_SHOWN_KEY = "show_playlist"
TABS_SHOWN_KEY = "show_tabs"

_ON, _OFF = "on", "off"


def pane_shown(key: str) -> bool:
    """Whether the pane was left showing; off until a listener turns it on."""
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

    return read_device_pref(MEDIA_PLAYER_PREFS, key).strip().lower() == _ON


def remember_pane(key: str, shown: bool) -> None:
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

    if pane_shown(key) != shown:
        save_device_pref(MEDIA_PLAYER_PREFS, key, _ON if shown else _OFF)


class PlayerLayoutMixin:
    """The minimal window and the View toggles that grow it."""

    frame: Any
    _main_panel: Any
    _notebook: Any
    _compact: bool
    _announce: Any

    def _apply_saved_layout(self) -> None:
        """At launch, after the panes are built: show only what was left showing."""
        view = getattr(self, "_playlist_view", None)
        if view is not None:
            view.Show(pane_shown(PLAYLIST_SHOWN_KEY))
        notebook = getattr(self, "_notebook", None)
        if notebook is not None:
            notebook.Show(pane_shown(TABS_SHOWN_KEY))
        self._sync_pane_checks()
        self._main_panel.Layout()

    def _sync_pane_checks(self) -> None:
        bar = self.frame.GetMenuBar()
        if bar is None:
            return
        for attr, pane in (
            ("_playlist_toggle_id", "_playlist_view"),
            ("_tabs_toggle_id", "_notebook"),
        ):
            item_id = getattr(self, attr, None)
            control = getattr(self, pane, None)
            if item_id is not None and control is not None:
                bar.Check(int(item_id), bool(control.IsShown()))

    def _tabs_shown(self) -> bool:
        notebook = getattr(self, "_notebook", None)
        return notebook is not None and bool(notebook.IsShown())

    def _set_tabs_shown(self, shown: bool) -> None:
        notebook = getattr(self, "_notebook", None)
        if notebook is None:
            return
        if shown and getattr(self, "_compact", False):
            # Compact mode hides the tabs; asking for them ends it.
            from quill.apps.player_preferences import _toggle

            _toggle(self, "compact", "_on_toggle_compact", False)
        notebook.Show(shown)
        remember_pane(TABS_SHOWN_KEY, shown)
        self._sync_pane_checks()
        self._main_panel.Layout()

    def _on_toggle_tabs(self) -> None:
        """Ctrl+Alt+T: show the tabs and go to them; again, hide them."""
        import wx

        notebook = getattr(self, "_notebook", None)
        if notebook is None:
            return
        if self._tabs_shown():
            focused = wx.Window.FindFocus()
            inside = focused is not None and (focused is notebook or notebook.IsDescendant(focused))
            # Said before focus moves, so what the reader says next follows it.
            self._announce("Tabs hidden")
            self._set_tabs_shown(False)
            if inside:
                self._focus_deck()  # type: ignore[attr-defined]
            return
        self._set_tabs_shown(True)
        notebook.SetFocus()

    def _show_tabs_for(self, page: Any) -> None:
        """A command that lives on a tab: show the tabs, and that page."""
        if not self._tabs_shown():
            self._set_tabs_shown(True)
        notebook = self._notebook
        for index in range(notebook.GetPageCount()):
            if notebook.GetPage(index) is page:
                # ChangeSelection: the page-changed handler would say its name,
                # and the control focus lands on says where we are.
                notebook.ChangeSelection(index)
                return

    def _go_to_bookmarks_list(self) -> None:
        """Ctrl+Alt+M: the Bookmarks tab's list, shown first when it is hidden."""
        bookmarks = getattr(self, "_bookmarks_list", None)
        if bookmarks is None:
            return
        self._show_tabs_for(bookmarks.GetParent())
        bookmarks.SetFocus()
