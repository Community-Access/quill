"""#3278: the shared Cast/Radio host runs the Quillin the registry kept.

A bundled Quillin and a third-party one contribute the same ``ext.*`` command
id. ``build_registry`` keeps the bundled (first) one; the host used to index the
last contributor, so the third-party Quillin took the id over. wx-free.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.quillins import app_host as app_host_module
from quill.core.quillins.app_host import QuillinAppHost
from quill.core.quillins.loader import InstalledExtension
from quill.core.quillins.validation import parse_manifest

_SHARED = "ext.shared.run"


def _manifest(extension_id: str, snippet: str, binding: str) -> Any:
    return parse_manifest({
        "schema": "quill.extension/1",
        "id": extension_id,
        "name": extension_id,
        "version": "1.0.0",
        "targets": ["cast"],
        "contributes": {
            "commands": [{"id": _SHARED, "title": f"Run {snippet}", "run": {"snippet": snippet}}],
            "hotkeys": [{"command": _SHARED, "binding": binding}],
        },
    })


class _Features:
    def __init__(self, third_party: bool) -> None:
        self._third_party = third_party

    def is_enabled(self, feature_id: str) -> bool:
        if feature_id == "core.third_party_plugins":
            return self._third_party
        return feature_id == "core.bundled_quillins"


class _Services:
    def __init__(self) -> None:
        self.clipboard = ""

    def set_clipboard(self, text: str) -> None:
        self.clipboard = text

    def get_clipboard(self) -> str:
        return self.clipboard

    def is_verbosity_speech_enabled(self) -> bool:
        return True


class _Adapter:
    def __init__(self) -> None:
        self.commands: list[tuple[str, str, object, object]] = []
        self.menu: list[tuple[str, str]] = []
        self.announced: list[str] = []

    def register_command(self, command_id, title, handler, binding) -> None:  # noqa: ANN001
        self.commands.append((command_id, title, handler, binding))

    def add_menu_command(self, command_id: str, title: str) -> None:
        self.menu.append((command_id, title))

    def announce(self, message: str) -> None:
        self.announced.append(message)


@pytest.mark.parametrize("third_party", [False, True])
def test_bundled_winner_runs_and_loser_contributions_are_absent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, third_party: bool
) -> None:
    bundled = _manifest("com.quill.bundled", "from bundled", "Ctrl+Alt+Shift+F11")
    third = _manifest("com.example.third", "from third party", "Ctrl+Alt+Shift+F12")
    monkeypatch.setattr(
        app_host_module, "load_enabled_bundled_manifests", lambda *a, **k: [bundled]
    )
    monkeypatch.setattr(app_host_module, "load_enabled_manifests", lambda *a, **k: [third])
    monkeypatch.setattr(
        app_host_module,
        "discover_bundled_extensions",
        lambda *a, **k: [
            InstalledExtension(
                id=bundled.id, directory=tmp_path / "a", manifest=bundled, enabled=True
            )
        ],
    )
    monkeypatch.setattr(
        app_host_module,
        "discover_extensions",
        lambda *a, **k: [
            InstalledExtension(id=third.id, directory=tmp_path / "b", manifest=third, enabled=True)
        ],
    )
    services = _Services()
    adapter = _Adapter()
    host = QuillinAppHost(
        app_id="cast",
        services=services,
        consent=lambda _c, _d: False,
        frame_adapter=adapter,
        features=_Features(third_party),
        keymap={},
    )
    monkeypatch.setattr(host, "_run_handler", lambda *a, **k: pytest.fail("no handler should run"))

    host.load()
    host.run_command(_SHARED)

    assert services.clipboard == "from bundled"
    assert not any("disabled" in message for message in adapter.announced)
    assert [(cid, title, binding) for cid, title, _h, binding in adapter.commands] == [
        (_SHARED, "Run from bundled", "Ctrl+Alt+Shift+F11")
    ]
    assert adapter.menu == [(_SHARED, "Run from bundled")]
    assert host.registry is not None
    assert host.registry.hotkeys_for("com.example.third") == ()
