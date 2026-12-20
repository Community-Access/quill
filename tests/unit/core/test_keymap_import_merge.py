"""Import Keymap and Import Keyboard Pack change only what the file names (#3047).

Both imports used to merge the file onto the *defaults* as a pre-epoch file:
an intentional unbinding came back, a swap lost its first half, and every
custom binding the file did not mention was wiped.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import keymap as keymap_module
from quill.core.keymap import (
    DEFAULT_KEYMAP,
    KEYMAP_DEFAULTS_EPOCH,
    import_keyboard_pack,
    import_keymap,
    load_keymap,
    save_keymap,
)
from tests.unit.core.test_keymap import _free_chord

#: Two commands with distinct shipped chords, for the swap and unbind cases.
SWAP_A = "edit.undo"
SWAP_B = "edit.redo"


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "keymap-store.json"
    monkeypatch.setattr(keymap_module, "keymap_path", lambda: path)
    return path


def _customised() -> dict[str, str]:
    """The user's own keymap: one unrelated custom binding on file.new."""
    keymap = DEFAULT_KEYMAP.copy()
    keymap["file.new"] = _free_chord()
    save_keymap(keymap)
    return keymap


def _write_pack(path: Path, bindings: dict[str, str]) -> Path:
    payload = {"kqp_version": 1, "name": "Pack", "description": "", "bindings": bindings}
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _write_keymap(path: Path, payload: dict[str, object]) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _swap_and_unbind() -> dict[str, str]:
    return {
        SWAP_A: DEFAULT_KEYMAP[SWAP_B],
        SWAP_B: DEFAULT_KEYMAP[SWAP_A],
        "edit.find": "",
    }


def _assert_applied_and_unrelated_kept(merged: dict[str, str]) -> None:
    assert merged[SWAP_A] == DEFAULT_KEYMAP[SWAP_B]
    assert merged[SWAP_B] == DEFAULT_KEYMAP[SWAP_A]
    assert merged["edit.find"] == ""
    assert merged["file.new"] == _free_chord()
    # And it is what the next launch reads, not only what came back.
    assert load_keymap() == merged


def test_pack_keeps_unbinding_swap_and_unrelated_custom_binding(
    store: Path, tmp_path: Path
) -> None:
    assert DEFAULT_KEYMAP["edit.find"], "fixture needs a command with a shipped chord"
    _customised()
    _, _, merged = import_keyboard_pack(_write_pack(tmp_path / "p.kqp", _swap_and_unbind()))
    _assert_applied_and_unrelated_kept(merged)


def test_unstamped_keymap_file_is_read_as_current_epoch(store: Path, tmp_path: Path) -> None:
    _customised()
    merged = import_keymap(_write_keymap(tmp_path / "k.json", dict(_swap_and_unbind())))
    _assert_applied_and_unrelated_kept(merged)


def test_full_snapshot_does_not_reset_unrelated_custom_binding(store: Path, tmp_path: Path) -> None:
    _customised()
    snapshot = DEFAULT_KEYMAP.copy()
    snapshot.update(_swap_and_unbind())
    merged = import_keymap(_write_keymap(tmp_path / "full.json", dict(snapshot)))
    _assert_applied_and_unrelated_kept(merged)


def test_pre_epoch_keymap_file_still_reads_blank_as_default(store: Path, tmp_path: Path) -> None:
    _customised()
    old = {"edit.find": "", "edit.find_next": "Ctrl+Shift+Grave, Z", "_defaults_epoch": 0}
    assert KEYMAP_DEFAULTS_EPOCH > 0
    merged = import_keymap(_write_keymap(tmp_path / "old.json", old))
    assert merged["edit.find"] == DEFAULT_KEYMAP["edit.find"]
    assert merged["edit.find_next"] == "Ctrl+Shift+Grave, Z"
    assert merged["file.new"] == _free_chord()


def test_imported_entry_never_takes_a_chord_the_user_chose_elsewhere(
    store: Path, tmp_path: Path
) -> None:
    _customised()
    pack = _write_pack(tmp_path / "clash.kqp", {"edit.find_next": _free_chord()})
    _, _, merged = import_keyboard_pack(pack)
    assert merged["file.new"] == _free_chord()
    assert merged["edit.find_next"] == DEFAULT_KEYMAP["edit.find_next"]


def test_refused_pack_leaves_saved_keymap_untouched(store: Path, tmp_path: Path) -> None:
    _customised()
    before = store.read_bytes()
    bad = tmp_path / "bad.kqp"
    bad.write_text(json.dumps({"kqp_version": 1, "bindings": {"edit.find": "Alt+F"}}), "utf-8")
    with pytest.raises(ValueError):
        import_keyboard_pack(bad)
    assert store.read_bytes() == before
