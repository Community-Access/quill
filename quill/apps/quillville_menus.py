"""QuillVille's menu bar, the app list's context menu and the tray menu.

File, View, Apps, Tools, Options and Help (``quillville-hub.md`` section 8).
Every row of the bar shows its key, rendered from ``APP_KEYMAPS["quillville"]``
through ``_menu_label`` so a key the listener rebinds is the key the menu says
(the family's menu rule; rule 8, every command has a key). No access letter is
used twice within one menu.

The context menu (the Applications key or Shift+F10 on the app list) has every
action for the selected app, enabled when that app can take it, so arrowing
through it says what is possible. The tray menu, which has no keys, gives each
row its own letter; its commands are bound on the menu itself, because a tray
popup routes commands through the menu it was handed (#1465).

The rows are tables of ``("&Label", "command.id", handler)`` so the keyboard
reference harvests each command's title from here (GATE-KEYREF).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.menu_lifetime import pin_menu

__all__ = [
    "APP_ROWS",
    "FILTER_ROWS",
    "NEWS_ROWS",
    "SHOW_CLEARED_ROW",
    "build_context_menu",
    "build_menu_bar",
    "build_news_context_menu",
    "build_tray_menu",
]

#: The Apps menu, and the context menu: (label, command id, host method, the
#: AppStatus flag that enables it in the context menu, "" for always; a dotted
#: flag is read from the row itself, so ``local.folder`` is "has a folder").
APP_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("&Open", "quillville.app_launch", "cmd_open_app", "can_open"),
    ("&Install", "quillville.app_install", "cmd_install_app", "can_install"),
    # qv.md 2: one app can differ from the welcome's edition (quillville_app_commands.py).
    # "Install as Installed" until 2026-12-23, which said nothing to anyone who
    # did not already know; the id and handler keep the old name.
    (
        "Install &with Installer",
        "quillville.app_install_installed",
        "cmd_install_as_installed",
        "can_install",
    ),
    (
        "Install as &Portable",
        "quillville.app_install_portable",
        "cmd_install_as_portable",
        "can_install",
    ),
    ("&Update", "quillville.app_update", "cmd_update_app", "can_update"),
    ("Update &All", "quillville.update_all", "cmd_update_all", ""),
    ("&Repair", "quillville.app_repair", "cmd_repair_app", "can_repair"),
    ("Uni&nstall...", "quillville.app_uninstall", "cmd_uninstall_app", "can_uninstall"),
    # The id predates the name: a key someone rebound stays theirs.
    ("Update Not&es for This App...", "quillville.app_whats_new", "cmd_app_update_notes", ""),
    ("User &Guide for This App", "quillville.app_user_guide", "cmd_app_user_guide", ""),
    (
        "Release &Channel for This App...",
        "quillville.app_channel",
        "cmd_app_release_channel",
        "",
    ),
    ("Open Its &Folder", "quillville.app_folder", "cmd_open_app_folder", "local.folder"),
    ("Cop&y Its Download Link", "quillville.app_copy_link", "cmd_copy_download_link", "latest"),
)

#: The rows a separator goes before, in the Apps menu and the context menu.
_APP_GROUPS = frozenset({"quillville.app_whats_new", "quillville.app_channel"})

#: View > the four lists: (label, command id, filter).
FILTER_ROWS: tuple[tuple[str, str, str], ...] = (
    ("&All Apps", "quillville.view_all", "all"),
    ("&Installed", "quillville.view_installed", "installed"),
    ("&Updates Available", "quillville.view_updates", "updates"),
    ("&Not Installed", "quillville.view_not_installed", "not_installed"),
)

#: The Messages list's rows, on the View menu and its context menu:
#: (label, command id, host method). Show Cleared is the check row after them.
NEWS_ROWS: tuple[tuple[str, str, str], ...] = (
    ("C&lear This Notification", "quillville.news_clear", "cmd_clear_news"),
    ("Clear All Rea&d Notifications", "quillville.news_clear_read", "cmd_clear_read_news"),
    ("Res&tore This Notification", "quillville.news_restore", "cmd_restore_news"),
)
SHOW_CLEARED_ROW: tuple[str, str] = (
    "Show Clear&ed Notifications",
    "quillville.news_show_cleared",
)


def build_news_context_menu(host: Any) -> Any:
    """The Messages list's context menu: each row enabled when it can act."""
    _index, item = host._selected_news()
    cleared = item is not None and item.id in host._news_cleared
    enabled = {
        "quillville.news_clear": item is not None and not cleared,
        "quillville.news_restore": cleared,
        "quillville.news_clear_read": True,
    }
    menu = wx.Menu()
    for label, command_id, method in NEWS_ROWS:
        item_id = wx.NewIdRef()
        menu.Append(item_id, host._menu_label(label, command_id))
        menu.Enable(item_id, enabled[command_id])
        handler = getattr(host, method)
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: wx.CallAfter(h), id=item_id)
        pin_menu(menu, item_id)
    item_id = wx.NewIdRef()
    label, command_id = SHOW_CLEARED_ROW
    menu.AppendCheckItem(item_id, host._menu_label(label, command_id))
    menu.Check(item_id, bool(host._show_cleared_news))
    menu.Bind(
        wx.EVT_MENU,
        lambda e: wx.CallAfter(host.cmd_show_cleared_news, e.IsChecked()),
        id=item_id,
    )
    pin_menu(menu, item_id)
    return menu


_PAGE_ROWS: tuple[tuple[str, str, int], ...] = (
    ("Apps &Page", "quillville.page_apps", 0),
    ("&What's New Page", "quillville.page_whats_new", 1),
    ("N&otifications Page", "quillville.page_notifications", 2),
)

#: The rows written out one by one below, named here so the keyboard reference
#: can harvest their titles (``("&Label", "command.id")``).
_ROW_LABELS: tuple[tuple[str, str], ...] = (
    ("Minimize to &Tray", "quillville.to_tray"),
    ("E&xit", "quillville.exit"),
    ("&Refresh", "quillville.refresh"),
    # The family's status bar (quillville_status.py): QUILL's and QUILL Lite's
    # key to hide it, QUILL Player's to hear it.
    ("Status &Bar", "quillville.toggle_status_bar"),
    ("Read &Status Bar", "quillville.read_status_bar"),
    ("Check for Updates &Automatically", "quillville.check_automatically"),
    ("&Install Updates Automatically", "quillville.install_automatically"),
    # Off by default: every setup runs quietly and QuillVille says what it does.
    ("Show Each Installer's Full &Setup Window", "quillville.show_setup_window"),
    ("Start QuillVille with &Windows", "quillville.start_with_windows"),
    # The welcome's two defaults (qv.md 1a), changeable here later.
    ("Install New Apps as &Portable", "quillville.default_portable"),
    ("Put New Apps on &Beta", "quillville.default_beta"),
    ("QuillVille User &Guide", "quillville.user_guide"),
    ("&Key Card", "quillville.key_card"),
    ("Wel&come Again...", "quillville.welcome"),
    ("&What's New in QuillVille", "quillville.changelog"),
    ("C&hangelog", "quillville.full_changelog"),
    ("Check for &Updates...", "quillville.check_updates"),
    ("&About QuillVille", "quillville.about"),
)
_LABEL: dict[str, str] = {command_id: label for label, command_id in _ROW_LABELS}

_TOOLS_ROWS: tuple[tuple[str, str, str], ...] = (
    ("&Find the Right App", "quillville.find_app", "cmd_find_app"),
    ("&Back Up Family Settings...", "quillville.backup", "cmd_backup"),
    ("&Restore Family Settings...", "quillville.restore", "cmd_restore"),
    ("&Check the Family...", "quillville.check_family", "cmd_check_family"),
    ("Open the &Data Folder", "quillville.data_folder", "cmd_open_data_folder"),
    # The family's removal tool, when Uninstall is not enough (quillville_removal.py).
    ("&Emergency Removal...", "quillville.emergency_removal", "cmd_emergency_removal"),
)


def _add(host: Any, menu: Any, label: str, command_id: str, handler: Callable[[], None]) -> Any:
    item_id = wx.NewIdRef()
    menu.Append(item_id, host._menu_label(label, command_id))
    host.frame.Bind(wx.EVT_MENU, lambda _e: handler(), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def _check(
    host: Any,
    menu: Any,
    label: str,
    command_id: str,
    checked: bool,
    handler: Callable[[bool], None],
) -> Any:
    item_id = wx.NewIdRef()
    menu.AppendCheckItem(item_id, host._menu_label(label, command_id))
    menu.Check(item_id, checked)
    host.frame.Bind(wx.EVT_MENU, lambda e: handler(e.IsChecked()), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def _row(host: Any, menu: Any, command_id: str, handler: Callable[[], None]) -> Any:
    return _add(host, menu, _LABEL[command_id], command_id, handler)


def build_menu_bar(host: Any, *, title: str, version: str) -> None:
    """File, View, Apps, Tools, Options, Help."""
    menu_bar = wx.MenuBar()

    file_menu = wx.Menu()
    tray_id = _row(host, file_menu, "quillville.to_tray", host.cmd_to_tray)
    file_menu.Enable(int(tray_id), bool(getattr(host, "_tray_available", False)))
    file_menu.AppendSeparator()
    _row(host, file_menu, "quillville.exit", host._exit_application)
    menu_bar.Append(file_menu, "&File")

    view = wx.Menu()
    host._filter_item_ids = {}
    for label, command_id, which in FILTER_ROWS:
        item_id = wx.NewIdRef()
        view.AppendRadioItem(item_id, host._menu_label(label, command_id))
        host.frame.Bind(wx.EVT_MENU, lambda _e, w=which: host.set_filter(w), id=item_id)
        host._keep_menu_ids(item_id)
        host._filter_item_ids[which] = item_id
    view.Check(int(host._filter_item_ids[host._filter]), True)
    view.AppendSeparator()
    _row(host, view, "quillville.refresh", host.cmd_refresh)
    view.AppendSeparator()
    for label, command_id, page in _PAGE_ROWS:
        _add(host, view, label, command_id, lambda p=page: host.show_page(p))
    view.AppendSeparator()
    # The Notifications page's Messages list (quillville_messages.py): Delete on
    # the list is its own key; these rows carry the chords.
    for label, command_id, method in NEWS_ROWS:
        _add(host, view, label, command_id, getattr(host, method))
    label, command_id = SHOW_CLEARED_ROW
    host._show_cleared_item_id = _check(
        host,
        view,
        label,
        command_id,
        bool(getattr(host, "_show_cleared_news", False)),
        host.cmd_show_cleared_news,
    )
    view.AppendSeparator()
    host._status_bar_item_id = _check(
        host,
        view,
        _LABEL["quillville.toggle_status_bar"],
        "quillville.toggle_status_bar",
        bool(getattr(host._settings, "show_status_bar", True)),
        lambda _checked: host.cmd_toggle_status_bar(),
    )
    _row(host, view, "quillville.read_status_bar", host.cmd_read_status_bar)
    menu_bar.Append(view, "&View")

    apps = wx.Menu()
    for label, command_id, method, _flag in APP_ROWS:
        if command_id in _APP_GROUPS:
            apps.AppendSeparator()
        _add(host, apps, label, command_id, getattr(host, method))
    menu_bar.Append(apps, "&Apps")

    tools = wx.Menu()
    for label, command_id, method in _TOOLS_ROWS:
        if command_id in ("quillville.backup", "quillville.emergency_removal"):
            tools.AppendSeparator()
        _add(host, tools, label, command_id, getattr(host, method))
    menu_bar.Append(tools, "&Tools")

    options = wx.Menu()
    host._option_item_ids = {}
    for command_id, checked, handler in (
        (
            "quillville.check_automatically",
            host._settings.check_automatically,
            host.set_check_automatically,
        ),
        (
            "quillville.install_automatically",
            host._settings.install_automatically,
            host.set_install_automatically,
        ),
        (
            "quillville.show_setup_window",
            host.show_setup_window_enabled(),
            host.set_show_setup_window,
        ),
        (
            "quillville.default_portable",
            host.new_apps_portable(),
            host.set_new_apps_portable,
        ),
        (
            "quillville.default_beta",
            host._settings.default_channel == "beta",
            host.set_new_apps_beta,
        ),
    ):
        # Kept, so the welcome's answers can tick them (sync_option_checks).
        host._option_item_ids[command_id] = _check(
            host, options, _LABEL[command_id], command_id, checked, handler
        )
    options.AppendSeparator()
    host._startup_item_id = _check(
        host,
        options,
        _LABEL["quillville.start_with_windows"],
        "quillville.start_with_windows",
        host.launch_at_startup_enabled(),
        host.set_launch_at_startup,
    )
    options.Enable(int(host._startup_item_id), host.launch_at_startup_available())
    menu_bar.Append(options, "&Options")

    help_menu = wx.Menu()
    _row(host, help_menu, "quillville.user_guide", host.open_user_guide)
    # The one-page card of the keys used most, beside the guide (#2217).
    from quill.ui.key_card import open_shell_key_card

    _row(
        host,
        help_menu,
        "quillville.key_card",
        lambda: open_shell_key_card(host, "quillville", title),
    )
    # The welcome QuillVille showed once (qv.md 1a), again on request.
    _row(host, help_menu, "quillville.welcome", host.cmd_welcome_again)
    from quill.ui.whats_new import open_changelog, open_whats_new

    _row(
        host,
        help_menu,
        "quillville.changelog",
        lambda: open_whats_new("quillville", title, host._announce, host=host),
    )
    _row(
        host,
        help_menu,
        "quillville.full_changelog",
        lambda: open_changelog("quillville", title, host._announce),
    )
    updates_id = _row(host, help_menu, "quillville.check_updates", host.check_for_updates)
    from quill.ui.updates.shell import append_release_channel_item

    host._keep_menu_ids(append_release_channel_item(host, help_menu, "quillville", updates_id))
    from quill.ui.menu_palette import append_palette_row
    from quill.ui.support_menu import append_get_help_item

    append_palette_row(host, help_menu)
    # Where a result said while you were elsewhere is found again (FUX-04).
    item_id = wx.NewIdRef()
    help_menu.Append(item_id, host._menu_label("Activit&y...", "app.activity"))
    host.frame.Bind(wx.EVT_MENU, lambda _e: host.open_activity(), id=item_id)
    host._keep_menu_ids(item_id)
    item_id = wx.NewIdRef()
    help_menu.Append(item_id, host._menu_label("Re&peat Last Result", "app.repeat_last_result"))
    host.frame.Bind(wx.EVT_MENU, lambda _e: host.repeat_last_result(), id=item_id)
    host._keep_menu_ids(item_id)
    # The family's messages (qv.md, Q-N1 and Q-N2): Help > Notifications, and
    # Family News as in every app -- both open the Notifications page here.
    # The row carries how many messages are new -- the title's count, from the
    # one shared seen list -- and its letter is chosen once, on the bare name,
    # so the count never moves it (quillville_messages._refresh_unseen).
    from quill.apps.quillville_messages import (
        access_index,
        keep_access_index,
        notifications_row_label,
    )
    from quill.ui.family_news import free_access_label

    item_id = wx.NewIdRef()
    host._unseen_menu_access = access_index(
        free_access_label(help_menu, notifications_row_label(host, 0))
    )
    count_now = getattr(host, "_unseen_count", lambda: 0)()
    help_menu.Append(
        item_id,
        keep_access_index(notifications_row_label(host, count_now), host._unseen_menu_access),
    )
    host._unseen_menu_id = item_id
    host._unseen_shown = None  # a new row: the next refresh labels it
    host.frame.Bind(wx.EVT_MENU, lambda _e: host.open_notifications(), id=item_id)
    host._keep_menu_ids(item_id)
    append_get_help_item(
        host, help_menu, wx, source_app=title, app_version=version, app_key="quillville"
    )
    _row(host, help_menu, "quillville.about", host._show_about)
    menu_bar.Append(help_menu, "&Help")

    host.frame.SetMenuBar(menu_bar)


def build_context_menu(host: Any, row: Any) -> Any:
    """Every action for *row*'s app, each enabled when the app can take it."""
    menu = wx.Menu()
    for label, command_id, method, flag in APP_ROWS:
        if command_id in _APP_GROUPS:
            menu.AppendSeparator()
        item_id = wx.NewIdRef()
        menu.Append(item_id, host._menu_label(label, command_id))
        enabled = True
        if flag and row is not None:
            enabled = _flag(row, flag)
        elif command_id == "quillville.update_all":
            enabled = host.updates_ready() > 0
        elif row is None:
            enabled = False
        menu.Enable(item_id, enabled)
        handler = getattr(host, method)
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: wx.CallAfter(h), id=item_id)
        # The popup owns its IDs (menu_lifetime.pin_menu): pinned on the frame,
        # every right-click kept 13 of the ~30,000 the process has, for good.
        pin_menu(menu, item_id)
    return menu


def _flag(row: Any, flag: str) -> bool:
    """Whether *row* can take a row whose enabling flag is *flag*."""
    if "." not in flag and flag != "latest":
        return bool(getattr(row.status, flag, False))
    value: Any = row
    for part in flag.split("."):
        value = getattr(value, part, None)
    return value is not None and value is not False


def build_tray_menu(host: Any, menu: Any) -> None:
    """The tray's own rows, between the shell's Show and Exit."""

    def add(label: str, handler: Callable[[], None], *, enabled: bool = True) -> None:
        item_id = wx.NewIdRef()
        menu.Append(item_id, label)
        menu.Enable(item_id, enabled)
        menu.Bind(wx.EVT_MENU, lambda _e: wx.CallAfter(handler), id=item_id)
        pin_menu(menu, item_id)  # released by the shell's destroy_menu

    ready = host.updates_ready()
    readout = wx.NewIdRef()
    menu.Append(readout, host.updates_cell())
    menu.Enable(readout, False)
    pin_menu(menu, readout)
    menu.AppendSeparator()
    add("&Refresh the App List", host.cmd_refresh)
    add("Update &All", host.cmd_update_all, enabled=ready > 0)
