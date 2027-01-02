"""Named layout commands. Imported files never execute commands or load library data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quill.core.podcasts import arrange_layouts
from quill.ui.podcasts.folder_prompt import name_prompt
from quill.ui.podcasts.place_shortcuts import _choose

MAX_IMPORT_BYTES = 512 * 1024


def _file(parent: Any, *, export: bool) -> Path | None:
    import wx

    from quill.ui.dialog_contract import show_modal_dialog

    title = "Export Layout" if export else "Import Layout"
    dialog = wx.FileDialog(
        parent,
        title,
        wildcard="Cast layout (*.json)|*.json",
        style=(wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if export
        else (wx.FD_OPEN | wx.FD_FILE_MUST_EXIST),
    )
    try:
        return Path(dialog.GetPath()) if show_modal_dialog(dialog, title) == wx.ID_OK else None
    finally:
        dialog.Destroy()


def run_layout(host: Any, command: str) -> None:
    library = host._podcast_library
    if command == "reset_layout":
        _reset_layout(host, library)
        return
    if command == "save_layout":
        name = name_prompt(host.frame, "Save Layout", message="Layout name:")
        if name is None:
            return
        if host._podcast_library is not library:
            raise ValueError("The library changed. Save the layout again.")
        from quill.core.podcasts import interface_profiles as profiles

        data = arrange_layouts.snapshot(library, host._cast_menu_mode())
        active = profiles.selected(library)
        if active:
            data["interface_visibility"] = {
                "hidden_areas": list(active.get("hidden_areas", [])),
                "full_context": bool(active.get("full_context", False)),
                "shortcuts": active.get("shortcuts", {}),
            }
        arrange_layouts.save(library, name, data)
        host._save_podcast_library()
        host._announce(f"{name} layout saved.")
        return
    if command == "import_layout":
        path = _file(host.frame, export=False)
        if path is None:
            return
        try:
            with path.open("rb") as stream:
                payload = stream.read(MAX_IMPORT_BYTES + 1)
            if len(payload) > MAX_IMPORT_BYTES:
                raise ValueError("This layout file is too large.")
            data = arrange_layouts.sanitize(json.loads(payload))
        except (OSError, UnicodeError, ValueError) as error:
            raise ValueError(f"Cannot import layout: {error}") from error
        name = name_prompt(host.frame, "Import Layout", path.stem, message="Name for this layout:")
        if name is None:
            return
        if host._podcast_library is not library:
            raise ValueError("The library changed. Import the layout again.")
        arrange_layouts.save(library, name, data)
        host._save_podcast_library()
        host._announce(f"{name} layout imported. Choose Switch Layout to use it.")
        return
    layouts = arrange_layouts.named(library)
    names = sorted(layouts, key=str.casefold)
    if not names:
        raise ValueError("No layouts saved yet. Choose Save Layout first.")
    title = "Switch Layout" if command == "switch_layout" else "Export Layout"
    selected = _choose(host.frame, title, "Choose a saved layout:", names)
    if selected is None:
        return
    name = names[selected]
    if host._podcast_library is not library:
        raise ValueError("The library changed. Choose the layout again.")
    if command == "export_layout":
        path = _file(host.frame, export=True)
        if path is None:
            return
        from quill.core.storage import write_json_atomic

        try:
            write_json_atomic(path, arrange_layouts.sanitize(layouts[name]))
        except OSError as error:
            raise ValueError(f"Cannot export layout: {error}") from error
        host._announce(f"{name} layout exported.")
        return
    mode = arrange_layouts.apply(library, layouts[name])
    visibility = layouts[name].get("interface_visibility")
    if isinstance(visibility, dict):
        from quill.core.podcasts import interface_profiles as profiles

        state = profiles.read(library, mode)
        state["profiles"][state["active"]].update(visibility)
        profiles.save(library, state)
    from quill.ui.podcasts.interface_profiles import install_shortcuts, refresh_buttons

    install_shortcuts(host)
    _refresh(host, mode)

    refresh_buttons(host)
    host._announce(f"{name} layout.")


def _refresh(host: Any, mode: str) -> None:
    host._podcast_history.menu_mode = mode
    host._save_podcast_history()
    host._save_podcast_library(refresh_now=True)
    visible = host._visible_places()
    if not any(row.id == host._current_place for row in visible) and visible:
        host.show_place(visible[0].id, focus=False)
    host._rebuild_places()
    host._build_menu_bar()


def _reset_layout(host: Any, library: Any) -> None:
    import wx

    from quill.ui.dialog_contract import show_message_box

    mode = host._cast_menu_mode()
    changes = arrange_layouts.changes(library, mode)
    if not changes:
        host._announce("No active arrangement customizations.")
        return
    choices = [*changes, ("all", "Reset all active arrangement customizations")]
    index = _choose(
        host.frame,
        "What Have I Changed?",
        "Choose a customization to reset, or Escape to keep everything:",
        [text for _key, text in choices],
    )
    if index is None:
        return
    key, label = choices[index]
    explanation = (
        "Other saved layouts, followed podcasts, episode progress and downloads stay unchanged."
        if key.startswith('detail:["layout"')
        else "Saved layouts, followed podcasts, episode progress and downloads stay unchanged."
    )
    confirm = show_message_box(
        f"Reset {label}? {explanation}",
        "Reset Arrangement",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
        announce=host._announce,
    )
    if confirm != wx.YES:
        return
    if host._podcast_library is not library or changes != arrange_layouts.changes(
        library, host._cast_menu_mode()
    ):
        raise ValueError("The arrangement changed. Review the customizations again.")
    _refresh(host, arrange_layouts.reset(library, mode, key))
    host._announce("Arrangement reset.")
