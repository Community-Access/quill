"""Update transport labels only when facts change, never on every timer tick."""

from __future__ import annotations

from typing import Any

from quill.core.radio import transport_commands as tc


def update_button(button: Any, *, label: str, name: str, enabled: bool, help_text: str) -> None:
    """Avoid re-announcing name, availability, or help under a stationary cursor."""
    if button.GetLabel() != label:
        button.SetLabel(label)
    if button.GetName() != name:
        button.SetName(name)
    if button.IsEnabled() != enabled:
        button.Enable(enabled)
    if button.GetHelpText() != help_text:
        button.SetHelpText(help_text)


def update_mute(button: Any, host: Any, help_text: str) -> None:
    """The same short action as the status bar and Cast's Now Playing."""
    from quill.ui.radio import transport_keys

    controller = transport_keys._controller_of(host)
    _, muted = transport_keys._volume_of(controller)
    label = "Un&mute" if muted else "&Mute"
    command = tc.command(tc.MUTE)
    key = command.key if command is not None else ""
    name = f"{label.replace('&', '')} ({key})" if key else label.replace("&", "")
    update_button(button, label=label, name=name, enabled=True, help_text=help_text)


def can_favorite(station: Any) -> bool:
    from quill.core.radio.public_audio_session import is_followed_row, is_guarded_session

    return station is not None and not is_guarded_session(station) and not is_followed_row(station)
