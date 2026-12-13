"""Tests for cross-Quillin contribution merging and conflict detection."""

from __future__ import annotations

from quill.core.quillins.model import (
    ContextMenuContribution,
    Contributions,
    ExtensionCommand,
    ExtensionManifest,
    HotkeyContribution,
    MenuContribution,
)
from quill.core.quillins.registry import build_registry


def _manifest(
    extension_id: str,
    *,
    commands: tuple[ExtensionCommand, ...] = (),
    menus: tuple[MenuContribution, ...] = (),
    context_menu: tuple[ContextMenuContribution, ...] = (),
    hotkeys: tuple[HotkeyContribution, ...] = (),
) -> ExtensionManifest:
    return ExtensionManifest(
        id=extension_id,
        name=extension_id,
        version="1.0.0",
        contributes=Contributions(
            commands=commands, menus=menus, context_menu=context_menu, hotkeys=hotkeys
        ),
    )


def test_single_manifest_registers_everything() -> None:
    manifest = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="Run A", snippet="x"),),
        menus=(MenuContribution(parent="Tools", command="ext.a.run"),),
        context_menu=(ContextMenuContribution(command="ext.a.run", when="always"),),
        hotkeys=(HotkeyContribution(command="ext.a.run", binding="Ctrl+Alt+A"),),
    )
    registry = build_registry([manifest])
    assert "ext.a.run" in registry.commands
    assert registry.command_title("ext.a.run") == "Run A"
    assert len(registry.menus) == 1
    assert len(registry.context_menu) == 1
    assert registry.keymap_additions() == {"ext.a.run": "Ctrl+Alt+A"}
    assert registry.conflicts == ()


def test_duplicate_command_id_across_quillins_is_a_conflict() -> None:
    first = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.shared.run", title="A", snippet="a"),),
    )
    second = _manifest(
        "com.example.b",
        commands=(ExtensionCommand(id="ext.shared.run", title="B", snippet="b"),),
    )
    registry = build_registry([first, second])
    # First Quillin wins the id; the second is recorded as a conflict, not merged.
    assert registry.commands["ext.shared.run"].extension_id == "com.example.a"
    assert any(
        c.kind == "command" and c.extension_id == "com.example.b" for c in registry.conflicts
    )


def test_hotkey_conflicting_with_host_keymap_is_rejected() -> None:
    manifest = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="A", snippet="a"),),
        hotkeys=(HotkeyContribution(command="ext.a.run", binding="Ctrl+S"),),
    )
    registry = build_registry([manifest], host_keymap={"app.save": "Ctrl+S"})
    assert registry.keymap_additions() == {}
    assert any(c.kind == "hotkey" and c.conflicting_with == "app.save" for c in registry.conflicts)


def test_cross_quillin_hotkey_collision_is_rejected() -> None:
    first = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="A", snippet="a"),),
        hotkeys=(HotkeyContribution(command="ext.a.run", binding="Ctrl+Alt+Z"),),
    )
    second = _manifest(
        "com.example.b",
        commands=(ExtensionCommand(id="ext.b.run", title="B", snippet="b"),),
        hotkeys=(HotkeyContribution(command="ext.b.run", binding="ctrl+alt+z"),),
    )
    registry = build_registry([first, second])
    # The earlier Quillin keeps the binding; the later collision is dropped.
    assert registry.keymap_additions() == {"ext.a.run": "Ctrl+Alt+Z"}
    assert any(c.kind == "hotkey" and c.extension_id == "com.example.b" for c in registry.conflicts)


def test_menu_title_resolves_from_contributed_command() -> None:
    manifest = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="Pretty Title", snippet="a"),),
        menus=(MenuContribution(parent="Format", command="ext.a.run"),),
    )
    registry = build_registry([manifest])
    assert registry.menus[0].title == "Pretty Title"
    assert registry.menus[0].parent == "Format"


# -- #2738: a shortcut that lost a conflict is reported, with who kept it ----


def test_two_quillins_same_chord_reports_the_loser_and_the_winner() -> None:
    first = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="A", snippet="a"),),
        hotkeys=(HotkeyContribution(command="ext.a.run", binding="Ctrl+Alt+Z"),),
    )
    second = _manifest(
        "com.example.b",
        commands=(ExtensionCommand(id="ext.b.run", title="B", snippet="b"),),
        hotkeys=(HotkeyContribution(command="ext.b.run", binding="ctrl+alt+z"),),
    )
    registry = build_registry([first, second])

    # Winner rule unchanged: the earlier Quillin keeps the chord.
    assert registry.keymap_additions() == {"ext.a.run": "Ctrl+Alt+Z"}
    assert [h.command_id for h in registry.hotkeys_for("com.example.a")] == ["ext.a.run"]
    assert registry.hotkeys_for("com.example.b") == ()
    assert registry.hotkey_conflicts_for("com.example.a") == ()

    (lost,) = registry.hotkey_conflicts_for("com.example.b")
    assert lost.command_id == "ext.b.run"
    assert lost.binding == "ctrl+alt+z"
    assert lost.conflicting_with == "ext.a.run"
    assert lost.winner_extension_id == "com.example.a"
    assert lost.explanation() == (
        "ctrl+alt+z for ext.b.run is not active: "
        "the Quillin com.example.a already uses it for ext.a.run."
    )


def test_quillin_claiming_a_host_chord_reports_the_host_as_winner() -> None:
    manifest = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.a.run", title="A", snippet="a"),),
        hotkeys=(HotkeyContribution(command="ext.a.run", binding="Ctrl+S"),),
    )
    registry = build_registry([manifest], host_keymap={"app.save": "Ctrl+S"})

    assert registry.keymap_additions() == {}
    assert registry.hotkeys_for("com.example.a") == ()
    (lost,) = registry.hotkey_conflicts_for("com.example.a")
    assert lost.binding == "Ctrl+S"
    assert lost.conflicting_with == "app.save"
    assert lost.winner_extension_id == ""
    assert lost.explanation() == (
        "Ctrl+S for ext.a.run is not active: it is already a built-in shortcut (app.save)."
    )


def test_command_conflicts_are_not_listed_as_hotkey_conflicts() -> None:
    first = _manifest(
        "com.example.a", commands=(ExtensionCommand(id="ext.x", title="A", snippet="a"),)
    )
    second = _manifest(
        "com.example.b", commands=(ExtensionCommand(id="ext.x", title="B", snippet="b"),)
    )
    registry = build_registry([first, second])
    assert registry.hotkey_conflicts_for("com.example.b") == ()
    (lost,) = [c for c in registry.conflicts if c.kind == "command"]
    assert lost.explanation() == "Another Quillin, com.example.a, already provides this command."


def test_command_conflict_names_the_winner_by_display_name() -> None:
    """The Manager's words name the Quillin that kept the id, as people know it."""
    first = ExtensionManifest(
        id="com.example.a",
        name="Alpha Tools",
        version="1.0.0",
        contributes=Contributions(commands=(ExtensionCommand(id="ext.x", title="A", snippet="a"),)),
    )
    second = _manifest(
        "com.example.b", commands=(ExtensionCommand(id="ext.x", title="B", snippet="b"),)
    )
    (lost,) = build_registry([first, second]).conflicts
    assert lost.winner_name == "Alpha Tools"
    assert lost.explanation() == "Another Quillin, Alpha Tools, already provides this command."


def test_command_loser_keeps_no_menu_context_or_hotkey() -> None:
    """#3278: the Quillin that lost a command id loses its entries for it too."""
    first = _manifest(
        "com.example.a",
        commands=(ExtensionCommand(id="ext.x", title="A", snippet="a"),),
        menus=(MenuContribution(parent="Tools", command="ext.x"),),
        context_menu=(ContextMenuContribution(command="ext.x", when="always"),),
        hotkeys=(HotkeyContribution(command="ext.x", binding="Ctrl+Alt+Shift+F11"),),
    )
    second = _manifest(
        "com.example.b",
        commands=(ExtensionCommand(id="ext.x", title="B", snippet="b"),),
        menus=(MenuContribution(parent="Tools", command="ext.x"),),
        context_menu=(ContextMenuContribution(command="ext.x", when="always"),),
        hotkeys=(HotkeyContribution(command="ext.x", binding="Ctrl+Alt+Shift+F12"),),
    )
    registry = build_registry([first, second])
    assert [m.extension_id for m in registry.menus] == ["com.example.a"]
    assert [c.extension_id for c in registry.context_menu] == ["com.example.a"]
    assert registry.keymap_additions() == {"ext.x": "Ctrl+Alt+Shift+F11"}
    assert registry.hotkeys_for("com.example.b") == ()
