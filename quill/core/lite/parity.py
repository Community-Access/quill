"""Where the two editors' vocabularies are written down, once.

The same concept is spelled two ways in several settings, the same verb has two
command ids, and the same announcement had two shapes. None of those is a bug on
its own; together they are **the mechanism by which the two editors drift**,
because there was no place where a name got decided once (bad.md 7.7).

This module is that place. Today it holds the **settings** half:
:data:`SETTINGS_ALIASES` maps QUILL Lite's field name to QUILL's, for every
concept both products store under different names (bad.md G1). It is what
"Bring my QUILL Lite settings" reads when somebody grows up into QUILL (5.8),
and what the settings-vocabulary gate checks a new field against.

The **command** half belongs here too and is not written yet: the family parity
gate (§9 item 1, bad.md P1.15) needs a QuillLite-handler-to-QUILL-command-id
table so the two can be asserted to resolve to the same chord. The mapping
exists today inside ``tests/unit/core/lite/test_lite_selection.py``, covering
the selection family only; moving it here and completing it is P1.15's job, and
:data:`DIVERGENCES` is waiting for it.

**Why a mapping and not a rename.** Both tables could be emptied by renaming
one side, and both sides' names are already on disk in people's settings files
and keymap overrides. A rename is a migration for every existing user, in
exchange for a tidiness nobody can see. The mapping costs one row and is
checkable, which is the thing the rename was supposed to buy.

**The table is the review.** A new shared concept that lands under a second
name fails the gate until somebody either picks the existing name or writes the
row -- and writing the row is where they have to say, in words, why two names
are right.
"""

from __future__ import annotations

from quill.core.lite.commands_insight import INSIGHT_EQUIVALENTS
from quill.core.lite.commands_scribe import SCRIBE_EQUIVALENTS

__all__ = [
    "COMMAND_EQUIVALENTS",
    "DIVERGENCES",
    "LITE_ONLY",
    "NATIVE_IN_BOTH",
    "SETTINGS_ALIASES",
    "quill_setting_for",
]

#: QUILL Lite's field name -> QUILL's, for one concept stored under two names.
#:
#: Five rows, and each one is a concept a person would describe with the same
#: sentence in either product (bad.md G1). Three more pairs the audit named have
#: since converged on one name and are deliberately absent: ``font_name``,
#: ``font_size`` and ``show_status_bar`` are spelled identically in both.
SETTINGS_ALIASES: dict[str, str] = {
    # "How often it saves a copy of unsaved work." QUILL Lite's name is the
    # shorter and the clearer of the two; QUILL's says "interval" twice.
    "autosave_seconds": "autosave_interval_seconds",
    # "Whether long lines wrap to the window." Notepad, WordPad and Word all
    # call this Word Wrap, which is QUILL Lite's name and the one the menus in
    # both products show -- QUILL's field is the outlier, not its label.
    "word_wrap": "soft_wrap",
    # "Whether it checks spelling as you type."
    "spell_check_while_typing": "spellcheck_as_you_type",
    # "What kind of document a new one is." Not quite the same shape -- Lite's
    # is plain/rich, QUILL's names a format -- which is why 5.8's importer has
    # to translate rather than copy, and why this row exists.
    "default_mode": "default_new_document_format",
    # "Whether it looks for a new version by itself." A fifth pair the G1 audit
    # missed, found by this table's own gate on 2026-09-17: neither name
    # contains a word the other does, so no amount of eyeballing the two field
    # lists finds it. That is the argument for the gate.
    "check_updates_on_launch": "auto_check_updates",
}

#: Pairs that look like the same concept and are not, recorded so nobody adds
#: them to the table above by pattern-matching on the name.
#:
#: ``recent_files`` / ``recent_files_limit`` is the one that catches people:
#: QUILL Lite's is **the list of files** and QUILL's is **how many to keep**. A
#: mapping between them would hand an importer a list where it expected a
#: number.
NOT_ALIASES: dict[str, str] = {
    "recent_files": "recent_files_limit",
}

#: QUILL Lite handlers whose chord is allowed to differ, each with its reason.
#:
#: A row here is a promise that somebody thought about it, not a place to park
#: a collision -- and the gate prints the reason when it reports the pair, so
#: the next person reads the argument rather than re-having it.
DIVERGENCES: dict[str, str] = {
    "cmd_toggle_fold": (
        "QUILL's folds are Ctrl+Shift+[ and ] beside its indent pair, which is "
        "where every code editor puts folding, and that freed Ctrl+Shift+F for "
        "Word's Font (bad.md 3.1). QUILL Lite uses the F9 row and has no font "
        "dialog to make room for."
    ),
    "cmd_next_fold": (
        "As cmd_toggle_fold: the whole fold family sits on the bracket row in "
        "QUILL, beside indent and outdent, and on the F9 row in QUILL Lite."
    ),
    "cmd_previous_fold": (
        "As cmd_toggle_fold: the whole fold family sits on the bracket row in "
        "QUILL, beside indent and outdent, and on the F9 row in QUILL Lite."
    ),
    "cmd_spelling_voice_settings": (
        "Ctrl+Alt+Shift+F7 was a QuillVille launcher in QUILL when this was "
        "decided -- the siblings sat on Ctrl+Alt+Shift+F7 through F12 until "
        "that menu was removed on 2026-12-01. QUILL's Announcements window "
        "stays one key down on Ctrl+Alt+Shift+F6, the key people learned "
        "(rule 2): same modifiers, same finger shape, so the habit transfers "
        "(bad.md P1.14)."
    ),
    "cmd_find_open_docs": (
        "Ctrl+Alt+Shift+F8 was Open Quill Weather in QUILL's QuillVille menu "
        "(removed 2026-12-01), and QUILL Lite had no launchers, so it keeps that "
        "key. Every other Ctrl+Alt+Shift F-key was taken in QUILL, so Find in Open Documents is "
        "Ctrl+Shift+F10 there: free in QUILL, and nowhere near a key that "
        "closes anything (rule 4). In QUILL Lite that key is Unfold "
        "Everything, whose QUILL counterpart lives beside Ctrl+Shift+[ and ]. "
        "Decided 2026-10-15. The key is the only divergence: since 2026-10-16 "
        "both editors put Find in Open Documents, Search in Files and Replace "
        "Across Files as three rows of Edit itself, in that order (rules 1 "
        "and 2); QUILL Lite had them in Edit > Matches, QUILL in two places."
    ),
    "cmd_ai_usage": (
        "Ctrl+Alt+Shift+F9 was a QuillVille launcher in QUILL when this was "
        "decided -- the siblings sat on Ctrl+Alt+Shift+F7 through F12 until that "
        "menu was removed on 2026-12-01. QUILL's Free AI Usage stays on "
        "Ctrl+Alt+Shift+F2, the key people learned (rule 2): same modifiers, "
        "same finger shape, and "
        "a rule 9 command either way. Exactly the argument "
        "cmd_spelling_voice_settings makes below."
    ),
    "cmd_ai_sign_in": (
        "As cmd_ai_usage: Ctrl+Alt+Shift+F10 was a QuillVille launcher in QUILL. "
        "QUILL's Connect or Sign Out is Ctrl+Alt+Shift+F4. The other three hosted-AI "
        "commands kept QUILL Lite's chords unchanged (rule 2); these two could not, "
        "and a chord claimed twice means one of the pair silently never fires."
    ),
    # cmd_snippet_gallery was here until 2026-10-04: Alt+Shift+I is Add Inline
    # Note, and QUILL Lite had no notes. Lite gained all six note commands on
    # QUILL's chords (rule 2), Snippets moved to Ctrl+Alt+Shift+Home in Lite,
    # and QUILL aliased that chord for its gallery (rule 5), so they agree.
    "cmd_context_help": (
        "F1 in QUILL is help.help_on_control, the same idea under another id: "
        "the command that answers 'what is this control?' owns F1 in both, and "
        "help.context_help is QUILL's second, chord-reached help window."
    ),
    "cmd_customize_features": (
        "Not the same verb: QUILL Lite's Customize Features toggles individual "
        "features, QUILL's Alt+Shift+P switches whole feature PROFILES. The "
        "closest QUILL command to Lite's is tools.individual_feature_toggles, "
        "which is on Ctrl+Alt+F10 -- QUILL Lite's chord -- and the mapping "
        "points at the profile switcher because that is the row the menus "
        "share. Reviewed 2026-09-18; left as a divergence rather than forcing "
        "two different verbs onto one key."
    ),
    # Five pairs that looked like divergences and are not: QUILL Lite's chord is
    # a QUILL *alias*, which is rule 5 working -- both keys reach the command
    # here. The gate said so on its first run and they were deleted from this
    # table (cmd_list_headings, cmd_insert_html_tag, cmd_manage_abbreviations,
    # cmd_shortcuts, cmd_next_window_mdi).
}


#: QUILL Lite handler -> the QUILL command id that means the same thing.
#:
#: 186 rows, and the table IS the review (bad.md P1.15): a new QUILL Lite command
#: fails the family parity gate until somebody writes its row, and writing the
#: row is where they have to decide whether QUILL has that verb at all. Three
#: things fell out of building it -- five chords that had drifted (the heading
#: organiser, the tab-mode toggle, Expand Abbreviations, the bookmark list and
#: block comment), and four QUILL Lite verbs QUILL simply does not have.
COMMAND_EQUIVALENTS: dict[str, str] = {
    # The Say commands: one set of handlers (quill/ui/say_commands.py) on the
    # same keys in both editors; the three with no key have none in either.
    "cmd_say_clipboard": "edit.say_clipboard",
    "cmd_append_to_clipboard": "edit.append_to_clipboard",
    "cmd_save_clipboard": "edit.save_clipboard_to_file",
    "cmd_clear_clipboard": "edit.clear_clipboard",
    "cmd_say_time": "navigate.say_time",
    "cmd_say_windows_open": "window.say_windows_open",
    "cmd_copy_log": "help.copy_log",
    # Paste Copied Files and the saved replace jobs (quill/ui/paste_file.py,
    # quill/ui/replace_jobs.py): one set of handlers, no key in either editor.
    "cmd_paste_file": "edit.paste_file",
    "cmd_run_replace_job": "edit.run_replace_job",
    "cmd_manage_replace_jobs": "edit.manage_replace_jobs",
    "cmd_about": "help.about_quill",
    "cmd_add_word_to_dictionary": "tools.add_word_to_dictionary",
    # The hosted free AI: five commands both editors now have, on the same five
    # chords, running the same shared code (quill/ui/hosted_ai_commands.py).
    # QUILL's ids are prefixed tools.hosted_ai_ rather than reusing the older
    # tools.ai_ namespace, which belongs to the BYOK provider surface -- two
    # different services under one prefix would be one prefix meaning two things.
    "cmd_ai_ask_document": "tools.hosted_ai_ask_document",
    "cmd_ai_assistant": "tools.hosted_ai_assistant",
    "cmd_ai_chatgpt": "tools.hosted_ai_chatgpt",
    "cmd_ai_image": "tools.hosted_ai_image",
    "cmd_ai_own_key": "tools.hosted_ai_own_key",
    # 2026-10-15: the Chat Key, the Prompt Library on the free AI and Web
    # Searches Left -- the shared mixin's (quill/ui/hosted_ai_answers.py), on
    # the same three chords in both (commands_ai.py says why those).
    "cmd_ai_chat_key": "tools.hosted_ai_chat_key",
    "cmd_ai_prompt_library": "tools.hosted_ai_prompt_library",
    "cmd_ai_web_searches": "tools.hosted_ai_web_searches",
    "cmd_ai_find_conversations": "tools.hosted_ai_find_conversations",  # #2535
    # Choose Your AI (codex.md 10A.14, 2026-10-31): the shared mixin's
    # (quill/ui/hosted_ai_choose_commands.py), Ctrl+8 and Ctrl+4 in both.
    "cmd_ai_which": "tools.hosted_ai_which",
    "cmd_ai_choose": "tools.hosted_ai_choose",
    "cmd_ai_hub": "tools.ai_hub",
    **INSIGHT_EQUIVALENTS,  # agent insight, the same Alt+Shift chords (commands_insight.py)
    # Do a Document Task (codex.md 6.2): the shared mixin's
    # (quill/ui/hosted_ai_task_commands.py), Ctrl+3 in both.
    "cmd_ai_task": "tools.hosted_ai_task",
    # Propose Alt Text (codex.md 6.4): the same mixin, no key in either editor.
    "cmd_ai_alt_text": "tools.hosted_ai_alt_text",
    # Describe the Screen and its three siblings (#2282): the shared mixin's
    # (quill/ui/describe_screen_commands.py), no in-app key in either editor
    # (core/describe_screen.py says what was measured). QUILL alone also offers each as a
    # system-wide key, Describe the Active Window on Ctrl+Alt+Shift+F11 by
    # default: QUILL Lite registers no system-wide key at all, and one key
    # registered by two family apps is a key one of them silently loses
    # (family_chords.py) -- so this is not a divergence in the editors' chords,
    # which are the same (none), but a QUILL-only key outside both (rule 11).
    "cmd_describe_screen": "tools.describe_screen",
    "cmd_describe_window": "tools.describe_window",
    "cmd_describe_focus": "tools.describe_focus",
    "cmd_describe_clipboard_picture": "tools.describe_clipboard_picture",
    # Project tasks (code.md 6.4): the shared mixin's
    # (quill/ui/project_task_commands.py), in both editors' Developer profiles.
    "cmd_open_project_folder": "project.open_folder",
    "cmd_project_task": "project.task",
    "cmd_stop_agent": "project.stop_agent",
    "cmd_undo_agent_turn": "project.undo_turn",
    "cmd_explain_agent_turn": "project.explain_turn",
    "cmd_open_command_output": "project.command_output",
    "cmd_project_transcript": "project.transcript",
    "cmd_project_allowed_commands": "project.allowed_commands",
    "cmd_project_engine_tools": "project.engine_tools",
    "cmd_close_project": "project.close",
    "cmd_dictation_tidy": "tools.dictation_tidy",
    # Inline notes, Toggle Task Done and Export as HTML (2026-10-04, from
    # PlanCake): QUILL's code, shared, on QUILL's chords (rule 2).
    "cmd_add_inline_note": "notes.add_inline_note",
    "cmd_next_inline_note": "notes.next_inline_note",
    "cmd_previous_inline_note": "notes.previous_inline_note",
    "cmd_speak_inline_note": "notes.speak_inline_note",
    "cmd_delete_inline_note": "notes.delete_inline_note",
    "cmd_list_inline_notes": "notes.list_inline_notes",
    "cmd_next_highlight": "navigate.next_highlight",
    "cmd_previous_highlight": "navigate.previous_highlight",
    "cmd_list_highlights": "navigate.list_highlights",
    "cmd_toggle_task_done": "format.toggle_task_done",
    "cmd_export_html": "file.export_html",
    "cmd_export_speech_audio": "tools.read_aloud_generate_audio",
    "cmd_activity": "app.activity",
    "cmd_look_up": "tools.look_up",
    "cmd_thesaurus": "tools.thesaurus",
    "cmd_word_summary": "tools.word_summary",
    "cmd_dictionary_status": "tools.dictionary_status",
    "cmd_word_define": "tools.word_define",
    "cmd_word_explorer": "tools.word_explorer",
    "cmd_word_synonyms": "tools.word_synonyms",
    "cmd_word_simpler": "tools.word_simpler",
    "cmd_word_formal": "tools.word_formal",
    "cmd_word_vivid": "tools.word_vivid",
    "cmd_word_opposites": "tools.word_opposites",
    "cmd_word_right": "tools.word_right",
    "cmd_word_examples": "tools.word_examples",
    "cmd_word_origin": "tools.word_origin",
    "cmd_word_pronounce": "tools.word_pronounce",
    "cmd_word_rhymes": "tools.word_rhymes",
    "cmd_find_word": "tools.find_word",
    "cmd_repeat_last_result": "app.repeat_last_result",
    "cmd_say_progress": "app.say_progress",
    "cmd_ai_privacy": "tools.hosted_ai_privacy",
    "cmd_ai_sign_in": "tools.hosted_ai_sign_in",
    "cmd_ai_usage": "tools.hosted_ai_usage",
    "cmd_align_center": "format.align_center",
    "cmd_align_justify": "format.justify",
    "cmd_align_left": "format.align_left",
    "cmd_align_right": "format.align_right",
    "cmd_back_location": "navigate.back_location",
    "cmd_backup_family_settings": "file.backup_family_settings",
    "cmd_backup_settings": "tools.share_export",
    "cmd_bold": "format.bold",
    "cmd_browse_backups": "file.restore_previous_version",
    "cmd_check_updates": "tools.check_updates",
    "cmd_clear_bookmarks": "navigate.clear_numbered_bookmarks",
    "cmd_clear_copy_tray": "edit.clear_all_tray_slots",
    "cmd_close": "file.close_document",
    "cmd_clipboard_collector": "power.toggle_clipboard_collector",
    "cmd_toggle_read_only": "power.toggle_read_only_guard",
    "cmd_command_palette": "app.command_palette",
    # 2026-11-08: the Command Key and its help list, one shared module
    # (quill/ui/command_key_hosts.py), on the same keys in both (command-key.md).
    "cmd_command_key": "app.command_key",
    "cmd_what_can_i_say_here": "help.what_can_i_do_here",
    "cmd_complete_selection": "edit.complete_selection",
    "cmd_context_help": "help.context_help",
    "cmd_copy_all": "edit.copy_all",
    "cmd_copy_to_tray": "edit.copy_to_next_slot",
    "cmd_copy_to_tray_slot": "edit.copy_to_tray_slot",
    "cmd_count_occurrences": "power.count_occurrences",
    "cmd_customize_features": "help.switch_feature_profile",
    "cmd_cycle_list_style": "format.toggle_bullet_list",
    "cmd_delete_line": "format.delete_line",
    "cmd_delete_lines_containing": "power.delete_lines_containing",
    "cmd_delete_paragraph": "power.delete_paragraph",
    "cmd_delete_to_line_end": "power.delete_to_line_end",
    "cmd_delete_to_line_start": "power.delete_to_line_start",
    "cmd_demote_heading": "format.increase_heading_level",
    "cmd_describe": "format.describe_formatting",
    "cmd_describe_character": "power.describe_character",
    "cmd_describe_character_detail": "power.describe_character_detail",
    "cmd_describe_indent": "format.describe_indent_depth",
    # Windows Dictation: two commands both editors have, on the same two chords,
    # from one shared module (quill/ui/windows_dictation_commands.py). Not
    # tools.dictation_lock_toggle, which is QUILL's offline Whisper dictation --
    # a different engine that records first and transcribes afterwards.
    "cmd_dictation_settings": "tools.windows_dictation_settings",
    "cmd_dictation_recent": "tools.windows_dictation_recent",
    "cmd_dictation_words": "tools.windows_dictation_words",
    "cmd_transcribe_audio_file": "tools.windows_dictation_transcribe_file",
    "cmd_read_transcript": "tools.read_transcript",
    "cmd_open_transcriptions": "tools.windows_dictation_transcriptions",
    "cmd_cloud_transcription_setup": "tools.cloud_transcription_setup",
    # 2026-10-05, the dictation gap plan: the same shared mixins, the same chords.
    # Dictation Status is QUILL's Locked Dictation status key, which now answers
    # for live dictation whenever Locked Dictation is idle.
    "cmd_switch_dictation_language": "tools.windows_dictation_switch_language",
    "cmd_live_transcript": "tools.windows_dictation_live_transcript",
    "cmd_dictation_context": "tools.windows_dictation_context",
    "cmd_dictation_status": "tools.dictation_status",
    # 2026-10-15 (D-1): Next Phrase Is a Dictation Command, one shared handler, on
    # no key in either since F11 became the Command Key (2026-11-08).
    "cmd_dictation_command": "tools.windows_dictation_command",
    # 2026-10-15 (D-2): Review Dictation, Shift+F4 in both, one handler.
    "cmd_dictation_review": "tools.windows_dictation_review",
    "cmd_duplicate_line": "format.duplicate_line",
    "cmd_duplicate_selection": "edit.duplicate_selection",
    "cmd_editor_font": "format.editor_font",
    "cmd_exchange_point_mark": "edit.exchange_point_mark",
    "cmd_exit": "app.exit",
    "cmd_family_news": "help.family_news",
    "cmd_expand_selection": "edit.expand_selection",
    "cmd_file_format": "file.file_format",
    "cmd_find": "edit.find",
    "cmd_find_all": "edit.find_all_matches",
    "cmd_find_open_docs": "edit.find_in_open_documents",
    "cmd_find_next": "edit.find_next",
    "cmd_find_previous": "edit.find_previous",
    "cmd_focus_status_bar": "navigate.next_region",
    "cmd_forward_location": "navigate.forward_location",
    "cmd_get_help_from_support": "help.report_bug",
    "cmd_go_to_anything": "navigate.go_to_anything",
    "cmd_go_to_selection_start": "edit.go_to_start_of_selection",
    "cmd_go_to_temp_bookmark": "navigate.go_to_temp_bookmark",
    "cmd_goto_line": "navigate.go_to_line",
    "cmd_normal_text": "format.clear_formatting",
    "cmd_grow_font": "format.grow_font",
    "cmd_hard_wrap": "power.hard_wrap_lines",
    "cmd_heading_0": "format.body_text",
    "cmd_heading_1": "format.heading_1",
    "cmd_heading_2": "format.heading_2",
    "cmd_heading_3": "format.heading_3",
    "cmd_heading_4": "format.heading_4",
    "cmd_heading_5": "format.heading_5",
    "cmd_heading_6": "format.heading_6",
    "cmd_heading_organizer": "navigate.heading_organizer",
    "cmd_indent": "format.indent",
    "cmd_indentation_to_spaces": "edit.convert_indentation_to_spaces",
    "cmd_indentation_to_tabs": "edit.convert_indentation_to_tabs",
    "cmd_insert_datetime": "edit.insert_date_time",
    "cmd_insert_page_break": "format.insert_page_break",
    "cmd_insert_emoji": "edit.insert_emoji",
    "cmd_insert_html_tag": "format.insert_html_tag",
    "cmd_insert_line_break": "power.insert_line_break",
    "cmd_insert_link": "edit.insert_link",
    # Both editors since 2026-10-25, on QUILL's Ctrl+Alt+T; Trim Trailing Spaces
    # moved to QUILL's Ctrl+Alt+R, which closed the last bad.md 3.2 divergence.
    "cmd_insert_table": "format.insert_table",
    # Editing a table (quill.core.table_edit), keyless in both editors.
    "cmd_table_insert_row_below": "table.insert_row_below",
    "cmd_table_insert_column_right": "table.insert_column_right",
    "cmd_table_delete_row": "table.delete_row",
    "cmd_table_delete_column": "table.delete_column",
    "cmd_table_tidy": "table.tidy",
    # Navigate > Code (2026-11-06): the shared quill.ui.problems_commands and
    # quill.core.navigation, on the same keys in both.
    "cmd_next_block": "navigate.next_block",
    "cmd_previous_block": "navigate.previous_block",
    "cmd_next_indent": "navigate.next_indent",
    "cmd_previous_indent": "navigate.previous_indent",
    "cmd_check_this_file": "tools.check_this_file",
    "cmd_next_problem": "navigate.next_problem",
    "cmd_previous_problem": "navigate.previous_problem",
    "cmd_insert_markdown_tag": "format.insert_markdown_tag",
    "cmd_insert_special_character": "power.insert_special_character",
    "cmd_italic": "format.italic",
    "cmd_join_lines": "format.join_lines",
    "cmd_keyboard_manager": "tools.keymap_editor",
    "cmd_line_statistics": "power.compute_line_statistics",
    "cmd_list_bookmarks": "navigate.list_bookmarks",
    "cmd_list_headings": "navigate.outline_navigator",
    "cmd_list_marks": "edit.list_marks",
    "cmd_lower_case": "format.lower_case",
    "cmd_manage_abbreviations": "format.manage_abbreviations",
    "cmd_autocorrect_entries": "format.autocorrect_entries",
    "cmd_misspelling_list": "tools.misspelling_list",
    "cmd_move_line_down": "format.move_line_down",
    "cmd_move_line_up": "format.move_line_up",
    "cmd_move_section_down": "format.move_section_down",
    "cmd_select_section": "edit.select_section",
    "cmd_move_section_to": "format.move_section_to",
    "cmd_move_section_up": "format.move_section_up",
    "cmd_new": "file.new",
    "cmd_new_plain": "file.new_plain_text_document",
    "cmd_new_rich": "file.new_rich_document",
    "cmd_next_bookmark": "navigate.next_bookmark",
    "cmd_next_fold": "navigate.next_fold",
    "cmd_next_heading": "navigate.next_heading",
    "cmd_next_misspelling": "tools.next_misspelling",
    "cmd_next_window": "window.next_document",
    "cmd_next_window_mdi": "window.next_document",
    "cmd_normalize_whitespace": "edit.normalize_whitespace",
    "cmd_number_lines": "power.number_lines",
    "cmd_open": "file.open",
    "cmd_open_from_clipboard": "file.open_from_clipboard",
    "cmd_open_from_url": "file.open_url",
    "cmd_post_to_mastodon": "tools.post_to_mastodon",
    "cmd_mastodon_accounts": "tools.manage_mastodon_accounts",
    "cmd_view_mastodon_profile": "tools.view_mastodon_profile",
    "cmd_mastodon_add_user_to_list": "tools.mastodon_add_user_to_list",
    "cmd_publish_to_writefreely": "tools.publish_to_writefreely",
    "cmd_writefreely_sign_out": "tools.writefreely_sign_out",
    "cmd_publish_to_micropub": "tools.publish_to_micropub",
    "cmd_micropub_sign_out": "tools.micropub_sign_out",
    "cmd_publish_to_ghost": "tools.publish_to_ghost",
    "cmd_ghost_sign_out": "tools.ghost_sign_out",
    "cmd_document_provenance": "power.document_provenance",  # no key in either (rule 9)
    "cmd_import_convert": "file.import_convert",  # no key in either (rule 9), 2026-10-17
    "cmd_open_review_buffer": "edit.open_review_buffer",
    "cmd_outdent": "format.outdent",
    "cmd_page_setup": "file.page_setup",
    "cmd_paste_clip": "edit.open_clip_library",
    "cmd_paste_from_tray": "edit.open_copy_tray",
    "cmd_paste_plain": "edit.paste_plain_text",
    "cmd_pop_mark": "edit.pop_mark",
    "cmd_preferences": "app.preferences",
    "cmd_previous_bookmark": "navigate.previous_bookmark",
    "cmd_previous_fold": "navigate.previous_fold",
    "cmd_previous_heading": "navigate.previous_heading",
    "cmd_previous_misspelling": "tools.previous_misspelling",
    "cmd_close_other_windows": "window.close_other_documents",
    "cmd_previous_window": "window.previous_document",
    "cmd_print": "file.print",
    "cmd_promote_heading": "format.decrease_heading_level",
    "cmd_quote_lines": "edit.quote_lines",
    "cmd_redo": "edit.redo",
    # Release channels: one shared window, and no chord in any of the four
    # channel apps (rules 4 and 9; keymap.py's help.release_channel says why).
    "cmd_release_channel": "help.release_channel",
    # The User Guide (one shared module, quill.ui.guide_opener): Ctrl+Shift+F1 in both.
    "cmd_user_guide": "help.open_user_guide",
    # This version's notes and every version's, in the browser (quill.ui.whats_new).
    "cmd_whats_new": "help.whats_new",
    "cmd_changelog": "help.changelog",
    "cmd_remember_clip": "edit.keep_selection_in_clip_library",
    "cmd_remove_blank_lines": "power.remove_blank_lines",
    "cmd_remove_duplicate_lines": "edit.remove_duplicate_lines",
    "cmd_recent_documents": "file.recent_documents",
    "cmd_reopen_last_session": "file.reopen_last_session",
    "cmd_replace": "edit.replace",
    "cmd_replace_in_files": "tools.replace_in_files",
    "cmd_search_in_files": "tools.search_in_files",  # beside its twin
    "cmd_reselect": "edit.reselect",
    "cmd_restore_deletion": "edit.restore_deletion",
    "cmd_restore_family_settings": "file.restore_family_settings",
    "cmd_restore_settings": "tools.share_import",
    "cmd_reverse_lines": "edit.reverse_lines",
    "cmd_save": "file.save",
    "cmd_save_as": "file.save_as",
    "cmd_say_selection": "edit.say_selected",
    "cmd_select_block": "edit.select_block",
    "cmd_select_line": "edit.select_line",
    "cmd_select_paragraph": "edit.select_paragraph",
    "cmd_select_sentence": "edit.select_sentence",
    "cmd_select_word": "edit.select_word",
    "cmd_selection_font": "format.selection_font",
    "cmd_sentence_case": "format.sentence_case",
    "cmd_set_bookmark": "navigate.set_numbered_bookmark",
    "cmd_set_bookmark_1": "navigate.set_numbered_bookmark_1",
    "cmd_set_bookmark_2": "navigate.set_numbered_bookmark_2",
    "cmd_set_bookmark_3": "navigate.set_numbered_bookmark_3",
    "cmd_set_bookmark_4": "navigate.set_numbered_bookmark_4",
    "cmd_set_bookmark_5": "navigate.set_numbered_bookmark_5",
    "cmd_set_bookmark_6": "navigate.set_numbered_bookmark_6",
    "cmd_set_bookmark_7": "navigate.set_numbered_bookmark_7",
    "cmd_set_bookmark_8": "navigate.set_numbered_bookmark_8",
    "cmd_set_bookmark_9": "navigate.set_numbered_bookmark_9",
    "cmd_set_language": "navigate.set_language",
    "cmd_set_mark": "edit.set_mark",
    "cmd_set_temp_bookmark": "navigate.set_temp_bookmark",
    "cmd_shortcuts": "help.key_cheatsheet",
    "cmd_shrink_font": "format.shrink_font",
    "cmd_shrink_selection": "edit.shrink_selection",
    "cmd_snippet_gallery": "power.open_snippet_gallery",
    "cmd_sort_lines": "edit.sort_lines_ascending",
    "cmd_sort_lines_descending": "edit.sort_lines_descending",
    "cmd_sound_scheme": "tools.sound_events",
    "cmd_spacing_double": "format.line_spacing_double",
    "cmd_spacing_one_half": "format.line_spacing_one_and_a_half",
    "cmd_spacing_single": "format.line_spacing_single",
    "cmd_spell_review": "tools.spell_check_dialog",
    "cmd_spell_word_at_cursor": "tools.spell_check_word_at_cursor",
    "cmd_spelling_voice_settings": "tools.spelling_announcements",
    "cmd_start_selection": "edit.start_selection",
    "cmd_statistics": "tools.word_count",
    "cmd_switch_document_kind": "format.switch_document_format",
    "cmd_table_cell_above": "table.cell_above",
    "cmd_table_cell_below": "table.cell_below",
    "cmd_table_first_cell": "table.first_cell",
    "cmd_table_last_cell": "table.last_cell",
    "cmd_table_next_cell": "table.next_cell",
    "cmd_table_previous_cell": "table.previous_cell",
    "cmd_table_row_end": "table.row_end",
    "cmd_table_row_start": "table.row_start",
    "cmd_title_case": "format.title_case",
    "cmd_toggle_abbreviations": "format.toggle_abbreviation_expansion",
    "cmd_toggle_case": "format.toggle_case",
    "cmd_toggle_dark": "view.toggle_dark_mode",
    "cmd_toggle_dictation": "tools.windows_dictation_toggle",
    "cmd_toggle_extend_mode": "edit.toggle_selection_marker",
    "cmd_toggle_extend_selection_mode": "edit.toggle_extend_selection_mode",
    "cmd_toggle_fold": "edit.toggle_fold",
    "cmd_toggle_heading_announcements": "view.toggle_heading_announcements",
    "cmd_toggle_line_comment": "format.toggle_line_comment",
    "cmd_toggle_list_announcements": "view.toggle_list_announcements",
    "cmd_toggle_live_spelling": "view.toggle_spellcheck_as_you_type",
    "cmd_toggle_overwrite": "view.toggle_overwrite_mode",
    "cmd_toggle_problems_pane": "view.problems_pane",
    "cmd_problems_this_file": "view.problems_this_file",
    "cmd_problems_all_files": "view.problems_all_files",
    "cmd_parameter_hints": "edit.parameter_hints",
    "cmd_language_servers": "tools.language_servers",
    "cmd_word_prediction": "edit.word_prediction",
    "cmd_toggle_quiet_mode": "tools.sound_toggle",
    "cmd_toggle_status_bar": "view.toggle_status_bar",
    "cmd_toggle_tab_mode": "format.toggle_tab_insert_mode",
    "cmd_toggle_wrap": "view.toggle_soft_wrap",
    "cmd_trim_trailing_space": "edit.trim_trailing_whitespace",
    "cmd_tutorials": "help.tutorials",
    "cmd_undo": "edit.undo",
    "cmd_unquote_lines": "edit.unquote_lines",
    "cmd_unselect_all": "edit.unselect_all",
    "cmd_upper_case": "format.upper_case",
    "cmd_zoom_in": "view.text_size_up",
    "cmd_zoom_out": "view.text_size_down",
    "cmd_zoom_reset": "view.text_size_reset",
    **SCRIBE_EQUIVALENTS,  # Scribe for Documents, shared code (quill/ui/scribe_entry.py)
}

#: Handlers with no QUILL command id because the *control* answers the key.
#: Copy, Cut, Paste, Select All and Delete are native in both editors; a
#: command id for them would be a second implementation of a key that already
#: works.
NATIVE_IN_BOTH: frozenset[str] = frozenset({
    "cmd_copy",
    "cmd_cut",
    "cmd_delete",
    "cmd_paste",
    "cmd_select_all",
})

#: QUILL Lite verbs QUILL does not have, each a real gap or a real difference:
#:
#: * ``cmd_close_mdi`` / MDI child windows -- QUILL has tabs (bad.md 5.7).
#: * ``cmd_print_preview`` -- QUILL prints but has no preview window.
#: * ``cmd_unfold_all`` -- QUILL folds and lists folds, but cannot unfold all.
#: * ``cmd_underline`` -- QUILL's Ctrl+U is hard-coded in the char hook and has
#:   no keymap entry at all, which is why it cannot be compared (bad.md 3.1).
#: * ``cmd_collect_selection`` / ``cmd_paste_collected`` / ``cmd_clear_collected``
#:   -- QUILL's collector is a mode that writes into the document, so it has
#:   none of these verbs (C4). QUILL Lite has that mode too since 2026-10-15
#:   (``cmd_clipboard_collector``); these three are its in-app buffer.
#:
#: This set is the P1 backlog, restated as data: every entry is QUILL Lite ahead
#: of QUILL, which rule 10 does not allow to stand.
LITE_ONLY: frozenset[str] = frozenset({
    "cmd_clear_collected",
    "cmd_collect_selection",
    "cmd_close_mdi",
    "cmd_paste_collected",
    "cmd_print_preview",
    "cmd_underline",
    "cmd_unfold_all",
})


def quill_setting_for(lite_field: str) -> str:
    """QUILL's name for *lite_field*, or *lite_field* when they agree.

    Never raises, and never guesses: a field this table has never heard of is
    returned unchanged, which is correct for the thirty-odd names the two
    products already spell identically.
    """
    if lite_field in NOT_ALIASES:
        # Same-looking, different thing. Returning QUILL's name here would be
        # the one wrong answer that looks right.
        return lite_field
    return SETTINGS_ALIASES.get(lite_field, lite_field)
