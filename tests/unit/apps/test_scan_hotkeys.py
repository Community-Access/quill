"""QUILL Scan uses the family's editable app keymap rather than literal keys."""

from __future__ import annotations

from collections import Counter

from quill.core.app_keymap_overrides import calculate_app_keymap_overrides
from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.keymap import DEFAULT_KEYMAP


def test_scan_defaults_cover_the_release_commands_without_chord_collisions() -> None:
    rows = APP_KEYMAPS["scan"]
    required = {
        "file.open_session",
        "file.save_text",
        "file.save_all",
        "edit.find_all_pages",
        "scan.quick_scan",
        "scan.next_page",
        "scan.compare_models",
        "scan.ai_page",
        "scan.ai_compare",
        "tools.keymap_editor",
        "tools.hosted_ai_choose",
        "tools.hosted_ai_web_searches",
    }
    assert required <= set(rows)
    counts = Counter(binding.casefold() for binding in rows.values() if binding)
    duplicates = {binding: count for binding, count in counts.items() if count > 1}
    assert duplicates == {}
    assert rows["scan.next_page"] == "Ctrl+F5"
    assert rows["scan.ai_page"] == "Ctrl+Alt+F5"
    assert rows["tools.keymap_editor"] == "Ctrl+Alt+Shift+Space"


def test_scan_app_defaults_do_not_overwrite_a_users_real_custom_binding() -> None:
    custom = dict(DEFAULT_KEYMAP)
    custom["file.save_text"] = "Ctrl+Shift+S"
    overrides = calculate_app_keymap_overrides(
        "scan",
        custom,
        app_keymaps=APP_KEYMAPS,
        default_keymap=DEFAULT_KEYMAP,
    )
    assert "file.save_text" not in overrides
    overrides = calculate_app_keymap_overrides(
        "scan",
        DEFAULT_KEYMAP,
        app_keymaps=APP_KEYMAPS,
        default_keymap=DEFAULT_KEYMAP,
    )
    assert overrides["file.save_text"] == "Ctrl+S"
