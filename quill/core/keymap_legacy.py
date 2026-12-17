"""The one-time old->new rebindings a pre-epoch keymap file gets.

``merge_keymaps`` applies these to a file stamped below
``KEYMAP_DEFAULTS_EPOCH`` (or unstamped -- a legacy full snapshot): a saved
binding equal to the old chord is rewritten to the new one. Moved out of
``keymap.py`` unchanged (GATE-11); the platform is passed in so a test that
stands in for ``quill.core.keymap.sys.platform`` still decides it.
"""

from __future__ import annotations


def legacy_rebindings(platform: str) -> dict[str, tuple[str, str]]:
    """command id -> (old chord, new chord); old is compared case-insensitively."""
    rebindings: dict[str, tuple[str, str]] = {
        # NOTE: edit.find is handled separately by the 0.8.0 beta force in merge_keymaps,
        # which overwrites *any* stale QUILL-key-leader Find binding with Ctrl+F
        # (several pre-release builds defaulted it to different leader chords).
        # #608: Quote Lines moves from Ctrl+Q to Ctrl+Shift+Q so Cmd+Q can quit on
        # macOS; Unquote Lines left Ctrl+Shift+Q. Rewrite a saved prior pair on load.
        "edit.quote_lines": ("Ctrl+Q", "Ctrl+Shift+Q"),
        "file.forget_external_change_answers": ("CTRL+SHIFT+F11", "Ctrl+Shift+0"),
        # Two hops now (#608, then the 2026-09-18 blockquote merge): a saved
        # Ctrl+Shift+Q or Ctrl+Shift+K both mean "wherever Unquote Lines lives",
        # and it lives on Alt+Shift+. since 2026-10-03 (Ctrl+Alt+Shift+Q, its
        # home before that, is the global show/hide hotkey).
        "edit.unquote_lines": ("Ctrl+Shift+K", "Alt+Shift+."),
        # window.next_document / previous_document: Ctrl+Tab restored as default
        # in #190; no cross-platform legacy rebinding needed (the macOS-only
        # rewrite lives in the darwin block below).
        # Three chords in three days (bad.md P1.10 then P1.15): Alt+Shift+B
        # went to the status-bar switch, Word's Ctrl+Shift+F5 was promoted in
        # its place, and QUILL Lite's Alt+Shift+G became the primary two days
        # later. A saved Alt+Shift+B follows the command rather than colliding
        # with the switch that now owns it; Ctrl+Shift+F5 needs no hop because
        # it is still a live alias.
        "navigate.list_bookmarks": ("ALT+SHIFT+B", "Alt+Shift+G"),
        "view.send_to_tray": ("CTRL+ALT+T", "Ctrl+Shift+Grave, T"),
        "view.toggle_tab_control": ("CTRL+ALT+SHIFT+T", "Ctrl+Shift+Grave, Shift+T"),
        "navigate.heading_organizer": ("CTRL+ALT+SHIFT+H", "Ctrl+Shift+Grave, O"),
        "tools.read_aloud_start_pause": ("CTRL+ALT+P", "Ctrl+Shift+Grave, R"),
        "tools.read_aloud_stop": ("CTRL+ALT+S", "Ctrl+Shift+Grave, Shift+R"),
        "tools.dictation_toggle": ("CTRL+ALT+V", "Ctrl+Shift+Grave, D"),
        "edit.toggle_extend_selection_mode": ("F8", ""),
        "edit.copy_selection_for_email": ("CTRL+ALT+C", "Ctrl+Shift+Grave, C"),
        "tools.sticky_note_capture": ("CTRL+ALT+SHIFT+N", "Ctrl+Shift+Grave, Shift+N"),
        "view.browser_preview": ("CTRL+ALT+SHIFT+V", "Ctrl+Shift+Grave, V"),
        "format.list_manager": ("CTRL+ALT+L", "Ctrl+Shift+Grave, L"),
        "format.heading_1": ("CTRL+SHIFT+GRAVE, 1", "Ctrl+Alt+1"),
        "format.heading_2": ("CTRL+SHIFT+GRAVE, 2", "Ctrl+Alt+2"),
        "format.heading_3": ("CTRL+SHIFT+GRAVE, 3", "Ctrl+Alt+3"),
        "format.heading_4": ("CTRL+SHIFT+GRAVE, 4", "Ctrl+Alt+4"),
        "format.heading_5": ("CTRL+SHIFT+GRAVE, 5", "Ctrl+Alt+5"),
        "format.heading_6": ("CTRL+SHIFT+GRAVE, 6", "Ctrl+Alt+6"),
        "format.insert_html_tag": ("CTRL+ALT+H", "Ctrl+Shift+Grave, H"),
        "format.insert_markdown_tag": ("CTRL+ALT+M", "Ctrl+Shift+Grave, M"),
        "format.insert_snippet": ("CTRL+ALT+SPACE", "Ctrl+Shift+Grave, S"),
        "format.manage_snippets": ("CTRL+ALT+SHIFT+SPACE", "Ctrl+Shift+Grave, Shift+S"),
        "format.expand_abbreviation": ("", "Ctrl+Shift+Grave, A"),
        "format.manage_abbreviations": ("", "Ctrl+Shift+Grave, Shift+A"),
        "format.quick_insert": ("", ""),
        "format.new_abbreviation_from_clipboard": ("", ""),
        "format.toggle_abbreviation_expansion": ("", "Ctrl+Shift+Grave, E"),
        # PR1 (EdSharp port): users from any pre-0.7.0 build who had the old
        # Alt+Shift+Up/Down expand/shrink selection bindings saved in their
        # keymap are migrated to the new QUILL-key chord home for those
        # commands.  The new format.move_section_up/down defaults take the
        # Alt+Shift+Up/Down slot.
        "edit.expand_selection": ("ALT+SHIFT+UP", "Ctrl+Shift+Grave, J"),
        "edit.shrink_selection": ("ALT+SHIFT+DOWN", "Ctrl+Shift+Grave, Shift+J"),
        # Structured List Studio claims F2; migrate a saved F2 special-character
        # binding to its new Shift+F2 home so the muscle-memory pair stays intact.
        "power.insert_special_character": ("F2", "Shift+F2"),
    }
    # #609: on macOS, a user who saved Alt+Left / Alt+Right for
    # back/forward location on a pre-#609 build has a saved entry that
    # now collides with the system word-by-word shortcut. Rewrite it to
    # the new macOS chord (Cmd+[ / Cmd+]) on first load.
    if platform == "darwin":
        rebindings["navigate.back_location"] = ("Alt+Left", "Cmd+[")
        rebindings["navigate.forward_location"] = ("Alt+Right", "Cmd+]")
        # A macOS user who saved the pre-Mac-fix Ctrl+Tab / Ctrl+Shift+Tab
        # document-switch bindings has an entry that can never fire (Ctrl+Tab
        # maps to Cmd+Tab, the reserved App Switcher shortcut). Rewrite it to
        # the new macOS chord on first load.
        rebindings["window.next_document"] = ("Ctrl+Tab", "Cmd+Shift+]")
        rebindings["window.previous_document"] = ("Ctrl+Shift+Tab", "Cmd+Shift+[")
    return rebindings
