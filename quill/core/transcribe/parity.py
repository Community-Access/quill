"""QUILL Transcribe's dictation keys, against the editors' (D-14, 2026-10-13).

QUILL Transcribe runs the same dictation as QUILL and QUILL Lite, so where it
has the same command it answers the same key (family rule 2): somebody who
learned Ctrl+F11 in an editor should not have to learn Ctrl+D here. The keys
are read from :data:`quill.core.keymap.DEFAULT_KEYMAP`, never retyped, so the
menu cannot drift from the editors.

Three tables, and ``tests/unit/ui/test_dictation_parity.py`` holds every
editor dictation command to exactly one of the first and the last:

* :data:`SHARED_COMMANDS` -- the editor's command, and the QUILL Transcribe
  method its chord runs here. The menu shows the editors' chord.
* :data:`ALIASES` -- the key each of those had in QUILL Transcribe 1.0, kept as
  a second key rather than moved (rule 5): it is in the 1.0 user guide, and
  nothing else here wants it. The menu shows one key; both work.
* :data:`MENU_KEYS` -- the shared commands whose menu row shows a family key
  instead of the editors' chord. The editors' chord is then the second key
  (:func:`second_keys`), so it still works.
* :data:`DIVERGENCES` -- the editors' dictation commands QUILL Transcribe does
  not have, each with the reason, in words (rule 11). The chord stays free.

wx-free.
"""

from __future__ import annotations

__all__ = [
    "ALIASES",
    "DIVERGENCES",
    "MENU_KEYS",
    "PREFERENCES_OFF",
    "SHARED_COMMANDS",
    "chord",
    "menu_key",
    "second_keys",
]

#: The shared dictation settings QUILL Transcribe always runs with switched
#: off, and why. Empty since D-9 (2026-10-15): every setting is the editors',
#: under the editors' name and cleaned by the same loader. The wake phrase and
#: holding the key to talk were here until then; QUILL Transcribe now listens
#: for the wake phrase while another program is in front, and follows its start
#: and stop key while it is held (quill/apps/transcribe_talk.py). A setting put
#: back here needs its reason in words, and the parity test holds the rest equal.
PREFERENCES_OFF: dict[str, str] = {}

#: The editor's command id -> the QUILL Transcribe method its chord runs.
SHARED_COMMANDS: dict[str, str] = {
    # Ctrl+F11: start or stop. From the window it waits for the field you
    # switch to (the window itself is never dictated into).
    "tools.windows_dictation_toggle": "start_or_stop_from_here",
    # Alt+Shift+F6: the same Dictation Settings window as both editors.
    "tools.windows_dictation_settings": "edit_dictation_settings",
    # Alt+Shift+F10: the same My Words and Phrases window, over the same list.
    "tools.windows_dictation_words": "edit_dictation_words",
    # Shift+F11: the last twenty phrases of this run, newest first; Insert
    # Again types one into the program you go back to (transcribe_recent.py).
    "tools.windows_dictation_recent": "show_recent_phrases",
    # Ctrl+Shift+F11: English to Spanish and back, kept for next time.
    "tools.windows_dictation_switch_language": "switch_dictation_language",
    # Shift+F5: a recording into text, with dictation's models.
    "tools.windows_dictation_transcribe_file": "transcribe_a_recording",
    # Like the editors, this file picker has an access path and no default chord.
    "tools.read_transcript": "cmd_read_transcript",
    # Ctrl+Shift+PageUp: the Progress window, every long job in the background.
    "tools.windows_dictation_transcriptions": "cmd_open_transcriptions",
    # Next Phrase Is a Dictation Command (D-1), with no key since F11 became the
    # Command Key (command-key.md decision 5). The next thing said is a command; twice,
    # command mode. In another program the system-wide Command Key, empty until
    # chosen (transcribe_keys.py), does the same from the field itself.
    "tools.windows_dictation_command": "speak_a_command",
    # Shift+F4: Review Dictation (D-2), the editors' window over the
    # same shared review; Insert types into the field the session is locked to.
    "tools.windows_dictation_review": "review_dictation",
    # Alt+F9: Dictation Status (D-6), one sentence -- the state, the program,
    # the model and what is held. From another program, the system-wide
    # Dictation Status key, empty until chosen (transcribe_keys.py), says it.
    "tools.dictation_status": "speak_dictation_status",
    # Ctrl+Shift+PageDown: Say Progress, the Progress cell in words, in Help
    # beside Activity as in every app (transcription plan 6).
    "app.say_progress": "cmd_say_progress",
}

#: QUILL Transcribe method -> the key it had in 1.0, still answered (rule 5).
ALIASES: dict[str, str] = {
    "start_or_stop_from_here": "Ctrl+D",
    "transcribe_a_recording": "Ctrl+O",
}

#: Shared command id -> the key its menu row shows instead of the editors' chord.
#: Dictation Settings is QUILL Transcribe's settings window, and Ctrl+, opens
#: settings in every app in the family (qc.md X-01). It was 1.0's second key
#: until 2026-12-01; now it is the one shown, and the editors' Alt+Shift+F6 is
#: the second key, so both still work.
MENU_KEYS: dict[str, str] = {
    "tools.windows_dictation_settings": "Ctrl+,",
}

#: The editors' dictation commands that QUILL Transcribe does not have, and why.
DIVERGENCES: dict[str, str] = {
    "tools.windows_dictation_live_transcript": (
        "A live transcript writes into a new QUILL document for as long as "
        "somebody else talks. QUILL Transcribe has no documents to write one into; "
        "QUILL and QUILL Lite do."
    ),
    "tools.windows_dictation_context": (
        "Dictation Context belongs to a document, and QUILL Transcribe types into "
        "other programs' fields, whose text it never reads."
    ),
    "tools.dictation_tidy": (
        "Tidy Dictated Text rewrites text already in the document. QUILL "
        "Transcribe cannot read the other program's text (anywhere.EXTERNAL_COMMANDS), "
        "so there is nothing for it to tidy."
    ),
}


def chord(command_id: str) -> str:
    """The editors' default chord for *command_id*."""
    from quill.core.keymap import DEFAULT_KEYMAP

    return str(DEFAULT_KEYMAP[command_id])


def menu_key(command_id: str) -> str:
    """The key *command_id*'s menu row shows: its :data:`MENU_KEYS` key, else the editors'."""
    return MENU_KEYS.get(command_id) or chord(command_id)


def second_keys() -> dict[str, str]:
    """QUILL Transcribe method -> the key that also runs it without being shown.

    The 1.0 keys (:data:`ALIASES`), plus the editors' chord for every command
    whose row shows a :data:`MENU_KEYS` key instead.
    """
    keys = dict(ALIASES)
    for command_id in MENU_KEYS:
        keys[SHARED_COMMANDS[command_id]] = chord(command_id)
    return keys
