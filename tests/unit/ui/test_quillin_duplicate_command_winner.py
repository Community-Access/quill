"""#3278: a duplicate ``ext.*`` command id runs the Quillin the registry kept.

``build_registry`` keeps the first contributor of a command id (bundled
Quillins are processed first) and records later ones as a conflict. The editor
used to index the *last* contributor instead, so a third-party Quillin sharing
a bundled command's id took the id over: with third-party Quillins off the
bundled command stopped working, and with them on the third-party code ran under
the bundled command's name and menu entry. These drive the editor mixin's real
registration path with fake manifests and no ``wx``.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import quill.ui.main_frame_quillins as quillins_module
from quill.core.quillins.loader import InstalledExtension
from quill.core.quillins.smart_triggers import SmartTriggerDef
from quill.core.quillins.validation import parse_manifest

_SHARED = "ext.shared.run"


def _manifest(extension_id: str, snippet: str, binding: str) -> Any:
    return parse_manifest({
        "schema": "quill.extension/1",
        "id": extension_id,
        "name": extension_id,
        "version": "1.0.0",
        "contributes": {
            "commands": [{"id": _SHARED, "title": f"Run {snippet}", "run": {"snippet": snippet}}],
            "menus": [{"parent": "Insert", "command": _SHARED}],
            "context_menu": [{"command": _SHARED, "when": "always"}],
            "hotkeys": [{"command": _SHARED, "binding": binding}],
        },
    })


class _Commands:
    def __init__(self) -> None:
        self.registered: dict[str, tuple[str, Any, Any]] = {}

    def register(self, command_id: str, title: str, handler: Any, binding: Any) -> None:
        if command_id in self.registered:
            raise ValueError(command_id)
        self.registered[command_id] = (title, handler, binding)


class _Editor(quillins_module.QuillinsMenuMixin):
    def __init__(self, *, third_party: bool) -> None:
        self._third_party = third_party
        self.features = SimpleNamespace(is_enabled=lambda _fid: self._third_party)
        self.keymap: dict[str, str] = {}
        self._safe_mode = False
        self.commands = _Commands()
        self.announced: list[str] = []
        self.snippets: list[str] = []
        self.handlers: list[tuple[str, str]] = []

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _run_quillin_snippet(self, body: str, manifest: object = None) -> None:
        self.snippets.append(body)

    def _run_quillin_handler(
        self, manifest: Any, directory: Any, command_id: str, context: Any
    ) -> None:
        self.handlers.append((manifest.id, command_id))


@pytest.fixture
def editor_with_clash(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    bundled = _manifest("com.quill.bundled", "from bundled", "Ctrl+Alt+Shift+F11")
    third = _manifest("com.example.third", "from third party", "Ctrl+Alt+Shift+F12")
    bundled_entry = InstalledExtension(
        id=bundled.id, directory=tmp_path / "a", manifest=bundled, enabled=True
    )
    third_entry = InstalledExtension(
        id=third.id, directory=tmp_path / "b", manifest=third, enabled=True
    )
    monkeypatch.setattr(quillins_module, "load_enabled_bundled_manifests", lambda *_a: [bundled])
    monkeypatch.setattr(quillins_module, "load_enabled_manifests", lambda *_a: [third])
    monkeypatch.setattr(quillins_module, "discover_bundled_extensions", lambda *_a: [bundled_entry])
    monkeypatch.setattr(quillins_module, "discover_extensions", lambda *_a: [third_entry])

    def _build(*, third_party: bool) -> _Editor:
        editor = _Editor(third_party=third_party)
        editor._register_quillin_contributions()
        return editor

    return _build


@pytest.mark.parametrize("third_party", [False, True])
def test_bundled_winner_runs_and_third_party_never_does(
    editor_with_clash: Any, third_party: bool
) -> None:
    editor = editor_with_clash(third_party=third_party)

    editor.run_quillin_command(_SHARED)

    assert editor.snippets == ["from bundled"]
    assert editor.handlers == []
    assert not any("disabled" in message for message in editor.announced)
    manifest, directory = editor._quillin_index[_SHARED]
    assert manifest.id == "com.quill.bundled"
    assert directory.name == "a"
    assert _SHARED in editor._bundled_command_ids


def test_loser_menu_context_and_hotkey_are_dropped(editor_with_clash: Any) -> None:
    editor = editor_with_clash(third_party=True)
    registry = editor._quillin_registry

    assert [m.extension_id for m in registry.menus] == ["com.quill.bundled"]
    assert [c.extension_id for c in registry.context_menu] == ["com.quill.bundled"]
    assert registry.keymap_additions() == {_SHARED: "Ctrl+Alt+Shift+F11"}
    assert registry.hotkeys_for("com.example.third") == ()
    title, _handler, binding = editor.commands.registered[_SHARED]
    assert (title, binding) == ("Run from bundled", "Ctrl+Alt+Shift+F11")
    assert any(
        c.kind == "command" and c.extension_id == "com.example.third" for c in registry.conflicts
    )


def test_loser_menu_entry_is_absent_from_the_built_menu(editor_with_clash: Any) -> None:
    editor = editor_with_clash(third_party=True)

    class _Menu:
        def __init__(self) -> None:
            self.labels: list[str] = []

        def AppendSeparator(self) -> None:  # noqa: N802 - wx spelling
            pass

        def Append(self, _item_id: object, label: str) -> None:  # noqa: N802 - wx spelling
            self.labels.append(label)

    editor._wx = SimpleNamespace(NewIdRef=lambda: 1, EVT_MENU=object())
    editor.frame = SimpleNamespace(Bind=lambda *_a, **_k: None)
    editor._menu_label = lambda title, _cid: title
    menu = _Menu()

    editor._append_quillin_menu_items(menu, "Insert")

    assert menu.labels == ["Run from bundled"]


def test_loser_smart_trigger_cannot_fire_the_winner(editor_with_clash: Any) -> None:
    editor = editor_with_clash(third_party=True)
    loser = SmartTriggerDef(name="x", command_id=_SHARED, quillin_id="com.example.third")
    winner = SmartTriggerDef(name="y", command_id=_SHARED, quillin_id="com.quill.bundled")

    assert editor._smart_trigger_enabled(loser) is False
    assert editor._smart_trigger_enabled(winner) is True
