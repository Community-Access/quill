"""Multi-vintage shared-store safety for the settings store.

Several apps of possibly different vintages (QUILL, Quill Radio, QUILL Cast,
Audio Studio) read AND rewrite the same ``%APPDATA%\\Quill\\settings.json``.
Adding a setting *field* does not bump ``schema_version``, so the load path
must not let an older build drop a field a newer sibling wrote, and must never
downgrade a genuinely newer-schema file.
"""

from __future__ import annotations

import json

from quill.core.settings import Settings
from quill.core.settings_migration import (
    RETIRED_SETTINGS_KEYS,
    SETTINGS_SCHEMA_VERSION,
    from_versioned,
    is_future_settings_document,
    is_legacy_settings_document,
    reconcile_unknown_overrides,
    to_versioned,
)
from quill.core.versioned_store import load_with_migration


def _load(path):
    return load_with_migration(
        path,
        store_name="settings",
        parse=from_versioned,
        serialize=to_versioned,
        is_legacy=is_legacy_settings_document,
        default=Settings,
        reconcile_unknown=reconcile_unknown_overrides,
        is_future=is_future_settings_document,
    )


def _write(path, doc) -> None:
    path.write_text(json.dumps(doc), encoding="utf-8")


def _flat(doc) -> dict:
    return {k: v for b in doc.get("groups", {}).values() for k, v in b.items()}


# --- pure reconcile / is_future logic ---------------------------------------


def test_reconcile_preserves_unknown_override():
    desired = {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": {"general": {}}}
    raw = {
        "schema_version": SETTINGS_SCHEMA_VERSION,
        "groups": {"general": {"future_setting_from_newer_app": 42}},
    }
    out = reconcile_unknown_overrides(raw, desired)
    assert out["groups"]["general"]["future_setting_from_newer_app"] == 42


def test_reconcile_no_unknown_returns_desired_unchanged():
    desired = {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": {"general": {}}}
    raw = {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": {"general": {}}}
    assert reconcile_unknown_overrides(raw, desired) is desired


def test_reconcile_does_not_preserve_retired_keys():
    if not RETIRED_SETTINGS_KEYS:
        return  # nothing retired in this build; property holds vacuously
    retired = sorted(RETIRED_SETTINGS_KEYS)[0]
    desired = {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": {}}
    raw = {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": {"general": {retired: 1}}}
    out = reconcile_unknown_overrides(raw, desired)
    assert retired not in _flat(out)


def test_is_future_detects_newer_schema():
    assert is_future_settings_document({"schema_version": SETTINGS_SCHEMA_VERSION + 1})
    assert not is_future_settings_document({"schema_version": SETTINGS_SCHEMA_VERSION})
    assert not is_future_settings_document({"schema_version": 1})
    assert not is_future_settings_document("junk")


# --- end-to-end through the loader ------------------------------------------


def test_unknown_only_file_preserved_verbatim_no_churn(tmp_path):
    path = tmp_path / "settings.json"
    raw = {
        "schema_version": SETTINGS_SCHEMA_VERSION,
        "groups": {"_ungrouped": {"future_only_field": "keep-me"}},
    }
    _write(path, raw)
    before = path.read_text(encoding="utf-8")
    _load(path)
    after = path.read_text(encoding="utf-8")
    assert before == after
    assert _flat(json.loads(after)).get("future_only_field") == "keep-me"


def test_unknown_survives_a_rewrite(tmp_path):
    # Force a rewrite (a retired key that migration strips) and confirm the
    # unknown newer-app field is still carried forward.
    if not RETIRED_SETTINGS_KEYS:
        return
    retired = sorted(RETIRED_SETTINGS_KEYS)[0]
    path = tmp_path / "settings.json"
    raw = {
        "schema_version": SETTINGS_SCHEMA_VERSION,
        "groups": {"general": {retired: "stale", "future_only_field": "keep-me"}},
    }
    _write(path, raw)
    _load(path)
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    flat = _flat(on_disk)
    assert retired not in flat  # migration dropped the retired key
    assert flat.get("future_only_field") == "keep-me"  # unknown preserved


def test_future_schema_file_not_rewritten(tmp_path):
    path = tmp_path / "settings.json"
    raw = {
        "schema_version": SETTINGS_SCHEMA_VERSION + 5,
        "groups": {"general": {"something_a_future_build_added": 1}},
    }
    _write(path, raw)
    before = path.read_text(encoding="utf-8")
    _load(path)
    after = path.read_text(encoding="utf-8")
    assert before == after  # an older build must never downgrade a newer file


def test_legacy_flat_file_still_migrates(tmp_path, quill_data_dir):
    # A stamp-less flat legacy document is unaffected by the new preservation
    # path (it has no "groups"); it migrates to the canonical v2 shape as before.
    #
    # ``quill_data_dir`` because migrating writes a backup under the *data*
    # directory and then prunes the older ones -- which, unisolated, deletes
    # backups out of the developer's own profile. Caught 2026-09-21, when the
    # profile guard in tests/conftest.py learned to watch deletions.
    path = tmp_path / "settings.json"
    _write(path, {"some_legacy_flat_key": "v"})
    _load(path)
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk.get("schema_version") == SETTINGS_SCHEMA_VERSION
    assert "groups" in on_disk


# --- an explicit save, not only the load (#2560: downgrade safety) -----------


def _save(path, settings) -> None:
    from quill.core.settings_migration import for_save

    _write(path, for_save(path, settings))


def test_a_save_writes_back_what_a_newer_build_wrote_unchanged(tmp_path):
    """After an update is undone, changing one setting must not delete the new build's."""
    path = tmp_path / "settings.json"
    newer = {"nested": [1, {"a": "b"}], "flag": True}
    _write(
        path,
        {
            "schema_version": SETTINGS_SCHEMA_VERSION,
            "groups": {
                "general": {"future_only_field": newer},
                "a_group_this_build_lacks": {"another": 7},
            },
        },
    )
    settings = _load(path)
    settings.low_resource_mode = True
    _save(path, settings)

    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["groups"]["general"]["future_only_field"] == newer
    assert on_disk["groups"]["a_group_this_build_lacks"] == {"another": 7}
    assert _flat(on_disk)["low_resource_mode"] is True
    assert on_disk["schema_version"] == SETTINGS_SCHEMA_VERSION
    assert _load(path).low_resource_mode is True  # and this build still reads its own


def test_a_save_over_a_newer_schema_keeps_its_stamp_and_its_keys(tmp_path):
    path = tmp_path / "settings.json"
    _write(
        path,
        {
            "schema_version": SETTINGS_SCHEMA_VERSION + 5,
            "written_by": "a newer build",
            "groups": {"general": {"something_a_future_build_added": 1}},
        },
    )
    settings = _load(path)
    settings.low_resource_mode = True
    _save(path, settings)

    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["schema_version"] == SETTINGS_SCHEMA_VERSION + 5
    assert on_disk["written_by"] == "a newer build"
    assert _flat(on_disk)["something_a_future_build_added"] == 1
    assert _flat(on_disk)["low_resource_mode"] is True


def test_a_save_drops_a_known_setting_put_back_to_its_default(tmp_path):
    """Only what this build does not know is carried: its own keys follow the person."""
    path = tmp_path / "settings.json"
    _write(
        path,
        {
            "schema_version": SETTINGS_SCHEMA_VERSION,
            "groups": {"performance": {"low_resource_mode": True}, "general": {"new": 1}},
        },
    )
    settings = _load(path)
    settings.low_resource_mode = False
    _save(path, settings)
    flat = _flat(json.loads(path.read_text(encoding="utf-8")))
    assert "low_resource_mode" not in flat and flat["new"] == 1


def test_save_settings_itself_keeps_the_newer_build_s_keys(quill_data_dir):
    """The real entry point, through the real store."""
    from quill.core import settings as settings_module

    path = settings_module.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    _write(
        path,
        {
            "schema_version": SETTINGS_SCHEMA_VERSION,
            "groups": {"general": {"future_only_field": "keep-me"}},
        },
    )
    settings = settings_module.load_settings()
    settings.low_resource_mode = True
    settings_module.save_settings(settings)
    flat = _flat(json.loads(path.read_text(encoding="utf-8")))
    assert flat == {"future_only_field": "keep-me", "low_resource_mode": True}
