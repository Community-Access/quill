"""Live, grouped cheat sheet for the QUILL key (QK-2 and QK-9).

This module is UI-agnostic: it builds a structured, screen-reader-friendly cheat
sheet of the follow-on keys available from the QUILL key prefix and inside browse
mode. The cheat sheet reflects the *active* key bindings (resolved through a
caller-supplied lookup) and *live* element counts, so the help always matches
what the user can actually do in the current document right now.

The UI layer renders the returned groups in an accessible read-only surface and
uses :func:`summarize_cheat_sheet` for the spoken announcement.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from quill.branding import QUILL_KEY_LABEL
from quill.core.forms.menu import LAYER_KEYS as FORMS_LAYER_KEYS
from quill.core.forms.menu import all_rows as forms_rows
from quill.core.wordpress.menu import LAYER_KEYS as WORDPRESS_LAYER_KEYS
from quill.core.wordpress.menu import all_rows as wordpress_rows

#: Cheat-sheet for the prefix-pending state (just after the QUILL key is pressed).
MODE_PREFIX = "prefix"
#: Cheat-sheet for browse mode (after the QUILL key, then N).
MODE_BROWSE = "browse"

#: Second keys the QUILL key handler answers itself, before the keymap is
#: consulted, so a keymap binding on one of them can never fire. N enters browse
#: mode and ? opens this cheat sheet. (A is answered first only while text is
#: selected, which is why the leader-A binding is documented as the
#: no-selection half of the pair.) G was here until 2026-10-03 and silently ate
#: the default leader G binding; a test now holds DEFAULT_KEYMAP off this set.
RESERVED_LEADER_KEYS: frozenset[str] = frozenset({"N", "?"})

#: Command ids for the structural quick-nav follow-on keys, mapped to the
#: documented default key shown when no binding is configured.
_DEFAULT_KEYS: dict[str, str] = {
    "quill.quick_nav.heading": "H",
    "quill.quick_nav.link": "A",
    "quill.quick_nav.list": "L",
    "quill.quick_nav.list_item": "I",
    "quill.quick_nav.table": "T",
    "quill.quick_nav.block_quote": "Q",
    "quill.quick_nav.bookmark": "B",
    "quill.quick_nav.code_block": "'",
    "quill.quick_nav.table_of_contents": "C",
    "quill.quick_nav.paragraph": "P",
    "quill.quick_nav.sentence": "S",
    "quill.quick_nav.block": "Tab",
    "quill.quick_nav.skip_forward": "]",
    "quill.quick_nav.skip_backward": "[",
    "quill.quick_nav.inline_note": "N",
    "quill.quick_nav.misspelling": "M",
    "quill.quick_nav.page": "F",
}


@dataclass(frozen=True)
class KeyHelpEntry:
    """A single follow-on key, its effect, and an optional live element count."""

    key: str
    description: str
    count: int | None = None


@dataclass(frozen=True)
class KeyHelpGroup:
    """A purpose-titled group of follow-on keys."""

    title: str
    entries: tuple[KeyHelpEntry, ...]


def _key_for(binding_lookup: Callable[[str], str | None], command_id: str) -> str:
    """Return the active key for a command, falling back to the documented default."""
    configured = binding_lookup(command_id)
    if configured:
        text = str(configured).strip()
        if text and "," not in text:
            return text
    return _DEFAULT_KEYS.get(command_id, "")


def _count(counts: Mapping[str, int], key: str) -> int | None:
    value = counts.get(key)
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def build_cheat_sheet(
    *,
    mode: str,
    binding_lookup: Callable[[str], str | None],
    counts: Mapping[str, int],
    selection_active: bool = False,
    quill_key_label: str = QUILL_KEY_LABEL,
    chord_map: Mapping[str, str] | None = None,
    prefix: str = "Ctrl+Shift+Grave",
) -> tuple[KeyHelpGroup, ...]:
    """Build the grouped cheat sheet for the given mode.

    ``mode`` is :data:`MODE_PREFIX` or :data:`MODE_BROWSE`. ``binding_lookup``
    resolves a command id to its active key string (or ``None``). ``counts`` maps
    count keys (``"links"``, ``"headings"``, ``"heading_level_1"`` .. ``"6"``,
    ``"lists"``, ``"list_items"``, ``"tables"``, ``"block_quotes"``,
    ``"bookmarks"``, ``"code_blocks"``, ``"paragraphs"``, ``"sentences"``) to
    live counts. Unknown counts are simply omitted.

    When ``chord_map`` is provided, the cheat sheet also lists every chord
    command bound to ``<prefix>, <second-key>``, grouped by command prefix
    in fixed order (file / edit / format / navigate / view / tools / help)
    and alphabetical within each group. ``binding_lookup`` resolves the
    active second-key for each chord command.
    """
    if mode == MODE_PREFIX:
        return _build_prefix_groups(quill_key_label, selection_active)
    if mode == MODE_BROWSE:
        groups = list(_build_browse_groups(binding_lookup, counts))
    else:
        raise ValueError(f"Unknown QUILL key help mode: {mode!r}")
    if chord_map is not None:
        groups.extend(_build_chord_groups(chord_map, prefix, binding_lookup))
    return tuple(groups)


def _build_prefix_groups(quill_key_label: str, selection_active: bool) -> tuple[KeyHelpGroup, ...]:
    entries = [KeyHelpEntry("N", "Enter browse mode")]
    entries.append(KeyHelpEntry("M", "Paste HTML clipboard as Markdown (magic paste)"))
    entries.append(KeyHelpEntry("V", "Browser Preview"))
    if selection_active:
        entries.append(KeyHelpEntry("A", "Selection actions for the current selection"))
    entries.append(KeyHelpEntry(quill_key_label, "Press again to lock browse mode"))
    entries.append(KeyHelpEntry("?", "Show this help"))
    entries.append(KeyHelpEntry("Escape", "Cancel the QUILL key"))
    return (KeyHelpGroup("QUILL key prefix", tuple(entries)),)


def _build_browse_groups(
    binding_lookup: Callable[[str], str | None],
    counts: Mapping[str, int],
) -> tuple[KeyHelpGroup, ...]:
    def entry(command_id: str, description: str, count_key: str | None) -> KeyHelpEntry:
        return KeyHelpEntry(
            _key_for(binding_lookup, command_id),
            description,
            _count(counts, count_key) if count_key else None,
        )

    def _sorted(entries: tuple[KeyHelpEntry, ...]) -> tuple[KeyHelpEntry, ...]:
        return tuple(sorted(entries, key=lambda item: item.key.lower()))

    move = KeyHelpGroup(
        "Move by structure",
        _sorted((
            entry("quill.quick_nav.heading", "Next or previous heading", "headings"),
            entry("quill.quick_nav.paragraph", "Next or previous paragraph", "paragraphs"),
            entry("quill.quick_nav.sentence", "Next or previous sentence", "sentences"),
            entry("quill.quick_nav.block", "Next or previous block", None),
        )),
    )
    jump = KeyHelpGroup(
        "Jump to elements",
        _sorted((
            entry("quill.quick_nav.link", "Next or previous link", "links"),
            entry("quill.quick_nav.list", "Next or previous list", "lists"),
            entry("quill.quick_nav.list_item", "Next or previous list item", "list_items"),
            entry("quill.quick_nav.table", "Next or previous table", "tables"),
            entry("quill.quick_nav.block_quote", "Next or previous block quote", "block_quotes"),
            entry("quill.quick_nav.bookmark", "Next or previous bookmark", "bookmarks"),
            entry("quill.quick_nav.code_block", "Next or previous code block", "code_blocks"),
            entry("quill.quick_nav.inline_note", "Next or previous inline note", None),
            entry("quill.quick_nav.misspelling", "Next or previous misspelled word", None),
            entry("quill.quick_nav.page", "Next or previous page (page breaks)", None),
            entry(
                "quill.quick_nav.table_of_contents",
                "Open the table of contents",
                "headings",
            ),
        )),
    )
    levels = KeyHelpGroup(
        "Headings by level",
        tuple(
            KeyHelpEntry(
                str(level),
                f"Next or previous level {level} heading",
                _count(counts, f"heading_level_{level}"),
            )
            for level in range(1, 7)
        ),
    )
    skip = KeyHelpGroup(
        "Skip past containers",
        _sorted((
            entry("quill.quick_nav.skip_forward", "Skip forward past a list or table", None),
            entry("quill.quick_nav.skip_backward", "Skip backward past a list or table", None),
        )),
    )
    control = KeyHelpGroup(
        "Control",
        (
            KeyHelpEntry("Shift+Escape", "Refresh the navigation cache"),
            KeyHelpEntry("?", "Show this help"),
            KeyHelpEntry("Escape", "Exit browse mode"),
        ),
    )
    return (move, jump, levels, skip, control)


#: Display order for chord-group categories. Unknown prefixes fall through to
#: "Other" so a fresh command prefix still surfaces in the cheat sheet.
_CHORD_CATEGORY_ORDER: tuple[str, ...] = (
    "file",
    "edit",
    "format",
    "navigate",
    "view",
    "tools",
    "help",
    "power",
)

#: Display title for each chord category. Keeps titles consistent with the
#: rest of the cheat sheet rather than leaking the raw command prefix.
_CHORD_CATEGORY_TITLES: dict[str, str] = {
    "file": "File",
    "edit": "Edit",
    "format": "Format",
    "navigate": "Navigate",
    "view": "View",
    "tools": "Tools",
    "help": "Help",
    "power": "Power",
}


#: Display titles for known command ids in the chord cheat sheet. Falls
#: back to the bare command id (with the prefix stripped) for any unknown
#: command so user-defined chords still surface in some recognizable form.
_CHORD_COMMAND_TITLES: dict[str, str] = {
    # Moving to a new computer: the File menu's words, as QuillVille's Tools menu says them.
    "file.backup_family_settings": "Back Up Family Settings",
    "file.restore_family_settings": "Restore Family Settings",
    # Choose Your AI (codex.md 10A.9): plain chords, titled here so the Key
    # Describer says the name a person reads in the AI menu.
    "tools.hosted_ai_which": "Which AI Am I Using",
    "tools.hosted_ai_choose": "Choose Your AI",
    "tools.hosted_ai_task": "Do a Document Task",
    "tools.ai_what_shapes": "What Shapes the AI",
    "tools.ai_answer_waiting": "Answer Waiting Request",
    "tools.ai_agent_activity": "Agent Activity",
    "tools.ai_turn_status": "Turn Status",
    "tools.ai_return_to_agent": "Return to Agent",
    "tools.hosted_ai_find_conversations": "Find in Saved Conversations",
    # The Say commands (quill/ui/say_commands.py), by their menu names, so the
    # Key Describer says what the menu says rather than a name made from the id.
    "edit.say_clipboard": "Say Clipboard",
    "edit.append_to_clipboard": "Append Selection to Clipboard",
    "navigate.say_time": "Say Time and Date",
    "window.say_windows_open": "Say Windows Open",
    # Project tasks (code.md 6.4): the two leader keys, by their menu names.
    "project.stop_agent": "Stop Agent",
    "project.undo_turn": "Undo Last Agent Turn",
    # Took the leader G on 2026-09-17 when favourite folders left the
    # three-modifier chords for the leader (bad.md §0.6, rule 7).
    "file.open_from_favorite_folder": "Open From Favourite Folder",
    # Its two managing verbs joined it there on 2026-09-17, on positions the
    # leader reclaim freed (bad.md 3.5, P1.11), together with the intake
    # report -- a once-per-file reading, not an editing-loop verb.
    "file.add_favorite_folder": "Add Favourite Folder",
    "file.remove_favorite_folder": "Remove Favourite Folder",
    "tools.document_intake_report": "Document Intake Report",
    "edit.magic_paste": "Magic Paste",
    "format.toggle_numbered_list": "Numbered List",
    # The verbosity trio, which had a chord only in the stale default profile
    # until 2026-09-17 and now has one in DEFAULT_KEYMAP (bad.md P2.6).
    "verbosity.toggle_quiet": "Toggle Quiet Mode",
    "verbosity.toggle_meeting": "Toggle Meeting Mode",
    "verbosity.undo": "Undo The Last Verbosity Change",
    "file.open_from_remote": "Open From Remote",
    "file.save_to_remote": "Save To Remote",
    "file.manage_remote_sites": "Manage Remote Sites",
    "navigate.speak_window_title": "Speak Window Title",
    "navigate.speak_full_path": "Speak Full Path",
    "navigate.speak_status_summary": "Speak Status Summary",
    "view.send_to_tray": "Send To Tray",
    "view.toggle_tab_control": "Toggle Tab Control",
    "navigate.heading_organizer": "Heading Organizer",
    "tools.read_aloud_start_pause": "Read Aloud Start / Pause",
    "tools.read_aloud_stop": "Read Aloud Stop",
    "tools.dictation_toggle": "Dictation Toggle",
    "tools.read_transcript": "Read Transcript",
    "tools.windows_dictation_transcriptions": "Progress",
    "app.say_progress": "Say Progress",
    "tools.describe_image": "Describe Image",
    "edit.copy_selection_for_email": "Copy Selection For Email",
    "app.preferences_hub": "More Preferences",
    "edit.open_review_buffer": "Review Buffer",
    "view.text_size_up": "Increase Text Size",
    "view.text_size_down": "Decrease Text Size",
    "view.text_size_reset": "Reset Text Size",
    "format.editor_font": "Editor Font",
    "format.selection_font": "Font For Selection",
    # Three leader chords whose Key Describer title was being machine-derived
    # from the command id, which is what GATE-DESCRIBE exists to catch: the
    # cheat sheet read "Play Favorite" and "Sound Enhancements" and
    # "Replace All" only because those ids happen to read cleanly, and the
    # gate cannot tell a lucky id from an authored title.
    "radio.play_favorite": "Play Favourite Station",
    "media.sound_enhancements": "Sound Enhancements",
    "edit.replace_all": "Replace All",
    "tools.sticky_note_capture": "Sticky Note Capture",
    "view.browser_preview": "Browser Preview",
    "format.switch_document_format": "Switch Document Format",
    "format.list_manager": "List Manager",
    "format.insert_html_tag": "Insert HTML Tag",
    "power.paste_html_as_markdown": "Paste HTML As Markdown",
    "power.open_snippet_gallery": "Open Snippet Gallery",
    "format.insert_snippet": "Insert Snippet",
    "format.manage_snippets": "Manage Snippets",
    "format.expand_abbreviation": "Expand Abbreviation",
    "format.manage_abbreviations": "Manage Abbreviations",
    "format.toggle_abbreviation_expansion": "Toggle Abbreviation Expansion",
    "help.context_help": "Context Help",
    # Leader W and Shift+K since 2026-11-07, by their Help menu names.
    "help.whats_new": "What's New",
    "help.changelog": "Changelog",
    "tools.open_keyboard_reference": "Open Keyboard Reference",
    "navigate.go_to_anything": "Go To Anything",
    "view.announce_contrast": "Announce Contrast",
    "edit.open_copy_tray": "Open Copy Tray",
    # Authored for GATE-DESCRIBE (2026-08-27): every default chord command
    # carries a spoken title; the derived fallback is for user-defined
    # chords only.
    "file.open_github_repository": "Open Remote GitHub Repository",
    "file.open_github_file_url": "Open Remote GitHub File URL",
    "file.github_save_back": "Save To GitHub",
    "file.github_manage_accounts": "Manage GitHub Accounts",
    "file.open_github_items": "Open GitHub Workbench",
    "tools.speech_dictate": "Dictate Into Document",
    "tools.speech_batch_export": "Batch Speech Export",
    "tools.find_recording_chapters": "Find Chapters in a Recording",
    "radio.play_pause": "Radio Play Or Pause",
    "radio.stop": "Radio Stop",
    "radio.mute_toggle": "Radio Mute Toggle",
    "radio.record_toggle": "Radio Record Toggle",
    "podcasts.play_pause": "Podcast Play Or Pause",
    "podcasts.stop": "Podcast Stop",
    "podcasts.skip_forward": "Podcast Skip Forward",
    "podcasts.skip_back": "Podcast Skip Back",
    "tools.post_to_mastodon": "Post To Mastodon",
    "file.batch_conversion": "Batch Conversion",
    "edit.expand_selection": "Expand Selection",
    "edit.shrink_selection": "Shrink Selection",
    "format.toggle_tab_insert_mode": "Toggle Tab Insert Mode",
    "github.create_repository": "Create GitHub Repository",
    "github.fork_repository": "Fork GitHub Repository",
    "github.rename_repository": "Rename GitHub Repository",
    "github.change_repository_visibility": "Change GitHub Repository Visibility",
    "github.change_default_branch": "Change GitHub Default Branch",
    "github.configure_branch_protection": "Configure GitHub Branch Protection",
    "github.delete_branch": "Delete GitHub Branch",
    "github.commit_multiple_files": "Commit Multiple Files To GitHub",
    "edit.copy_to_tray_1": "Copy To Tray 1",
    "edit.copy_to_tray_2": "Copy To Tray 2",
    "edit.copy_to_tray_3": "Copy To Tray 3",
    "edit.copy_to_tray_4": "Copy To Tray 4",
    "edit.copy_to_tray_5": "Copy To Tray 5",
    "edit.copy_to_tray_6": "Copy To Tray 6",
    "edit.copy_to_tray_7": "Copy To Tray 7",
    "edit.copy_to_tray_8": "Copy To Tray 8",
    "edit.copy_to_tray_9": "Copy To Tray 9",
    "edit.copy_to_tray_10": "Copy To Tray 10",
    "edit.copy_to_tray_11": "Copy To Tray 11",
    "edit.copy_to_tray_12": "Copy To Tray 12",
    # The WordPress keys (Ctrl+Alt+Shift+Grave, then a letter; wordpress.md 19),
    # titled as their menu rows read, from the one table both editors use.
    **{
        command_id: title.replace("&", "").removesuffix("...")
        for _path, (command_id, title, _handler) in wordpress_rows()
        if command_id in WORDPRESS_LAYER_KEYS.values()
    },
    # The Forms key on the same layer (forms/menu.py LAYER_KEYS).
    **{
        command_id: title.replace("&", "").removesuffix("...")
        for _path, (command_id, title, _handler) in forms_rows()
        if command_id in FORMS_LAYER_KEYS.values()
    },
}


def _chord_description(command_id: str) -> str:
    title = _CHORD_COMMAND_TITLES.get(command_id)
    if title:
        return title
    # The family command catalogue names a command once for every reader
    # (docs/design/command-key.md 5.5), so a row there is a better name than
    # one guessed from the id.
    from quill.core.command_catalogue import row

    spec = row(command_id)
    if spec is not None:
        return spec.title
    if "." in command_id:
        return command_id.split(".", 1)[1].replace("_", " ").title()
    return command_id


def _build_chord_groups(
    chord_map: Mapping[str, str],
    prefix: str,
    binding_lookup: Callable[[str], str | None],
) -> tuple[KeyHelpGroup, ...]:
    """Build chord-command groups (file / edit / format / ...) for the cheat sheet.

    Walks ``chord_map`` for any binding of the form ``<prefix>, <second-key>``.
    The active second-key is resolved through ``binding_lookup`` so user
    remappings show up immediately. Commands whose binding is empty or
    returns None from ``binding_lookup`` are skipped — they are effectively
    unbound and would only add clutter.
    """
    if not prefix:
        return ()
    chord_prefix = prefix.strip() + ", "
    by_category: dict[str, list[tuple[str, str]]] = {}
    for command_id, binding in chord_map.items():
        if not binding or not binding.startswith(chord_prefix):
            continue
        active = binding_lookup(command_id)
        if not active:
            continue
        text = str(active).strip()
        if not text:
            continue
        # Extract the second key (everything after the first comma) so a
        # full chord binding like "Ctrl+Shift+Grave, F" surfaces as "F"
        # in the cheat sheet. The user-facing key is the second key, not
        # the prefix.
        if "," in text:
            second_key = text.split(",", 1)[1].strip()
            if not second_key:
                continue
            text = second_key
        category = command_id.split(".", 1)[0] if "." in command_id else "other"
        by_category.setdefault(category, []).append((text, command_id))
    if not by_category:
        return ()

    groups: list[KeyHelpGroup] = []
    ordered_categories = sorted(
        by_category,
        key=lambda name: (
            _CHORD_CATEGORY_ORDER.index(name)
            if name in _CHORD_CATEGORY_ORDER
            else len(_CHORD_CATEGORY_ORDER)
        ),
    )
    for category in ordered_categories:
        title = _CHORD_CATEGORY_TITLES.get(category, category.title())
        entries = tuple(
            KeyHelpEntry(second_key, _chord_description(command_id))
            for second_key, command_id in sorted(by_category[category], key=lambda item: item[1])
        )
        groups.append(KeyHelpGroup(title, entries))
    return tuple(groups)


def format_cheat_sheet(groups: tuple[KeyHelpGroup, ...]) -> str:
    """Render the cheat sheet as plain text for an accessible read-only surface."""
    lines: list[str] = []
    for group in groups:
        lines.append(group.title)
        for item in group.entries:
            suffix = f"  ({item.count})" if item.count is not None else ""
            key = item.key or "(unbound)"
            lines.append(f"  {key}\t{item.description}{suffix}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def summarize_cheat_sheet(groups: tuple[KeyHelpGroup, ...]) -> str:
    """Return a one-line spoken summary of the cheat sheet."""
    total = sum(len(group.entries) for group in groups)
    action_word = "action" if total == 1 else "actions"
    group_word = "group" if len(groups) == 1 else "groups"
    return f"QUILL key help, {total} {action_word} in {len(groups)} {group_word}."
