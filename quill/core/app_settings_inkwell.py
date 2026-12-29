"""Quill Inkwell's rows of *Find a setting*: every Preferences setting it has.

Split out of :mod:`quill.core.app_settings_index` under GATE-11 when Inkwell's
learn mode, near misses, AutoCorrect everywhere, spelling alert and feedback
choice took it past the module cap; that module still exports
``INKWELL_SETTINGS`` and is where every caller reads it. The rules for a row
are there too.

No ``wx``: this is data.
"""

from __future__ import annotations

from quill.core.settings_finder import SettingEntry

__all__ = ["inkwell_settings"]


def inkwell_settings(ai_tasks: SettingEntry) -> tuple[SettingEntry, ...]:
    """Inkwell's rows, with *ai_tasks* -- the AI Task Notifications row every
    app shares -- in its place on the General page."""
    return (
        SettingEntry(
            "app.sounds",
            "App Sounds Play On",
            description="Where this app's own sounds play, or None to turn them off. "
            "Alt+Shift+M turns them off and on.",
            aliases=("sounds", "earcons", "sound card", "mute sounds", "quiet"),
        ),
        ai_tasks,
        SettingEntry(
            "inkwell.expansion_enabled",
            "Expand abbreviations in other applications",
            description="The master switch. Also Abbreviations, Ctrl+Shift+E.",
            aliases=("pause", "on", "off", "enable", "disable", "system-wide"),
        ),
        SettingEntry(
            "inkwell.start_with_windows",
            "Start Quill Inkwell with Windows",
            description="On the General page.",
            aliases=("startup", "login", "sign in", "boot", "launch"),
        ),
        SettingEntry(
            "inkwell.start_minimized_at_startup",
            "Start minimized to the tray when Windows starts",
            description="On the General page. Not offered in a portable copy.",
            aliases=("startup", "login", "sign in", "tray", "hidden", "minimized"),
        ),
        SettingEntry(
            "inkwell.start_in_tray",
            "Start minimized to the tray",
            description="On the General page.",
            aliases=("tray", "hidden", "minimized", "notification area"),
        ),
        SettingEntry(
            "inkwell.close_to_tray",
            "Close button keeps Quill Inkwell running",
            description="Closing the window leaves expansion running. On the General page.",
            aliases=("close", "tray", "exit", "keep running"),
        ),
        SettingEntry(
            "inkwell.paste",
            "Offer a copy to paste instead of typing",
            description="Offer Copy Replacement or Cancel. On the Expansion page.",
            aliases=("paste", "clipboard", "typing", "injection", "keystrokes"),
        ),
        SettingEntry(
            "inkwell.plain_time_style",
            "Plain time code types",
            description="What a time code with no style types: as before, 12-hour, 24-hour "
            "or the Windows format. On the Expansion page.",
            aliases=("time", "clock", "12-hour", "24-hour", "time style", "AM PM"),
        ),
        SettingEntry(
            "inkwell.excluded_processes",
            "Excluded Applications",
            description="Programs where expansion never runs. Its own page.",
            aliases=("exclude", "block", "never", "programs", "password"),
        ),
        SettingEntry(
            "inkwell.announce_expansions",
            "Announce every expansion",
            description="Speak a short confirmation. On the Sound and Speech page.",
            aliases=("speak", "speech", "confirm", "say"),
        ),
        SettingEntry(
            "inkwell.play_expansion_sound",
            "Play a sound when text expands",
            description="A short, soft sound after each expansion. On the Sound and Speech page.",
            aliases=("sound", "beep", "tone", "click", "quiet", "earcon"),
        ),
        SettingEntry(
            "inkwell.action_feedback",
            "When an action works",
            description="A sound, words, both or neither when an expansion is taken back, a "
            "correction is made, a clip is pasted or the library changes. A failure is always "
            "said. On the Sound and Speech page.",
            aliases=("feedback", "outcome", "sound", "speech", "undone", "refused", "silent"),
        ),
        SettingEntry(
            "inkwell.learn_mode",
            "Learn mode",
            description="A trigger you type is described, and nothing expands. Also "
            "Abbreviations, Learn Mode, Ctrl+Shift+R. On the Expansion page.",
            aliases=("learn", "describe", "practise", "practice", "key describer", "safe"),
        ),
        SettingEntry(
            "inkwell.autocorrect_everywhere",
            "Correct common typos in every program",
            description="AutoCorrect everywhere: teh becomes the, in any program. Off until "
            "you turn it on. On the Expansion page.",
            aliases=("autocorrect", "typo", "typos", "misspelling", "correct", "teh"),
        ),
        SettingEntry(
            "inkwell.near_miss_alert",
            "Play a tone for a near miss",
            description="A tone when a word is one letter away from an abbreviation; the "
            "Expand Word key then expands it. On the Sound and Speech page.",
            aliases=("near miss", "typo", "almost", "did you mean", "tone"),
        ),
        SettingEntry(
            "inkwell.near_miss_speak",
            "Say Did you mean for a near miss",
            description="With the near miss tone, also say Did you mean and the "
            "abbreviation. On the Sound and Speech page.",
            aliases=("near miss", "did you mean", "speak"),
        ),
        SettingEntry(
            "inkwell.spelling_alert",
            "Play a tone for a misspelled word",
            description="Live spelling alert: a tone when you finish a misspelled word, in "
            "any program. On the Sound and Speech page.",
            aliases=("spelling", "spell check", "misspelled", "alert", "tone"),
        ),
        SettingEntry(
            "inkwell.tray_hotkey",
            "Show and hide key",
            description="Shows and hides Quill Inkwell from any program. On the Keys page.",
            aliases=("hotkey", "shortcut", "global key", "tray", "show", "hide"),
        ),
        SettingEntry(
            "inkwell.quick_insert_hotkey",
            "Quick Insert key",
            description="Opens Quick Insert from any program. On the Keys page.",
            aliases=("hotkey", "shortcut", "global key", "insert", "pick"),
        ),
        SettingEntry(
            "inkwell.expand_now_hotkey",
            "Expand Word key",
            description="Expands the word just typed, from any program. On the Keys page.",
            aliases=("hotkey", "shortcut", "global key", "expand now", "manual"),
        ),
        SettingEntry(
            "inkwell.test_expansion_hotkey",
            "Test Expansion key",
            description="Types a test sentence where you are and says whether it arrived "
            "intact. On the Keys page.",
            aliases=("hotkey", "shortcut", "global key", "test", "check", "arrived"),
        ),
        SettingEntry(
            "inkwell.state_hotkey",
            "Inkwell Running key",
            description="Says whether Quill Inkwell is running and expanding, from any "
            "program. On the Keys page.",
            aliases=("hotkey", "shortcut", "global key", "running", "state", "status"),
        ),
        SettingEntry(
            "inkwell.clipboard_history",
            "Keep a history of what I copy",
            description="The clipboard history, off until you turn it on. On the Clipboard page.",
            aliases=("clipboard", "history", "copy", "clips", "paste recent"),
        ),
        SettingEntry(
            "inkwell.clipboard_size",
            "Entries to keep",
            description="How many entries the clipboard history keeps. On the Clipboard page.",
            aliases=("clipboard", "history size", "limit", "how many"),
        ),
        SettingEntry(
            "inkwell.clipboard_keep_days",
            "Delete unpinned entries after this many days",
            description="How long clipboard entries are kept. On the Clipboard page.",
            aliases=("clipboard", "days", "age", "expire", "retention"),
        ),
        SettingEntry(
            "inkwell.clipboard_excluded",
            "Never keep copies from these programs",
            description="Programs whose copies the history never keeps. On the Clipboard page.",
            aliases=("clipboard", "exclude", "privacy", "programs", "password"),
        ),
        SettingEntry(
            "inkwell.clipboard_patterns",
            "Skip card numbers, one-time codes, long keys",
            description="Optional patterns the history skips. On the Clipboard page.",
            aliases=("clipboard", "credit card", "code", "token", "sensitive", "privacy"),
        ),
        SettingEntry(
            "inkwell.clipboard_separators",
            "Append mode and Combine separators",
            description="What joins copies in append mode and Combine. On the Clipboard page.",
            aliases=("clipboard", "append", "combine", "separator", "join"),
        ),
        SettingEntry(
            "inkwell.clipboard_clear_after_paste",
            "Clear the clipboard after Inkwell pastes",
            description="Clears the clipboard after a paste. On the Clipboard page.",
            aliases=("clipboard", "clear", "after paste", "privacy"),
        ),
        SettingEntry(
            "inkwell.clipman_path",
            "Clipman program",
            description="Where clipman.exe is, if Inkwell cannot find it. On the Clipboard page.",
            aliases=("clipman", "path", "location"),
        ),
        SettingEntry(
            "inkwell.clipboard_keys",
            "Clipboard keys",
            description="Paste recent, clip slot and other clipboard keys. On the Keys page.",
            aliases=("clipboard", "hotkey", "shortcut", "global key", "slot", "paste recent"),
        ),
        SettingEntry(
            "inkwell.typing_suggestions",
            "Suggest abbreviations from my typing",
            description="Suggestions from your typing, off until you turn them on; turning "
            "them off deletes what was learned. On the Suggestions page.",
            aliases=("suggest", "suggestions", "learn", "phrases", "typing", "privacy"),
        ),
        SettingEntry(
            "inkwell.suggestion_programs_mode",
            "Learn in",
            description="Learn from typing in every program except those listed, or only "
            "in them. On the Suggestions page.",
            aliases=("suggestions", "programs", "only in", "except", "learn"),
        ),
        SettingEntry(
            "inkwell.suggestion_programs",
            "Programs for that choice",
            description="The programs suggestions learn in, or leave alone. On the "
            "Suggestions page.",
            aliases=("suggestions", "programs", "outlook", "word", "exclude"),
        ),
    )
