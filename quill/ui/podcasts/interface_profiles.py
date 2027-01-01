"""Accessible profile selector and editor, using Cast's existing layout operations."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from quill.core.podcasts import cast_features
from quill.core.podcasts import interface_profiles as profiles
from quill.core.podcasts.inbox_everything import SWITCHED_ON, turn_on_for_simple
from quill.ui.podcasts.arrange_layout_dialog import _refresh
from quill.ui.podcasts.folder_prompt import name_prompt
from quill.ui.podcasts.place_shortcuts import _choose


def _select(host: Any, state: dict[str, Any], *, first: bool = False) -> str | None:
    # The full short description is part of the selectable native list row,
    # so arrowing between choices immediately reads what each actually offers.
    keys = list(state["profiles"])
    first_key = profiles.LEGACY if first else state["active"]
    if first_key in keys:
        keys.remove(first_key)
        keys.insert(0, first_key)
    names = [
        ("Current: " if key == state["active"] else "")
        + state["profiles"][key]["name"]
        + " — "
        + state["profiles"][key]["description"]
        for key in keys
    ]
    pick = _choose(
        host.frame,
        "Interface Profiles",
        "Choose how much of Cast you see. You can customize and switch anytime. "
        "Your listening, downloads, and settings stay intact.",
        names,
    )
    return keys[pick] if pick is not None else None


def _apply(host: Any, state: dict[str, Any], key: str) -> None:
    previous = getattr(host, "_current_place", "")
    if not profile_shortcuts_active(host) and hasattr(host, "keymap"):
        host._profile_base_keymap = dict(host.keymap)
    inbox_opened = key == "simple" and turn_on_for_simple(host._podcast_library)
    mode = profiles.switch(host._podcast_library, state, key)
    install_shortcuts(host)
    _refresh(host, mode)
    current = getattr(host, "_current_place", previous)
    if previous and previous != current:
        content = getattr(host, "_content", None)
        if content is not None:
            content.focus()
        if current:
            host._announce(
                f"Your previous place is hidden in this profile. {host._place_label(current)}."
            )
    refresh_buttons(host)
    host._announce(
        f"{state['profiles'][key]['name']} interface profile. "
        "Change it anytime under View, Interface Profiles."
        + (f" {SWITCHED_ON}" if inbox_opened else "")
    )


def offer_once(host: Any) -> None:
    if not hasattr(host, "_podcast_library") or getattr(host, "_safe_mode", False):
        return
    library = host._podcast_library
    if install_shortcuts(host):
        host._build_menu_bar()
    if not host.frame.IsShown():
        return
    state = profiles.read(library, host._cast_menu_mode())
    if state["offered"]:
        return
    history = host._podcast_history
    current_layout = state["profiles"][profiles.LEGACY]["layout"]
    existing = bool(
        library.shows
        or getattr(getattr(history, "onboarding", None), "completed_first_run", False)
        or current_layout.get("menus") == "advanced"
        or any(
            current_layout.get(key)
            for key in (
                "places",
                "names",
                "lists",
                "views",
                "hidden_rows",
                "show_hidden",
                "launch",
                "my_commands",
                "context_commands",
            )
        )
        or library.extra_settings.get("cast_named_layouts")
    )
    if not existing:
        state["active"] = "simple"  # default choice when a new listener dismisses the offer
    key = _select(host, state, first=existing)
    if host._podcast_library is not library:
        return
    if existing and key in (None, profiles.LEGACY):
        state["offered"] = True
        profiles.save(library, state)
        host._save_podcast_library()
        host._announce("Your current interface is unchanged. Switch profiles anytime under View.")
        return
    _apply(host, state, key or "simple")


def open_profiles(host: Any) -> None:
    library = host._podcast_library
    state = profiles.read(library, host._cast_menu_mode())
    key = _select(host, state)
    if key is not None and host._podcast_library is library:
        _apply(host, state, key)


def edit_profiles(host: Any) -> None:
    library = host._podcast_library
    state = profiles.read(library, host._cast_menu_mode())
    key = _select(host, state)
    if key is None:
        return
    choices = [
        "Switch to this profile",
        "Customize visible features",
        "Duplicate as a new profile",
        "Copy settings from another profile",
        "Reset this level",
        "Rename custom profile",
        "Remove custom profile",
    ]
    action = _choose(
        host.frame,
        "Customize Interface Profile",
        f"Choose how to customize {state['profiles'][key]['name']}:",
        choices,
    )
    if action is None or host._podcast_library is not library:
        return
    try:
        if action == 0:
            _apply(host, state, key)
            return
        if action == 1:
            if not _edit_visible(host, state["profiles"][key]):
                return
        elif action == 2:
            name = name_prompt(host.frame, "Name New Interface Profile", message="Profile name:")
            if not name:
                return
            key = profiles.duplicate(state, key, name)
        elif action == 3:
            source = _select(host, state)
            if source is None or source == key:
                return
            entry = deepcopy(state["profiles"][source])
            entry.update(
                name=state["profiles"][key]["name"],
                description=state["profiles"][key]["description"],
            )
            state["profiles"][key] = entry
        elif action == 4:
            import wx

            from quill.ui.dialog_contract import show_message_box

            if (
                show_message_box(
                    "Reset this level to its original layout? "
                    "Other profiles and listening data stay.",
                    "Reset Interface Level",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                    host.frame,
                )
                != wx.YES
            ):
                return
            profiles.reset(state, key)
        elif action == 5:
            name = name_prompt(
                host.frame,
                "Rename Interface Profile",
                state["profiles"][key]["name"],
                message="New profile name:",
            )
            if not name:
                return
            profiles.rename(state, key, name)
        elif action == 6:
            import wx

            from quill.ui.dialog_contract import show_message_box

            if key in (*profiles.BUILTINS, profiles.LEGACY):
                raise ValueError("Built-in levels and your original experience cannot be removed.")
            if (
                show_message_box(
                    "Remove this custom profile? "
                    "No podcasts, downloads or other profiles are removed.",
                    "Remove Interface Profile",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                    host.frame,
                )
                != wx.YES
            ):
                return
            del state["profiles"][key]
            if state["active"] == key:
                key = profiles.LEGACY
            else:
                profiles.save(library, state)
                host._save_podcast_library()
                host._announce("Custom profile removed.")
                return
    except ValueError as exc:
        host._announce(str(exc))
        return
    if host._podcast_library is library:
        _apply(host, state, key)


def _edit_visible(host: Any, entry: dict[str, Any]) -> bool:
    from quill.core.app_features import AppArea, AppFeatureSettings
    from quill.ui.app_features_dialog import AppFeaturesDialog

    areas = [
        AppArea(
            area.id,
            area.label,
            "Show its menus and controls where applicable. "
            "Does not change operational or privacy settings.",
        )
        for area in cast_features.AREAS
        if area.id in profiles.VISIBLE_AREAS
    ]
    areas.extend((
        AppArea("favorite_button", "Favorites button", "Show the main Favorites button."),
        AppArea("unfollow_button", "Unfollow button", "Show the main Unfollow button."),
        AppArea("chapter_buttons", "Chapter buttons", "Show the main chapter controls."),
        AppArea(
            "collections",
            "Collections",
            "Show publisher collections in the Podcasts menu and tree.",
        ),
        AppArea(
            "advanced_tools",
            "Advanced technical tools",
            "Show media diagnostics and technical items.",
        ),
        AppArea(
            "transcripts_detail",
            "Transcript processing details",
            "Show speaker and timestamp choices; transcribing remains available.",
        ),
        AppArea(
            profiles.STANDARD_ROWS,
            "Standard menu items",
            "Show the items that start in Standard, such as Arrange and Clips. "
            "A feature checked above shows all of its own items either way.",
        ),
        AppArea(
            profiles.ADVANCED_ROWS,
            "Advanced menu items",
            "Show the items that start in Advanced, such as Feed Tools and Timestamps.",
        ),
    ))
    areas.append(
        AppArea(
            "full_context",
            "Full context menus",
            "Show every action directly rather than under More Actions.",
        )
    )
    settings = AppFeatureSettings("cast-profile", set(entry["hidden_areas"]))
    if not entry["full_context"]:
        settings.disabled.add("full_context")
    dialog = AppFeaturesDialog(
        host.frame,
        app_title="Cast interface profile visibility",
        areas=areas,
        settings=settings,
        announce_cb=host._announce,
    )
    if not dialog.show():
        return False
    entry["full_context"] = "full_context" not in settings.disabled
    entry["hidden_areas"] = sorted(
        (set(entry["hidden_areas"]) - profiles.ALL_VISIBLE)
        | (settings.disabled & profiles.ALL_VISIBLE)
    )
    return True


def refresh_buttons(host: Any) -> None:
    """Only the main window buttons change; transport and chapters keep their state."""
    panel = getattr(host, "_main_panel", None)
    if panel is None:
        return
    import wx

    from quill.ui.podcasts.main_chapter_controls import refresh_main_chapter_controls

    for attr, area in (
        ("_favorite_toggle_btn", "favorite_button"),
        ("_unfollow_btn", "unfollow_button"),
    ):
        button = getattr(host, attr, None)
        if button is not None:
            visible = profiles.area_visible(host._podcast_library, area)
            if not visible and wx.Window.FindFocus() is button:
                host._play_pause_btn.SetFocus()
            button.Show(visible)
    refresh_main_chapter_controls(host)
    # Initial controls live on an unrealized panel; laying it out at its
    # placeholder size can collapse the report list before the frame opens.
    # wx lays the panel out at the real size on the first show/size event.
    if panel.IsShownOnScreen():
        panel.Layout()


def profile_shortcuts_active(host: Any) -> bool:
    if getattr(host, "_safe_mode", False):
        return False
    raw = getattr(getattr(host, "_podcast_library", None), "extra_settings", {}).get(
        profiles.KEY, {}
    )
    return bool(isinstance(raw, dict) and raw.get("active") not in (None, profiles.LEGACY))


def install_shortcuts(host: Any) -> bool:
    """Restore the shared baseline before applying an isolated local overlay."""
    from quill.core.podcasts.profile_shortcuts import apply

    if not hasattr(host, "keymap") or getattr(host, "_safe_mode", False):
        return False
    base = getattr(host, "_profile_base_keymap", None)
    if base is None:
        base = host._profile_base_keymap = dict(host.keymap)
    if not profile_shortcuts_active(host):
        wanted = dict(base)
    else:
        selected = profiles.selected(host._podcast_library)
        wanted = apply(base, selected.get("shortcuts"))
    if wanted == host.keymap:
        return False
    host.keymap = wanted
    return True


def save_shortcuts(host: Any) -> bool:
    from quill.core.podcasts.profile_shortcuts import capture

    if not profile_shortcuts_active(host):
        return False
    library = host._podcast_library
    state = profiles.read(library, host._cast_menu_mode())
    entry = state["profiles"][state["active"]]
    entry["shortcuts"] = capture(host._profile_base_keymap, host.keymap)
    profiles.save(library, state)
    host._save_podcast_library()
    return True
