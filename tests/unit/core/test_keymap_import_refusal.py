"""Import Keymap refuses a bad file and leaves the keymap alone (review #2688)."""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from quill.core import keymap as keymap_module
from quill.core.keymap import DEFAULT_KEYMAP, import_keymap, save_keymap
from quill.ui.main_frame_keymap_io import KeymapIoMixin
from tests.unit.core.test_keymap import _free_chord


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "keymap-store.json"
    monkeypatch.setattr(keymap_module, "keymap_path", lambda: path)
    save_keymap({"edit.find": DEFAULT_KEYMAP["edit.find"], "file.new": _free_chord()})
    return path


BAD_FILES = {
    "empty": "",
    "blank": "   " + chr(10),
    "not_json": "{ this is not json",
    "list_shape": '["edit.find", "Ctrl+F"]',
    "scalar_shape": "42",
    "empty_object": "{}",
    "only_metadata": '{"_defaults_epoch": 9}',
    "non_string_binding": '{"edit.find": 7}',
    "unknown_ids_only": '{"nothing.such": _free_chord()}',
}


@pytest.mark.parametrize("body", BAD_FILES.values(), ids=BAD_FILES.keys())
def test_a_bad_file_is_refused_and_nothing_is_written(store: Path, tmp_path: Path, body) -> None:
    source = tmp_path / "incoming.json"
    source.write_text(body, encoding="utf-8")
    before = store.read_bytes()

    with pytest.raises(ValueError, match="keymap was not changed"):
        import_keymap(source)

    assert store.read_bytes() == before


def test_a_binary_file_is_refused(store: Path, tmp_path: Path) -> None:
    source = tmp_path / "incoming.json"
    source.write_bytes(bytes([0xFF, 0xFE, 0x00, 0x9D]))
    with pytest.raises(ValueError, match="keymap was not changed"):
        import_keymap(source)


def test_a_good_file_still_imports(store: Path, tmp_path: Path) -> None:
    source = tmp_path / "incoming.json"
    # skip=1: the store already gave _free_chord() to file.new, and an import
    # no longer takes a chord the user chose for a command it does not name (#3047).
    source.write_text(json.dumps({"edit.find": _free_chord(skip=1)}), encoding="utf-8")
    assert import_keymap(source)["edit.find"] == _free_chord(skip=1)


def test_the_menu_command_keeps_the_keymap_and_says_why(
    store: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "incoming.json"
    source.write_text("not json", encoding="utf-8")
    shown: list[str] = []

    class _Dialog:
        def __init__(self, *a, **k) -> None: ...
        def __enter__(self):
            return self

        def __exit__(self, *a) -> None: ...
        def GetPath(self) -> str:
            return str(source)

    wx = types.SimpleNamespace(
        FileDialog=_Dialog,
        FD_OPEN=1,
        FD_FILE_MUST_EXIST=2,
        ID_OK=5100,
        ICON_ERROR=1,
        OK=2,
    )
    previous = {"edit.find": "Ctrl+F"}
    frame = types.SimpleNamespace(
        _wx=wx,
        frame=None,
        keymap=previous,
        _show_modal_dialog=lambda dialog, title: 5100,
        _show_message_box=lambda text, title, style: shown.append(text),
        _mark_keyboard_pack_custom=lambda: pytest.fail("keymap must not change"),
        _reload_shortcuts_from_keymap=lambda: pytest.fail("keymap must not change"),
        _set_status=lambda text: pytest.fail("must not claim success"),
    )

    KeymapIoMixin.import_keymap_file(frame)

    assert frame.keymap is previous
    assert shown and "not valid JSON" in shown[0]
