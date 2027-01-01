"""QUILL Cast's &Episode menu: what you do *with* an episode (R-MENUS, 2026-12-15).

The Episode menu used to hold 46 rows: playing, sleep, sound, bookmarks, clips,
notes, WordPress and statistics, one after another. Jeff approved the split on
15 December 2026 (``complete.md``, Transcription plan section 9): the transport
went to the new Playback menu (``podcasts_menu_playback.py``), Listening
Statistics to Tools, Lineups to View, and what stayed is the episode itself --
its chapters, your bookmarks and clips, your note, its details, and the verbs
that change what Cast keeps of it.

No command changed its key or its handler; only where it is listed. Each row is
still built by ``_area_row`` when a Customize Features area owns it, so the
Simple and Advanced profiles hide exactly what they hid before. The access
letters were re-chosen for the shorter menu, so every row has one again (B
belongs to the shared Bookmarks... row's label).
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["CastEpisodeMenuMixin"]


def _has_clips(host: Any) -> bool:
    """Whether any clip has been made; an unreadable list counts as none."""
    from quill.ui.podcasts.clip_host import store

    try:
        return bool(store(host).clips)
    except Exception:  # noqa: BLE001 - a menu is never lost to a file
        return False


class CastEpisodeMenuMixin:
    """Builds &Episode. Mixed into ``PodcastsAppFrame`` through the menu bar."""

    def _build_episode_menu(self, menu_bar: Any) -> Any:
        """Append &Episode to *menu_bar* and return it."""
        menu = wx.Menu()
        app: Any = self
        label = app._menu_label
        # The status read-out: disabled, so it is read and never pressed.
        app._now_playing_item_id = wx.NewIdRef()
        menu.Append(app._now_playing_item_id, "Podcasts: stopped")
        menu.Enable(app._now_playing_item_id, False)
        menu.AppendSeparator()
        rows: list[tuple[Any, Any]] = []

        def row(area: str, text: str, handler: Any) -> Any:
            item_id = wx.NewIdRef()
            if area:
                app._area_row(menu, area, item_id, text)
            else:
                menu.Append(item_id, text)
            rows.append((item_id, handler))
            return item_id

        row("transcripts", "Chapter &List...\tCtrl+Alt+L", lambda: app.open_podcast_chapter_list())
        from quill.ui.media.checked_chapters_dialog import supported

        if supported():
            row(
                "transcripts",
                "Pla&y Checked Chapters...\tCtrl+Alt+Shift+F5",
                lambda: app.open_podcast_checked_chapters(),
            )
        menu.AppendSeparator()
        row(
            "notes",
            label("Bookmark This &Moment", "app.bookmark_moment"),
            lambda: app.bookmark_this_moment(),
        )
        row(
            "notes",
            label("Bookmark with a &Note...", "podcasts.bookmark_note"),
            lambda: app.bookmark_with_note(),
        )
        row(
            "notes",
            label("Bookmarks in This &Episode...", "podcasts.episode_bookmarks"),
            lambda: app.open_episode_bookmarks(),
        )
        # Bookmarks... (every app's marks in one list) came from Help, where
        # nobody looking for a bookmark would go. The shared row, so its label
        # and key are Quill Radio's (quill/ui/support_menu.py).
        from quill.ui.support_menu import append_bookmarks_item

        append_bookmarks_item(app, menu, wx)
        menu.AppendSeparator()
        # Clips is Alt+Shift+C: Ctrl+Alt+Shift+P is the family's Recent Problems (rule 2).
        row("transcripts", "Make &Clip...\tCtrl+Alt+Shift+M", lambda: app.podcast_make_clip())
        # Clips already made stay reachable when the feature is switched off.
        row(
            "" if _has_clips(app) else "transcripts",
            "Clip&s...\tAlt+Shift+C",
            lambda: app.open_podcast_clips(),
        )
        menu.AppendSeparator()
        row("notes", "Add Ep&isode Note...\tCtrl+Alt+N", lambda: app.add_podcast_note())
        row(
            "notes",
            "Ab&out This Episode...\tCtrl+Shift+A",
            lambda: app.open_podcast_episode_extras(),
        )
        row(
            "",
            label("Player In&formation...", "podcasts.player_information"),
            lambda: app.podcast_player_information(),
        )
        row(
            "now_playing",
            # P is free on the Episode menu, so the letter is in the title
            # rather than appended as "(&J)", which read as a stray letter.
            label("Now &Playing...", "podcasts.now_playing"),
            lambda: app.open_now_playing(),
        )
        menu.AppendSeparator()
        mark_all_id = row(
            "",
            label("Mar&k All as Played...", "podcasts.mark_all_played"),
            lambda: app.podcast_mark_all_played(),
        )
        # Dimmed when the current show has nothing unheard (in-memory check;
        # EVT_UPDATE_UI fires far too often for a disk read).
        app.frame.Bind(
            wx.EVT_UPDATE_UI,
            lambda e: e.Enable(app.podcast_current_show_unheard() > 0),
            id=mark_all_id,
        )
        row(
            "",
            label("Start from the Be&ginning", "podcasts.start_over"),
            lambda: app.podcast_start_over(),
        )
        row("keep_episode", "Keep &This Episode\tCtrl+Alt+K", lambda: app.podcast_keep_episode())
        menu.AppendSeparator()
        # The shared WordPress code (wordpress.md 15 item 9). Ctrl+Alt+P is
        # free on Cast's bar.
        from quill.apps.podcasts_wordpress import post_selected_episode

        row(
            "share",
            "Post This Episode to &WordPress...\tCtrl+Alt+P",
            lambda: post_selected_episode(app),
        )
        from quill.ui.share_listening import post_playing_episode

        row(
            "share",
            label("Post W&hat's Playing to Mastodon...", "podcasts.post_playing"),
            lambda: post_playing_episode(app),
        )
        from quill.ui.podcasts.auphonic_handoff import MENU_LABEL as auphonic_label

        row(  # #2189: queues in Quill Converter; its own confirmation gates uploads
            "share",
            label(auphonic_label, "podcasts.process_with_auphonic"),
            lambda: app.podcast_process_with_auphonic(),
        )
        if app._cast_area_visible("scribe"):
            app._append_scribe_episode_row(menu)  # PRD 8.6, podcasts_scribe.py
        played = list(getattr(app._podcast_history, "episodes", ()) or ())
        if played and app._cast_area_visible("recently_played"):
            menu.AppendSeparator()
            app._append_podcast_recent_submenu(menu)  # absent until something has played
        for item_id, handler in rows:
            app.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
        app._keep_menu_ids(app._now_playing_item_id, *(item_id for item_id, _h in rows))
        menu_bar.Append(menu, "&Episode")
        return menu
