"""QUILL Lite's command table keeps the house keyboard rules, mechanically.

``CLAUDE.md`` states the rule this file enforces: **every enabled menu item
shows a keyboard route in its label, and no two items in one menu bar may claim
the same key.** Walking a menu to discover there is no shortcut is a cost a
screen-reader user pays on every visit, and a key claimed twice means one of the
pair silently never fires.

Four checks, each for a failure that is invisible until somebody pays for it:

1. **Every item carries a key.** A keyless item is a menu-only command.
2. **No key twice.** Windows fires one of a duplicated pair and the other is
   dead, with nothing announcing the loss.
3. **No ``&`` mnemonic twice inside one menu.** Windows *cycles* focus between
   duplicate mnemonics instead of pressing, so one of the pair cannot be
   reached at all (GATE-14's rule, applied to menu items, which the source-level
   access-key gate does not see).
4. **Every key is one wx can parse.** ``wx.AcceleratorEntry`` silently drops
   what it cannot parse -- ``Ctrl+Shift+Plus`` is the known example -- leaving
   the menu advertising a key that does nothing.

The last one needs wx, so it is skipped where wx is absent; the first three are
pure data and run anywhere.
"""

from __future__ import annotations

import collections

import pytest

from quill.core.lite.commands import COMMANDS, SUBMENU_SEP, menu_titles
from quill.core.lite.shortcut_text import shortcut_text
from tests.wx_session import shared_wx_app


def _items() -> list[tuple[str, str, str, str]]:
    """``(menu, label, key, handler)`` for every real command.

    Separators are out, and so are the ``"sub"`` rows: a submenu's title names a
    menu rather than a command, so it has no key and no handler and would fail
    every check below. Its *mnemonic* is checked with the rest -- that is the
    whole reason the title is a row rather than something inferred -- which
    :func:`_labelled` is for.
    """
    return [
        (menu, label, key, handler)
        for menu, label, key, handler, kind in COMMANDS
        if kind not in {"sep", "sub"}
    ]


#: Rows that ship with no key, each with the reason (rule 8: a key or a written
#: reason). The route is the menu's own Alt path, which the access-key checks
#: below keep unique. Shrink this, never grow it without an argument.
KEYLESS_WITH_REASON: dict[str, str] = {
    "cmd_export_speech_audio": "As in QUILL, no default chord; Alt+F, H or Command Palette.",
    "cmd_backup_family_settings": "As in QUILL, keyless (rules 2/8/9): Lite File > Back Up Family "
    "Settings... or Ctrl+Shift+P Command Palette; no suitable shared chord.",
    "cmd_restore_family_settings": "As in QUILL, keyless: Lite File > Restore Family Settings... "
    "or Ctrl+Shift+P Command Palette rather than an unsafe Ctrl+Alt punctuation default.",
    "cmd_dictation_command": "Deliberately vacated (command-key.md decision 5): F11 is the "
    "Command Key now, commands only, and the command word reaches the same dictation phrases; "
    "a key beside F11 would mix commanding and dictating up again. Alt+T, D, M reaches it.",
    **{
        handler: "As in QUILL (rule 2), where Next and Previous Block have no chord either: "
        "every chord near them is taken in one editor or the other, and Navigate > Code "
        "reaches both (Alt+N, C, then N or P)."
        for handler in ("cmd_next_block", "cmd_previous_block")
    },
    "cmd_toggle_problems_pane": "As in QUILL (rule 2), where Problems Pane has no chord "
    "either: Ctrl+Shift+M is Set Mark in both editors and nothing near it was free in both "
    "(measured 2026-11-08). Shown once, it stays shown (rule 9). Alt+V, P, S.",
    **{
        handler: "As in QUILL (rule 2), where This File Only and All Open Files have no "
        "chord either; the pane's Files chooser does the same, and the choice is "
        "remembered, so it is set once (rule 9). Alt+V, P, then T or A."
        for handler in ("cmd_problems_this_file", "cmd_problems_all_files")
    },
    "cmd_parameter_hints": "As in QUILL (rule 2), where Parameter Hints has no chord "
    "either: Ctrl+Shift+. and Ctrl+Alt+Shift+Space are taken in both editors (measured "
    "2026-11-08), and Parameter hints as you type says it unasked. Alt+N, C, H.",
    "cmd_read_transcript": "As in QUILL (rule 2), Progress (Ctrl+Shift+PageUp), Alt+A reads a "
    "finished recording. Alt+T, D, E chooses another file. No letter or function key is "
    "free in both editors without taking a system or recent-file key (rule 9).",
    "cmd_cloud_transcription_setup": "As in QUILL (rule 2), where Set Up Cloud Transcription "
    "has no chord either: a window for saving a key, opened once in a while (rule 9), and "
    "Transcribe a Recording's Add a Cloud Service button reaches it too. Alt+T, A, U, T.",
    "cmd_language_servers": "As in QUILL (rule 2): a settings window visited once in a "
    "while (rule 9). Alt+N, C, L.",
    # Scribe for Documents (PRD 8.2, commands_scribe.py): as in QUILL, where none
    # has a default key either.
    **{
        handler: "As in QUILL (rule 2), where no Scribe for Documents command has a default "
        "key: each is once in a while (rule 9), reached from File > Scribe for Documents "
        "(Alt+F, B) and the Command Palette, and any can be given a key in Keyboard Manager."
        for handler in (
            "cmd_scribe_convert_file",
            "cmd_scribe_convert_this",
            "cmd_scribe_export",
            "cmd_scribe_convert_link",
            "cmd_scribe_my_documents",
            "cmd_scribe_conversions",
            "cmd_scribe_status",
            "cmd_scribe_repeat",
            "cmd_scribe_sign_in",
            "cmd_scribe_sign_out",
            "cmd_scribe_account",
            "cmd_scribe_options",
            "cmd_scribe_about",
        )
    },
    "cmd_scribe_window": "As in QUILL (rule 2), where Window > Conversions on This Computer has no "
    "default key: Alt+W, V reaches it, and so does File > Scribe for Documents > "
    "Conversions on This Computer.",
    "cmd_open_studio": "Rule 7: launching another app does not take an editor chord. "
    "Lite already uses QUILL's positional QuillVille keys for editing commands. "
    "Alt+T, Q reaches Studio when the shared release gate permits it; the user can "
    "assign a chord in Keyboard Manager.",
    "cmd_open_project_folder": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Open Project Folder: once a session, then Ctrl+3 does the work. Alt+F, J.",
    "cmd_project_task": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Do a Project Task: Ctrl+3 already opens it whenever a project is open. Alt+T, A, P.",
    "cmd_stop_agent": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Stop Agent: the task window's own Stop is Alt+T there; elsewhere Alt+E, K, S.",
    "cmd_undo_agent_turn": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Undo Last Agent Turn: Alt+U in the task window; elsewhere Alt+E, K, U.",
    "cmd_explain_agent_turn": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Explain Last Turn: Alt+X in the task window; elsewhere Alt+T, A, R.",
    "cmd_open_command_output": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Agent Command Output: Alt+O in the task window; elsewhere Alt+V, U.",
    "cmd_project_transcript": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Agent Task Transcript: Alt+R in the task window; elsewhere Alt+V, G.",
    "cmd_project_allowed_commands": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Commands Allowed in This Project: a settings list, opened rarely. Alt+T, J.",
    "cmd_project_engine_tools": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Engine Tools for This Project: a settings list, opened rarely. Alt+T, A, E.",
    "cmd_close_project": "As in QUILL (rule 2), where it has no plain key either: "
    "no chord is free in both editors (measured 2026-11-04; keymap.py lists what "
    "took each candidate), and these are the Developer profile's once-a-task "
    "commands (rule 9). "
    "Close Project: once a session at most. Alt+F, T.",
    "cmd_ai_alt_text": "As in QUILL (rule 2), where Propose Alt Text has no key either: "
    "Do a Document Task (Ctrl+3) takes the same request, and this row only types it in. "
    "Rule 9: an occasional repair pass gets a way in, not a chord -- Alt+T, A, T.",
    # Measured 2026-12-25 with the numbered Open Recent rows and every system-wide
    # key counted (quill/core/keymap_agent_insight.py): no plain chord is free in
    # both editors, and what is left is AltGr. QUILL has these on its leader (rule 6).
    "cmd_ai_find_conversations": "No plain chord is free in both editors and the rest are "
    "AltGr characters, so QUILL has it on its leader (rule 6). Find in Saved "
    "Conversations: now and then, and Alt+F in the conversation window. Alt+T, A, F.",
    "cmd_ai_what_shapes": "No plain chord is free in both editors and the rest are AltGr "
    "characters, so QUILL has it on its leader (rule 6). What Shapes the AI: a window "
    "read now and then (rule 9). Alt+T, A, S.",
    "cmd_ai_answer_waiting": "No plain chord is free in both editors and the rest are AltGr "
    "characters, so QUILL has it on its leader (rule 6). Answer Waiting Request: the task "
    "window asks in its own right; this is the way back to it. Alt+T, A, W.",
    "cmd_ai_agent_activity": "No plain chord is free in both editors and the rest are AltGr "
    "characters, so QUILL has it on its leader (rule 6). Agent Activity: the task window's "
    "Activity button is Alt+V there. Alt+T, A, V.",
    "cmd_ai_turn_status": "No plain chord is free in both editors and the rest are AltGr "
    "characters, so QUILL has it on its leader (rule 6). Turn Status: a button in the task "
    "window, and F9 repeats the last result anywhere. Alt+T, A, N.",
    "cmd_ai_find_open_tasks": "As in QUILL (rules 2, 8 and 9): an explicit same-app open-task "
    "search, no global chord. Tools > AI > Find Messages in Open Agent Tasks.",
    "cmd_ai_originating_agent_status": "As in QUILL (rules 2, 8 and 9): an explicit status "
    "of the exact originating task. Tools > AI > Originating Agent Status.",
    "cmd_ai_return_to_agent": "As in QUILL (rules 2, 8 and 9): this occasional return "
    "requires a one-use receipt from the exact idle Workbench task that opened its originating "
    "editor, not a global task switch. Its explicit menu route is Alt+T, A, G.",
    **{
        handler: "As in QUILL (rule 2), where the four Describe commands have no in-app key "
        "either: every Ctrl+Alt+Shift letter and digit is taken in one editor or the other "
        "(measured 2026-12-09), and QUILL's own key for them is a system-wide one QUILL Lite "
        f"cannot share without one of the two losing it. Alt+T, A, C, then {letter}."
        for handler, letter in (
            ("cmd_describe_screen", "S"),
            ("cmd_describe_window", "W"),
            ("cmd_describe_focus", "F"),
            ("cmd_describe_clipboard_picture", "C"),
        )
    },
    "cmd_release_channel": "Deliberately vacated 2026-10-03 in all four channel apps: "
    "Alt+Shift+F4 closed a dialog or a separate window wherever Windows read it as "
    "Alt+F4, and rule 4 fixes destructive habits first. Rule 9: once a year needs a "
    "way in, not a short chord -- Alt+H, C, and the Preferences row.",
    "cmd_document_provenance": "Reached another way, as in QUILL, where Document "
    "Provenance has no key either: it answers only for a .knobe.md file, whose result is "
    "said as the file opens. Rule 9 asks an occasional check for a way in -- Alt+F, M.",
    **{
        handler: "Reached another way: Tools > Share (Alt+T, V). QUILL's one chord "
        "for Mastodon is on its leader (Ctrl+Shift+Grave, Shift+P), which rule 6 keeps "
        "away from anything QUILL Lite reaches plainly, and rule 9 asks an occasional "
        "command for a way in, not a chord."
        for handler in (
            "cmd_post_to_mastodon",
            "cmd_mastodon_accounts",
            "cmd_view_mastodon_profile",
            "cmd_mastodon_add_user_to_list",
        )
    },
    **{
        handler: "As in QUILL (rule 2), where the WriteFreely commands are keyless too: "
        "publishing a post is occasional and opens a window that asks where it goes "
        "(rule 9). Tools > Share (Alt+T, V), then W or O."
        for handler in ("cmd_publish_to_writefreely", "cmd_writefreely_sign_out")
    },
    **{
        handler: "As in QUILL (rule 2), where the Micropub commands are keyless too: "
        "publishing a post is occasional and opens a window that asks where it goes "
        "(rule 9). Tools > Share (Alt+T, V), then M or U."
        for handler in ("cmd_publish_to_micropub", "cmd_micropub_sign_out")
    },
    **{
        handler: "As in QUILL (rule 2), where the Ghost commands are keyless too: "
        "publishing a post is occasional and opens a window that asks where it goes "
        "(rule 9). Tools > Share (Alt+T, V), then G or H."
        for handler in ("cmd_publish_to_ghost", "cmd_ghost_sign_out")
    },
    "cmd_open_from_url": "Reached another way, as in QUILL, where Open from URL has "
    "no key either: a link usually arrives on the clipboard, and Open from Clipboard "
    "(Ctrl+Alt+Shift+Enter) opens it. This row is for typing an address -- Alt+F, F.",
    "cmd_import_convert": "As in QUILL, where Import / Convert Document has no key either "
    "(rule 2; rule 9 for an occasional command): the next thing it does is ask which "
    "file, so a chord saves nothing. Alt+F, I reaches it.",
    "cmd_save_clipboard": "As in QUILL (rule 2), where it has no key either: no chord was "
    "free in both editors (measured 2026-11-06, commands_say.py), and saving the clipboard "
    "is occasional and asks for a file name next (rule 9). Alt+E, B, F.",
    "cmd_clear_clipboard": "As in QUILL (rule 2), where it has no key either: no chord was "
    "free in both editors (measured 2026-11-06), and a key that empties the clipboard "
    "by accident costs what was on it (rule 4). Alt+E, B, B.",
    "cmd_copy_log": "As in QUILL (rule 2), where it has no key either: no chord was free "
    "in both editors (measured 2026-11-06), and it is pressed when writing to support, "
    "not in the editing loop (rule 9). Alt+H, L.",
    "cmd_notifications": "As in QUILL (rule 2), where Tools > Customize and Support > Show "
    "Notifications has no key either: no chord was free in both editors (measured "
    "2026-12-15; Ctrl+Shift+N is Normal Text and Ctrl+Alt+Shift+F3 Count Occurrences), and "
    "it is opened to catch up, not in the editing loop (rule 9). Alt+H, N.",
    **{
        handler: "As in QUILL (rule 2), and as in Word, which has no keys for these either: "
        "the table's own submenu reaches them (Alt+N, T), and Tab in a table's last cell "
        "adds a row without any menu at all."
        for handler in (
            "cmd_table_insert_row_below",
            "cmd_table_insert_column_right",
            "cmd_table_delete_row",
            "cmd_table_delete_column",
            "cmd_table_tidy",
        )
    },
    "cmd_whats_new": "QUILL's key for What's New is on its leader (Ctrl+Shift+Grave, W, "
    "2026-11-07), which rule 6 keeps away from anything QUILL Lite reaches plainly; no "
    "plain chord is free in both editors -- Ctrl+Shift+F1, the standalone apps' key for "
    "it, is QUILL's User Guide. Rule 9: read once per update, so Alt+H, W is enough.",
    "cmd_changelog": "QUILL's key for the Changelog is on its leader (Ctrl+Shift+Grave, Shift+E, "
    "2026-12-27), which rule 6 keeps away from anything QUILL Lite reaches plainly; the "
    "standalone apps' key for it, Alt+Shift+F12, is Reopen Last Session in both editors. "
    "Rule 9: read when What's New is not enough, so Alt+H, E is enough.",
    "cmd_paste_file": "As in QUILL (rule 2), where it has no key either: no chord was "
    "free in both editors (measured 2026-11-07), and it asks text or paths next, so a "
    "chord would save little (rule 9). Alt+E, B, D.",
    "cmd_run_replace_job": "As in QUILL (rule 2), where it has no key either: no chord was "
    "free in both editors (measured 2026-11-07), and it asks which job next (rule 9). "
    "Alt+E, J, R.",
    "cmd_manage_replace_jobs": "As in QUILL (rule 2), where it has no key either: making "
    "and editing jobs is occasional work in a window of its own (rule 9). Alt+E, J, M.",
}


def _labelled() -> list[tuple[str, str]]:
    """``(menu, label)`` for everything that appears in a menu, titles included."""
    return [(menu, label) for menu, label, _key, _handler, kind in COMMANDS if kind != "sep"]


def _mnemonic(label: str) -> str:
    """The Alt letter *label* claims, or "" (``&&`` escapes a literal &)."""
    index = label.find("&")
    while label[index : index + 2] == "&&":
        index = label.find("&", index + 2)
    if index == -1 or index + 1 >= len(label):
        return ""
    char = label[index + 1]
    return char.upper() if char.isalnum() else ""


def test_the_table_is_not_empty_and_every_row_is_well_formed() -> None:
    """A gate that inspects nothing passes everything."""
    assert len(_items()) > 40
    for menu, label, key, handler, kind in COMMANDS:
        assert kind in {"", "check", "sep", "sub"}, (menu, label, kind)
        if kind == "sep":
            continue
        if kind == "sub":
            # A title row: no key, no handler, and the submenu it names has to
            # exist. A title pointing at nothing is a menu item that opens an
            # empty submenu, which reads as a broken app rather than an empty
            # one.
            assert (key, handler) == ("", ""), (menu, label, key, handler)
            assert f"{menu}{SUBMENU_SEP}{label}" in {row[0] for row in COMMANDS}, (
                f"{menu} offers a {label!r} submenu and no row is in it"
            )
            continue
        assert menu.startswith("&") or "&" in menu, menu
        assert label and handler, (menu, label)
        assert key or handler in KEYLESS_WITH_REASON, (menu, label)


def test_every_enabled_item_advertises_a_key() -> None:
    keyless = [
        f"{menu} > {label}"
        for menu, label, key, handler in _items()
        if not key.strip() and handler not in KEYLESS_WITH_REASON
    ]
    assert keyless == [], f"menu items with no keyboard route: {keyless}"


def test_the_keyless_reasons_are_current_and_argued() -> None:
    """An exemption for a row that has a key again, or no longer exists, is stale."""
    keys = {handler: key for _menu, _label, key, handler in _items()}
    for handler, reason in KEYLESS_WITH_REASON.items():
        assert handler in keys, f"{handler}: no such row"
        assert not keys[handler], f"{handler} has a key now; drop its exemption"
        assert len(reason) > 40 and reason.rstrip().endswith("."), handler
        assert _mnemonic(next(label for _m, label, _k, h in _items() if h == handler)), (
            f"{handler}: a keyless row needs an access letter, its only route"
        )


def _normalised_chord(key: str) -> str:
    """A chord's identity, independent of how its modifiers were spelled.

    ``Ctrl+Alt+Shift+H`` and ``Ctrl+Shift+Alt+H`` are one key to wx and to the
    keyboard, and two different strings to a set. Comparing the raw strings let
    a collision through review once, which is exactly the failure this file
    exists to prevent: a key claimed twice means one of the pair silently never
    fires, and nothing announces the loss.
    """
    parts = [part.strip().lower() for part in key.split("+") if part.strip()]
    mods = sorted(part for part in parts if part in {"ctrl", "alt", "shift", "cmd", "win"})
    rest = [part for part in parts if part not in {"ctrl", "alt", "shift", "cmd", "win"}]
    return "+".join(mods + rest)


def test_no_key_is_claimed_twice() -> None:
    spellings: dict[str, str] = {}
    duplicates: list[str] = []
    for _menu, _label, key, _handler in _items():
        if not key:
            continue  # a KEYLESS_WITH_REASON row claims nothing
        chord = _normalised_chord(key)
        if chord in spellings:
            duplicates.append(f"{spellings[chord]!r} and {key!r}")
        else:
            spellings[chord] = key
    assert duplicates == [], (
        "these keys are claimed more than once, so one of each pair never fires "
        f"(compared with modifier order ignored): {duplicates}"
    )


def test_no_access_key_is_claimed_twice_within_one_menu() -> None:
    """Windows cycles focus between duplicate mnemonics instead of pressing."""
    per_menu: dict[str, dict[str, str]] = collections.defaultdict(dict)
    collisions: list[str] = []
    for menu, label in _labelled():
        letter = _mnemonic(label)
        if not letter:
            continue
        claimed = per_menu[menu]
        if letter in claimed:
            collisions.append(f"{menu}: {claimed[letter]!r} and {label!r} both claim Alt+{letter}")
        else:
            claimed[letter] = label
    assert collisions == [], "\n".join(collisions)


def test_no_two_menus_on_the_bar_claim_the_same_alt_letter() -> None:
    letters = [_mnemonic(title) for title in menu_titles()]
    assert all(letters), f"a menu with no mnemonic: {menu_titles()}"
    assert len(set(letters)) == len(letters), f"duplicate menu-bar mnemonics: {letters}"


def test_every_handler_name_is_unique_and_looks_like_a_command() -> None:
    handlers = [handler for _m, _l, _k, handler in _items()]
    assert all(handler.startswith("cmd_") for handler in handlers), handlers
    duplicates = [h for h, n in collections.Counter(handlers).items() if n > 1]
    assert duplicates == [], f"one handler on two items: {duplicates}"


def test_every_handler_actually_exists_on_the_document_window() -> None:
    """A row naming a method nobody wrote is a menu item that crashes on use.

    The table is data and the handlers are spread across fourteen mixins, so
    nothing else connects the two: a typo, or a method that moved out during a
    GATE-11 split and was not re-mixed in, shows up only when somebody presses
    the key. There was a check like this for the Selection submenu alone
    (``test_lite_selection.py``); this is the same check for all of it.

    The status bar's Enter actions are checked here too. They are a second,
    smaller table of handler names -- ``_CELL_ACTIONS`` -- and a cell whose
    action does not exist is worse than a menu item, because the way you find
    out is by pressing Enter on a status readout.
    """
    pytest.importorskip("wx", reason="the document window needs wx")
    from quill.apps.lite_window import DocumentFrame
    from quill.apps.lite_window_status import _CELL_ACTIONS

    missing = sorted(
        f"{menu} > {label}: {handler}"
        for menu, label, _key, handler in _items()
        if not hasattr(DocumentFrame, handler)
    )
    assert missing == [], "command rows naming methods that do not exist:\n  " + "\n  ".join(
        missing
    )
    absent = sorted(
        f"status cell {cell!r}: {handler}"
        for cell, handler in _CELL_ACTIONS.items()
        if not hasattr(DocumentFrame, handler)
    )
    assert absent == [], "status cells naming methods that do not exist: " + ", ".join(absent)


def test_every_key_is_one_wx_can_actually_parse() -> None:
    """wx drops what it cannot parse, leaving a menu advertising a dead key."""
    wx = pytest.importorskip("wx", reason="wx is not installed")
    app = shared_wx_app()  # AcceleratorEntry needs an app object on some platforms
    try:
        unparsed = []
        for menu, label, key, _handler in _items():
            if not key:
                continue  # a KEYLESS_WITH_REASON row has nothing to parse
                continue  # two presses, run by the WordPress keys layer, never wx
            entry = wx.AcceleratorEntry()
            if not entry.FromString(f"item\t{key}"):
                unparsed.append(f"{menu} > {label}: {key!r}")
        assert unparsed == [], "wx cannot parse these accelerators:\n  " + "\n  ".join(unparsed)
    finally:
        del app


def test_the_shortcut_window_lists_what_is_actually_bound() -> None:
    """The key list follows the same release gate as the menu and palette."""
    from quill.core.lite.command_areas import visible_commands

    text = shortcut_text()
    for _menu, label, key, _handler, kind in visible_commands(lambda _area: True):
        if kind in {"sep", "sub"}:
            continue
        assert key in text, f"{key} ({label}) is bound but not listed"
        assert label.replace("&", "") in text, f"{label} is bound but not listed"
    # The two things the table cannot carry, because they are built per window.
    assert "Alt+1 to Alt+9" in text
    assert "Alt+Shift+1 to Alt+Shift+8" in text
    # And the one fact about rich mode that saves a support email.
    assert "20, 16, 14, 12, 11.5" in text


def test_f1_is_the_context_help_key_and_the_key_list_moved_off_it() -> None:
    """Every app in the family answers F1 with what this window is for."""
    by_key = {key: handler for _m, _l, key, handler in _items()}
    assert by_key["F1"] == "cmd_context_help"
    assert by_key["Ctrl+F1"] == "cmd_shortcuts"
