"""The Help rows of QUILL Lite's menu bar.

Split out of :mod:`quill.core.lite.commands` under GATE-11 when What's New
arrived, and spliced back into ``COMMANDS`` at the end, where Help sits on the
bar. The shape of every row is the table's (``menu, label, key, handler,
kind``); see that module.

Most of these rows also work with no document open: the empty window's bar
(:mod:`quill.apps.lite_shell_menu`) borrows them, so a listener who closed the
last document still reaches Help.
"""

from __future__ import annotations

HELP_ROWS: tuple[tuple[str, str, str, str, str], ...] = (
    # F1 belongs to the family's context help (quill.ui.app_context_help): it
    # answers with what *this* window is for and then what the focused control
    # does. The static key list moved to Ctrl+F1 rather than taking F1 from the
    # engine every other QuillVille app answers with.
    ("&Help", "&Help for This Window", "F1", "cmd_context_help", ""),
    # QUILL's key and id for it (rule 2; command-key.md decision 12). No access key.
    ("&Help", "What Can I Say Here?", "Ctrl+Alt+Shift+F1", "cmd_what_can_i_say_here", ""),
    # The family key for lessons, and the family window. Ctrl+Alt+F1 is what
    # Radio, Cast, Weather and QUILL answer with (bad.md P3.2).
    ("&Help", "&Tutorials...", "Ctrl+Alt+F1", "cmd_tutorials", ""),
    ("&Help", "&Keyboard Shortcuts", "Ctrl+F1", "cmd_shortcuts", ""),
    # The guides, opened by the code QUILL's Help rows use (quill/ui/guide_opener.py).
    # Open User Guide keeps QUILL's chord (rule 2): Ctrl+Shift+F1, free here. &O and
    # &I because Get Help from Support owns G in this menu (GATE-14).
    ("&Help", "&Open User Guide", "Ctrl+Shift+F1", "cmd_user_guide", ""),
    ("&Help", "Activit&y...", "Shift+F9", "cmd_activity", ""),
    ("&Help", "&Repeat Last Result", "F9", "cmd_repeat_last_result", ""),
    # Say Progress (transcription plan 6): the Activity group's third row, in every
    # app on the same chord (rule 2). Ctrl+Shift+PageDown is the spoken half of
    # Progress's Ctrl+Shift+PageUp. Free in both editors, where page keys with
    # Ctrl+Shift do nothing. The one other binding in the family is Workbench's
    # Load All (QUILL), in the Workbench window only: there Load All wins.
    ("&Help", "Say &Progress", "Ctrl+Shift+PageDown", "cmd_say_progress", ""),
    # The notification centre, which only a status cell reached until 2026-12-15
    # (complete.md section 7). No key, as in QUILL, where Tools > Customize and
    # Support > Show Notifications has none either: no chord is free in both
    # editors, and it is opened to catch up, not in the editing loop (rule 9).
    # Alt+H, N. See KEYLESS_WITH_REASON.
    ("&Help", "&Notifications...", "", "cmd_notifications", ""),
    # The family's messages for QUILL Lite (qv.md, Q-N2), on the family key every
    # app gives Family News, QUILL's included (rule 2). M: N is Notifications here.
    ("&Help", "Fa&mily News...", "Ctrl+Alt+PageDown", "cmd_family_news", ""),
    # The family item and key: Lite's users least know where else to write.
    ("&Help", "&Get Help from Support...", "Ctrl+Alt+F2", "cmd_get_help_from_support", ""),
    # This session's log on the clipboard, as a file and as its path, for a
    # support email (quill/ui/say_commands.py, shared). No key, as in QUILL: no
    # chord is free in both editors and it is pressed when something has gone
    # wrong, not in the editing loop (rule 9). Alt+H, L. See KEYLESS_WITH_REASON.
    ("&Help", "Copy &Log", "", "cmd_copy_log", ""),
    ("&Help", "Check for &Updates...", "Ctrl+Alt+U", "cmd_check_updates", ""),
    # No key (rules 4 and 9; keymap.py): Alt+H, C. See KEYLESS_WITH_REASON.
    ("&Help", "Release &Channel...", "", "cmd_release_channel", ""),
    # This version's notes, as HTML in the browser -- every QuillVille app has this
    # row (quill.ui.whats_new). No key, as in QUILL: no chord is free in both
    # editors (Ctrl+Shift+F1 is the User Guide in both), and rule 9 asks only for a
    # way in. Alt+H, W. See KEYLESS_WITH_REASON.
    ("&Help", "&What's New", "", "cmd_whats_new", ""),
    # Every version's changes, beside it (2026-12-27). Keyless for the same
    # reason; QUILL has it on its leader, Shift+E. Alt+H, E. See KEYLESS_WITH_REASON.
    ("&Help", "Chang&elog", "", "cmd_changelog", ""),
    ("&Help", "&About QUILL Lite", "Shift+F1", "cmd_about", ""),
)

__all__ = ["HELP_ROWS"]
