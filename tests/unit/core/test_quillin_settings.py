from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import quillin_settings as qs


def test_round_trip_uses_versioned_envelope(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    qs.save_settings("demo", {"foo": 1, "bar": "x"})
    # On disk it is wrapped with a schema_version, but the API returns the inner dict.
    raw = json.loads(qs._settings_path("demo").read_text(encoding="utf-8"))
    assert raw["schema_version"] == 1
    assert raw["settings"] == {"foo": 1, "bar": "x"}
    assert qs.load_settings("demo") == {"foo": 1, "bar": "x"}


def test_load_reads_legacy_bare_dict(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    path = qs._settings_path("demo")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Pre-versioning files were the bare settings dict (no envelope).
    path.write_text(json.dumps({"foo": 1, "bar": "x"}), encoding="utf-8")
    assert qs.load_settings("demo") == {"foo": 1, "bar": "x"}


def test_set_setting_round_trips(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    qs.set_setting("demo", "enabled", True)
    assert qs.get_setting("demo", "enabled") is True


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(qs, "app_data_dir", lambda: tmp_path)
    path = qs.settings_path_for("demo")
    path.parent.mkdir()
    return path


@pytest.mark.parametrize(
    "original",
    [
        b"\xff\xfe",
        b'{"name":',
        b'["entry"]',
        b"null",
        b'{"schema_version": 1, "settings": []}',
        b'{"schema_version": 1}',
    ],
)
def test_damaged_preferences_are_never_replaced(store: Path, original: bytes) -> None:
    from quill.core.storage import StoreUnreadableError

    store.write_bytes(original)
    assert qs.get_setting("demo", "size", 3) == 3
    for change in (
        lambda: qs.set_setting("demo", "size", 8),
        lambda: qs.reset_setting("demo", "size"),
        lambda: qs.apply_defaults("demo", {"size": 5}),
        lambda: qs.save_settings("demo", {"size": 7}),
    ):
        with pytest.raises(StoreUnreadableError):
            change()
        assert store.read_bytes() == original


def test_temporary_read_failure_blocks_setting_changes(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.storage import StoreUnreadableError

    store.write_bytes(b'{"saved": 4}')
    original = Path.read_text

    def busy(path: Path, *args, **kwargs):
        if path == store:
            raise PermissionError("busy")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", busy)
    assert qs.load_settings("demo") == {}
    with pytest.raises(StoreUnreadableError):
        qs.apply_defaults("demo", {"added": True})
    assert store.read_bytes() == b'{"saved": 4}'


def test_preserve_unedited_values_and_versioned_metadata(store: Path) -> None:
    store.write_bytes(b'{"schema_version": 1, "settings": {"saved": 4}, "other": [3]}')
    qs.set_setting("demo", "extra", 8)
    qs.apply_defaults("demo", {"saved": 2, "added": True})
    qs.reset_setting("demo", "extra")
    assert json.loads(store.read_text()) == {
        "schema_version": 1,
        "settings": {"saved": 4, "added": True},
        "other": [3],
    }


def test_future_settings_are_read_only(store: Path) -> None:
    from quill.core.storage import StoreUnreadableError

    original = b'{"schema_version": 2, "settings": {"saved": 4}, "other": [3]}'
    store.write_bytes(original)
    assert qs.get_setting("demo", "saved") == 4
    with pytest.raises(StoreUnreadableError):
        qs.set_setting("demo", "extra", 8)
    assert store.read_bytes() == original


def test_independent_preferences_writes_keep_both_keys(store: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    store.write_bytes(b'{"kept": "legacy"}')
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: qs.set_setting("demo", str(i), i), range(8)))
    assert qs.load_settings("demo") == {"kept": "legacy", **{str(i): i for i in range(8)}}
