"""Resolve per-app accelerator defaults without overwriting custom bindings."""

from __future__ import annotations

from collections.abc import Mapping


def calculate_app_keymap_overrides(
    app_id: str,
    keymap: Mapping[str, str],
    *,
    app_keymaps: Mapping[str, Mapping[str, str]],
    default_keymap: Mapping[str, str],
) -> dict[str, str]:
    """Apply app defaults when a key is absent or still equals the shipped default.

    This leaves a listener's real customisation untouched. It also replaces
    editor-only chords with the menu accelerators the owning app can use.

    Absent and empty are different answers (#3031): a command missing from
    *keymap* inherits the app default, but ``""`` is a binding the listener
    cleared on purpose -- often to free a chord a screen reader or the system
    needs -- and it stays cleared. The one exception is an empty shipped
    default, which is indistinguishable from "never touched".
    """
    return {
        command_id: binding
        for command_id, binding in app_keymaps.get(app_id, {}).items()
        if command_id not in keymap or keymap[command_id] == default_keymap.get(command_id)
    }
