"""Back Up and Restore Family Settings: what goes in, what never does, what comes back."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from quill.core.quillville.backup import (
    MANIFEST_NAME,
    SECRETS_NOTE,
    SUMMARY_NAME,
    BackupSource,
    backup_family_settings,
    default_sources,
    describe_backup,
    is_secret_name,
    restore_family_settings,
    scrub_secrets,
)

DPAPI_BLOB = "AQAAANCMnd8BFdERjHoAwE/Cl+sBAAAA" + "x" * 40


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def family(tmp_path: Path) -> list[BackupSource]:
    shared = tmp_path / "Quill"
    lite = tmp_path / "QuillLite"
    _write(shared / "settings.json", {"font": "Arial", "wordpress_password": "hunter2"})
    _write(shared / "keymap.json", {"save": "Ctrl+S"})
    _write(shared / "assistant-secret.json", {"key": DPAPI_BLOB})
    _write(shared / "radio_favorites.json", {"stations": ["WAMU"], "auth": DPAPI_BLOB})
    _write(lite / "settings.json", {"theme": "dark", "tokens": [DPAPI_BLOB, "keep"]})
    return [
        BackupSource("quill", "QUILL", shared, ("settings.json", "keymap.json")),
        BackupSource("quilllite", "QUILL Lite", lite, ("settings.json", "lite_keymap.json")),
        BackupSource(
            "radio",
            "Quill Radio",
            shared,
            ("radio_favorites.json", "keymap.json", "assistant-secret.json"),
        ),
    ]


def test_secret_file_names_never_go_in() -> None:
    for name in ("assistant-secret.json", "keys.enc", "remote-site-secrets.json", "token.json"):
        assert is_secret_name(name), name
    for name in ("settings.json", "radio_recording_settings.json", "keymap.json"):
        assert not is_secret_name(name), name


def test_scrub_takes_out_dpapi_blobs_and_secret_keys() -> None:
    clean, removed = scrub_secrets({
        "a": 1,
        "password": "x",
        "nested": {"api_key": "y", "blob": DPAPI_BLOB},
        "l": [DPAPI_BLOB, 2],
    })
    assert clean == {"a": 1, "nested": {}, "l": [2]}
    assert removed == 4


def test_backup_carries_settings_and_no_secrets(tmp_path: Path, family: list[BackupSource]) -> None:
    target = tmp_path / "family.zip"
    result = backup_family_settings(target, stamped="2026-12-09T00:00:00Z", sources=family)
    assert result.ok
    assert result.apps == ("QUILL", "QUILL Lite", "Quill Radio")
    assert "Passwords, keys and sign-ins are not included" in result.message
    with zipfile.ZipFile(target) as archive:
        names = set(archive.namelist())
        assert names == {
            MANIFEST_NAME,
            SUMMARY_NAME,
            "apps/quill/settings.json",
            "apps/quill/keymap.json",
            "apps/quilllite/settings.json",
            "apps/radio/radio_favorites.json",
        }
        everything = b"".join(archive.read(name) for name in names).decode()
        manifest = json.loads(archive.read(MANIFEST_NAME))
    assert "hunter2" not in everything
    assert "AQAAANCMnd8" not in everything
    assert "assistant-secret" not in everything
    assert manifest["note"] == SECRETS_NOTE
    assert manifest["secrets_removed"]


def test_keymap_is_carried_once_by_its_first_owner(
    tmp_path: Path, family: list[BackupSource]
) -> None:
    target = tmp_path / "family.zip"
    backup_family_settings(target, stamped="now", sources=family)
    with zipfile.ZipFile(target) as archive:
        assert "apps/radio/keymap.json" not in archive.namelist()


def test_describe_lists_the_apps_restore_will_touch(
    tmp_path: Path, family: list[BackupSource]
) -> None:
    target = tmp_path / "family.zip"
    backup_family_settings(target, stamped="2026-12-09", sources=family)
    contents = describe_backup(target)
    assert contents is not None
    assert [key for key, _name in contents.apps] == ["quill", "quilllite", "radio"]
    assert contents.created == "2026-12-09"
    assert describe_backup(tmp_path / "missing.zip") is None


def test_restore_writes_back_only_the_inventory(tmp_path: Path, family: list[BackupSource]) -> None:
    target = tmp_path / "family.zip"
    backup_family_settings(target, stamped="now", sources=family)
    with zipfile.ZipFile(target, "a") as archive:
        archive.writestr("apps/quill/evil.json", "{}")
        archive.writestr("apps/quill/../../escape.json", "{}")
        archive.writestr("apps/radio/assistant-secret.json", "{}")
        archive.writestr("elsewhere.txt", "x")
    elsewhere = tmp_path / "restored"
    sources = [BackupSource(s.app_key, s.app_name, elsewhere / s.app_key, s.files) for s in family]
    result = restore_family_settings(target, sources=sources)
    assert result.ok
    assert result.restored == 4
    assert json.loads((elsewhere / "quill" / "settings.json").read_text()) == {"font": "Arial"}
    assert not (elsewhere / "quill" / "evil.json").exists()
    assert not (tmp_path / "escape.json").exists()
    assert not (elsewhere / "radio" / "assistant-secret.json").exists()
    assert "apps/quill/evil.json" in result.skipped


def test_restore_only_the_chosen_apps(tmp_path: Path, family: list[BackupSource]) -> None:
    target = tmp_path / "family.zip"
    backup_family_settings(target, stamped="now", sources=family)
    out = tmp_path / "out"
    sources = [BackupSource(s.app_key, s.app_name, out / s.app_key, s.files) for s in family]
    result = restore_family_settings(target, sources=sources, only_apps={"quilllite"})
    assert result.apps == ("QUILL Lite",)
    assert not (out / "quill").exists()


def test_restore_refuses_a_file_that_is_not_a_backup(tmp_path: Path) -> None:
    junk = tmp_path / "junk.zip"
    junk.write_bytes(b"not a zip")
    assert not restore_family_settings(junk, sources=[]).ok
    plain = tmp_path / "plain.zip"
    with zipfile.ZipFile(plain, "w") as archive:
        archive.writestr("apps/quill/settings.json", "{}")
    assert not restore_family_settings(plain, sources=[]).ok


def test_damaged_json_is_reported_not_written(tmp_path: Path, family: list[BackupSource]) -> None:
    target = tmp_path / "family.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"kind": "quillville-family-settings"}))
        archive.writestr("apps/quill/settings.json", "{broken")
    out = tmp_path / "out"
    sources = [BackupSource(s.app_key, s.app_name, out / s.app_key, s.files) for s in family]
    result = restore_family_settings(target, sources=sources)
    assert result.failed and not (out / "quill" / "settings.json").exists()


def test_default_sources_cover_the_family(quill_data_dir: Path) -> None:
    keys = {source.app_key for source in default_sources()}
    assert {"quill", "radio", "cast", "quillville", "weather", "transcribe"} <= keys
    for source in default_sources():
        assert not any(is_secret_name(name) for name in source.files), source
