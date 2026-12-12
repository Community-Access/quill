"""Worker deadline (#2658) and persisted preferences (#2661) for the Quillin host."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from quill.core import quillin_settings
from quill.core.quillins.host import ApiDispatcher, ExtensionHost
from quill.core.quillins.model import (
    CAP_SETTINGS_OWN_READ,
    CAP_SETTINGS_OWN_WRITE,
    CAP_STORAGE,
    Contributions,
    ExtensionCommand,
    ExtensionManifest,
    QuillinError,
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


def test_a_hung_handler_is_killed_at_the_deadline(tmp_path: Path) -> None:
    (tmp_path / "extension.py").write_text(
        "def register(api):\n"
        "    def run(ctx):\n"
        "        while True:\n"
        "            pass\n"
        "    api.register_command('run', run)\n",
        encoding="utf-8",
    )
    host = ExtensionHost(
        _manifest("ui.command"),
        tmp_path,
        _NoServices(),
        invoke_timeout=1.0,  # type: ignore[arg-type]
    )
    started = time.monotonic()
    try:
        host.start()
        host.load()
        process = host._process
        assert process is not None
        with pytest.raises(QuillinError, match="did not respond"):
            host.invoke("ext.t.run", {})
        assert time.monotonic() - started < 20
        process.wait(timeout=10)
        assert process.poll() is not None, "the hung worker process was left running"
    finally:
        host.close()


def test_time_spent_servicing_api_calls_does_not_count_against_the_deadline(
    tmp_path: Path,
) -> None:
    """A user reading a prompt must not be mistaken for a hung worker."""
    (tmp_path / "extension.py").write_text(
        "def register(api):\n"
        "    def run(ctx):\n"
        "        api.announce('asked')\n"
        "        api.announce('asked again')\n"
        "    api.register_command('run', run)\n",
        encoding="utf-8",
    )
    announced: list[str] = []

    class _Slow:
        def is_verbosity_speech_enabled(self) -> bool:
            return True

        def announce(self, message: str, severity: str = "info") -> None:
            time.sleep(0.8)  # the user is thinking
            announced.append(message)

    host = ExtensionHost(
        _manifest("ui.announce", "ui.command"),
        tmp_path,
        _Slow(),  # type: ignore[arg-type]
        invoke_timeout=1.5,
    )
    try:
        host.start()
        host.load()
        host.invoke("ext.t.run", {})
    finally:
        host.close()
    assert announced == ["asked", "asked again"]


def test_get_and_set_setting_use_the_persisted_preferences(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    manifest = _manifest(CAP_SETTINGS_OWN_READ, CAP_SETTINGS_OWN_WRITE, CAP_STORAGE)
    dispatcher = ApiDispatcher(manifest, _NoServices())  # type: ignore[arg-type]

    # What the Preferences dialog saved is what the handler reads.
    quillin_settings.set_setting("com.example.t", "save_stamp_enabled", True)
    reply = dispatcher.handle({"id": 1, "method": "get_setting", "args": ["save_stamp_enabled"]})
    assert reply["value"] is True

    # What the handler writes is what the Preferences dialog will show.
    dispatcher.handle({"id": 2, "method": "set_setting", "args": ["count_mode", "chars"]})
    assert quillin_settings.get_setting("com.example.t", "count_mode") == "chars"

    # Settings and storage are separate namespaces.
    dispatcher.handle({"id": 3, "method": "set_storage", "args": ["scratch", "x"]})
    reply = dispatcher.handle({"id": 4, "method": "get_setting", "args": ["scratch"]})
    assert reply["value"] is None
    reply = dispatcher.handle({"id": 5, "method": "get_storage", "args": ["count_mode"]})
    assert reply["value"] is None


def test_an_unstorable_quillin_id_keeps_settings_in_memory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    manifest = _manifest(CAP_SETTINGS_OWN_READ, CAP_SETTINGS_OWN_WRITE, quillin_id="Bad Id!")
    dispatcher = ApiDispatcher(manifest, _NoServices())  # type: ignore[arg-type]
    dispatcher.handle({"id": 1, "method": "set_setting", "args": ["k", "v"]})
    reply: dict[str, Any] = dispatcher.handle({"id": 2, "method": "get_setting", "args": ["k"]})
    assert reply["value"] == "v"


def test_damaged_preferences_refuse_handler_save(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(quillin_settings, "app_data_dir", lambda: tmp_path)
    path = quillin_settings.settings_path_for("com.example.t")
    path.parent.mkdir()
    path.write_bytes(b'{"unfinished":')
    dispatcher = ApiDispatcher(
        _manifest(CAP_SETTINGS_OWN_READ, CAP_SETTINGS_OWN_WRITE),
        _NoServices(),  # type: ignore[arg-type]
    )
    reply = dispatcher.handle({"id": 1, "method": "set_setting", "args": ["count", "words"]})
    assert reply["ok"] is False
    assert path.read_bytes() == b'{"unfinished":'
