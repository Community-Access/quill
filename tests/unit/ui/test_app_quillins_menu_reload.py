"""Reload, Disable and Enable leave the companion-app Quillins menu exact.

Finding #3263 (tracker #3849): ``QuillinAppHost.load()`` calls
``add_menu_command`` for every contributed command each time it runs, and the
mixin only ever appended to ``_quillin_menu_items``. Two Reloads listed each
command three times; Disable left the command in the menu (and in the command
registry, so the palette still offered it with its chord) where running it said
"Quillin command is unavailable."

These tests drive the real Quillins Manager buttons against a real
``QuillinAppHost`` whose discovery is pointed at one controlled, in-memory
Quillin, then count the items on the real ``wx.Menu`` the mixin builds.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.commands import CommandRegistry  # noqa: E402
from quill.core.quillins import app_host as app_host_module  # noqa: E402
from quill.core.quillins import loader  # noqa: E402
from quill.core.quillins.loader import InstalledExtension  # noqa: E402
from quill.core.quillins.validation import parse_manifest  # noqa: E402
from quill.ui.app_quillins import QuillinsAppMixin  # noqa: E402

_QUILLIN_ID = "com.example.menutest"
_COMMAND_ID = "ext.menutest.hello"
_TITLE = "Say Hello"
_CHORD = "Ctrl+Alt+Shift+F11"


def _manifest() -> Any:
    return parse_manifest({
        "schema": "quill.extension/1",
        "id": _QUILLIN_ID,
        "name": "Menu Test",
        "version": "1.0.0",
        "targets": ["cast"],
        "contributes": {
            "commands": [{"id": _COMMAND_ID, "title": _TITLE, "run": {"snippet": "hello"}}],
            "hotkeys": [{"command": _COMMAND_ID, "binding": _CHORD}],
        },
    })


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id == "core.bundled_quillins"


class _Frame(QuillinsAppMixin):
    """The slice of a companion-app frame the mixin drives (Cast's shape)."""

    def __init__(self, parent: Any, script: Any) -> None:
        self._wx = wx
        self.frame = parent
        self.features = _Features()
        self.keymap: dict[str, str] = {}
        self.commands = CommandRegistry()
        self._safe_mode = False
        self._menu_id_refs: list[object] = []
        self.menu: Any = None
        self.spoken: list[str] = []
        self._script = script
        self._init_app_quillins("cast")

    def _defer_startup_tasks(self, _tasks: Any) -> None:
        pass  # the test runs the startup load itself

    def _menu_label(self, title: str, command_id: str) -> str:
        binding = self.keymap.get(command_id)
        return f"{title}\t{binding}" if binding else title

    def _keep_menu_ids(self, *refs: object) -> None:
        self._menu_id_refs.extend(refs)

    def _build_menu_bar(self) -> None:
        if self.menu is not None:
            self.menu.Destroy()
        self.menu = self._build_quillins_menu()

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        assert title == "Quillins Manager"
        self._script(dialog)
        return wx.ID_OK

    def contributed_labels(self) -> list[str]:
        return [
            item.GetItemLabelText()
            for item in self.menu.GetMenuItems()
            if not item.IsSeparator() and item.GetItemLabelText() != "Manage Quillins..."
        ]


@pytest.fixture
def parent(wx_session_app: Any, wx_call_after: Any) -> Any:
    wx_call_after()
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


@pytest.fixture
def quillin_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> dict[str, bool]:
    """One bundled Quillin whose enabled state the Manager's buttons flip."""

    state = {"enabled": True}
    manifest = _manifest()
    directory = tmp_path / "menutest"
    directory.mkdir()

    def installed(*_a: Any, **_k: Any) -> list[InstalledExtension]:
        return [
            InstalledExtension(
                id=_QUILLIN_ID,
                directory=directory,
                manifest=manifest,
                enabled=state["enabled"],
                bundled=True,
            )
        ]

    monkeypatch.setattr(app_host_module, "discover_bundled_extensions", installed)
    monkeypatch.setattr(app_host_module, "discover_extensions", lambda *a, **k: [])
    monkeypatch.setattr(
        app_host_module,
        "load_enabled_bundled_manifests",
        lambda *a, **k: [manifest] if state["enabled"] else [],
    )
    monkeypatch.setattr(app_host_module, "load_enabled_manifests", lambda *a, **k: [])

    def fake_set_enabled(extension_id: str, enabled: bool, **_kw: Any) -> None:
        assert extension_id == _QUILLIN_ID
        state["enabled"] = enabled

    monkeypatch.setattr(loader, "set_enabled", fake_set_enabled)
    return state


def _click(dialog: Any, label: str) -> None:
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel().replace("&", "") == label:
            event = wx.CommandEvent(wx.wxEVT_BUTTON, child.GetId())
            event.SetEventObject(child)
            child.GetEventHandler().ProcessEvent(event)
            return
    raise AssertionError(f"no {label} button")


def _start(parent: Any, script: Any) -> _Frame:
    window = _Frame(parent, script)
    window._finish_app_quillins()
    return window


def test_repeated_reload_lists_each_command_once(parent, quillin_state) -> None:
    seen: list[list[str]] = []

    def script(dialog: Any) -> None:
        for _ in range(3):
            _click(dialog, "Reload")
            seen.append(window.contributed_labels())

    window = _Frame(parent, script)
    window._finish_app_quillins()
    assert window.contributed_labels() == [_TITLE]

    window.open_quillins_manager()

    assert seen == [[_TITLE], [_TITLE], [_TITLE]]
    assert window._quillin_menu_items == [(_COMMAND_ID, _TITLE)]
    assert [c.id for c in window.commands.list() if c.id == _COMMAND_ID] == [_COMMAND_ID]


def test_disable_removes_the_entry_and_its_command(parent, quillin_state) -> None:
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        _click(dialog, "Disable")
        seen["labels"] = window.contributed_labels()
        seen["registered"] = window.commands.get(_COMMAND_ID)

    window = _Frame(parent, script)
    window._finish_app_quillins()
    window.open_quillins_manager()

    assert quillin_state["enabled"] is False
    assert seen["labels"] == []
    # Nothing left for the palette to offer, with a chord that runs nothing.
    assert seen["registered"] is None
    # Only Manage Quillins remains: no orphan separator after it.
    assert [i.GetItemLabelText() for i in window.menu.GetMenuItems()] == ["Manage Quillins..."]


def test_disable_then_enable_restores_exactly_one_entry(parent, quillin_state) -> None:
    def script(dialog: Any) -> None:
        _click(dialog, "Disable")
        _click(dialog, "Enable")
        _click(dialog, "Disable")
        _click(dialog, "Enable")

    window = _Frame(parent, script)
    window._finish_app_quillins()
    window.open_quillins_manager()

    assert window.contributed_labels() == [_TITLE]
    command = window.commands.get(_COMMAND_ID)
    assert command is not None
    assert command.keybinding == _CHORD
    assert window.spoken[-1] == f"Enabled {_QUILLIN_ID}."


def test_a_reload_never_unregisters_an_app_command_it_did_not_add(parent, quillin_state) -> None:
    # An app command that happens to share the id keeps its handler: the
    # Quillin's try_register lost, so the reload has nothing of its own to drop.
    calls: list[str] = []

    def script(dialog: Any) -> None:
        _click(dialog, "Disable")

    window = _Frame(parent, script)
    window.commands.register(_COMMAND_ID, "App Hello", lambda: calls.append("app"))
    window._finish_app_quillins()
    window.open_quillins_manager()

    command = window.commands.get(_COMMAND_ID)
    assert command is not None and command.title == "App Hello"
