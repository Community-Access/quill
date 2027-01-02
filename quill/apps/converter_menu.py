"""Quill Converter's menu bar, and the Help menu the family shares.

Split out of :mod:`quill.apps.converter` (GATE-11). Every enabled item shows
its key (the menu-accelerator rule), no key is claimed twice, and the Help
menu carries the same doors as Quill Radio's and QUILL Lite's, on the same
keys wherever the two agree:

* F1 -- help for the window and control you are on;
* Ctrl+F1 the User Guide, Shift+F1 the Release Notes, Ctrl+Shift+F1 What's
  New (the changelog), Alt+Shift+F1 the Product Requirements (Radio's ladder);
* Ctrl+Alt+K -- every key in this app, in one read-only list;
* Ctrl+Alt+F2 -- Get Help from Support, the family's one door to a person;
* Ctrl+Alt+F -- Get FFmpeg, the repair door for the one tool the app needs;
* Ctrl+Alt+U -- Check for Updates; Alt+F1 -- About.

The documents are the rendered HTML the build ships in ``docs\\`` beside the
app; in a checkout they come from ``standalone/converter/docs``.
"""

from __future__ import annotations

from typing import Any

from quill.ui.key_card import open_shell_key_card
from quill.ui.whats_new import CHANGELOG_MENU_LABEL, open_changelog, open_whats_new

#: Which document each Help item opens, by file stem -> window title.
DOC_TITLES: dict[str, str] = {
    "userguide": "Quill Converter User Guide",
    "release-notes-2.0": "Quill Converter Release Notes",
    "prd": "Quill Converter Product Requirements",
}


def open_doc(host: Any, stem: str) -> None:
    """Open the rendered document *stem* in the browser."""
    host.open_app_document(
        host._doc_candidates("quill-converter", stem),
        title=DOC_TITLES.get(stem, stem),
        cache_name="app-docs",
    )


def build_menu_bar(host: Any, wx: Any, *, title: str, version: str, repo: str) -> Any:
    """Build, bind and return the menu bar. Every id is pinned on *host*.

    *version* is the installed copy's version (``1.0.0+1``), already resolved by
    the caller through :func:`quill.core.app_version.installed_version`.
    """
    # The family's AI rows read their keys from APP_KEYMAPS (codex.md Phase 3).
    host._apply_app_keymap("converter")
    bar = wx.MenuBar()
    ids: list[Any] = []

    def add(menu: Any, label: str, handler: Any) -> Any:
        item_id = wx.NewIdRef()
        menu.Append(item_id, label)
        host.frame.Bind(wx.EVT_MENU, lambda _e: handler(), id=item_id)
        ids.append(item_id)
        return item_id

    file_menu = wx.Menu()
    add(file_menu, "&Add Files...\tCtrl+O", lambda: host._on_add_files(None))
    add(file_menu, "Add F&older...\tCtrl+Shift+O", lambda: host._on_add_folder(None))
    add(file_menu, "&Paste Files\tCtrl+V", host.paste_files)
    add(file_menu, "Convert from &URL...\tCtrl+U", host.convert_from_url)
    # Documents, with Scribe for Documents as the engine (PRD 8.4), and the
    # family's shared rows, on the keys they have in every app.
    add(
        file_menu,
        "Convert Docu&ments with Scribe for Documents...\tAlt+Shift+F6",
        host.scribe_convert_documents,
    )
    from quill.ui.scribe_app_host import append_scribe_submenu

    ids.extend(append_scribe_submenu(host, file_menu, wx, title="Scribe for &Documents"))
    file_menu.AppendSeparator()
    add(file_menu, "Open Output &Folder\tCtrl+Shift+F", host.open_output_folder)
    # WordPress as a destination (wordpress.md 15 item 9), through the shared code.
    from quill.apps.converter_wordpress import upload_outputs

    add(file_menu, "Upload to &WordPress...\tCtrl+Alt+W", lambda: upload_outputs(host))
    file_menu.AppendSeparator()
    from quill.ui.family_backup_commands import append_family_backup_rows

    append_family_backup_rows(
        host,
        file_menu,
        app_key="converter",
        app_name="Quill Converter",
        backup_label="&Back Up Family Settings...",
        restore_label="&Restore Family Settings...",
        from_keymap=True,
    )
    file_menu.AppendSeparator()
    # Ctrl+, is Preferences in every app in the family (qc.md X-01). P is
    # Paste Files, so the access key is E.
    from quill.apps.converter_preferences import open_preferences

    add(file_menu, "Pr&eferences...\tCtrl+,", lambda: open_preferences(host))
    # Alt+Shift+M: this app's own sounds off and on, as in every QUILL app.
    from quill.ui import app_sounds

    ids.append(app_sounds.append_menu_item(host, file_menu))
    add(file_menu, "Minimize to &Tray\tCtrl+W", host.toggle_window_to_tray)
    host._append_show_hide_key_item(file_menu, "converter")
    add(file_menu, "E&xit\tCtrl+Q", host._exit_application)
    bar.Append(file_menu, "&File")

    queue_menu = wx.Menu()
    add(queue_menu, "File &Properties...\tAlt+Enter", host.show_properties)
    add(queue_menu, "Chapter &Workbench...\tCtrl+H", host.open_chapter_workbench)
    add(queue_menu, "Edit &Tags...\tCtrl+T", host.edit_tags)
    add(queue_menu, "&Remove from Queue\tCtrl+Delete", lambda: host._on_remove(None))
    add(queue_menu, "&Clear Queue\tCtrl+Shift+Delete", host.clear_queue)
    add(queue_menu, "Move &Up\tAlt+Up", lambda: host.move_entry(-1))
    add(queue_menu, "Move &Down\tAlt+Down", lambda: host.move_entry(1))
    bar.Append(queue_menu, "&Queue")

    # View > Advanced Options shows more of the main window, the Windows way,
    # rather than opening a second window with its own Convert button.
    view_menu = wx.Menu()
    advanced_item = wx.NewIdRef()
    view_menu.AppendCheckItem(advanced_item, "&Advanced Options\tCtrl+Alt+V")
    view_menu.Check(advanced_item, host._settings.show_advanced)
    host.frame.Bind(
        wx.EVT_MENU, lambda e: host.set_advanced_visible(e.IsChecked()), id=advanced_item
    )
    ids.append(advanced_item)
    host._advanced_item = advanced_item  # Preferences keeps the check mark true
    bar.Append(view_menu, "&View")

    convert_menu = wx.Menu()
    host._convert_item = add(convert_menu, "&Convert Now\tCtrl+Enter", host.convert_or_stop)
    from quill.apps.converter_picture import preview_picture

    add(convert_menu, "Compare Converted &Picture...\tCtrl+Alt+P", lambda: preview_picture(host))
    # The last comparison's frames, in QUILL Studio's Inspector (#4154). Its key
    # is in APP_KEYMAPS["converter"], so the label follows a rebinding.
    from quill.apps.converter_studio import inspect_last_comparison

    add(
        convert_menu,
        host._menu_label("&Inspect Compared Frames in Studio...", "converter.frames_to_studio"),
        lambda: inspect_last_comparison(host),
    )
    add(convert_menu, "Pre&view with Your Settings\tCtrl+P", lambda: host.preview(original=False))
    # Ctrl+Alt+O, O for original: Ctrl+Shift+P is the family's Command Palette
    # (Help > Find a Setting or Command), and this row held it until 2026-12-14.
    add(convert_menu, "Preview &Original\tCtrl+Alt+O", lambda: host.preview(original=True))
    convert_menu.AppendSeparator()
    add(convert_menu, "Custom &Effects...\tCtrl+E", lambda: host._on_custom_effects(None))
    add(convert_menu, "&Join into One File...\tCtrl+J", host.join_into_one)
    add(convert_menu, "&Split by Chapters\tCtrl+Shift+S", host.split_by_chapters)
    convert_menu.AppendSeparator()
    # The one online command (docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md):
    # nothing is sent before its confirmation, and Safe Mode declines both. These
    # four rows and the separator after them are Auphonic (beta)'s: in the menu,
    # keys and all, only while File > Preferences > Auphonic (beta) is checked.
    from quill.apps.converter_auphonic import WORK_IN_PROGRESS

    first_auphonic_row = convert_menu.GetMenuItemCount()

    # Marked a work in progress until its live run passes (#2248). Two literal
    # rows, so the family chord snapshot can read the label.
    if WORK_IN_PROGRESS:
        add(
            convert_menu,
            "Process with &Auphonic (Work in Progress)...\tCtrl+Shift+A",
            host.process_with_auphonic,
        )
    else:
        add(convert_menu, "Process with &Auphonic...\tCtrl+Shift+A", host.process_with_auphonic)
    add(convert_menu, "Auphonic Wor&k Waiting...\tCtrl+Alt+A", host.show_auphonic_work)
    # Post-MVP (PRD section 14): both read locally on opening; their buttons ask.
    add(convert_menu, "Auphonic Production &History...\tCtrl+Alt+H", host.show_auphonic_history)
    add(convert_menu, "Auphonic Accou&nt...\tCtrl+Alt+Shift+A", host.show_auphonic_account)
    convert_menu.AppendSeparator()
    host._auphonic_rows = [
        (convert_menu, convert_menu.FindItemByPosition(position), position)
        for position in range(first_auphonic_row, convert_menu.GetMenuItemCount())
    ]
    host._auphonic_shown = True
    host._auphonic_bar = bar
    add(convert_menu, "Conversion &Report...\tCtrl+R", host.show_report)
    open_item = wx.NewIdRef()
    convert_menu.AppendCheckItem(open_item, "Open Output Folder &When Done\tCtrl+Shift+W")
    convert_menu.Check(open_item, host._settings.open_folder_when_done)
    from quill.apps.converter_preferences import set_open_when_done

    host.frame.Bind(wx.EVT_MENU, lambda e: set_open_when_done(host, e.IsChecked()), id=open_item)
    ids.append(open_item)
    host._open_when_done_item = open_item
    bar.Append(convert_menu, "&Convert")

    # Ask, Which AI, Choose Your AI, Will This Play on My Device? and the
    # accounts (codex.md Phase 3). A&I, not &AI: Alt+A is the Add Files button.
    host._append_app_ai_menu(bar, "A&I")

    help_menu = wx.Menu()
    add(help_menu, "&Help for This Window\tF1", host.show_context_help)
    from quill.ui.menu_palette import append_palette_row

    ids.append(append_palette_row(host, help_menu))  # qc.md X-01
    add(help_menu, "&User Guide\tCtrl+F1", lambda: open_doc(host, "userguide"))
    # The one-page card of the keys used most (#2217). E: K is Keyboard Shortcuts.
    card = lambda: open_shell_key_card(host, "converter", title)  # noqa: E731
    add(help_menu, "K&ey Card\tAlt+Shift+/", card)
    add(help_menu, "&Release Notes\tShift+F1", lambda: open_doc(host, "release-notes-2.0"))
    # What every QuillVille app calls its changelog door (quill.ui.whats_new);
    # it was "Changelog" here, on the same key, until 2026-10-25. Since
    # 2026-12-27 What's New is this version's notes and Changelog every version's.
    add(
        help_menu,
        "&What's New\tCtrl+Shift+F1",
        lambda: open_whats_new("converter", title, host._announce, host=host),
    )
    # C, not the family's H: H is Help for This Window here, and C is free.
    changelog = CHANGELOG_MENU_LABEL.replace("C&hangelog", "&Changelog")
    add(help_menu, changelog, lambda: open_changelog("converter", title, host._announce))
    add(help_menu, "Product Re&quirements\tAlt+Shift+F1", lambda: open_doc(host, "prd"))
    add(help_menu, "&Keyboard Shortcuts...\tCtrl+Alt+K", host.show_keyboard_shortcuts)
    # Activity and Repeat Last Result (qc.md F-10, FUX-04): where a batch's
    # result is kept, with Open Folder and a Retry that converts only the rest.
    add(help_menu, host._menu_label("Activit&y...", "app.activity"), host.open_activity)
    add(
        help_menu,
        host._menu_label("Re&peat Last Result", "app.repeat_last_result"),
        host.repeat_last_result,
    )
    help_menu.AppendSeparator()
    from quill.ui.support_menu import append_get_help_item

    append_get_help_item(
        host, help_menu, wx, source_app=title, app_version=version, app_key="converter"
    )
    add(help_menu, "Get &FFmpeg...\tCtrl+Alt+F", host.download_ffmpeg_component)
    updates_id = add(
        help_menu,
        "Check for Up&dates...\tCtrl+Alt+U",
        lambda: host.check_for_app_updates(
            repo_slug=repo, current_version=version, app_key="converter", match_edition=False
        ),
    )
    from quill.ui.updates.shell import append_release_channel_item

    ids.append(append_release_channel_item(host, help_menu, "converter", updates_id))
    help_menu.AppendSeparator()
    add(help_menu, f"&About {title}\tAlt+F1", host._show_about)
    bar.Append(help_menu, "&Help")

    host._keep_menu_ids(*ids)
    show_auphonic_rows(host)
    return bar


def install_menu_bar(host: Any, wx: Any, *, title: str, version: str, repo: str) -> None:
    """Install one bar inside the app shell's wrapped menu generation."""
    previous_bar = host.frame.GetMenuBar()
    previous_rows = getattr(host, "_auphonic_rows", [])
    previous_shown = getattr(host, "_auphonic_shown", True)
    try:
        menu_bar = build_menu_bar(host, wx, title=title, version=version, repo=repo)
        host._windows.install(host.frame, menu_bar)
        host.frame.SetMenuBar(menu_bar)
    finally:
        # The shared generation owns the replaced bar, but not the rows
        # Remove detached from it. The old IDs are still reserved here.
        if host.frame.GetMenuBar() is not previous_bar:
            retire_auphonic_rows(previous_rows, shown=previous_shown)
        else:
            # Construction/attachment failed; keep the old generation
            # intact for shared rollback, and dispose of the failed one.
            attempted = getattr(host, "_auphonic_rows", [])
            if attempted is not previous_rows:
                retire_auphonic_rows(attempted, shown=getattr(host, "_auphonic_shown", True))
    host._windows.register(host.frame, title)


def retire_auphonic_rows(rows: list[tuple[Any, Any, int]], *, shown: bool) -> None:
    """Retire a generation's rows, deleting only MenuItems removed from its bar.

    Menu.Remove transfers ownership to the caller without deleting the C++
    item. The shared menu-generation wrapper destroys the old bar and its
    attached rows; hidden rows are our responsibility. Dispose of them now
    rather than waiting for Python reference cycles or a later collection.
    """
    retiring = tuple(rows)
    rows.clear()
    if not shown:
        for _menu, item, _position in retiring:
            item.Destroy()


def bind_auphonic_lifetime(host: Any, wx: Any) -> None:
    """The live bar's detached rows also belong to the life of its own frame."""
    own = host.frame.GetId()

    def destroyed(event: Any) -> None:
        event.Skip()
        if event.GetId() == own:
            retire_auphonic_rows(
                getattr(host, "_auphonic_rows", []),
                shown=getattr(host, "_auphonic_shown", True),
            )
            host._auphonic_bar = None

    host.frame.Bind(wx.EVT_WINDOW_DESTROY, destroyed)


def show_auphonic_rows(host: Any) -> None:
    """Take Auphonic's rows out of the Convert menu, or put them back where they were.

    QUILL Scan's beta rows, the same way (``scan_menu_table.show_beta_rows``):
    removed rather than rebuilt, so each row keeps its item, its ID and its
    binding. A row out of the menu is out of the Keyboard Shortcuts list and
    Find a Setting or Command too, because both are read from the menu bar.

    Its key needs one more step. wxMSW builds a menu bar's keys when the bar is
    attached to its window, and a row removed from a bar already attached kept
    answering its key (checked by pressing it, 2026-12-15). So when the bar is
    on a window, it is taken off and put back, which rebuilds its keys from
    the rows it now has; while the bar is being built there is nothing to do.
    """
    wanted = bool(host._settings.auphonic_beta)
    if wanted == host._auphonic_shown:
        return
    if wanted:
        for menu, item, position in host._auphonic_rows:
            menu.Insert(position, item)
    else:
        for menu, item, _position in reversed(host._auphonic_rows):
            menu.Remove(item)
    host._auphonic_shown = wanted
    frame = getattr(host, "frame", None)
    if frame is not None and frame.GetMenuBar() is host._auphonic_bar:
        frame.SetMenuBar(None)
        frame.SetMenuBar(host._auphonic_bar)


def queue_row_entries(host: Any) -> list[tuple[str, Any]]:
    """The queue's row menu: the Queue menu's verbs for one file, on their real keys.

    The keys are the ones the queue itself answers to (Delete rather than the
    menu bar's Ctrl+Delete), because the menu opens from the queue.
    """
    return [
        ("File &Properties...	Alt+Enter", host.show_properties),
        ("&Remove from Queue	Delete", lambda: host._on_remove(None)),
        ("Move &Up	Alt+Up", lambda: host.move_entry(-1)),
        ("Move &Down	Alt+Down", lambda: host.move_entry(1)),
    ]


def show_queue_menu(host: Any, wx: Any) -> None:
    """The Applications key, Shift+F10 or a right-click on the queue."""
    index = host._list.GetSelection()
    if not host._entries:
        host._announce("The queue is empty. Add Files or paste files to fill it.")
        return
    if index == wx.NOT_FOUND or not 0 <= index < len(host._entries):
        host._announce("Highlight a file in the queue first.")
        return
    menu = wx.Menu()
    ids = []
    for label, handler in queue_row_entries(host):
        item_id = wx.NewIdRef()
        ids.append(item_id)
        menu.Append(item_id, label)
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
    from quill.ui.menu_lifetime import destroy_menu, pin_menu

    pin_menu(menu, *ids)  # the popup's, not the frame's (#4468)
    try:
        host._list.PopupMenu(menu)
    finally:
        destroy_menu(menu)


def bind_queue(host: Any, wx: Any) -> None:
    """The queue's own keys (Delete, Alt+Up, Alt+Down) and its row menu.

    ``EVT_CONTEXT_MENU`` is what the Applications key, Shift+F10 and a
    right-click all raise, so one binding serves all three.
    """
    host._list.Bind(wx.EVT_KEY_DOWN, host._on_list_key)
    host._list.Bind(wx.EVT_CONTEXT_MENU, lambda _e: show_queue_menu(host, wx))


def shortcut_list(bar: Any, show_hide_key: str = "") -> str:
    """Every menu item and its key, grouped by menu, as plain text, and the
    show/hide key the listener chose, when there is one."""
    lines: list[str] = []
    for index in range(bar.GetMenuCount()):
        menu = bar.GetMenu(index)
        heading = bar.GetMenuLabelText(index)
        rows = []
        for item in menu.GetMenuItems():
            if item.IsSeparator() or item.GetSubMenu() is not None:
                continue
            label = item.GetItemLabelText().rstrip(".")
            accel = item.GetItemLabel().partition("\t")[2]
            rows.append(f"  {label}: {accel}" if accel else f"  {label}")
        if rows:
            lines.append(heading)
            lines += rows
            lines.append("")
    lines.append(
        "In the queue: Delete removes the highlighted row; Alt+Up and Alt+Down reorder it; "
        "the Applications key or Shift+F10 opens its row menu."
    )
    if show_hide_key:
        lines.append(f"Anywhere: {show_hide_key} shows or hides Quill Converter from the tray.")
    return "\n".join(lines).strip()
