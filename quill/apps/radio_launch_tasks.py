"""Everything Quill Radio does *after* its window is up.

Five things happen at the end of a launch, and every one of them is deferred
through ``wx.CallAfter`` for the same reason: a launch is not the moment to
seize focus a screen reader has not settled on yet, and it is not the moment
to wait on a network. Doing them inline would make the window appear late and
speak over itself when it did.

They are ordered, and the order is the argument:

1. **The data folder**, if it moved at this launch, or looks in use on another
   computer. Spoken, because it is news about where things are rather than
   something to act on now.
2. **Media health**, when this installation has lost the engine that plays
   Ogg/Opus/HLS or the one that records. Spoken for the same reason, and
   silent on a healthy install by design (#259).
3. **The startup window**, whichever one the listener chose -- or none. When
   Quill Radio was started *with files* (File Explorer's Open with, or a
   double-click once it is the media player), those files play instead.
4. **The first-run flow**, modal, because on a genuinely first launch it is
   the whole content of the window and Skip leaves in one keystroke. It comes
   after the startup window so it opens over a settled app rather than racing
   one.
5. **The subscribed-feed check**, which is armed rather than run: the monitor
   has to exist before Preferences can re-apply its cadence.
6. **Reminders**, armed the same way and for the same reason -- plus one look
   straight away, which is what makes a reminder that came due while the app
   was closed still get said.
7. **Stale launch entries** -- "start with Windows" and the recording wake
   written by an older build -- rewritten off the UI thread, and only when
   they exist.

Extracted from ``apps/radio.py`` under GATE-11.
"""

from __future__ import annotations

from typing import Any


def schedule(app: Any, wx: Any, *, safe_mode: bool = False) -> Any:
    """Queue the launch tasks and return the feed monitor the app must keep.

    The monitor is returned rather than stashed on *app* from here, so the
    frame's attribute is assigned where every other attribute of it is and a
    reader of ``__init__`` can still see what the app owns.
    """
    from quill.apps import radio_podcast_refresh
    from quill.apps.radio_startup_window import open_startup_window
    from quill.ui.data_folder_dialog import surface_data_folder_startup
    from quill.ui.radio.first_run_dialog import maybe_run_first_run
    from quill.ui.radio.media_preflight import surface_media_health_startup

    wx.CallAfter(surface_data_folder_startup, app)
    wx.CallAfter(surface_media_health_startup, app)
    # 3. Files Quill Radio was opened with (Open with, a double-click) play in
    #    place of the startup window: they are what this launch is for.
    import sys

    from quill.core.radio.opened_files import parse_argv
    from quill.ui.radio.opened_files_ui import open_launch_files

    launch = parse_argv(sys.argv[1:])
    if launch.paths:
        wx.CallAfter(open_launch_files, app, launch)
    else:
        wx.CallAfter(open_startup_window, app)
        # The Lineup pinned with Start Here, in front of the main window (which
        # is untouched). Files opened with Radio win: they are what this launch
        # is for. First run wins too; open_start_lineup checks.
        from quill.ui.radio.lineups_commands import open_start_lineup

        wx.CallAfter(open_start_lineup, app)
    wx.CallAfter(maybe_run_first_run, app)
    # 4b. The one question about Project Gutenberg's audiobook list, while it is
    #     not downloaded yet; it waits for the welcome above to close.
    if not safe_mode:
        from quill.ui.radio.gutenberg_shelf_ui import maybe_ask_at_launch

        wx.CallAfter(maybe_ask_at_launch, app)
    # Shared family choices newer than Radio's own, adopted and said, as Cast
    # does at its launch (qc.md X-05; plan.md, shared desktop settings review).
    from quill.ui.family_sharing import at_launch

    wx.CallAfter(at_launch, app, "radio", app._radio_history)
    # The previous session's closing failure, said once, with its Retry (F-06).
    from quill.apps.radio_shutdown import radio_launch_notice

    wx.CallAfter(radio_launch_notice, app)
    # A settings file with numbers Radio could not use (Infinity, NaN), kept
    # beside itself when it was read: said once, naming the copy.
    from quill.core.settings_recovery import announce_later

    announce_later("Quill Radio", app._announce, wx.CallAfter)
    # 6. **Reminders**, armed here for the same reason the feed check is: the
    #    timer has to exist before anything can set one, and its first look is
    #    what makes a reminder missed while the app was closed still speak.
    from quill.ui.radio import calendar_wiring

    app._reminder_monitor = calendar_wiring.install_reminders(app, wx)
    # 7. **Stale launch entries**, repaired in the background: shared-runtime
    #    builds before 3.0.1 wrote "start with Windows" and the recording wake
    #    as the bare runtime exe, which runs no app (2026-09-27).
    if not safe_mode:
        from quill.platform.windows import launch_heal, radio_startup, recording_wake_task

        launch_heal.heal_in_background(
            getattr(app, "_task_manager", None),
            radio_startup.heal_launch_at_startup,
            recording_wake_task.heal_registered_task,
        )
    return radio_podcast_refresh.install(app, wx, safe_mode=safe_mode)


def register_surfaces(app: Any) -> None:
    """Register the surfaces that are neither menus nor launch tasks.

    Bookmarks (4.3) and the ACB Media schedule (section 6) each need two
    things done at the same moment -- commands registered, and the app told
    what it plays or can reopen -- and both have to happen after the command
    registry exists. One call because "which extra surfaces does Quill Radio
    have?" should have one answer in one place, and because ``radio.py`` is at
    its GATE-11 ceiling and is not improved by knowing either answer.
    """
    import wx

    from quill.apps import radio_main_keys
    from quill.ui.radio import bookmarks_wiring, calendar_wiring

    bookmarks_wiring.register(app)
    calendar_wiring.register(app)
    # What's New (todo P3 Radio extras 8): one key, what arrived meanwhile.
    from quill.ui.radio import whats_new_wiring

    whats_new_wiring.register(app)
    # Refresh Audiobook List: Project Gutenberg's list, downloaded on request.
    from quill.ui.radio import gutenberg_shelf_ui

    gutenberg_shelf_ui.register(app)
    # Add an Audiobook Collection: LibriVox books as podcasts, shared with Cast.
    from quill.ui.radio import audiobook_collections_wiring

    audiobook_collections_wiring.register(app)
    # System-wide keys the listener gave favourites (xradio2 4.9); none by default.
    from quill.ui.radio import favorite_hotkeys_ui

    favorite_hotkeys_ui.register_all(app, wx)
    # A background station or a mirror on another device (xradio2 4.6, 4.7).
    from quill.ui.radio import second_output_ui

    second_output_ui.register(app)
    # Station Details: search and read the signed station pack (todo P2 #33).
    from quill.ui.radio import station_details_dialog

    station_details_dialog.register(app)
    # Make Quill Radio My Media Player (2026-10-04): standalone only, because
    # it registers *this* program, and embedded QUILL is a different one.
    from quill.ui.radio import media_player_registration

    media_player_registration.register(app)
    # Ask and the family's AI (codex.md Phase 3; quill/ui/radio/radio_ai_host.py).
    app._register_radio_ai_commands()
    # Alt+1..0, Stop and Ctrl+Shift+O: keys the main window answers that no
    # menu item carries, so no accelerator did either (2026-09-25).
    radio_main_keys.install(app, wx)


def append_calendar_menu(app: Any, menu: Any, wx: Any) -> None:
    """The ACB Media schedule's three items, fenced by a separator.

    **On the Community menu** since 2026-08-24. They were on Station, on the
    argument that a schedule is about what is *on*; but Station is the menu of
    everything this app can tune, and it had grown past twenty items, while the
    Community menu is precisely "places this community already goes, brought
    inside the app" -- which is what an ACB Media schedule is.

    The separator is only added when the menu already has something above, so
    the caller's empty menu opens on a row rather than on a rule.
    """
    from quill.ui.radio import acb_podcasts_wiring, calendar_wiring, community_picks_wiring

    # Ask first (2026-09-29, as Ask QUILL Radio): it is the row that answers a
    # question in words, and it already knows what is playing. Then the AI
    # submenu: Which AI, Choose Your AI, the accounts, Usage (codex.md Phase 3).
    if menu.GetMenuItemCount():
        menu.AppendSeparator()
    app._append_radio_ai_rows(menu)
    menu.AppendSeparator()
    calendar_wiring.append_menu_items(app, menu, wx)
    # What's New sits beside What Is On Now: one asks what is broadcast, the
    # other what arrived while you were away.
    from quill.ui.radio import whats_new_wiring

    whats_new_wiring.append_menu_item(app, menu, wx)
    # Beside the schedule, because they are the same question asked of the same
    # broadcaster: what is on live, and what can I keep. Both are "places this
    # community already goes, brought inside the app".
    acb_podcasts_wiring.append_menu_item(app, menu, wx)
    # The wider curated list, and the way to add to it. Last, because ACB is
    # what most people came for and the general list is the "what else?".
    menu.AppendSeparator()
    community_picks_wiring.append_menu_items(app, menu, wx)
    # Beside Community Picks: both are lists somebody gathered for you.
    from quill.ui.radio import audiobook_collections_wiring

    audiobook_collections_wiring.append_menu_item(app, menu, wx)
