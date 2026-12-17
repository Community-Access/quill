"""#2738: the Cast/Radio Quillin host logs a shortcut it dropped (wx-free).

#4365 made the companion-app Manager show the loss; the log line is the other
half the finding asks for, and it must never be an announcement (GATE-13).
"""

from __future__ import annotations

import logging

import pytest

from quill.core.quillins import app_host as app_host_module
from quill.core.quillins.app_host import QuillinAppHost
from quill.core.quillins.validation import parse_manifest


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id == "core.bundled_quillins"


class _Adapter:
    def __init__(self) -> None:
        self.bindings: dict[str, object] = {}
        self.announced: list[str] = []

    def register_command(self, command_id, title, handler, binding) -> None:  # noqa: ANN001
        self.bindings[command_id] = binding

    def add_menu_command(self, command_id: str, title: str) -> None:
        pass

    def announce(self, message: str) -> None:
        self.announced.append(message)


def test_a_shortcut_the_app_owns_is_logged_and_not_announced(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    manifest = parse_manifest({
        "schema": "quill.extension/1",
        "id": "com.example.beta",
        "name": "Beta",
        "version": "1.0.0",
        "targets": ["cast"],
        "contributes": {
            "commands": [{"id": "ext.beta.run", "title": "Run", "run": {"snippet": "x"}}],
            "hotkeys": [{"command": "ext.beta.run", "binding": "Ctrl+S"}],
        },
    })
    monkeypatch.setattr(
        app_host_module, "load_enabled_bundled_manifests", lambda *a, **k: [manifest]
    )
    monkeypatch.setattr(app_host_module, "load_enabled_manifests", lambda *a, **k: [])
    monkeypatch.setattr(app_host_module, "discover_bundled_extensions", lambda *a, **k: [])
    monkeypatch.setattr(app_host_module, "discover_extensions", lambda *a, **k: [])
    adapter = _Adapter()
    host = QuillinAppHost(
        app_id="cast",
        services=object(),
        consent=lambda _c, _d: False,
        frame_adapter=adapter,
        features=_Features(),
        keymap={"app.save": "Ctrl+S"},
        safe_mode=False,
    )

    with caplog.at_level(logging.WARNING, logger="quill.core.quillins.conflict_report"):
        host.load()

    assert adapter.bindings == {"ext.beta.run": None}
    assert any(
        "Quillin com.example.beta:" in r.getMessage()
        and "Ctrl+S for ext.beta.run is not active" in r.getMessage()
        for r in caplog.records
    )
    assert adapter.announced == []
