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

from quill.ui.whats_new import open_whats_new

#: Which document each Help item opens, by file stem -> window title.
DOC_TITLES: dict[str, str] = {
    "userguide": "Quill Converter User Guide",
    "release-notes-1.0": "Quill Converter Release Notes",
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

    *version* is the app's version; with the app's build it is ``1.0.0+1``, and
    the installer's marker, when there is one, says which is installed.
    """
    from quill.apps.converter import _BUILD
    from quill.core.app_version import installed_version

    version = installed_version(version, build=_BUILD)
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
    add(file_menu, "Convert from &URL...\tCtrl+U", host.convert_from_url)
    from quill.apps import converter_local_documents

    add(
        file_menu,
        "Convert documents &Locally...\tAlt+Shift+F5",
        lambda: converter_local_documents.open_dialog(host),
    )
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

    edit_menu = wx.Menu()
    add(edit_menu, "&Paste Files\tCtrl+V", host.paste_files)
    bar.Append(edit_menu, "&Edit")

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

    queue_menu = wx.Menu()
    add(queue_menu, "File &Properties...\tAlt+Enter", host.show_properties)
    add(queue_menu, "Chapter &Workbench...\tCtrl+H", host.open_chapter_workbench)
    add(queue_menu, "Edit &Tags...\tCtrl+T", host.edit_tags)
    add(queue_menu, "&Remove from Queue\tCtrl+Delete", lambda: host._on_remove(None))
    add(queue_menu, "&Clear Queue\tCtrl+Shift+Delete", host.clear_queue)
    add(queue_menu, "Move &Up\tAlt+Up", lambda: host.move_entry(-1))
    add(queue_menu, "Move &Down\tAlt+Down", lambda: host.move_entry(1))
    bar.Append(queue_menu, "&Queue")

    convert_menu = wx.Menu()
    host._convert_item = add(convert_menu, "&Convert Now\tCtrl+Enter", host.convert_or_stop)
    add(convert_menu, "Pre&view with Your Settings\tCtrl+P", lambda: host.preview(original=False))
    add(convert_menu, "Preview &Original\tCtrl+Shift+P", lambda: host.preview(original=True))
    convert_menu.AppendSeparator()
    add(convert_menu, "Custom &Effects...\tCtrl+E", lambda: host._on_custom_effects(None))
    from quill.apps import converter_presets

    add(
        convert_menu,
        "Save Conversion &Preset...\tCtrl+Alt+Shift+P",
        lambda: converter_presets.save(host),
    )
    add(
        convert_menu,
        "&Load Conversion Preset...\tCtrl+Alt+Shift+L",
        lambda: converter_presets.load(host),
    )
    add(
        convert_menu,
        "&Delete Conversion Preset...\tCtrl+Alt+Shift+D",
        lambda: converter_presets.delete(host),
    )
    add(convert_menu, "&Join into One File...\tCtrl+J", host.join_into_one)
    add(convert_menu, "&Split by Chapters\tCtrl+Shift+S", host.split_by_chapters)
    from quill.apps import converter_image

    add(
        convert_menu,
        "Convert an &image...\tCtrl+Alt+Shift+I",
        lambda: converter_image.open_dialog(host),
    )
    from quill.apps import converter_picture_video

    add(
        convert_menu,
        "&Make a video from a picture and sound...\tCtrl+Alt+Shift+Y",
        lambda: converter_picture_video.open_dialog(host),
    )
    convert_menu.AppendSeparator()
    add(convert_menu, "Conversion &Report...\tCtrl+R", host.show_report)
    open_item = wx.NewIdRef()
    convert_menu.AppendCheckItem(open_item, "Open Output Folder &When Done\tCtrl+Shift+W")
    convert_menu.Check(open_item, host._settings.open_folder_when_done)
    from quill.apps.converter_preferences import set_open_when_done

    host.frame.Bind(wx.EVT_MENU, lambda e: set_open_when_done(host, e.IsChecked()), id=open_item)
    ids.append(open_item)
    host._open_when_done_item = open_item
    bar.Append(convert_menu, "&Convert")

    auphonic_menu = wx.Menu()
    add(auphonic_menu, "Process with &Auphonic...\tCtrl+Shift+A", host.process_with_auphonic)
    add(auphonic_menu, "Auphonic Wor&k Waiting...\tCtrl+Alt+A", host.show_auphonic_work)
    add(auphonic_menu, "Auphonic Production &History...\tCtrl+Alt+H", host.show_auphonic_history)
    add(auphonic_menu, "Auphonic Accou&nt...\tCtrl+Alt+Shift+A", host.show_auphonic_account)
    bar.Append(auphonic_menu, "&Auphonic")

    # Ask, Which AI, Choose Your AI, Will This Play on My Device? and the
    # accounts (codex.md Phase 3). A&I, not &AI: Alt+A is the Add Files button.
    host._append_app_ai_menu(bar, "A&I")

    host._windows.install(host.frame, bar)

    help_menu = wx.Menu()
    add(help_menu, "&Help for This Window\tF1", host.show_context_help)
    from quill.ui.menu_palette import append_palette_row

    ids.append(append_palette_row(host, help_menu))  # qc.md X-01
    add(help_menu, "&User Guide\tCtrl+F1", lambda: open_doc(host, "userguide"))
    add(help_menu, "&Release Notes\tShift+F1", lambda: open_doc(host, "release-notes-1.0"))
    # What every QuillVille app calls its changelog door (quill.ui.whats_new);
    # it was "Changelog" here, on the same key, until 2026-10-25.
    add(
        help_menu,
        "&What's New\tCtrl+Shift+F1",
        lambda: open_whats_new("converter", title, host._announce),
    )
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

    append_get_help_item(host, help_menu, wx, source_app=title, app_version=version)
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
    return bar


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
        "In the queue: Delete removes the highlighted row; Alt+Up and Alt+Down reorder it."
    )
    if show_hide_key:
        lines.append(f"Anywhere: {show_hide_key} shows or hides Quill Converter from the tray.")
    return "\n".join(lines).strip()
