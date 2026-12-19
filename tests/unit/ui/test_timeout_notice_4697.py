"""Load the persisted settings through the same route as editor startup."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import migration_backup, settings, settings_migration
from quill.ui.main_frame_keymap_io import KeymapIoMixin


@pytest.mark.parametrize("mode", ["announce", "silent", "prompt"])
def test_timeout_notice_matches_effective_values_once(tmp_path, monkeypatch, mode):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    monkeypatch.setattr(migration_backup, "pop_recent_migrations", lambda: [])
    monkeypatch.setattr(settings_migration, "pop_retired_settings_keys", lambda: [])
    raw = settings_migration.to_versioned(settings.Settings())
    raw["groups"]["general"] = {
        "migration_notice": mode,
        "console_python_timeout": -5,
        "console_typescript_timeout": 45,
        "quill_key_timeout_seconds": float("nan"),
    }
    path.write_text(json.dumps(raw), encoding="utf-8")
    host = SimpleNamespace(
        settings=settings.load_settings(), _announce_result=Mock(), _prompt_migration_summary=Mock()
    )
    assert host.settings.console_python_timeout == 5
    assert host.settings.quill_key_timeout_seconds == 2.5
    assert "NaN" not in path.read_text(encoding="utf-8")
    for _ in range(2):
        KeymapIoMixin._surface_migration_notice(host)
    host.settings = settings.load_settings()
    KeymapIoMixin._surface_migration_notice(host)
    assert host._announce_result.call_count == int(mode == "announce")
    assert host._prompt_migration_summary.call_count == int(mode == "prompt")
    if mode != "silent":
        target = host._announce_result if mode == "announce" else host._prompt_migration_summary
        message = target.call_args.args[0]
        assert "Python" in message and "5 seconds" in message
        assert "2.5 seconds" in message and "TypeScript" not in message
        assert "backup" not in message.lower()
