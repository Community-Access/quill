from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.converter_presets import PresetStore, snapshot
from quill.core.converter_settings import ConverterSettings
from quill.core.storage import StoreUnreadableError


def test_saved_presets_round_trip_without_private_or_destination_settings(tmp_path: Path) -> None:
    settings = ConverterSettings(
        fmt="wav", adv_depth="32f", dest_dir="private destination", auphonic_preset="account-id"
    )
    store = PresetStore(tmp_path)
    store.save("Editing master", settings)
    saved = store.load()
    assert saved[0].name == "Editing master"
    assert saved[0].settings == snapshot(settings)
    assert "private destination" not in store.path.read_text(encoding="utf-8")
    assert "account-id" not in store.path.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="already exists"):
        store.save("editing MASTER", settings)
    store.delete("Editing master")
    assert store.load() == []


def test_unreadable_or_invalid_store_is_never_overwritten(tmp_path: Path) -> None:
    store = PresetStore(tmp_path)
    store.path.write_text("{", encoding="utf-8")
    with pytest.raises(StoreUnreadableError):
        store.save("Editing", ConverterSettings())
    assert store.path.read_text(encoding="utf-8") == "{"
    original = json.dumps({"schema": 1, "presets": [{"name": "Bad", "settings": {}}]})
    store.path.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match="invalid settings"):
        store.save("Editing", ConverterSettings())
    assert store.path.read_text(encoding="utf-8") == original


def test_invalid_nested_numeric_type_does_not_replace_user_presets(tmp_path: Path) -> None:
    store = PresetStore(tmp_path)
    values = snapshot(ConverterSettings())
    values["custom_effects"]["tempo"] = True
    original = json.dumps({"schema": 1, "presets": [{"name": "Bad", "settings": values}]})
    store.path.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match="invalid settings"):
        store.save("Editing", ConverterSettings())
    assert store.path.read_text(encoding="utf-8") == original
