"""Shared command registration and replies through a real, isolated Python worker."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.quillins.host import ExtensionHost
from quill.core.quillins.model import (
    CAP_SETTINGS_OWN_READ,
    Contributions,
    ExtensionCommand,
    ExtensionManifest,
)


def _manifest(*capabilities: str, quillin_id: str = "com.example.t") -> ExtensionManifest:
    return ExtensionManifest(
        id=quillin_id,
        name="T",
        version="1.0.0",
        capabilities=tuple(capabilities),
        main="extension.py",
        contributes=Contributions(
            commands=(ExtensionCommand(id="ext.t.run", title="Run", handler="run"),)
        ),
    )


class _NoServices:
    def is_verbosity_speech_enabled(self) -> bool:
        return True


@pytest.mark.parametrize(
    "module,handler",
    [
        ("print('module ready')", "print('command complete')"),
        (
            "from __future__ import annotations\n"
            "from dataclasses import dataclass\n"
            "@dataclass\nclass Entry:\n    name: str",
            "assert Entry('demo').name == 'demo'",
        ),
    ],
)
def test_shared_host_loads_ordinary_python_modules(
    tmp_path: Path, module: str, handler: str
) -> None:
    (tmp_path / "extension.py").write_text(
        f"{module}\n"
        "def register(api):\n"
        "    def run(ctx):\n"
        f"        {handler}\n"
        "    api.register_command('run', run)\n",
        encoding="utf-8",
    )
    host = ExtensionHost(_manifest("ui.command"), tmp_path, _NoServices())  # type: ignore[arg-type]
    try:
        host.start()
        assert host.load() == ("run",)
        for _ in range(2):
            host.invoke("ext.t.run", {})
    finally:
        host.close()


def test_shared_host_reports_the_missing_settings_capability_once(tmp_path: Path) -> None:
    from quill.core.quillins.model import CapabilityError

    (tmp_path / "extension.py").write_text(
        "def register(api):\n"
        "    def run(ctx):\n"
        "        api.get_setting('display')\n"
        "    api.register_command('run', run)\n",
        encoding="utf-8",
    )
    host = ExtensionHost(_manifest("ui.command"), tmp_path, _NoServices())  # type: ignore[arg-type]
    try:
        host.start()
        host.load()
        with pytest.raises(CapabilityError) as raised:
            host.invoke("ext.t.run", {})
        assert raised.value.capability == CAP_SETTINGS_OWN_READ
        assert str(raised.value) == str(CapabilityError(CAP_SETTINGS_OWN_READ))
    finally:
        host.close()


def test_failed_import_preserves_prior_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import io
    import sys
    from types import ModuleType

    from quill.core.quillins.host_worker import _Worker

    prior = ModuleType("quillin_extension_main")
    monkeypatch.setitem(sys.modules, prior.__name__, prior)
    monkeypatch.setattr(sys, "path", list(sys.path))
    (tmp_path / "extension.py").write_text("raise ValueError('unavailable')", encoding="utf-8")
    worker = _Worker(tmp_path, io.StringIO(), io.StringIO())
    with pytest.raises(ValueError, match="unavailable"):
        worker._import_main("extension.py")
    assert sys.modules[prior.__name__] is prior
