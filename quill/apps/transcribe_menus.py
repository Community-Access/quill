"""QUILL Transcribe's menu bar and its tray menu.

Every enabled item shows its key (the family's menu rule). A dictation command
the editors have too shows the editors' chord -- Ctrl+F11, Alt+Shift+F10,
Ctrl+Shift+F11, Shift+F5, Alt+F9 -- read from the keymap, and QUILL
Transcribe 1.0's own key for it still works (:mod:`quill.core.transcribe.parity`).
Dictation Settings shows Ctrl+,, the family's settings key, and the editors'
Alt+Shift+F6 still opens it.
The tray menu, which
has no keys of its own, gives every row a distinct access letter instead, so a
screen-reader user can reach any row with one letter. The tray menu's commands
are bound on the menu itself, not on the frame: a tray popup routes its
commands through the menu it was handed (#1465).

The three status rows at the top of the tray menu -- what dictation is doing,
which model it uses and which profile (D-23) -- are disabled read-outs, so
arrowing past them says the state without anything to press.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.transcribe.parity import SHARED_COMMANDS, menu_key, second_keys
from quill.ui.menu_lifetime import pin_menu

__all__ = ["build_menu_bar", "build_tray_menu", "start_stop_label"]


def start_stop_label(host: Any) -> str:
    """The Start/Stop command as it should read now."""
    if host.dictation_armed():
        return "Cancel Waiting to &Start"
    return "&Stop Dictation" if host.dictation_active() else "&Start Dictation"


def _add(host: Any, menu: Any, label: str, handler: Callable[[], None]) -> Any:
    item_id = wx.NewIdRef()
    menu.Append(item_id, label)
    host.frame.Bind(wx.EVT_MENU, lambda _e: handler(), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def _check(host: Any, menu: Any, label: str, checked: bool, handler: Callable[[bool], None]) -> Any:
    item_id = wx.NewIdRef()
    menu.AppendCheckItem(item_id, label)
    menu.Check(item_id, checked)
    host.frame.Bind(wx.EVT_MENU, lambda e: handler(e.IsChecked()), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def build_menu_bar(host: Any, *, title: str, version: str) -> None:
    """File, Dictation, Model, Options, AI, Help."""
    bar = wx.MenuBar()

    shared: dict[str, Any] = {}  # method -> menu id, for the 1.0 keys (rule 5)

    def _shared(menu: Any, label: str, command_id: str) -> Any:
        """A command the editors have too, on the editors' chord (rule 2)."""
        method = SHARED_COMMANDS[command_id]
        key = menu_key(command_id)
        item_id = _add(host, menu, f"{label}\t{key}" if key else label, getattr(host, method))
        shared[method] = item_id
        return item_id

    file_menu = wx.Menu()
    _shared(file_menu, "Transcribe a &Recording...", "tools.windows_dictation_transcribe_file")
    _shared(file_menu, "Read Tran&script... (Alt+F, S)", "tools.read_transcript")
    _shared(
        file_menu,
        "Pro&gress...",
        "tools.windows_dictation_transcriptions",
    )
    _add(host, file_menu, "&Notifications...\tCtrl+Shift+N", host.open_dictation_notifications)
    file_menu.AppendSeparator()
    from quill.ui.family_backup_commands import append_family_backup_rows

    append_family_backup_rows(
        host,
        file_menu,
        app_key="transcribe",
        app_name=title,
        backup_label="&Back Up Family Settings...",
        restore_label="Rest&ore Family Settings...",
        from_keymap=True,
    )
    file_menu.AppendSeparator()
    _add(host, file_menu, "Minimize to &Tray\tCtrl+W", host.toggle_window_to_tray)
    host._append_key_items(file_menu)  # Show and Hide, Start and Stop, Command, ... Keys
    file_menu.AppendSeparator()
    _add(host, file_menu, "E&xit\tCtrl+Q", host._exit_application)
    bar.Append(file_menu, "&File")

    dictation = wx.Menu()
    host._start_item_id = _shared(
        dictation, start_stop_label(host), "tools.windows_dictation_toggle"
    )
    host._resume_item_id = _add(host, dictation, "&Resume\tCtrl+R", host.resume_dictation)
    host._here_item_id = _add(
        host, dictation, "Resume in &This Field\tCtrl+Shift+R", host.resume_in_this_field
    )
    host._discard_item_id = _add(
        host, dictation, "&Discard Held Words\tCtrl+Shift+D", host.discard_held_words
    )
    dictation.AppendSeparator()
    _add(
        host,
        dictation,
        "Use the &Built-in Model This Time\tCtrl+B",
        host.use_built_in_model_once,
    )
    _shared(dictation, "Dictation St&atus", "tools.dictation_status")
    # No chord (command-key.md decision 5), so its Alt path shows instead, as
    # Release Channel's does.
    _shared(
        dictation,
        "Next Phrase Is a Dictation Co&mmand (Alt+D, M)",
        "tools.windows_dictation_command",
    )
    _shared(dictation, "Re&view Dictation...", "tools.windows_dictation_review")
    _shared(dictation, "Recent &Phrases...", "tools.windows_dictation_recent")
    _shared(dictation, "Switch Dictation &Language", "tools.windows_dictation_switch_language")
    _shared(dictation, "My &Words and Phrases...", "tools.windows_dictation_words")
    host._commands_item_id = _add(
        host, dictation, "Dictation &Commands...\tCtrl+Shift+C", host.show_dictation_commands
    )
    dictation.AppendSeparator()
    # D-23: the profile, chosen here, from the tray, or by voice ("QUILL email mode").
    _add(host, dictation, "Dictation Pro&file...\tCtrl+Shift+F", host.choose_dictation_profile)
    host._lock_item_id = _check(
        host,
        dictation,
        "Loc&k Profile\tCtrl+Shift+L",
        host.profile_locked(),
        lambda _on: host.toggle_profile_lock(),
    )
    # D-25: a field of QUILL Transcribe's own to dictate into, and the recognition test.
    # Ctrl+Alt+P, P for practice: Ctrl+Shift+P is the family's Command Palette
    # (Help > Find a Setting or Command), and this row held it until 2026-12-14.
    _add(host, dictation, "Practice Dictatio&n...\tCtrl+Alt+P", host.open_practice)
    bar.Append(dictation, "&Dictation")

    model = wx.Menu()
    _add(host, model, "Choose &Model...\tCtrl+M", host.choose_model)
    _add(host, model, "Choose Micro&phone...\tCtrl+Shift+M", host.choose_microphone)
    _add(host, model, "Model &Library...\tCtrl+L", host.open_model_library)
    _shared(model, "Dictation &Settings...", "tools.windows_dictation_settings")
    bar.Append(model, "&Model")

    options = wx.Menu()
    from quill.platform.windows import transcribe_startup

    startup_available = (
        transcribe_startup.is_windows() and not transcribe_startup.running_portable()
    )
    host._startup_item_id = _check(
        host,
        options,
        f"Start {title} with &Windows\tCtrl+Alt+W",
        host.launch_at_startup_enabled(),
        host.set_launch_at_startup,
    )
    options.Enable(int(host._startup_item_id), startup_available)
    _check(
        host,
        options,
        "Start &minimized to the tray\tCtrl+Alt+M",
        host._settings.start_in_tray,
        lambda on: host.set_option("start_in_tray", on),
    )
    host._startup_minimized_item_id = _check(
        host,
        options,
        "S&tart minimized when Windows starts\tCtrl+Alt+L",  # startup_launch.py's label
        host.start_minimized_at_startup_enabled(),
        host.set_start_minimized_at_startup,
    )
    options.Enable(int(host._startup_minimized_item_id), startup_available)
    _check(
        host,
        options,
        f"&Close button keeps {title} running\tCtrl+Alt+C",
        host._settings.close_to_tray,
        lambda on: host.set_option("close_to_tray", on),
    )
    # The family's two notification switches (complete.md section 7). No chord:
    # set once, like the rows above them, so the Alt path shows (rule 9).
    options.AppendSeparator()
    _check(
        host,
        options,
        "&Notify When a Transcription or Model Download Finishes (Alt+O, N)",
        host._settings.notify_transcription_finished,
        lambda on: host.set_option("notify_transcription_finished", on),
    )
    _check(
        host,
        options,
        "Show Windows Notifications for Transcriptions and &Downloads (Alt+O, D)",
        host._settings.toasts_enabled,
        lambda on: host.set_option("toasts_enabled", on),
    )
    # Insert by voice (IW-TXT-4): "QUILL insert abbreviation sig", "QUILL insert
    # clip 3". Set once, so no chord: the Alt path shows (rule 9).
    options.AppendSeparator()
    _check(
        host,
        options,
        "Insert Abbreviations and Clips by &Voice (Alt+O, V)",
        host.insert_by_voice_on(),
        host.set_insert_by_voice,
    )
    # Alt+Shift+M and where the sounds play, as in every QUILL app (ui/app_sounds).
    from quill.ui import app_sounds

    options.AppendSeparator()
    app_sounds.append_menu_item(host, options)
    host._sounds_chooser_id = app_sounds.append_chooser_item(host, options, "Ctrl+Shift+S")
    bar.Append(options, "&Options")

    # Ask, Which AI, Choose Your AI and the accounts (codex.md Phase 3).
    host._append_transcribe_ai_menu(bar)

    help_menu = wx.Menu()
    _add(host, help_menu, "User &Guide\tCtrl+F1", host.open_user_guide)
    # The one-page card of the keys used most, beside the guide (#2217).
    from quill.ui.key_card import open_shell_key_card

    card = lambda: open_shell_key_card(host, "transcribe", title)  # noqa: E731
    _add(host, help_menu, "&Key Card\tAlt+Shift+/", card)
    _add(host, help_menu, "&Tutorials...\tCtrl+Alt+F1", host.open_transcribe_tutorials)  # D-25
    setup = title.replace("Transcribe", "T&ranscribe")
    _add(host, help_menu, f"Set Up {setup}...\tCtrl+Alt+S", host.open_setup)
    # This version's notes and every version's, on the keys every standalone
    # QuillVille app gives them (quill.ui.whats_new).
    from quill.ui.whats_new import CHANGELOG_MENU_LABEL, open_changelog, open_whats_new

    _add(
        host,
        help_menu,
        "&What's New\tCtrl+Shift+F1",
        lambda: open_whats_new("transcribe", title, host._announce, host=host),
    )
    _add(
        host,
        help_menu,
        CHANGELOG_MENU_LABEL,
        lambda: open_changelog("transcribe", title, host._announce),
    )
    updates_id = _add(host, help_menu, "Check for &Updates...\tCtrl+Alt+U", host.check_for_updates)
    from quill.ui.updates.shell import append_release_channel_item

    host._keep_menu_ids(append_release_channel_item(host, help_menu, "transcribe", updates_id))
    from quill.ui.menu_palette import append_palette_row
    from quill.ui.support_menu import append_get_help_item

    append_palette_row(host, help_menu)
    # Where a result said while you were elsewhere is found again (FUX-04).
    _add(host, help_menu, host._menu_label("Activit&y...", "app.activity"), host.open_activity)
    repeat = host._menu_label("Re&peat Last Result", "app.repeat_last_result")
    _add(host, help_menu, repeat, host.repeat_last_result)
    _shared(help_menu, "Say Pr&ogress", "app.say_progress")  # transcription plan 6
    append_get_help_item(
        host, help_menu, wx, source_app=title, app_version=version, app_key="transcribe"
    )
    _add(host, help_menu, f"&About {title}\tCtrl+Alt+I", host._show_about)
    bar.Append(help_menu, "&Help")

    host._windows.install(host.frame, bar)
    _install_aliases(host, shared)
    host.frame.SetMenuBar(bar)


def _install_aliases(host: Any, shared: dict[str, Any]) -> None:
    """The keys a row does not show, still answered: 1.0's Ctrl+D and Ctrl+O, and
    Alt+Shift+F6, the editors' Dictation Settings key (its row shows Ctrl+,).

    A menu row shows one key, so the second one goes in the frame's accelerator
    table, beside the Window menu's own rows (a table replaces the one before
    it, so those are folded in: ``WindowManager.accelerator_entries``).
    """
    entries = list(host._windows.accelerator_entries())
    for method, key in second_keys().items():
        item_id = shared.get(method)
        if item_id is None:
            continue
        entry = wx.AcceleratorEntry(cmd=int(item_id))
        if entry.FromString(key):
            entries.append(entry)
    host.frame.SetAcceleratorTable(wx.AcceleratorTable(entries))


def build_tray_menu(host: Any, menu: Any) -> None:
    """The tray's own rows, between the shared Show and Exit."""
    from quill.core.transcribe.models import model_name

    def add(label: str, handler: Callable[[], None], *, enabled: bool = True) -> None:
        item_id = wx.NewIdRef()
        menu.Append(item_id, label)
        menu.Enable(item_id, enabled)
        menu.Bind(wx.EVT_MENU, lambda _e: wx.CallAfter(handler), id=item_id)
        pin_menu(menu, item_id)  # the tray popup's, released with it (#4468)

    def readout(text: str) -> None:
        item_id = wx.NewIdRef()
        menu.Append(item_id, text)
        menu.Enable(item_id, False)
        pin_menu(menu, item_id)

    readout(f"State: {host.dictation_state_word()}")
    readout(f"Model: {model_name(host.engine_in_use())}")
    readout(f"Profile: {host.dictation_profile_name()}")  # D-23
    menu.AppendSeparator()
    if host.dictation_armed():
        label = "Cancel Wai&ting to Start"
    else:
        label = "Stop Dic&tation" if host.dictation_active() else "Start Dic&tation"
    add(label, host.start_or_stop_from_here)
    paused = host.dictation_paused()
    add("&Resume", host.resume_dictation, enabled=paused)
    add("Resume in This &Field", host.resume_in_this_field, enabled=paused)
    add("&Discard Held Words", host.discard_held_words, enabled=paused)
    menu.AppendSeparator()
    add("Choose &Model...", host.choose_model)
    add("Choose Micro&phone...", host.choose_microphone)
    add("Dictation Settin&gs...", host.edit_dictation_settings)
    add("Dictation Pr&ofile...", host.choose_dictation_profile)
    add("Model &Library...", host.open_model_library)
    add("Transcribe a Re&cording...", host.transcribe_a_recording)
    add("Progr&ess...", host.cmd_open_transcriptions)
    menu.AppendSeparator()
    add("&User Guide", host.open_user_guide)
    add("Chec&k for Updates...", host.check_for_updates)
