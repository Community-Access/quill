"""QuillVille's menu accelerators (``APP_KEYMAPS["quillville"]``).

Kept apart from ``quill/core/app_keymaps.py`` under GATE-11, as Radio's and
Weather's rows are: ``app_keymaps`` still owns the table; this module only holds
QuillVille's rows and the reasons for them (``quillville-hub.md`` section 8:
every command has a key, rule 8).

QuillVille has no editor, so Microsoft's keys for the same verbs win where
there is one (rule 1): Ctrl+O Open, Ctrl+F the search, F5 Refresh, Ctrl+W to the
tray, Ctrl+Q Exit. The family's own keys for the family's own rows (rule 2):
Ctrl+F1 the User Guide, Ctrl+Shift+F1 What's New, Ctrl+Alt+U Check for Updates,
Ctrl+Alt+I About -- as in QUILL Transcribe. The rest are Ctrl or Ctrl+Shift
letters and digits, deliberately not Ctrl+Alt: the window has a search box, and
on an AltGr keyboard Ctrl+Alt+letter is a character somebody types there.

Enter and Delete in the app list are the list's own keys (Open, and Uninstall
after a question), never menu accelerators: an accelerator would take Enter and
Delete away from the search box as well.
"""

from __future__ import annotations

QUILLVILLE_KEYMAPS: dict[str, str] = {
    "quillville.to_tray": "Ctrl+W",
    "quillville.exit": "Ctrl+Q",
    "quillville.view_all": "Ctrl+Shift+1",
    "quillville.view_installed": "Ctrl+Shift+2",
    "quillville.view_updates": "Ctrl+Shift+3",
    "quillville.view_not_installed": "Ctrl+Shift+4",
    "quillville.refresh": "F5",
    # The family's status bar (F6 reaches it, in the window's own key handler):
    # View > Status Bar on QUILL's and QUILL Lite's key (Notepad's View > Status
    # Bar), and Read Status Bar on QUILL Player's.
    "quillville.toggle_status_bar": "Alt+Shift+B",
    "quillville.read_status_bar": "Shift+F6",
    # Alt, not Ctrl: Ctrl+3, Ctrl+4 and Ctrl+8 are the family's AI chords in
    # every app with an AI menu, and an app may give them no other meaning
    # (test_main_frame_hosted_ai.py). Alt+digit is no menu's access key.
    "quillville.page_apps": "Alt+1",
    "quillville.page_whats_new": "Alt+2",
    "quillville.page_notifications": "Alt+3",
    # The Notifications page's Messages list (Jeff, 2026-12-26: "a way to clear
    # notifications"). Delete on the list is the list's own key, as on the app
    # list; the menu rows take Ctrl+D, Outlook's key for deleting the selected
    # message (rule 1), and its Ctrl+Shift sibling for every read one. Restore
    # is Ctrl+Shift+Z, the family's redo-shaped "put it back", and Show Cleared
    # is Ctrl+Shift+V for View -- occasional, so a key and not a short one (rule 9).
    "quillville.news_clear": "Ctrl+D",
    "quillville.news_clear_read": "Ctrl+Shift+D",
    "quillville.news_restore": "Ctrl+Shift+Z",
    "quillville.news_show_cleared": "Ctrl+Shift+V",
    "quillville.app_launch": "Ctrl+O",
    "quillville.app_install": "Ctrl+I",
    "quillville.app_update": "Ctrl+U",
    "quillville.update_all": "Ctrl+Shift+U",
    "quillville.app_repair": "Ctrl+R",
    # Destructive, and confirmed: a three-key chord, never bare Delete (rule 4).
    "quillville.app_uninstall": "Ctrl+Shift+Delete",
    "quillville.app_whats_new": "Ctrl+Shift+N",
    "quillville.app_user_guide": "Ctrl+Shift+G",
    # qv.md 2, the rest of one app's commands: occasional, so Ctrl+Shift letters
    # named for the verb where one was free (rule 9) -- installEd, porTable (P is
    # the shell's Find a Setting or Command), Channel, Folder, Link.
    "quillville.app_install_installed": "Ctrl+Shift+E",
    "quillville.app_install_portable": "Ctrl+Shift+T",
    "quillville.app_channel": "Ctrl+Shift+C",
    "quillville.app_folder": "Ctrl+Shift+F",
    "quillville.app_copy_link": "Ctrl+Shift+L",
    "quillville.find_app": "Ctrl+F",
    # Once-a-year commands get a key, not a short one (rule 9).
    "quillville.backup": "Ctrl+Shift+B",
    "quillville.restore": "Ctrl+Shift+R",
    "quillville.check_family": "Ctrl+Shift+H",
    "quillville.data_folder": "Ctrl+Shift+O",
    # Tools > Emergency Removal: rare and far-reaching, so a three-key chord
    # (rule 4) that opens an explanation first; the tool itself asks again
    # before it changes anything. X for "remove", a letter still free (rule 9).
    "quillville.emergency_removal": "Ctrl+Shift+X",
    "quillville.check_automatically": "Ctrl+Shift+A",
    "quillville.install_automatically": "Ctrl+Shift+I",
    "quillville.start_with_windows": "Ctrl+Shift+W",
    # The welcome's two defaults (qv.md 1a), on Options: K and Y, letters still
    # free (rule 9: a key, not a short one).
    "quillville.default_portable": "Ctrl+Shift+K",
    "quillville.default_beta": "Ctrl+Shift+Y",
    # Options > Show Each Installer's Full Setup Window (2026-12-29): every setup
    # runs quietly unless this is on. Rare, so a key and not a short one (rule 9):
    # J, a letter still free (S would be Save As, which QuillVille does not have).
    "quillville.show_setup_window": "Ctrl+Shift+J",
    "quillville.user_guide": "Ctrl+F1",
    # Help > Key Card (#2217): the key it has in every app of the family.
    "quillville.key_card": "Alt+Shift+/",
    # Help > Notifications: the family's key for it (Radio's and Cast's), where
    # every message QuillVille records is found again (qv.md, Q-N1).
    "app.notifications": "Ctrl+Alt+Shift+F3",
    # Help > Welcome Again (qv.md 1a): once in a while, so an F-key (rule 9).
    "quillville.welcome": "Ctrl+Shift+F3",
    # Help > What's New is this version's notes; Help > Changelog every version's,
    # on the family's key for it (quill.ui.whats_new.CHANGELOG_MENU_LABEL).
    "quillville.changelog": "Ctrl+Shift+F1",
    "quillville.full_changelog": "Alt+Shift+F12",
    "quillville.check_updates": "Ctrl+Alt+U",
    "quillville.about": "Ctrl+Alt+I",
}
