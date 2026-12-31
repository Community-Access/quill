"""Windows Integration preference page; no portable or default-app writes."""

from __future__ import annotations

import sys
from typing import Any

from quill.platform.windows import player_explorer as registration

FOLDER_KEY = "explorer_folder_mode"
FOLDER_MODES = ("ask", "audio", "playlist")


def folder_mode() -> str:
    from quill.apps.player_transport import deck_pref

    value = deck_pref(FOLDER_KEY)
    return value if value in FOLDER_MODES else "ask"


def build(host: Any, page: Any, sizer: Any) -> Any:
    import wx

    registry = None if getattr(host, "_safe_mode", False) else registration.installed_registry()
    batch = registry is not None and registry.batch_enabled
    selection_hint = (
        "Explorer actions accept one bounded selection of files or folders. "
        if batch
        else "Explorer actions apply to one selected file or folder. "
    )
    intro = wx.StaticText(
        page,
        label=(
            selection_hint + "On Windows 11, use Show more options. "
            "The default media player is independent."
        ),
    )
    intro.Wrap(450)
    sizer.Add(intro, 0, wx.EXPAND | wx.ALL, 6)
    if registry is None:
        sizer.Add(
            wx.StaticText(
                page,
                label=(
                    "Installed Player Explorer commands were not found. "
                    "The portable app does not register them."
                ),
            ),
            0,
            wx.ALL,
            6,
        )
        return None
    try:
        checked = registration.current(registry)
    except OSError:
        sizer.Add(wx.StaticText(page, label="Could not read Explorer commands."), 0, wx.ALL, 6)
        return None
    listing = None
    controls = []
    if wx.Platform == "__WXMSW__" and tuple(wx.VERSION)[:3] >= (4, 4, 0):
        listing = wx.ListCtrl(page, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        listing.SetName("Explorer actions")
        listing.SetHelpText("Arrow through Explorer actions. Space checks or clears an action.")
        if not listing.EnableCheckBoxes(True):
            listing.Destroy()
            listing = None
    if listing is not None:
        from quill.ui.dpi import dip

        listing.InsertColumn(0, "Explorer action", width=dip(page, 420))
        for i, (action, label) in enumerate(registration.LABELS):
            listing.InsertItem(i, label)
            listing.CheckItem(i, action in checked)
        sizer.Add(listing, 1, wx.EXPAND | wx.ALL, 6)
    else:
        for action, label in registration.LABELS:
            control = wx.CheckBox(page, label=label)
            control.SetHelpText(f"Show {label} in the Explorer context menu.")
            control.SetValue(action in checked)
            controls.append(control)
            sizer.Add(control, 0, wx.ALL, 6)

    def set_checks(wanted: set[str] | frozenset[str]) -> None:
        for i, (action, _) in enumerate(registration.LABELS):
            if listing is not None:
                listing.CheckItem(i, action in wanted)
            else:
                controls[i].SetValue(action in wanted)

    sizer.Add(wx.StaticText(page, label="Mixed folder audio and playlists:"), 0, wx.ALL, 6)
    choice = wx.Choice(
        page,
        choices=["Ask each time", "Prefer folder audio", "Prefer one playlist"],
        name="Default mixed folder action",
    )
    choice.SetHelpText(
        "Choose how mixed folders are handled. Ambiguous playlists are always reviewed."
    )
    choice.SetSelection(FOLDER_MODES.index(folder_mode()))
    sizer.Add(choice, 0, wx.EXPAND | wx.ALL, 6)
    reset = wx.Button(page, label="&Reset Explorer defaults")
    reset.SetHelpText("Restore Play, Play Next and Add to Queue, and ask about mixed folders.")

    def reset_all(_event: Any) -> None:
        set_checks(registration.DEFAULTS)
        choice.SetSelection(0)

    reset.Bind(wx.EVT_BUTTON, reset_all)
    sizer.Add(reset, 0, wx.ALL, 6)
    clear = wx.Button(page, label="&Disable all Explorer actions")
    clear.SetHelpText(
        "Hide all Player Explorer context actions without changing your default media player."
    )
    clear.Bind(wx.EVT_BUTTON, lambda _event: set_checks(set()))
    sizer.Add(clear, 0, wx.ALL, 6)

    def save() -> None:
        from quill.apps.player_transport import save_deck_pref
        from quill.platform.windows.editor_registration import notify_association_change

        wanted = {
            action
            for i, (action, _) in enumerate(registration.LABELS)
            if (listing.IsItemChecked(i) if listing is not None else controls[i].GetValue())
        }
        reg = registration.installed_registry()
        if reg is None:
            host._announce("Explorer registration changed; no Explorer preferences were saved.")
            return
        try:
            registration.update(reg, wanted)
        except OSError:
            host._announce(
                "Explorer settings could not be saved. Check registration before retrying."
            )
            return
        save_deck_pref(FOLDER_KEY, FOLDER_MODES[choice.GetSelection()])
        notify_association_change()
        host._announce(f"{len(wanted)} Explorer actions enabled.")

    return save


def register_preferences() -> None:
    if sys.platform != "win32":
        return
    from quill.apps.player_preference_pages import PlayerCategory, add_category

    add_category(
        PlayerCategory(
            "Windows Integration",
            "Choose the Explorer commands you want.",
            build,
            keys=("player.windows_default",),
        )
    )
