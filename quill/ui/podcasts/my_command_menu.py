"""Curate registry commands, and pin chosen commands in row context menus."""

from __future__ import annotations

from typing import Any

from quill.core.arrange import arrange
from quill.core.podcasts import my_commands as model
from quill.ui.podcasts.feature_rows import area_on, command_on
from quill.ui.podcasts.place_shortcuts import _choose

TITLE = "My Commands"


def _label(host: Any, command: Any) -> str:
    binding = host._binding_for(command.id) if hasattr(host, "_binding_for") else command.keybinding
    # Display, not install, an accelerator already owned by the original command.
    return command.title.replace("&", "&&") + (f" ({binding})" if binding else "")


def _run(host: Any, command_id: str) -> None:
    # Every availability and dispatch gate remains active, even for pinned commands.
    if host.commands.get(command_id) is None:
        host._announce("That command is no longer available.")
        return
    reason = host.commands.unavailable_reason(command_id)
    if reason:
        host._announce(reason)
        return
    host.commands.run(command_id)


def append_menu(host: Any, parent: Any) -> None:
    import wx

    if not hasattr(host, "commands") or not hasattr(host, "_podcast_library"):
        return
    submenu = wx.Menu()
    for command in model.visible_commands(
        host.commands, host.features, model.selected(host._podcast_library)
    ):
        if not command_on(host, command.id):
            continue  # kept in the list, absent while its feature is off
        item_id = wx.NewIdRef()
        submenu.Append(item_id, _label(host, command))
        host.frame.Bind(wx.EVT_MENU, lambda _e, key=command.id: _run(host, key), id=item_id)
        host._keep_menu_ids(item_id)
    if not area_on(host, "customizing"):  # the chosen commands stay; choosing goes
        if submenu.GetMenuItemCount():
            parent.AppendSubMenu(submenu, "My Co&mmands")
        else:
            submenu.Destroy()
        return
    if submenu.GetMenuItemCount():
        submenu.AppendSeparator()
    edit_id = wx.NewIdRef()
    submenu.Append(edit_id, "&Edit My Commands...")
    host.frame.Bind(wx.EVT_MENU, lambda _e: edit(host), id=edit_id)
    host._keep_menu_ids(edit_id)
    parent.AppendSubMenu(submenu, "My Co&mmands")


def context_key(host: Any, area: str) -> str:
    if area == "places":
        return "places"
    selected = (
        host._selected_tree_data()
        if area == "tree"
        else host._list_selected_data()
        if area == "list"
        else None
    )
    return f"{area}:{selected[0]}" if selected else ""


def append_pins(host: Any, menu: Any, area: str) -> None:
    if not area or not hasattr(host, "commands") or not hasattr(host, "_podcast_library"):
        return
    import wx

    context = context_key(host, area)
    commands = [
        command
        for command in model.visible_commands(
            host.commands, host.features, model.pins(host._podcast_library, context)
        )
        if command_on(host, command.id)
    ]
    for index, command in enumerate(commands):
        item = menu.Insert(index, wx.ID_ANY, _label(host, command))
        menu.Bind(wx.EVT_MENU, lambda _e, key=command.id: _run(host, key), item)
    if commands:
        menu.InsertSeparator(len(commands))


def _pick(host: Any, available: list[Any], title: str) -> str | None:
    if not available:
        host._announce("No more available commands.")
        return None
    index = _choose(
        host.frame,
        title,
        "Choose a command from the Command Palette:",
        [_label(host, cmd) for cmd in available],
    )
    return available[index].id if index is not None else None


def pin_command(host: Any, area: str, *, clear: bool = False) -> None:
    context = context_key(host, area)
    if not context:
        raise ValueError("Choose a row first.")
    library = host._podcast_library
    if clear:
        model.clear(library, context)
        host._save_podcast_library()
        host._announce("Context command pins cleared.")
        return
    key = _pick(host, list(host.commands.list(host.features)), "Pin Context Command")
    if key is None:
        return
    if host._podcast_library is not library or context_key(host, area) != context:
        raise ValueError("The row context changed. Choose a command again.")
    model.pin(library, context, key)
    host._save_podcast_library()
    host._announce("Command pinned to the top of this row menu.")


def edit(host: Any) -> None:
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

    library = host._podcast_library
    initial = model.selected(library)
    rows = list(initial)
    previous_focus = wx.Window.FindFocus()
    dialog = wx.Dialog(host.frame, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    try:
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(dialog, label="My &commands, in menu order:"), 0, wx.ALL, 8)
        selected = wx.ListBox(dialog, choices=[], size=dialog.FromDIP((440, 250)))
        selected.SetName("My commands, in menu order")
        selected.SetHelpText(
            "Use the arrow keys to select a command. Move Up or Down rearranges the menu."
        )
        root.Add(selected, 1, wx.EXPAND | wx.ALL, 8)

        def refresh(index: int = 0) -> None:
            selected.Set([
                _label(host, cmd) if (cmd := host.commands.get(key)) else f"Unavailable: {key}"
                for key in rows
            ])
            if rows:
                selected.SetSelection(max(0, min(index, len(rows) - 1)))

        def add(_event: Any) -> None:
            choices = [cmd for cmd in host.commands.list(host.features) if cmd.id not in rows]
            key = _pick(host, choices, "Add My Command")
            if key:
                rows.append(key)
                refresh(len(rows) - 1)
            selected.SetFocus()

        def remove(_event: Any) -> None:
            index = selected.GetSelection()
            if 0 <= index < len(rows):
                rows.pop(index)
                refresh(index)
            selected.SetFocus()

        def move(delta: int) -> None:
            index = selected.GetSelection()
            target = index + delta
            if 0 <= index < len(rows) and 0 <= target < len(rows):
                rows[:] = arrange(rows, rows[index], target + 1).order
                refresh(target)
                host._announce(f"{target + 1} of {len(rows)}.")
            selected.SetFocus()

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        add_btn = wx.Button(dialog, label="&Add...")
        add_btn.SetHelpText("Choose a new command from the Command Palette.")
        remove_btn = wx.Button(dialog, label="&Remove")
        remove_btn.SetHelpText("Remove the selected command from your menu, not from the app.")
        up_btn = wx.Button(dialog, label="Move &Up")
        up_btn.SetHelpText("Move the selected command one position earlier in your menu.")
        down_btn = wx.Button(dialog, label="Move &Down")
        down_btn.SetHelpText("Move the selected command one position later in your menu.")
        for button, handler in (
            (add_btn, add),
            (remove_btn, remove),
            (up_btn, lambda _e: move(-1)),
            (down_btn, lambda _e: move(1)),
        ):
            buttons.Add(button, 0, wx.ALL, 4)
            button.Bind(wx.EVT_BUTTON, handler)
        root.Add(buttons, 0, wx.ALL, 4)
        root.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        dialog.SetSizerAndFit(root)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        refresh()
        selected.SetFocus()
        if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
            return
        if host._podcast_library is not library or model.selected(library) != initial:
            raise ValueError("My Commands changed. Open it again.")
        if tuple(rows) != initial:
            model.save(library, rows)
            host._save_podcast_library()
            host._build_menu_bar()
            host._announce("My Commands saved.")
    finally:
        dialog.Destroy()
        if previous_focus is not None:
            previous_focus.SetFocus()
