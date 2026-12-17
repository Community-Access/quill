"""#2738, the editor half: a Quillin command or shortcut the editor drops is never silent.

Drives the editor mixin's real ``_register_quillin_contributions`` and
``_quillin_detail_text`` with fake manifests resolved by the real
``build_registry`` and a real ``CommandRegistry``. wx is not needed: the
registration path and the details text are plain Python.
"""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.commands import CommandRegistry
from quill.core.quillins.model import (
    Contributions,
    ExtensionCommand,
    ExtensionManifest,
    HotkeyContribution,
)
from quill.core.speech import quillin_providers
from quill.ui import main_frame_quillins as mfq


def _manifest(extension_id: str, command_id: str, binding: str) -> ExtensionManifest:
    return ExtensionManifest(
        id=extension_id,
        name=extension_id,
        version="1.0.0",
        contributes=Contributions(
            commands=(ExtensionCommand(id=command_id, title=f"Run {extension_id}", snippet="x"),),
            hotkeys=(HotkeyContribution(command=command_id, binding=binding),),
        ),
    )


class _Editor(mfq.QuillinsMenuMixin):
    def __init__(self, keymap: dict[str, str]) -> None:
        self._safe_mode = False
        self.features = object()
        self.keymap = keymap
        self.commands = CommandRegistry()
        self.announced: list[str] = []

    def _announce(self, text: str) -> None:
        self.announced.append(text)

    def _installed_quillins(self) -> list[Any]:
        return []


@pytest.fixture
def load(monkeypatch: pytest.MonkeyPatch):
    def _load(manifests: list[ExtensionManifest], keymap: dict[str, str] | None = None) -> _Editor:
        monkeypatch.setattr(mfq, "load_enabled_bundled_manifests", lambda _f: [])
        monkeypatch.setattr(mfq, "load_enabled_manifests", lambda _f: list(manifests))
        monkeypatch.setattr(
            quillin_providers, "register_quillin_transcription_providers", lambda _m: None
        )
        editor = _Editor(dict(keymap or {}))
        return editor

    return _load


def _details(editor: _Editor, manifest: ExtensionManifest, tmp_path: Path) -> str:
    item = SimpleNamespace(
        id=manifest.id, directory=tmp_path, manifest=manifest, enabled=True, errors=()
    )
    return editor._quillin_detail_text(item)


def test_details_say_which_quillin_kept_a_shared_chord(load, tmp_path: Path) -> None:
    alpha = _manifest("alpha", "ext.alpha.run", "Ctrl+Alt+Shift+Z")
    beta = _manifest("beta", "ext.beta.run", "Ctrl+Alt+Shift+Z")
    editor = load([alpha, beta])
    editor._register_quillin_contributions()

    beta_text = _details(editor, beta, tmp_path)
    assert (
        "Ctrl+Alt+Shift+Z for ext.beta.run is not active: the Quillin alpha already "
        "uses it for ext.alpha.run." in beta_text
    )
    assert "Ctrl+Alt+Shift+Z for ext.alpha.run: active." in _details(editor, alpha, tmp_path)
    # The loser's command still runs from its menu, but carries no chord, so its
    # menu label cannot advertise one.
    assert editor.commands.keybinding_for("ext.beta.run") is None
    assert editor.commands.keybinding_for("ext.alpha.run") == "Ctrl+Alt+Shift+Z"


def test_details_say_the_editor_owns_a_chord(load, tmp_path: Path) -> None:
    beta = _manifest("beta", "ext.beta.run", "Ctrl+S")
    editor = load([beta], keymap={"file.save": "Ctrl+S"})
    editor._register_quillin_contributions()

    text = _details(editor, beta, tmp_path)
    assert "Ctrl+S for ext.beta.run is not active: it is already a built-in shortcut" in text
    assert "(file.save)" in text
    assert editor.commands.keybinding_for("ext.beta.run") is None


def test_a_command_id_the_editor_already_has_is_reported_not_dropped(load, tmp_path: Path) -> None:
    beta = _manifest("beta", "ext.beta.run", "Ctrl+Alt+Shift+Q")
    editor = load([beta])
    editor.commands.register("ext.beta.run", "Built in", lambda: None)
    editor._register_quillin_contributions()

    text = _details(editor, beta, tmp_path)
    assert "Commands not active:" in text
    assert (
        "Command ext.beta.run is not active: the editor already has a command with that id." in text
    )
    assert "Ctrl+Alt+Shift+Q for ext.beta.run: not active (its command is not active)." in text
    # The editor's own command kept the id and stays untouched.
    assert editor.commands.get("ext.beta.run").title == "Built in"


def test_reloading_does_not_report_the_quillins_own_commands(load, tmp_path: Path) -> None:
    alpha = _manifest("alpha", "ext.alpha.run", "Ctrl+Alt+Shift+Z")
    editor = load([alpha])
    editor._register_quillin_contributions()
    editor._register_quillin_contributions()  # Reload: the id is already ours.

    text = _details(editor, alpha, tmp_path)
    assert "not active" not in text
    assert "Ctrl+Alt+Shift+Z for ext.alpha.run: active." in text


def test_losses_are_logged_and_never_announced(
    load, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    alpha = _manifest("alpha", "ext.alpha.run", "Ctrl+Alt+Shift+Z")
    beta = _manifest("beta", "ext.beta.run", "Ctrl+Alt+Shift+Z")
    gamma = _manifest("gamma", "ext.gamma.run", "Ctrl+Alt+Shift+G")
    editor = load([alpha, beta, gamma])
    editor.commands.register("ext.gamma.run", "Built in", lambda: None)
    with caplog.at_level(logging.WARNING, logger="quill.core.quillins.conflict_report"):
        editor._register_quillin_contributions()

    messages = [r.getMessage() for r in caplog.records]
    assert any("Quillin beta:" in m and "already uses it for ext.alpha.run" in m for m in messages)
    assert any("Quillin gamma:" in m and "ext.gamma.run is not active" in m for m in messages)
    # GATE-13: a load is not an action outcome; nothing is spoken.
    assert editor.announced == []


def test_a_clean_quillin_shows_only_active_shortcuts(load, tmp_path: Path) -> None:
    alpha = _manifest("alpha", "ext.alpha.run", "Ctrl+Alt+Shift+Z")
    editor = load([alpha])
    editor._register_quillin_contributions()

    text = _details(editor, alpha, tmp_path)
    assert "Commands not active" not in text
    assert "Shortcuts:\n  - Ctrl+Alt+Shift+Z for ext.alpha.run: active." in text


def test_a_command_id_another_quillin_kept_is_reported(load, tmp_path: Path) -> None:
    alpha = _manifest("alpha", "ext.shared.run", "Ctrl+Alt+Shift+A")
    beta = _manifest("beta", "ext.shared.run", "Ctrl+Alt+Shift+B")
    editor = load([alpha, beta])
    editor._register_quillin_contributions()

    text = _details(editor, beta, tmp_path)
    assert (
        "Commands not active:\n  - Run beta: Another Quillin, alpha, already provides this command."
        in text
    )
    assert "Ctrl+Alt+Shift+B for ext.shared.run: not active (its command is not active)." in text


def _named(manifest: ExtensionManifest, name: str) -> ExtensionManifest:
    return ExtensionManifest(
        id=manifest.id, name=name, version=manifest.version, contributes=manifest.contributes
    )


_EXPECTED = "Another Quillin, Alpha Tools, already provides this command."


def test_editor_manager_names_the_winning_quillin(load, tmp_path: Path) -> None:
    alpha = _named(_manifest("alpha", "ext.shared.run", "Ctrl+Alt+Shift+A"), "Alpha Tools")
    beta = _named(_manifest("beta", "ext.shared.run", "Ctrl+Alt+Shift+B"), "Beta Tools")
    editor = load([alpha, beta])
    editor._register_quillin_contributions()

    text = _details(editor, beta, tmp_path)
    assert f"  - Run beta: {_EXPECTED}" in text.splitlines()
    assert "Another Quillin" not in _details(editor, alpha, tmp_path)


def test_companion_manager_uses_the_same_words(tmp_path: Path) -> None:
    from quill.core.quillins.registry import build_registry
    from quill.ui.app_quillins import QuillinsAppMixin

    alpha = _named(_manifest("alpha", "ext.shared.run", "Ctrl+Alt+Shift+A"), "Alpha Tools")
    beta = _named(_manifest("beta", "ext.shared.run", "Ctrl+Alt+Shift+B"), "Beta Tools")
    app = QuillinsAppMixin()
    app._app_host = SimpleNamespace(registry=build_registry([alpha, beta]))
    item = SimpleNamespace(id=beta.id, directory=tmp_path, manifest=beta, enabled=True, errors=())

    lines = app._quillin_detail_text(item).splitlines()
    assert f"  - Run beta: {_EXPECTED}" in lines
    assert "  - Ctrl+Alt+Shift+B for ext.shared.run: not active (its command is not active)." in (
        lines
    )
