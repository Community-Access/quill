"""Saved clears of empty-default app chords (#3031 remainder, #4362)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.app_keymaps import app_keymap_overrides
from quill.core.keymap import (
    DEFAULT_KEYMAP,
    KEYMAP_DEFAULTS_EPOCH,
    keymap_path,
    load_keymap,
    reset_keymap,
    save_keymap,
    saved_clears,
)
from quill.core.keymap_clears import clears_after_save, explicit_clears

_DEFAULTS = {"a.empty": "", "b.empty": "", "c.bound": "Ctrl+K"}


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    return tmp_path


def _write(raw: dict[str, object]) -> None:
    keymap_path().parent.mkdir(parents=True, exist_ok=True)
    keymap_path().write_text(json.dumps(raw), encoding="utf-8")


def _read() -> dict[str, object]:
    return json.loads(keymap_path().read_text(encoding="utf-8"))


def test_only_a_current_epoch_empty_default_entry_is_a_clear() -> None:
    raw = {"a.empty": "", "c.bound": "", "unknown.id": "", "b.empty": "Alt+B"}
    assert explicit_clears(raw, _DEFAULTS, current_epoch=True) == {"a.empty"}
    # A pre-epoch file is a full snapshot: its "" means "use the default".
    assert explicit_clears(raw, _DEFAULTS, current_epoch=False) == frozenset()


def test_an_app_save_decides_its_own_commands_and_carries_the_rest() -> None:
    app = {"a.empty": "Alt+1", "b.empty": "Alt+2"}
    keymap = {"a.empty": "", "b.empty": "Alt+2"}
    assert clears_after_save(frozenset({"b.empty"}), keymap, _DEFAULTS, app_defaults=app) == {
        "a.empty"
    }
    # Another app's clear, or an editor save, keeps what the file held while unbound.
    assert clears_after_save(frozenset({"a.empty"}), {"a.empty": ""}, _DEFAULTS) == {"a.empty"}
    assert clears_after_save(frozenset({"a.empty"}), {"a.empty": "F5"}, _DEFAULTS) == frozenset()


def test_app_overrides_skip_only_what_was_cleared() -> None:
    keymap = dict(DEFAULT_KEYMAP)
    applied = app_keymap_overrides("radio", keymap, cleared=frozenset({"radio.play_favorite_1"}))
    assert "radio.play_favorite_1" not in applied
    assert applied["radio.play_favorite_2"] == "Alt+2"
    # Without a record the app chord is inherited, as before.
    assert app_keymap_overrides("radio", keymap)["radio.play_favorite_1"] == "Alt+1"


def test_an_existing_current_epoch_file_is_not_rewritten(profile: Path) -> None:
    """No migration: a delta written before this change loads byte-for-byte unchanged."""
    raw = {
        "radio.play_favorite_1": "Ctrl+Alt+Shift+F9",
        "_defaults_epoch": KEYMAP_DEFAULTS_EPOCH,
    }
    _write(raw)
    before = keymap_path().read_bytes()
    assert load_keymap()["radio.play_favorite_1"] == "Ctrl+Alt+Shift+F9"
    assert keymap_path().read_bytes() == before
    assert saved_clears() == frozenset()


def test_a_legacy_snapshot_records_no_clears(profile: Path) -> None:
    _write({"radio.play_favorite_1": "", "podcasts.player_information": ""})
    load_keymap()
    assert saved_clears() == frozenset()
    assert "radio.play_favorite_1" not in _read()


def test_load_keymap_keeps_a_saved_clear_and_reset_drops_it(profile: Path) -> None:
    _write({"radio.play_favorite_1": "", "_defaults_epoch": KEYMAP_DEFAULTS_EPOCH})
    load_keymap()
    assert _read()["radio.play_favorite_1"] == ""
    reset_keymap()
    assert saved_clears() == frozenset()


def test_an_app_save_writes_the_clear(profile: Path) -> None:
    keymap = load_keymap()
    keymap.update(app_keymap_overrides("cast", keymap))
    keymap["podcasts.player_information"] = ""
    save_keymap(keymap)  # without the app's id the clear looks like "never touched"
    assert saved_clears() == frozenset()
    save_keymap(keymap, app_id="cast")
    assert saved_clears() == {"podcasts.player_information"}
