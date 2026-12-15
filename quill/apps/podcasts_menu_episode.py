"""The Episode menu's chapter, skip and speed rows, split out of ``podcasts_menu``.

Under GATE-11: ``podcasts_menu`` is at its ceiling, and "the rows that move
you around inside an episode" is one concern. The caller keeps the Next and
Previous Chapter ids because it binds them with the rest of the transport.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["append_chapter_and_speed_rows"]


def append_chapter_and_speed_rows(app: Any, episode_menu: Any, next_id: Any, prev_id: Any) -> None:
    """Append chapters, the Chapter List, skip and speed rows, and bind the new ones."""
    app._area_row(episode_menu, "transcripts", next_id, "&Next Chapter\tCtrl+Alt+Right")
    app._area_row(episode_menu, "transcripts", prev_id, "P&revious Chapter\tCtrl+Alt+Left")
    chapter_list_id = wx.NewIdRef()
    app._area_row(episode_menu, "transcripts", chapter_list_id, "Chapter &List...\tCtrl+Alt+L")
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.open_podcast_chapter_list(), id=chapter_list_id)
    # Clips is Alt+Shift+C: Ctrl+Alt+Shift+P is the family's Recent Problems (rule 2).
    make_clip_id, clips_id = wx.NewIdRef(), wx.NewIdRef()
    app._area_row(episode_menu, "transcripts", make_clip_id, "Make Clip...\tCtrl+Alt+Shift+M")
    app._area_row(episode_menu, "transcripts", clips_id, "Clips...\tAlt+Shift+C")
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_make_clip(), id=make_clip_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.open_podcast_clips(), id=clips_id)
    skip_fwd_id, skip_back_id = wx.NewIdRef(), wx.NewIdRef()
    app._area_row(episode_menu, "skipping", skip_fwd_id, "Skip &Forward\tCtrl+Right")
    app._area_row(episode_menu, "skipping", skip_back_id, "Skip &Back\tCtrl+Left")
    # Speed on the family's scale (0.25x up to the Fastest speed), from the
    # keyboard, with the scope announced -- the playing show's own speed if
    # something is playing, otherwise the shared default. The keys move by the
    # family's Speed Steps; Set Speed takes a typed speed or a formula. No
    # access key on Set Speed: every letter of it is spoken for in this menu.
    speed_up_id, speed_down_id, speed_reset_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
    set_speed_id = wx.NewIdRef()
    app._area_row(episode_menu, "speed", speed_up_id, "Sp&eed Up\tCtrl+Shift+Up")
    app._area_row(episode_menu, "speed", speed_down_id, "Speed Do&wn\tCtrl+Shift+Down")
    app._area_row(episode_menu, "speed", speed_reset_id, "Reset Speed to Normal\tCtrl+Shift+0")
    app._area_row(episode_menu, "speed", set_speed_id, "Set Speed...\tCtrl+Alt+Shift+Up")
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_set_speed(), id=set_speed_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_speed_up(), id=speed_up_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_speed_down(), id=speed_down_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_speed_reset(), id=speed_reset_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_skip_forward(), id=skip_fwd_id)
    app.frame.Bind(wx.EVT_MENU, lambda _e: app.podcast_skip_back(), id=skip_back_id)
    # Held with the other menu ids so a rebuild does not recycle them.
    app._keep_menu_ids(
        chapter_list_id,
        make_clip_id,
        clips_id,
        skip_fwd_id,
        skip_back_id,
        speed_up_id,
        speed_down_id,
        speed_reset_id,
        set_speed_id,
    )
