"""QUILL Cast's Play&back menu: the transport, on its own (R-MENUS, 2026-12-15).

Everything you press while an episode is playing: play, stop, volume, skipping,
speed, chapters, the queue run, sleep and sound, and the three sentences that
say where you are. It was the first half of a 46-row Episode menu; Jeff approved
moving it here on 15 December 2026 (``complete.md``, Transcription plan
section 9). B is the menu's letter because P is Podcasts and every other letter
of "Playback" is spent on the bar.

Speed, Sleep and Sound are submenus: four, three and four rows that belong
together, heard as one row each until you want them. No command changed its key
or its handler. A row a Customize Features area owns is still built through
``_area_row``, and a submenu whose area is off is not built at all, so a
switched-off feature is absent rather than an empty submenu.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["CastPlaybackMenuMixin"]


class CastPlaybackMenuMixin:
    """Builds Play&back. Mixed into ``PodcastsAppFrame`` through the menu bar."""

    def _build_playback_menu(self, menu_bar: Any) -> Any:
        """Append Play&back to *menu_bar* and return it."""
        app: Any = self
        label = app._menu_label
        menu = wx.Menu()
        bound: list[tuple[Any, Any]] = []

        def row(target: Any, area: str, text: str, handler: Any) -> None:
            item_id = wx.NewIdRef()
            if area:
                app._area_row(target, area, item_id, text)
            else:
                target.Append(item_id, text)
            bound.append((item_id, handler))

        def submenu(area: str, title: str, rows: tuple[tuple[str, Any], ...]) -> None:
            if not app._cast_area_visible(area):
                return  # off in Customize Features: no row, and no empty submenu
            sub = wx.Menu()
            for text, handler in rows:
                row(sub, area, text, handler)
            menu.AppendSubMenu(sub, title)

        row(menu, "", "&Play/Pause\tCtrl+P", lambda: app.podcast_toggle_play_pause())
        row(menu, "", "&Stop\tCtrl+.", lambda: app.podcast_stop())
        row(menu, "", "&Mute/Unmute\tCtrl+Alt+M", lambda: app.podcast_mute_toggle())
        row(menu, "", "Volume &Up\tCtrl+Up", lambda: app.podcast_volume_up())
        row(menu, "", "Volume &Down\tCtrl+Down", lambda: app.podcast_volume_down())
        menu.AppendSeparator()
        row(menu, "skipping", "Skip &Forward\tCtrl+Right", lambda: app.podcast_skip_forward())
        row(menu, "skipping", "Skip &Back\tCtrl+Left", lambda: app.podcast_skip_back())
        # Speed on the family's scale (0.25x up to the Fastest speed), with the
        # scope announced: the playing show's own speed if something is
        # playing, otherwise the shared default. Set Speed takes a typed speed
        # or a formula.
        submenu(
            "speed",
            "Sp&eed",
            (
                ("Speed &Up\tCtrl+Shift+Up", lambda: app.podcast_speed_up()),
                ("Speed &Down\tCtrl+Shift+Down", lambda: app.podcast_speed_down()),
                ("&Reset Speed to Normal\tCtrl+Shift+0", lambda: app.podcast_speed_reset()),
                ("&Set Speed...\tCtrl+Alt+Shift+Up", lambda: app.podcast_set_speed()),
            ),
        )
        menu.AppendSeparator()
        # Jump to a typed position (11.8): Ctrl+Alt+J, the key Quill Radio uses.
        row(
            menu,
            "",
            label("&Go to Position...", "podcasts.go_to_position"),
            lambda: app.podcast_go_to_position(),
        )
        row(menu, "", "Back to &Where I Was\tAlt+Left", lambda: app.podcast_back_to_where_i_was())
        row(
            menu,
            "skipping",
            label("Skip S&ilence", "podcasts.skip_silence"),
            lambda: app.podcast_toggle_skip_silence(),
        )
        row(
            menu, "transcripts", "&Next Chapter\tCtrl+Alt+Right", lambda: app.podcast_next_chapter()
        )
        row(
            menu,
            "transcripts",
            "P&revious Chapter\tCtrl+Alt+Left",
            lambda: app.podcast_previous_chapter(),
        )
        if app._cast_area_visible("queue"):
            app._append_queue_run_submenu(menu)  # Pla&y Queue Run (podcasts_routes.py)
        row(
            menu,
            "",
            "Stop &After This Episode\tCtrl+Alt+Shift+A",
            lambda: app.podcast_toggle_stop_after_episode(),
        )
        menu.AppendSeparator()
        submenu(
            "sleep_timer",
            "S&leep",
            (
                ("&Sleep Timer...\tCtrl+Alt+T", lambda: app.open_sleep_timer_dialog()),
                (
                    "Sleep at &End of This Episode\tCtrl+Alt+Shift+T",
                    lambda: app.sleep_timer_end_of_episode(),
                ),
                (
                    "E&xtend Sleep Timer 5 Minutes\tCtrl+Alt+X",
                    lambda: app.extend_sleep_timer_command(),
                ),
            ),
        )
        self._append_sound_submenu(menu, row)
        menu.AppendSeparator()
        row(menu, "", label("W&here Am I?", "podcasts.where_am_i"), lambda: app.say_where_am_i())
        row(
            menu,
            "",
            label("&Time Remaining", "podcasts.time_remaining"),
            lambda: app.say_time_remaining(),
        )
        row(
            menu,
            "",
            label("Say &Current Episode", "podcasts.say_now_playing"),
            lambda: app.say_now_playing(),
        )
        for item_id, handler in bound:
            app.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
        app._keep_menu_ids(*(item_id for item_id, _handler in bound))
        menu_bar.Append(menu, "Play&back")
        return menu

    def _append_sound_submenu(self, menu: Any, row: Any) -> None:
        """S&ound: enhancements, where the audio comes out, and Cast's own sounds.

        Audio Output Mode cycles stereo, mono, left ear and right ear, exactly
        as in Quill Radio (quill.core.audio.channel_mode). Audio Output Device
        says, rather than pretends, that Cast cannot route audio itself (see
        ui/media/output_device). App Sounds is the same item and key in every
        QUILL app (ui/app_sounds), and is not an area of its own, so the
        submenu is built even when the sound area is off.
        """
        app: Any = self
        from quill.ui import app_sounds

        sub = wx.Menu()
        for text, handler in (
            ("Sound &Enhancements...\tCtrl+E", lambda: app.open_podcast_sound_enhancements()),
            ("Audio Output &Mode\tCtrl+Shift+M", lambda: app.podcast_cycle_channel_mode()),
            ("Audio Output &Device...\tCtrl+Shift+K", lambda: app.podcast_choose_output_device()),
        ):
            row(sub, "sound", text, handler)
        app._keep_menu_ids(app_sounds.append_menu_item(app, sub, label="App &Sounds"))
        menu.AppendSubMenu(sub, "S&ound")
