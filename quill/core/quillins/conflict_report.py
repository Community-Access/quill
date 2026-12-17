"""What a Quillin lost when the editor merged contributions, in words (#2738).

``build_registry`` decides who keeps a command id or a chord, and the editor's
``CommandRegistry`` refuses an id it already owns. Neither may be silent: each
loss is logged, and the Quillins Manager details say which command or shortcut
is not active and why. Nothing here is announced -- startup is not an action
outcome (GATE-13), and the details are read on demand.

Display only: this module reads the resolved registry and never decides a
winner again. The Cast/Radio Manager reads the same ``Conflict.explanation()``
sentences (``quill/ui/app_quillins.py``).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping

from quill.core.commands import CommandRegistry
from quill.core.quillins.model import ExtensionManifest
from quill.core.quillins.registry import ContributionRegistry

_log = logging.getLogger(__name__)


def host_refusal(command_id: str) -> str:
    """The sentence for a command id the editor already uses for its own command."""

    return f"Command {command_id} is not active: the editor already has a command with that id."


def _runner(run: Callable[[str], object], command_id: str) -> Callable[[], None]:
    def handler() -> None:
        run(command_id)

    return handler


def register_commands(
    commands: CommandRegistry,
    registry: ContributionRegistry,
    run: Callable[[str], object],
    owned: set[str],
) -> dict[str, str]:
    """Register the registry's commands; return the ids the host refused.

    ``owned`` holds the ids this host registered on an earlier load. Meeting
    one of those again is a reload, not a conflict, so it stays quiet. Any other
    duplicate is a command the editor already has: it is skipped (a duplicate
    must never crash startup), and it is reported, mapped to the Quillin that
    lost it. Every conflict is logged.
    """

    refused: dict[str, str] = {}
    for command_id, resolved in registry.commands.items():
        binding = next((h.binding for h in registry.hotkeys if h.command_id == command_id), None)
        try:
            commands.register(
                command_id,
                resolved.command.title,
                _runner(run, command_id),
                binding,
            )
        except ValueError:
            if command_id not in owned:
                refused[command_id] = resolved.extension_id
            continue
        owned.add(command_id)
    log_conflicts(registry, refused)
    return refused


def log_conflicts(registry: ContributionRegistry, refused: Mapping[str, str]) -> None:
    """Write one warning per lost command or shortcut."""

    for conflict in registry.conflicts:
        _log.warning("Quillin %s: %s", conflict.extension_id, conflict.explanation())
    for command_id, extension_id in refused.items():
        _log.warning("Quillin %s: %s", extension_id, host_refusal(command_id))


def detail_lines(
    registry: ContributionRegistry | None,
    manifest: ExtensionManifest,
    refused: Mapping[str, str],
) -> list[str]:
    """Manager detail lines: commands that are not active, then every shortcut."""

    extension_id = manifest.id
    titles = {c.id: c.title for c in manifest.contributes.commands}
    lost_commands: dict[str, str] = {}
    lost_chords: dict[tuple[str, str], str] = {}
    active: set[tuple[str, str]] = set()
    if registry is not None:
        for conflict in registry.conflicts:
            if conflict.extension_id != extension_id:
                continue
            if conflict.kind == "hotkey":
                key = (conflict.command_id, conflict.binding)
                lost_chords[key] = conflict.explanation()
            else:
                title = titles.get(conflict.detail) or conflict.detail
                lost_commands[conflict.detail] = f"{title}: {conflict.explanation()}"
        active = {
            (h.command_id, h.binding) for h in registry.hotkeys if h.extension_id == extension_id
        }
    for command_id, owner in refused.items():
        if owner == extension_id:
            lost_commands.setdefault(command_id, host_refusal(command_id))

    lines: list[str] = []
    not_active = [
        lost_commands[c.id] for c in manifest.contributes.commands if c.id in lost_commands
    ]
    if not_active:
        lines.append("Commands not active:")
        lines.extend(f"  - {line}" for line in not_active)
    hotkeys = manifest.contributes.hotkeys
    if hotkeys:
        lines.append("Shortcuts:")
    for hotkey in hotkeys:
        key = (hotkey.command, hotkey.binding)
        if key in lost_chords:
            line = lost_chords[key]
        elif hotkey.command in lost_commands:
            line = f"{hotkey.binding} for {hotkey.command}: not active (its command is not active)."
        elif key in active:
            line = f"{hotkey.binding} for {hotkey.command}: active."
        else:
            line = (
                f"{hotkey.binding} for {hotkey.command}: not active "
                "(this Quillin's contributions are not loaded)."
            )
        lines.append(f"  - {line}")
    return lines
