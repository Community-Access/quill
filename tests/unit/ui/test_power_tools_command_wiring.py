"""Source-contract tests for power-tool (EDS-1..21) UI wiring in main_frame.py.

These assert that every power-tool command is registered (palette + Keymap Editor)
and recirculated into its conventional menu, and that the read-only guard and
key/indent event hooks are wired. Live wx construction is impractical for the full
menu tree in CI, so we verify the wiring via the source text and the declarative
manifest — the same strategy used by the A11Y-4 dialog-contract guard and the
menu-contract test.

Phase 5 (menus-as-data): the command table and the menu recirculation are both
derived from the wx-free :data:`quill.ui.main_frame_power_tools_menu.POWER_TOOLS_COMMANDS`
manifest, so these tests read the data directly rather than parsing a literal
table body.
"""

from __future__ import annotations

from pathlib import Path

import quill.ui.main_frame as main_frame_module
import quill.ui.main_frame_menu as main_frame_menu_module
import quill.ui.main_frame_power_tools_menu as eds_menu_module
from quill.ui.main_frame_power_tools_menu import POWER_TOOLS_COMMANDS, POWER_TOOLS_REGISTRAR

_SOURCE = (
    Path(main_frame_module.__file__).read_text(encoding="utf-8")
    + "\n"
    + Path(main_frame_module.__file__)
    .with_name("main_frame_commands.py")
    .read_text(encoding="utf-8")
    + "\n"
    + Path(main_frame_menu_module.__file__).read_text(encoding="utf-8")
)
_MENU_SOURCE = Path(eds_menu_module.__file__).read_text(encoding="utf-8")

# Every power-tool command id that must be both registered and menu-wired.
_POWER_TOOLS_COMMAND_IDS = [
    "power.insert_special_character",
    # #1488: a hard break is a marker at the end of a line and both of its
    # spellings are impossible to type with confidence, so it needs a command.
    "power.insert_line_break",
    "power.insert_file_content",
    "power.insert_table_of_contents",
    "power.insert_image",
    "power.new_document_from_clipboard",
    "power.expand_abbreviation",
    "power.preview_abbreviation",
    "power.explain_abbreviation",
    "edit.repeat_command",
    "edit.restore_deletion",
    "power.describe_character",
    "power.describe_character_detail",
    "power.describe_image_at_cursor",
    "edit.copy_to_tray_slot",
    "power.paste_html_as_markdown",
    "power.paste_markdown_as_html",
    "power.number_lines",
    "power.hard_wrap_lines",
    "power.delete_to_line_start",
    "power.delete_to_line_end",
    "power.delete_to_document_start",
    "power.delete_to_document_end",
    "power.apply_auto_outline_numbering",
    "power.remove_auto_outline_numbering",
    "power.delete_paragraph",
    "power.set_lines_first_not_second",
    "power.set_lines_common",
    "power.count_regex_matches",
    "power.extract_regex_matches",
    "power.go_to_percent",
    "power.move_to_first_non_blank",
    "power.move_to_last_non_blank",
    "power.toggle_read_only_guard",
    "power.toggle_clipboard_collector",
    "power.collect_clipboard_now",
    "power.toggle_key_describer",
    "power.toggle_indent_announce",
    "power.infer_indent",
    "power.run_current_file",
    "power.run_target_at_cursor",
    "power.rename_current_file",
    "power.delete_current_file",
    # Send / Copy as Email (#900)
    "power.send_as_email",
    "power.copy_as_email_body",
    # KNOBE provenance (#4155)
    "power.document_provenance",
    "power.export_knobe",
    "power.save_knobe_adaptation",
    # §4.22/§4.23 TextMonkey/EdSharp-parity additions
    "power.trim_blank_lines",
    # Its companion, added 2026-09-10 with the shared format_ops helper
    # QUILL Lite needed. Two commands rather than one because trimming the ends
    # and emptying the middle are different jobs -- see the manifest comment.
    "power.remove_blank_lines",
    "power.strip_html_tags",
    "power.decode_html_entities",
    "power.encode_html_entities",
    "power.encode_all_non_ascii",
    "power.show_non_ascii",
    "power.reencode_file",
    "power.non_ascii_jump_to_source",
    "power.non_ascii_jump_to_report",
    "power.analyze_encoding_requirements",
    "power.save_minimum_encoding",
    "power.remove_email_quote_markers",
    "power.strip_low_ascii",
    "power.strip_high_ascii",
    "power.hex_dump",
    "power.convert_oem_to_ansi",
    "power.convert_ansi_to_oem",
    "power.convert_box_drawing_to_ascii",
    "power.strip_box_drawing",
    "power.number_lines_advanced",
    "power.multi_replace",
    "power.count_occurrences",
    "power.compute_line_statistics",
    "power.select_markdown_profile",
    "power.toggle_preserve_line_breaks",
    "power.read_markdown_status",
    "power.select_citation_style",
    "power.shuffle_lines",
    "power.sort_lines_numeric",
    "power.sort_lines_by_date",
    "power.sort_lines_by_length",
    "power.delete_lines_containing",
    "power.delete_lines_not_containing",
    # Copy Tray (dialog-level commands only; per-slot commands register directly
    # in MainFrame._build_commands to avoid duplicate menu entries)
    "edit.open_copy_tray",
    "edit.clear_all_tray_slots",
    # Clip Library (#895) -- shares the copy_tray menu group as its natural
    # neighbor; handlers live on ClipLibraryMixin, not CopyTrayMixin.
    "edit.keep_selection_in_clip_library",
    "edit.open_clip_library",
]


def test_command_table_lists_every_power_tools_command() -> None:
    manifest_ids = {command.id for command in POWER_TOOLS_COMMANDS}
    for command_id in _POWER_TOOLS_COMMAND_IDS:
        assert command_id in manifest_ids, (
            f"{command_id} missing from POWER_TOOLS_COMMANDS manifest"
        )


def test_commands_are_registered_and_keymap_assignable() -> None:
    assert "self._register_power_tools_commands()" in _SOURCE
    assert "PowerToolsMenuMixin" in _SOURCE.split("class MainFrame(")[1].split(")")[0]
    register = _MENU_SOURCE[_MENU_SOURCE.index("def _register_power_tools_commands") :][:400]
    # Registration goes through the standard command registry (palette + Keymap
    # Editor) and reads any user binding rather than shipping a default.
    assert "self.commands.register(" in register
    assert "self._binding_for(command_id)" in register


def test_every_command_is_menu_wired() -> None:
    # menus.md Phase 4 + 5: the power-tools monolith is dissolved and the menu
    # recirculation is data-driven. Each command carries a menu placement (group)
    # in the declarative manifest, and the generic group helper appends it.
    valid_groups = {
        "insert",
        "edit",
        "copy_tray",
        "file_ops",
        "file_export",  # File > Export: the KNOBE pair (#4155)
        "format_line",
        "sort_filter",
        "trim_blank",
        "html_encoding",
        "markdown_profiles",
        "navigate",
        "search",
        "accessibility",
        "power_tools",
    }
    for command in POWER_TOOLS_COMMANDS:
        assert command.placement.group in valid_groups, (
            f"{command.id} has unknown menu group {command.placement.group!r}"
        )
        assert command.placement.label, f"{command.id} has no menu label"
    # Every group is actually wired to a menu (the helpers / Power Tools submenu
    # delegate to the single data-driven primitive).
    assert "self._append_power_tools_group(" in _MENU_SOURCE
    # The cohesive remainder ships as Tools > Advanced (expanded inline build
    # per §10.3; the power_tools group is still appended via the data-driven helper).
    assert '_append_power_tools_group(power_tools_menu, "power_tools")' in _SOURCE
    # Accept both i18n-wrapped _("...") and bare string forms.
    assert (
        'tools_menu.AppendSubMenu(power_tools_menu, _("A&dvanced"))' in _SOURCE
        or 'tools_menu.AppendSubMenu(power_tools_menu, "A&dvanced")' in _SOURCE
    )
    for helper in (
        "_append_power_tools_insert_items",
        "_append_power_tools_edit_items",
        "_append_power_tools_file_ops_items",
        "_append_power_tools_format_line_items",
        "_append_power_tools_sort_filter_items",
        "_append_power_tools_trim_blank_items",
        "_append_power_tools_html_encoding_items",
        "_append_power_tools_markdown_profiles_items",
        "_append_power_tools_navigate_items",
        "_append_power_tools_search_items",
        "_append_power_tools_copy_tray_items",
    ):
        assert f"self.{helper}(" in _SOURCE, f"{helper} is not called from the menu build"


def test_menu_items_are_bound() -> None:
    # The shared _power_tools_menu_item helper appends and binds every entry in one step.
    assert "self.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)" in _MENU_SOURCE


def test_read_only_guard_protects_edit_helpers() -> None:
    """Two helpers left in main_frame, and the one they now share.

    `_apply_text_block_operation` gave its guard up on 2026-09-18 along with
    the rest of its body: it delegates to `apply_line_tool`, which is where the
    three line-tool helpers became one (bad.md N1, P1.16). The guard did not
    get weaker -- it got fewer places to be forgotten.
    """
    import inspect

    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin

    guard = (
        "if self._document_is_read_only():\n"
        '            self._set_status("Document is read-only")\n'
        "            return"
    )
    assert _SOURCE.count(guard) >= 2, "read-only guard missing from one of the _apply_* helpers"
    assert guard in inspect.getsource(PowerToolsActionsMixin.apply_line_tool)


def test_event_hooks_are_wired() -> None:
    char_hook = _SOURCE[_SOURCE.index("def _on_editor_char_hook") :][:200]
    assert "if self._maybe_describe_key(event):" in char_hook
    caret = _SOURCE[_SOURCE.index("def _on_editor_caret_activity") :][:600]
    assert "self._maybe_announce_indent()" in caret


def test_read_only_state_refreshes_on_tab_switch() -> None:
    # Fixed-width slice of a still-growing method; widen generously (rather
    # than to the exact current distance) so the next unrelated addition to
    # _activate_tab doesn't retrigger this.
    activate = _SOURCE[_SOURCE.index("def _activate_tab") :][:2400]
    assert "self._refresh_read_only_state()" in activate


def test_read_only_state_refreshes_on_open() -> None:
    # Newly opened/selected tabs must re-apply a persisted read-only guard.
    # This is a fixed-width slice of a large, still-growing method; widen it
    # generously (rather than to the exact current distance) so the next
    # unrelated addition to _create_document_tab doesn't retrigger this.
    create_tab = _SOURCE[_SOURCE.index("def _create_document_tab") :][:9000]
    assert "self._refresh_read_only_state()" in create_tab


def test_command_table_is_exactly_the_expected_ids_with_no_duplicates() -> None:
    ids = [command.id for command in POWER_TOOLS_COMMANDS]
    assert len(ids) == len(_POWER_TOOLS_COMMAND_IDS)
    assert len(set(ids)) == len(ids), "duplicate command id in manifest"
    assert set(ids) == set(_POWER_TOOLS_COMMAND_IDS)


def test_every_table_handler_exists_on_the_actions_mixin() -> None:
    from quill.ui.main_frame_classic_editor import ClassicEditorMixin
    from quill.ui.main_frame_clip_library import ClipLibraryMixin
    from quill.ui.main_frame_copy_tray import CopyTrayMixin
    from quill.ui.main_frame_image_alt import ImageAltMixin
    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin
    from quill.ui.main_frame_power_tools_menu import _MIGRATED_HANDLERS

    # The classic-editor trio (Repeat, Restore Deleted Text, Describe Character)
    # lives on ClassicEditorMixin, extracted to keep main_frame_power_tools.py
    # within its GATE-11 budget.
    classic_ids = {
        "edit.repeat_command",
        "edit.restore_deletion",
        "power.describe_character",
        "power.describe_character_detail",
    }
    # Clip Library (#895) shares the copy_tray menu group but its handlers live
    # on their own mixin, not CopyTrayMixin.
    clip_library_ids = {"edit.keep_selection_in_clip_library", "edit.open_clip_library"}
    # Image alt-text commands (#899) live on their own mixin, not
    # PowerToolsActionsMixin.
    image_alt_ids = {"power.insert_image", "power.describe_image_at_cursor"}

    for command in POWER_TOOLS_COMMANDS:
        if command.id in _MIGRATED_HANDLERS:
            # Migrated onto the contribution grammar: handler lives in a feature
            # module and runs through the Host facade, not on the mixin.
            assert callable(_MIGRATED_HANDLERS[command.id])
            continue
        name = command.handler_name
        if command.id in classic_ids:
            assert hasattr(ClassicEditorMixin, name), (
                f"missing handler {name} on ClassicEditorMixin for {command.id}"
            )
            continue
        if command.id in image_alt_ids:
            assert hasattr(ImageAltMixin, name), (
                f"missing handler {name} on ImageAltMixin for {command.id}"
            )
            continue
        if command.id in clip_library_ids:
            assert hasattr(ClipLibraryMixin, name), (
                f"missing handler {name} on ClipLibraryMixin for {command.id}"
            )
            continue
        # Copy Tray commands live on CopyTrayMixin, not PowerToolsActionsMixin.
        if command.placement.group == "copy_tray":
            assert hasattr(CopyTrayMixin, name), (
                f"missing handler {name} on CopyTrayMixin for {command.id}"
            )
            continue
        assert hasattr(PowerToolsActionsMixin, name), (
            f"missing handler {name} on PowerToolsActionsMixin for {command.id}"
        )


def test_line_transforms_are_migrated_off_the_mixin() -> None:
    # Wave 2 / §9: number_lines + hard_wrap_lines no longer live on the mixin;
    # they are resolved from the line_transforms feature module instead.
    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin
    from quill.ui.main_frame_power_tools_menu import _MIGRATED_HANDLERS

    assert set(_MIGRATED_HANDLERS) >= {"power.number_lines", "power.hard_wrap_lines"}
    assert not hasattr(PowerToolsActionsMixin, "number_lines")
    assert not hasattr(PowerToolsActionsMixin, "hard_wrap_lines")


def test_menu_recirculation_preserves_shipped_group_order() -> None:
    # The data-driven group helper appends commands in declaration order; verify
    # each conventional menu's power-tools group is in the exact shipped sequence.
    expected = {
        "insert": [
            "power.insert_special_character",
            "power.insert_line_break",
            "power.insert_file_content",
            "power.insert_table_of_contents",
            "power.insert_image",
        ],
        "edit": [
            "power.paste_html_as_markdown",
            "power.paste_markdown_as_html",
            "power.new_document_from_clipboard",
            "power.expand_abbreviation",
            "power.preview_abbreviation",
            "power.explain_abbreviation",
            "edit.repeat_command",
            "edit.restore_deletion",
        ],
        "copy_tray": [
            "edit.open_copy_tray",
            "edit.copy_to_tray_slot",
            "edit.clear_all_tray_slots",
            "edit.keep_selection_in_clip_library",
            "edit.open_clip_library",
        ],
        "format_line": [
            "power.number_lines",
            "power.number_lines_advanced",
            "power.hard_wrap_lines",
            "power.delete_paragraph",
            "power.delete_to_line_start",
            "power.delete_to_line_end",
            "power.delete_to_document_start",
            "power.delete_to_document_end",
            "power.apply_auto_outline_numbering",
            "power.remove_auto_outline_numbering",
        ],
        "sort_filter": [
            "power.shuffle_lines",
            "power.sort_lines_numeric",
            "power.sort_lines_by_date",
            "power.sort_lines_by_length",
            "power.delete_lines_containing",
            "power.delete_lines_not_containing",
        ],
        "trim_blank": [
            "power.trim_blank_lines",
            "power.remove_blank_lines",
        ],
        "html_encoding": [
            "power.strip_html_tags",
            "power.decode_html_entities",
            "power.encode_html_entities",
            "power.encode_all_non_ascii",
            "power.show_non_ascii",
            "power.reencode_file",
            "power.non_ascii_jump_to_source",
            "power.non_ascii_jump_to_report",
            "power.analyze_encoding_requirements",
            "power.save_minimum_encoding",
            "power.remove_email_quote_markers",
            "power.strip_low_ascii",
            "power.strip_high_ascii",
            "power.hex_dump",
            "power.convert_oem_to_ansi",
            "power.convert_ansi_to_oem",
            "power.convert_box_drawing_to_ascii",
            "power.strip_box_drawing",
        ],
        "markdown_profiles": [
            "power.select_markdown_profile",
            "power.toggle_preserve_line_breaks",
            "power.read_markdown_status",
            "power.select_citation_style",
        ],
        "navigate": [
            "power.go_to_percent",
            "power.move_to_first_non_blank",
            "power.move_to_last_non_blank",
            "power.run_target_at_cursor",
        ],
        "search": [
            "power.count_regex_matches",
            "power.extract_regex_matches",
            "power.set_lines_first_not_second",
            "power.set_lines_common",
            "power.multi_replace",
            "power.count_occurrences",
        ],
        "power_tools": [
            "power.run_current_file",
            "power.toggle_read_only_guard",
            "power.toggle_clipboard_collector",
            "power.collect_clipboard_now",
            "power.toggle_key_describer",
            "power.toggle_indent_announce",
            "power.infer_indent",
            "power.compute_line_statistics",
            "power.describe_character",
            "power.describe_character_detail",
            "power.describe_image_at_cursor",
        ],
    }
    for group, ids in expected.items():
        actual = [c.id for c in POWER_TOOLS_REGISTRAR.commands_in_group(group)]
        assert actual == ids, f"group {group} order drifted: {actual}"
