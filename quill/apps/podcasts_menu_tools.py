"""QUILL Cast's T&ools menu (R-MENUS, 2026-12-15).

The things you set up once and come back to now and then: Scribe for
Documents, watched folders, carrying your place between machines, resuming at
launch, your listening statistics, system-wide hotkeys, quiet hours, and moving
your setup to another computer. They were scattered across Podcasts, Episode
and Help; Jeff approved gathering them here on 15 December 2026 (``complete.md``,
Transcription plan section 9). O is the menu's letter, as in Windows' own
Tools menus, because T is the Transcript menu's.

No command changed its key or its handler. Watched Folders and Listening
Statistics are still built through ``_area_row``, so Customize Features hides
them exactly as before.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["CastToolsMenuMixin"]


def check_menu_item(item: Any, checked: bool) -> None:
    """Check *item* itself rather than looking its id up in the bar.

    A menu finds an id through its submenus too, and an id the pool hands out
    again can name a submenu row there, which wx refuses to check. An item
    from a bar that has since been rebuilt is gone, and is left alone.
    """
    if item is None:
        return
    try:
        item.Check(checked)
    except RuntimeError:  # the bar was rebuilt and this item went with it
        pass


def separate_group(menu: Any, start: int) -> None:
    """Put a separator before the rows appended since *start*, if there are any.

    For a group of Advanced rows: in Simple mode none of them is shown, and
    two separators in a row would be a step through nothing.
    """
    if menu.GetMenuItemCount() > start:
        menu.InsertSeparator(start)


class CastToolsMenuMixin:
    """Builds T&ools. Mixed into ``PodcastsAppFrame`` through the menu bar."""

    def _build_tools_menu(self, menu_bar: Any) -> Any:
        """Append T&ools to *menu_bar* and return it."""
        app: Any = self
        menu = wx.Menu()
        if app._cast_area_visible("scribe"):
            app._append_scribe_tools_submenu(menu)  # Scribe for Documents (podcasts_scribe.py)
        menu.AppendSeparator()
        watched_id, carry_id, stats_id, hotkeys_id = (wx.NewIdRef() for _ in range(4))
        app._area_row(menu, "watched_folders", watched_id, "&Watched Folders...\tCtrl+Alt+W")
        # Carry My Place Between Machines... was reachable only from the
        # Command Palette until qc.md C2-03 gave it a row.
        app._area_row(
            menu,
            "sync",
            carry_id,
            app._menu_label("&Carry My Place Between Machines...", "media.sync_places"),
        )
        app._resume_menu_item_id = wx.NewIdRef()
        app._resume_menu_item = menu.AppendCheckItem(
            app._resume_menu_item_id, "Resume Last Episode on Lau&nch\tCtrl+Alt+Shift+L"
        )
        app._resume_menu_item.Check(app._podcast_history.resume_on_launch)
        app._area_row(menu, "statistics", stats_id, "&Listening Statistics...\tCtrl+Alt+Shift+S")
        menu.AppendSeparator()
        # The Global Hotkeys manager opens the same dialog QUILL uses
        # (GlobalHotkeysMixin), scoped to this app's own commands.
        app._area_row(menu, "global_hotkeys", hotkeys_id, "&Global Hotkeys...\tCtrl+Alt+Shift+H")
        # Quiet Hours and Export / Import My Setup: the shared rows Quill Radio
        # keeps on its Help menu (quill/ui/support_menu.py).
        from quill.ui.support_menu import append_setup_items

        # The setup rows go with Backups when the feature is off, as the family's
        # own backup rows on the Podcasts menu do; an interface profile, which
        # only changes how much is shown, leaves both for somebody moving computers.
        append_setup_items(app, menu, wx, quiet=None if app._cast_area_enabled("backups") else True)
        if not app._cast_area_visible("ai_features"):
            self._append_ai_account_rows(menu)
        for item_id, handler in (
            (watched_id, lambda: app.open_watched_folders()),
            (carry_id, lambda: app.open_sync_places()),
            (app._resume_menu_item_id, lambda: app._toggle_resume_on_launch()),
            (stats_id, lambda: app.open_podcast_statistics()),
            (hotkeys_id, lambda: app.open_global_hotkeys_manager()),
        ):
            app.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
        app._keep_menu_ids(watched_id, carry_id, stats_id, hotkeys_id, app._resume_menu_item_id)
        menu_bar.Append(menu, "T&ools")
        return menu

    def _append_ai_account_rows(self, menu: Any) -> None:
        """AI Accounts and Privacy: what is left when the AI menu is off.

        Signing out and the privacy agreement are the two things somebody who
        has just switched AI off may still want, so they never go with it. The
        same commands, labels and keys as the AI menu's own rows.
        """
        from quill.ui.podcasts.cast_ai_host import AI_ROWS

        app: Any = self
        accounts = wx.Menu()
        for command_id, text, handler_name in AI_ROWS:
            if command_id not in ("tools.hosted_ai_sign_in", "tools.hosted_ai_privacy"):
                continue
            item_id = wx.NewIdRef()
            accounts.Append(item_id, app._menu_label(text, command_id))
            run = getattr(app, handler_name)
            app.frame.Bind(wx.EVT_MENU, lambda _e, r=run: r(), id=item_id)
            app._keep_menu_ids(item_id)
        menu.AppendSubMenu(accounts, "&AI Accounts and Privacy")
