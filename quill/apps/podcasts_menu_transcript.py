"""QUILL Cast's &Transcript menu (R-MENUS, 2026-12-15).

Until this menu, Cast's transcript commands existed only on an episode's
context menu (``ui/podcasts/manager_verbs.py``, ``_append_transcript_items``),
so somebody who never pressed the Applications key never learned that Cast
could read a transcript at all. They stay on the context menu too; this menu
is the place a listener scanning the bar finds them.

**What they act on.** The selected episode, exactly as the context menu's rows
do; with no episode selected, the one playing. **When there is no
transcript**, the row says so rather than being dimmed: the context menu
decides by the episode's ``transcript_url``, and so does this, but a dimmed
row tells a screen-reader user nothing about why.

**Later phases add rows here** (making a transcript, speakers, timestamps,
progress: the transcription plan's section 8), so the menu is a table:
append a row to :data:`TRANSCRIPT_ROWS` and it gets its menu row, its
binding, its key from ``APP_KEYMAPS["cast"]`` and its Command Palette entry.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["TRANSCRIPT_ROWS", "CastTranscriptMenuMixin"]

#: ``(command id, label, handler name)``, in menu order. The handler is a
#: method of the frame that takes no arguments.
TRANSCRIPT_ROWS: tuple[tuple[str, str, str], ...] = (
    ("podcasts.read_transcript", "&Read Transcript...", "podcast_read_transcript"),
    ("podcasts.save_transcript", "&Save Transcript As...", "podcast_save_transcript"),
    ("podcasts.open_transcript", "Open Transcript in &Editor", "podcast_open_transcript"),
)

#: The Customize Features area that owns transcripts (core/podcasts/cast_features).
TRANSCRIPT_AREA = "transcripts"


class CastTranscriptMenuMixin:
    """Builds &Transcript and answers its rows. Mixed into ``PodcastsAppFrame``."""

    def _build_transcript_menu(self, menu_bar: Any) -> Any:
        """Append &Transcript to *menu_bar* and return it, or None when its area is off."""
        app: Any = self
        self._register_transcript_commands()
        if not app._cast_area_enabled(TRANSCRIPT_AREA):
            # Only the menu goes: the commands stay registered above, so the
            # Command Palette and Go To still find them by name.
            return None
        menu = wx.Menu()
        for command_id, label, handler_name in TRANSCRIPT_ROWS:
            item_id = wx.NewIdRef()
            menu.Append(item_id, app._menu_label(label, command_id))
            handler = getattr(self, handler_name)
            app.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
            app._keep_menu_ids(item_id)
        menu_bar.Append(menu, "&Transcript")
        return menu

    def _register_transcript_commands(self) -> None:
        """Every row in the Command Palette and Go To's command list, once."""
        app: Any = self
        if getattr(self, "_cast_transcript_registered", False):
            return
        self._cast_transcript_registered = True
        for command_id, label, handler_name in TRANSCRIPT_ROWS:
            app.commands.try_register(
                command_id,
                label.replace("&", ""),
                getattr(self, handler_name),
                app._binding_for(command_id),
            )

    # -- what the rows act on ---------------------------------------------- #

    def _transcript_episode(self) -> tuple[Any, Any] | None:
        """The selected episode, else the playing one; None after saying why."""
        app: Any = self
        pair = app._selected_episode()
        playing = pair is None
        if playing:
            state = getattr(getattr(app, "_podcast_controller", None), "state", None)
            show_id = str(getattr(state, "show_id", "") or "")
            guid = str(getattr(state, "episode_guid", "") or "")
            show = app._podcast_library.find_show(show_id) if show_id and guid else None
            episode = show.find_episode(guid) if show is not None else None
            pair = (show, episode) if episode is not None else None
        if pair is None:
            app._announce("Choose an episode, or play one, first.")
            return None
        if not getattr(pair[1], "transcript_url", ""):
            # The context menu's own test: no published transcript, no row.
            app._announce(
                "The playing episode has no transcript."
                if playing
                else "This episode has no transcript."
            )
            return None
        return pair

    def podcast_read_transcript(self) -> None:
        """Transcript > Read Transcript...: the shared reader, with its timings."""
        pair = self._transcript_episode()
        if pair is not None:
            self._on_read_transcript(*pair)  # type: ignore[attr-defined]

    def podcast_save_transcript(self) -> None:
        """Transcript > Save Transcript As..."""
        pair = self._transcript_episode()
        if pair is not None:
            self._on_save_transcript(*pair)  # type: ignore[attr-defined]

    def podcast_open_transcript(self) -> None:
        """Transcript > Open Transcript in Editor."""
        pair = self._transcript_episode()
        if pair is not None:
            self._on_open_transcript(*pair)  # type: ignore[attr-defined]
