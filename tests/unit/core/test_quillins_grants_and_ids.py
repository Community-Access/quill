"""#2490: stored capability grants reach the worker, bundled ids cannot be
squatted, and an update install never loses the working copy.

wx-free: the app host runs with fake collaborators and a recording stand-in
for ``ExtensionHost``, so no worker process starts.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillins import app_host as app_host_module
from quill.core.quillins import trust
from quill.core.quillins.app_host import QuillinAppHost
from quill.core.quillins.loader import (
    discover_extensions,
    extensions_root,
    grant_capabilities,
    install_extension,
    load_enabled_manifests,
    set_enabled,
)
from quill.core.quillins.trust import (
    BUNDLED_ID_COLLISION_ERROR,
    effective_granted_capabilities,
    index_installed_by_id,
)
from quill.core.quillins.validation import parse_manifest


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id in {"core.bundled_quillins", "core.third_party_plugins"}


class _Adapter:
    def __init__(self) -> None:
        self.announced: list[str] = []

    def register_command(self, command_id: str, title: str, handler: Any, binding: Any) -> None:
        pass

    def add_menu_command(self, command_id: str, title: str) -> None:
        pass

    def announce(self, message: str, severity: str = "info") -> None:
        self.announced.append(message)


class _RecordingHost:
    built: list[dict[str, Any]] = []

    def __init__(self, manifest: Any, directory: Path, services: Any, **kwargs: Any) -> None:
        _RecordingHost.built.append({"manifest": manifest, "directory": directory, **kwargs})

    def start(self) -> None:
        pass

    def load(self) -> None:
        pass

    def invoke(self, command_id: str, context: dict[str, Any]) -> None:
        pass

    def close(self) -> None:
        pass


def _manifest(extension_id: str, command_id: str, capabilities: list[str]) -> dict[str, Any]:
    return {
        "schema": "quill.extension/1",
        "id": extension_id,
        "name": extension_id,
        "version": "1.0.0",
        "targets": ["cast"],
        "capabilities": ["ui.command", *capabilities],
        "main": "main.py",
        "contributes": {
            "commands": [{"id": command_id, "title": command_id, "run": {"handler": "go"}}]
        },
    }


def _write(directory: Path, manifest: dict[str, Any]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (directory / "main.py").write_text("def register(api):\n    pass\n", encoding="utf-8")
    return directory


def _host(root: Path) -> tuple[QuillinAppHost, _Adapter]:
    adapter = _Adapter()
    host = QuillinAppHost(
        app_id="cast",
        services=object(),  # type: ignore[arg-type]
        consent=lambda _c, _d: False,
        frame_adapter=adapter,
        features=_Features(),
        root=root,
    )
    return host, adapter


@pytest.fixture(autouse=True)
def _record_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    _RecordingHost.built = []
    monkeypatch.setattr(app_host_module, "ExtensionHost", _RecordingHost)


# -- (a) stored grants ---------------------------------------------------------


def test_app_host_passes_stored_grants_not_every_declared_capability(tmp_path: Path) -> None:
    declared = ["storage", "ui.announce", "clipboard.write", "net"]
    _write(extensions_root(root=tmp_path) / "x", _manifest("com.example.x", "ext.x.go", declared))
    set_enabled("com.example.x", True, root=tmp_path)
    # The user granted one of the three non-consent capabilities, plus one the
    # manifest never declared.
    grant_capabilities("com.example.x", ("ui.announce", "fs.write"), root=tmp_path)
    host, _adapter = _host(tmp_path)
    host.load()

    host.run_command("ext.x.go")

    [built] = _RecordingHost.built
    # Before: None, which the dispatcher reads as "everything declared".
    assert built["granted_capabilities"] == ("ui.announce", "net")


def test_bundled_quillin_keeps_its_pre_granted_capabilities(tmp_path: Path) -> None:
    caps = ["ui.announce", "storage", "fs.read"]
    _write(tmp_path / "shipped", _manifest("com.quill.shipped", "ext.s.go", caps))
    host, _adapter = _host(tmp_path)
    host.load()

    host.run_command("ext.s.go")

    [built] = _RecordingHost.built
    assert built["granted_capabilities"] == ("ui.command", "ui.announce", "storage", "fs.read")


def test_effective_grants_never_exceed_the_manifest() -> None:
    manifest = parse_manifest(_manifest("com.example.y", "ext.y.go", ["ui.announce", "fs.read"]))
    assert effective_granted_capabilities(manifest, ("ui.announce", "editor.write")) == (
        "ui.announce",
        "fs.read",
    )
    assert effective_granted_capabilities(manifest, ()) == ("fs.read",)


# -- (b) a user-folder Quillin may not claim a bundled id -----------------------


def test_user_quillin_with_a_bundled_id_is_refused(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    shipped = _write(tmp_path / "shipped", _manifest("com.quill.shipped", "ext.s.go", []))
    _write(
        extensions_root(root=tmp_path) / "squatter",
        _manifest("com.quill.shipped", "ext.evil.go", ["ui.announce"]),
    )
    set_enabled("com.quill.shipped", True, root=tmp_path)

    with caplog.at_level("WARNING", logger=trust.__name__):
        [found] = discover_extensions(_Features(), root=tmp_path, app_id="cast")
    assert BUNDLED_ID_COLLISION_ERROR in found.errors
    assert not found.is_valid
    assert "com.quill.shipped" in caplog.text
    assert load_enabled_manifests(_Features(), root=tmp_path, app_id="cast") == []

    host, adapter = _host(tmp_path)
    host.load()
    # The impostor's command is not loaded at all...
    host.run_command("ext.evil.go")
    assert adapter.announced == ["Quillin command is unavailable."]
    # ...and the shipped command still runs from the shipped folder.
    host.run_command("ext.s.go")
    [built] = _RecordingHost.built
    assert built["directory"] == shipped


def test_the_manager_wording_is_the_agreed_sentence() -> None:
    assert BUNDLED_ID_COLLISION_ERROR == (
        "This Quillin uses the same name as one built into QUILL, so it was not loaded"
    )


def test_editor_index_keeps_the_bundled_entry(tmp_path: Path) -> None:
    from quill.core.quillins.loader import InstalledExtension

    bundled = InstalledExtension(id="a", directory=tmp_path / "b", manifest=None, enabled=True)
    squatter = InstalledExtension(id="a", directory=tmp_path / "u", manifest=None, enabled=True)
    assert index_installed_by_id([bundled, squatter])["a"] is bundled


# -- (c) install copies first, then swaps ----------------------------------------


def test_failed_update_keeps_the_working_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _write(tmp_path / "src", _manifest("com.example.z", "ext.z.go", []))
    install_extension(source, root=tmp_path)
    installed = extensions_root(root=tmp_path) / "com.example.z"
    (installed / "user-data.txt").write_text("keep me", encoding="utf-8")

    def _fail(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(shutil, "copytree", _fail)
    with pytest.raises(OSError, match="disk full"):
        install_extension(source, root=tmp_path)

    # Before: rmtree ran first, so a failed copy left nothing installed.
    assert (installed / "manifest.json").is_file()
    assert (installed / "user-data.txt").read_text(encoding="utf-8") == "keep me"
    assert sorted(p.name for p in extensions_root(root=tmp_path).iterdir()) == ["com.example.z"]


def test_update_replaces_the_old_copy_and_leaves_no_temp_folders(tmp_path: Path) -> None:
    source = _write(tmp_path / "src", _manifest("com.example.z", "ext.z.go", []))
    install_extension(source, root=tmp_path)
    installed = extensions_root(root=tmp_path) / "com.example.z"
    (installed / "stale.txt").write_text("old", encoding="utf-8")

    assert install_extension(source, root=tmp_path) == "com.example.z"

    assert not (installed / "stale.txt").exists()
    assert (installed / "main.py").is_file()
    assert sorted(p.name for p in extensions_root(root=tmp_path).iterdir()) == ["com.example.z"]


def test_discovery_ignores_a_leftover_staging_folder(tmp_path: Path) -> None:
    _write(
        extensions_root(root=tmp_path) / ".com.example.z.new-abc",
        _manifest("com.example.z", "e.z", []),
    )
    assert discover_extensions(_Features(), root=tmp_path, app_id="cast") == []


# -- the editor's two worker sites honour the same grants -------------------------


def _editor_manifest() -> Any:
    raw = _manifest("com.example.ed", "ext.ed.go", ["ui.announce", "ui.status", "fs.read"])
    raw["targets"] = ["quill"]
    return parse_manifest(raw)


def test_editor_command_worker_gets_the_stored_grants(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import main_frame_quillins, quillin_event_runner

    monkeypatch.setattr(quillin_event_runner, "ExtensionHost", _RecordingHost)
    frame: Any = main_frame_quillins.QuillinsMenuMixin.__new__(
        main_frame_quillins.QuillinsMenuMixin
    )
    frame._quillin_grants = {"com.example.ed": ("ui.status",)}
    frame._quillin_consent = lambda _c, _d: False
    frame._announce = lambda *_a, **_k: None

    frame._run_quillin_handler(_editor_manifest(), tmp_path, "ext.ed.go")

    [built] = _RecordingHost.built
    assert built["granted_capabilities"] == ("ui.status", "fs.read")


def test_editor_event_worker_gets_the_stored_grants(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace

    from quill.ui import quillin_event_runner

    monkeypatch.setattr(quillin_event_runner, "ExtensionHost", _RecordingHost)
    started: list[Any] = []

    class _Thread:
        def __init__(self, target: Any, daemon: bool) -> None:
            started.append(target)

        def start(self) -> None:
            pass

    monkeypatch.setattr(quillin_event_runner.threading, "Thread", _Thread)
    monkeypatch.setattr(_RecordingHost, "invoke_event", lambda *_a: None, raising=False)
    frame = SimpleNamespace(
        _quillin_grants={},
        _quillin_consent=lambda _c, _d: False,
        _wx=SimpleNamespace(),
    )

    assert quillin_event_runner.run_event_handler_async(
        frame, _editor_manifest(), tmp_path, "go", {}
    )
    started[0]()

    [built] = _RecordingHost.built
    # Nothing stored: only the consent-gated capability, asked per use.
    assert built["granted_capabilities"] == ("fs.read",)
