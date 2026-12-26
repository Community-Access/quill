"""Explicit local Terminal intents through existing task/hosted window methods."""

from __future__ import annotations

from typing import Any

from quill.core.ai.agent_terminal_commands import SlashCommand, SlashIntent

_ROUTES = {
    SlashCommand.STOP: ("stop",),
    SlashCommand.CHANGES: ("go_to_changes",),
    SlashCommand.EXPORT: ("_export", "open_transcript"),
    SlashCommand.ASIDE: ("ask_aside", "_ask_aside"),
    SlashCommand.COPY: ("_copy_last",),
    SlashCommand.STEER: ("steer",),
}


def _handler(window: Any, command: SlashCommand) -> Any:
    for name in _ROUTES.get(command, ()):
        route = getattr(window, name, None)
        if callable(route):
            return route
    return None


def available_commands(window: Any) -> set[SlashCommand]:
    return {SlashCommand.HELP, SlashCommand.LOOK, SlashCommand.STATUS} | {
        command for command in _ROUTES if _handler(window, command) is not None
    }


def dispatch_command(host: Any, composer: Any, intent: SlashIntent) -> None:
    """Never call a provider or shell directly; local failure keeps the draft."""
    if intent.error:
        host._announce(intent.error)
        return
    command = intent.command
    window = host.window
    if command not in available_commands(window):
        host._announce(f"/{command.value} is not available in this window. Nothing sent.")
        return
    if command == SlashCommand.LOOK:
        if intent.arguments.strip():
            host._announce("Use /look without arguments to open the look chooser.")
            return
        composer.ChangeValue("")
        host.choose()
        return
    if command == SlashCommand.HELP:
        host._announce(
            "Available local commands: "
            + ", ".join(
                "/" + item.value
                for item in sorted(available_commands(window), key=lambda c: c.value)
            )
            + ". No command runs a shell."
        )
        composer.ChangeValue("")
        return
    if command == SlashCommand.STATUS:
        status = getattr(window, "turn_status", None)
        host._announce(status() if callable(status) else str(host.model.session.state))
        composer.ChangeValue("")
        return
    route = _handler(window, command)
    if command == SlashCommand.STEER:
        if not getattr(window, "_running", False) or window._turn_is_stopping():
            host._announce("No running turn can take steering now; the instruction stays here.")
            return
        original = composer.GetValue()
        selection = composer.GetSelection()
        composer.ChangeValue(intent.arguments)
        route()
        if composer.GetValue():
            composer.ChangeValue(original)
            composer.SetSelection(*selection)
    elif route is not None:
        composer.ChangeValue("")
        route()
