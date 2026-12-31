"""Optional profile-scoped behavior for the existing shared keyboard editor."""

from __future__ import annotations

from typing import Any


def entries(host: Any, quick_nav: tuple[tuple[str, str], ...]) -> list[tuple[str, str]]:
    withheld = getattr(host, "_command_withheld", lambda _command_id: False)
    return [
        (command.title, command.id)
        for command in host.commands.list()
        if not command.id.startswith("tools.keymap_editor") and not withheld(command.id)
    ] + list(quick_nav)


def listed(host: Any) -> tuple[list[tuple[str, str]], bool]:
    result = getattr(host, "_keymap_listed_entries", host._keymap_editor_entries)()
    getter = getattr(host, "_profile_keymap_entries", None)
    scope = getter() if callable(getter) else None
    return (
        [(title, command) for title, command in result if command in scope]
        if scope is not None
        else result,
        scope is not None,
    )


def hide_shared_controls(scoped: bool, *buttons: Any) -> None:
    if scoped:
        for button in buttons:
            button.Hide()


def allowed(host: Any, command: str, binding: str, conflicts: list[str]) -> bool:
    guard = getattr(host, "_profile_binding_allowed", None)
    return not callable(guard) or bool(guard(command, binding, conflicts))


def persist(host: Any, save: Any) -> None:
    profile_save = getattr(host, "_profile_save_keymap", None)
    if not callable(profile_save) or not profile_save():
        save(host.keymap, app_id=getattr(host, "_app_keymap_id", None))
        host._mark_keyboard_pack_custom()
