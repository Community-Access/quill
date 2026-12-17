"""Aggregate Quillin contributions and detect conflicts.

Each validated manifest contributes commands, menu items, context-menu entries,
and hotkeys. Across *several* enabled Quillins these must be merged into a single
picture the host can wire onto its menus and keymap. Two rules from
``docs/quillins.md`` are enforced here:

* A contributed ``ext.*`` command id must be **globally unique** across enabled
  Quillins (§15 rule 4 lifts uniqueness from per-file to per-install).
* A hotkey binding must not collide with the host keymap or another Quillin.
  Conflicts are **rejected, never silently overridden** (§4) — the conflicting
  contribution is dropped and recorded so the Quillins Manager can announce it.

This module imports no ``wx`` and performs no IO.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from quill.core.keymap import find_keymap_conflict
from quill.core.quillins.model import (
    ContextMenuContribution,
    ExtensionCommand,
    ExtensionManifest,
    HotkeyContribution,
    MenuContribution,
)


@dataclass(frozen=True, slots=True)
class Conflict:
    """A contribution that could not be registered because it clashed."""

    kind: str  # "command" | "hotkey"
    extension_id: str
    detail: str
    conflicting_with: str
    # Hotkey conflicts also say which chord lost and who kept it (#2738), so a
    # surface can explain the loss instead of listing the shortcut as working.
    # ``winner_extension_id`` is the Quillin that kept the chord, or "" when it
    # is a built-in binding of the host (the editor or the app).
    command_id: str = ""
    binding: str = ""
    winner_extension_id: str = ""
    # A command conflict also names the Quillin that kept the id, by its
    # display name, so the Manager can say who (#3278); "" falls back to the id.
    winner_name: str = ""

    def explanation(self) -> str:
        """One plain sentence saying what did not register and why."""

        if self.kind == "hotkey":
            chord = self.binding or self.detail
            command = self.command_id or self.detail
            if self.winner_extension_id:
                owner = (
                    f"the Quillin {self.winner_extension_id} already uses it "
                    f"for {self.conflicting_with}"
                )
            else:
                owner = f"it is already a built-in shortcut ({self.conflicting_with})"
            return f"{chord} for {command} is not active: {owner}."
        winner = self.winner_name or self.conflicting_with
        return f"Another Quillin, {winner}, already provides this command."


@dataclass(frozen=True, slots=True)
class ResolvedCommand:
    extension_id: str
    command: ExtensionCommand


@dataclass(frozen=True, slots=True)
class ResolvedMenu:
    extension_id: str
    parent: str
    command_id: str
    title: str


@dataclass(frozen=True, slots=True)
class ResolvedContext:
    extension_id: str
    command_id: str
    title: str
    when: str


@dataclass(frozen=True, slots=True)
class ResolvedHotkey:
    extension_id: str
    command_id: str
    binding: str


@dataclass(frozen=True, slots=True)
class ContributionRegistry:
    """The merged, conflict-free contribution picture for the host."""

    commands: dict[str, ResolvedCommand] = field(default_factory=dict)
    menus: tuple[ResolvedMenu, ...] = ()
    context_menu: tuple[ResolvedContext, ...] = ()
    hotkeys: tuple[ResolvedHotkey, ...] = ()
    conflicts: tuple[Conflict, ...] = ()

    def command_title(self, command_id: str) -> str:
        resolved = self.commands.get(command_id)
        if resolved is not None:
            return resolved.command.title
        return command_id

    def keymap_additions(self) -> dict[str, str]:
        """Return ``{command_id: binding}`` for every registered hotkey."""

        return {hotkey.command_id: hotkey.binding for hotkey in self.hotkeys}

    def hotkeys_for(self, extension_id: str) -> tuple[ResolvedHotkey, ...]:
        """The shortcuts ``extension_id`` contributed that won and are active."""

        return tuple(h for h in self.hotkeys if h.extension_id == extension_id)

    def hotkey_conflicts_for(self, extension_id: str) -> tuple[Conflict, ...]:
        """The shortcuts ``extension_id`` contributed that lost a conflict."""

        return tuple(
            c for c in self.conflicts if c.kind == "hotkey" and c.extension_id == extension_id
        )


def _normalize_binding(binding: str) -> str:
    return binding.strip().upper()


def build_registry(
    manifests: Iterable[ExtensionManifest],
    *,
    host_keymap: Mapping[str, str] | None = None,
) -> ContributionRegistry:
    """Merge contributions from ``manifests`` into a conflict-free registry.

    ``host_keymap`` is the active QUILL keymap; extension bindings that collide
    with it are rejected. Manifests are processed in iteration order, so an
    earlier Quillin wins a tie and later clashing contributions are recorded as
    conflicts and skipped.
    """

    base_keymap: dict[str, str] = dict(host_keymap or {})

    commands: dict[str, ResolvedCommand] = {}
    menus: list[ResolvedMenu] = []
    context_menu: list[ResolvedContext] = []
    hotkeys: list[ResolvedHotkey] = []
    conflicts: list[Conflict] = []

    # Accumulates accepted extension bindings so cross-extension collisions are
    # detected with the same logic used against the host keymap.
    accepted_bindings: dict[str, str] = dict(base_keymap)
    # Which Quillin owns each accepted extension binding; a command id absent
    # here is the host's own. Reporting only: the winner is still whichever
    # binding find_keymap_conflict finds first, exactly as before.
    binding_owners: dict[str, str] = {}
    names: dict[str, str] = {}  # extension id -> display name, for conflict wording

    for manifest in manifests:
        extension_id = manifest.id
        names.setdefault(extension_id, manifest.name or extension_id)
        local_titles: dict[str, str] = {}

        for command in manifest.contributes.commands:
            local_titles[command.id] = command.title
            existing = commands.get(command.id)
            if existing is not None:
                conflicts.append(
                    Conflict(
                        kind="command",
                        extension_id=extension_id,
                        detail=command.id,
                        conflicting_with=existing.extension_id,
                        winner_name=names.get(existing.extension_id, ""),
                    )
                )
                continue
            commands[command.id] = ResolvedCommand(extension_id=extension_id, command=command)

        # A command id this Quillin declared but lost to an earlier one (#3278)
        # takes its menu, context-menu and hotkey entries with it: they would
        # otherwise sit in the menus and keymap under this Quillin's name while
        # running the winner's code.
        lost = {cid for cid in local_titles if commands[cid].extension_id != extension_id}
        _register_menus(
            tuple(m for m in manifest.contributes.menus if m.command not in lost),
            extension_id,
            local_titles,
            commands,
            menus,
        )
        _register_context(
            tuple(c for c in manifest.contributes.context_menu if c.command not in lost),
            extension_id,
            local_titles,
            commands,
            context_menu,
        )
        _register_hotkeys(
            tuple(h for h in manifest.contributes.hotkeys if h.command not in lost),
            extension_id,
            accepted_bindings,
            hotkeys,
            conflicts,
            binding_owners,
        )

    return ContributionRegistry(
        commands=commands,
        menus=tuple(menus),
        context_menu=tuple(context_menu),
        hotkeys=tuple(hotkeys),
        conflicts=tuple(conflicts),
    )


class _Installed(Protocol):
    @property
    def directory(self) -> Path: ...


def index_winning_commands(
    registry: ContributionRegistry,
    manifests: Iterable[ExtensionManifest],
    installed: Mapping[str, _Installed],
    bundled_manifests: Iterable[ExtensionManifest],
) -> tuple[dict[str, tuple[ExtensionManifest, Path]], set[str]]:
    """Map each command id to the Quillin that *won* it, for a host to run.

    Returns ``({command_id: (manifest, directory)}, bundled_command_ids)``. The
    first contributor keeps a shared ``ext.*`` id (#3278), so a host must index
    the registry's winner rather than whichever manifest it saw last: otherwise a
    later third-party Quillin takes over a bundled command's id -- running its
    own code under that name, or inheriting the bundled status that runs without
    the SEC-8 unlock. ``installed`` maps a Quillin id to its install (anything
    with a ``directory``); a winner with no install is left out.
    """

    by_id: dict[str, ExtensionManifest] = {}
    for manifest in manifests:
        by_id.setdefault(manifest.id, manifest)
    bundled = {manifest.id for manifest in bundled_manifests}
    index: dict[str, tuple[ExtensionManifest, Path]] = {}
    bundled_commands: set[str] = set()
    for command_id, resolved in registry.commands.items():
        winner = by_id.get(resolved.extension_id)
        entry = installed.get(resolved.extension_id)
        if winner is None or entry is None:
            continue
        index[command_id] = (winner, entry.directory)
        if resolved.extension_id in bundled:
            bundled_commands.add(command_id)
    return index, bundled_commands


def _title_for(
    command_id: str,
    local_titles: Mapping[str, str],
    commands: Mapping[str, ResolvedCommand],
) -> str:
    if command_id in local_titles:
        return local_titles[command_id]
    resolved = commands.get(command_id)
    if resolved is not None:
        return resolved.command.title
    return command_id


def _register_menus(
    contributions: tuple[MenuContribution, ...],
    extension_id: str,
    local_titles: Mapping[str, str],
    commands: Mapping[str, ResolvedCommand],
    out: list[ResolvedMenu],
) -> None:
    for menu in contributions:
        out.append(
            ResolvedMenu(
                extension_id=extension_id,
                parent=menu.parent,
                command_id=menu.command,
                title=_title_for(menu.command, local_titles, commands),
            )
        )


def _register_context(
    contributions: tuple[ContextMenuContribution, ...],
    extension_id: str,
    local_titles: Mapping[str, str],
    commands: Mapping[str, ResolvedCommand],
    out: list[ResolvedContext],
) -> None:
    for entry in contributions:
        out.append(
            ResolvedContext(
                extension_id=extension_id,
                command_id=entry.command,
                title=_title_for(entry.command, local_titles, commands),
                when=entry.when,
            )
        )


def _register_hotkeys(
    contributions: tuple[HotkeyContribution, ...],
    extension_id: str,
    accepted_bindings: dict[str, str],
    out: list[ResolvedHotkey],
    conflicts: list[Conflict],
    binding_owners: dict[str, str],
) -> None:
    for hotkey in contributions:
        existing_command = find_keymap_conflict(accepted_bindings, hotkey.command, hotkey.binding)
        if existing_command is not None:
            conflicts.append(
                Conflict(
                    kind="hotkey",
                    extension_id=extension_id,
                    detail=f"{hotkey.command} -> {hotkey.binding}",
                    conflicting_with=existing_command,
                    command_id=hotkey.command,
                    binding=hotkey.binding,
                    winner_extension_id=binding_owners.get(existing_command, ""),
                )
            )
            continue
        accepted_bindings[hotkey.command] = _normalize_binding(hotkey.binding)
        binding_owners[hotkey.command] = extension_id
        out.append(
            ResolvedHotkey(
                extension_id=extension_id,
                command_id=hotkey.command,
                binding=hotkey.binding,
            )
        )
