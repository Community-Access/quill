"""A cleared app shortcut stays cleared (finding #3031, tracker #3854).

Clearing an app-only shortcut (Radio's Ctrl+Space on ``radio.pause``) used to
come back on the next launch: ``merge_keymaps`` dropped the saved ``""`` for a
command ``DEFAULT_KEYMAP`` does not ship, and ``calculate_app_keymap_overrides``
read any falsy binding as "absent" and put the app default back.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.app_keymap_overrides import calculate_app_keymap_overrides
from quill.core.app_keymaps import APP_KEYMAPS, app_keymap_overrides
from quill.core.keymap import (
    DEFAULT_KEYMAP,
    keymap_path,
    load_keymap,
    merge_keymaps,
    save_keymap,
)
from quill.core.keymap_query import (
    commands_for_keystroke,
    diagnose_keymap,
    duplicate_bindings,
)

_APP_KEYMAPS = {"radio": {"radio.pause": "Ctrl+Space", "app.preferences": "Ctrl+Alt+P"}}
_DEFAULTS = {"app.preferences": "Ctrl+,"}


def _overrides(keymap: dict[str, str]) -> dict[str, str]:
    return calculate_app_keymap_overrides(
        "radio", keymap, app_keymaps=_APP_KEYMAPS, default_keymap=_DEFAULTS
    )


def test_missing_entry_inherits_the_app_default() -> None:
    assert _overrides({}) == {"radio.pause": "Ctrl+Space", "app.preferences": "Ctrl+Alt+P"}


def test_shipped_default_is_replaced_by_the_app_default() -> None:
    assert _overrides({"app.preferences": "Ctrl+,"})["app.preferences"] == "Ctrl+Alt+P"


def test_real_user_override_is_left_alone() -> None:
    applied = _overrides({"radio.pause": "Ctrl+Alt+Space", "app.preferences": "F9"})
    assert applied == {}


def test_explicitly_cleared_binding_is_not_reapplied() -> None:
    applied = _overrides({"radio.pause": "", "app.preferences": ""})
    assert applied == {}


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    return tmp_path


def _launch_radio() -> dict[str, str]:
    """What Radio's shell does at startup: load from disk, then apply app keys."""
    keymap = load_keymap()
    keymap.update(app_keymap_overrides("radio", keymap))
    return keymap


def test_cleared_radio_shortcut_survives_save_and_restart(profile: Path) -> None:
    assert "radio.pause" not in DEFAULT_KEYMAP
    assert APP_KEYMAPS["radio"]["radio.pause"] == "Ctrl+Space"

    keymap = _launch_radio()
    assert keymap["radio.pause"] == "Ctrl+Space"
    keymap["radio.pause"] = ""
    save_keymap(keymap)

    for _launch in range(2):  # the first load may rewrite the file; check after it too
        keymap = _launch_radio()
        assert keymap.get("radio.pause") == ""
    on_disk = json.loads(keymap_path().read_text(encoding="utf-8"))
    assert on_disk.get("radio.pause") == ""


def test_cleared_shortcut_with_an_editor_default_survives_restart(profile: Path) -> None:
    # A command both the editor and the app know, where the app's key differs.
    command_id = next(
        cid
        for cid, chord in APP_KEYMAPS["radio"].items()
        if DEFAULT_KEYMAP.get(cid, "").strip() and chord != DEFAULT_KEYMAP[cid]
    )
    keymap = _launch_radio()
    keymap[command_id] = ""
    save_keymap(keymap)
    assert _launch_radio().get(command_id) == ""


def test_missing_and_overridden_entries_after_restart(profile: Path) -> None:
    keymap = _launch_radio()
    keymap["radio.pause"] = "Ctrl+Alt+Space"
    save_keymap(keymap)
    reloaded = _launch_radio()
    assert reloaded["radio.pause"] == "Ctrl+Alt+Space"
    # Every other Radio key, never touched, still inherits its app default.
    for command_id, chord in APP_KEYMAPS["radio"].items():
        if command_id != "radio.pause" and not DEFAULT_KEYMAP.get(command_id, "").strip():
            assert reloaded.get(command_id) == chord, command_id


# --- An empty "" for a command id nobody ships -------------------------------
#
# The fix keeps a current-epoch "" for any id DEFAULT_KEYMAP lacks, which also
# covers ids no app ships (a newer sibling's command, or a stale one). These pin
# that keeping it binds nothing and leaves the existing clean-ups working.

_UNKNOWN = "nobody.ships_this_command"


def _known_everywhere() -> set[str]:
    return set(DEFAULT_KEYMAP).union(*(set(m) for m in APP_KEYMAPS.values()))


def test_unknown_empty_entry_binds_nothing(profile: Path) -> None:
    assert _UNKNOWN not in _known_everywhere()
    save_keymap({**load_keymap(), _UNKNOWN: ""})
    for app_id in APP_KEYMAPS:
        keymap = load_keymap()
        keymap.update(app_keymap_overrides(app_id, keymap))
        assert keymap[_UNKNOWN] == ""
        assert _UNKNOWN not in {cid for ids in duplicate_bindings(keymap).values() for cid in ids}
        for chord in {c for c in keymap.values() if c}:
            assert _UNKNOWN not in commands_for_keystroke(keymap, chord)
    report = diagnose_keymap(
        load_keymap(), known_commands=set(DEFAULT_KEYMAP), dispatchable_commands=set()
    )
    assert _UNKNOWN not in report.invalid
    assert _UNKNOWN not in report.missing_dispatch


def test_unknown_empty_entry_is_still_reported_and_healed(profile: Path) -> None:
    # Keymap Diagnostics lists bindings for commands that no longer exist and
    # Heal deletes them; an empty one is listed and removed like any other.
    save_keymap({**load_keymap(), _UNKNOWN: ""})
    keymap = load_keymap()
    report = diagnose_keymap(keymap, known_commands=set(DEFAULT_KEYMAP))
    assert _UNKNOWN in report.unknown_commands
    del keymap[_UNKNOWN]  # what _heal_keymap does, then it saves
    save_keymap(keymap)
    assert _UNKNOWN not in json.loads(keymap_path().read_text(encoding="utf-8"))
    assert _UNKNOWN not in load_keymap()


def test_retired_and_legacy_empty_entries_are_still_dropped() -> None:
    # Retired commands are dropped before the empty-binding rule runs, and a
    # pre-epoch (legacy snapshot) file still reads "" as "use the default".
    assert "app.open_radio" not in merge_keymaps({"app.open_radio": "", "_defaults_epoch": 1})
    assert _UNKNOWN not in merge_keymaps({_UNKNOWN: ""})
    assert "radio.pause" not in merge_keymaps({"radio.pause": ""})
