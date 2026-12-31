"""QUILL Cast's &Transcript menu (R-MENUS, 2026-12-15).

Until this menu, Cast's transcript commands existed only on an episode's
context menu (``ui/podcasts/manager_verbs.py``, ``_append_transcript_items``),
so somebody who never pressed the Applications key never learned that Cast
could read a transcript at all. They stay on the context menu too; this menu
is the place a listener scanning the bar finds them.

**What they act on.** The selected episode, exactly as the context menu's rows
do; with no episode selected, the one playing. Both saved and published transcripts are available.
The menu is a table:
append a row to :data:`TRANSCRIPT_ROWS` and it gets its menu row, its
binding, its key from ``APP_KEYMAPS["cast"]`` and its Command Palette entry.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import wx

from quill.core.transcription import reader_store
from quill.ui.transcript_reader_commands import time_description, with_time

__all__ = ["TRANSCRIPT_ROWS", "CastTranscriptMenuMixin"]

#: ``(command id, label, handler name)``, in menu order. The handler is a
#: method of the frame that takes no arguments.
TRANSCRIPT_ROWS: tuple[tuple[str, str, str], ...] = (
    (
        "podcasts.make_transcript",
        "Transcri&be Episode...",
        "podcast_make_transcript",
    ),
    (
        "podcasts.make_chapter_transcript",
        "Make a Transcript of This &Chapter...",
        "podcast_make_chapter_transcript",
    ),
    ("podcasts.read_transcript", "&Read Transcript...", "podcast_read_transcript"),
    ("podcasts.save_transcript", "&Save Transcript As...", "podcast_save_transcript"),
    ("podcasts.open_transcript", "Open Transcript in &Editor", "podcast_open_transcript"),
    ("podcasts.transcript_speakers", "Show Spea&kers", "podcast_show_speakers"),
    ("podcasts.rename_speakers", "Re&name Speakers...", "podcast_rename_speakers"),
)

TIME_ROWS = (
    ("podcasts.time_none", "&None", "none"),
    ("podcasts.time_headings", "Section &Headings Only", "headings"),
    ("podcasts.time_turn", "Each Speaker &Turn", "turn"),
    ("podcasts.time_paragraph", "Each &Paragraph", "paragraph"),
    ("podcasts.time_interval", "Every N &Minutes...", "interval"),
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
        from quill.core.podcasts.interface_profiles import area_visible

        detail = area_visible(getattr(app, "_podcast_library", None), "transcripts_detail")
        menu = wx.Menu()
        for command_id, label, handler_name in TRANSCRIPT_ROWS:
            if not detail and command_id in (
                "podcasts.transcript_speakers",
                "podcasts.rename_speakers",
            ):
                continue
            item_id = wx.NewIdRef()
            if command_id == "podcasts.transcript_speakers":
                menu.AppendSeparator()
                menu.AppendCheckItem(item_id, app._menu_label(label, command_id))
                self._cast_speaker_row = item_id
            else:
                menu.Append(item_id, app._menu_label(label, command_id))
            handler = getattr(self, handler_name)
            app.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
            app._keep_menu_ids(item_id)
        times = wx.Menu() if detail else None
        self._cast_time_rows = {}
        if times is not None:
            for command_id, label, mode in TIME_ROWS:
                item_id = wx.NewIdRef()
                times.AppendRadioItem(item_id, app._menu_label(label, command_id))
                self._cast_time_rows[mode] = item_id
                app.frame.Bind(
                    wx.EVT_MENU, lambda _e, m=mode: self.podcast_timestamps(m), id=item_id
                )
                app._keep_menu_ids(item_id)
            menu.AppendSubMenu(times, "&Timestamps")
        # Help already owns the key bindings and palette entries. A second
        # accelerator for either command would steal it from the first menu.
        from quill.ui.work_progress_commands import open_progress_window, say_progress

        menu.AppendSeparator()
        for label, action in (
            ("&Progress...", open_progress_window),
            ("Say Pro&gress", say_progress),
        ):
            item_id = wx.NewIdRef()
            menu.Append(item_id, label)
            app.frame.Bind(wx.EVT_MENU, lambda _event, run=action: run(app), id=item_id)
            app._keep_menu_ids(item_id)
        self._cast_display_menus = (menu, times) if times is not None else None
        self._sync_transcript_menu()
        menu.Bind(wx.EVT_MENU_OPEN, self._on_transcript_menu)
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

        for command_id, label, mode in TIME_ROWS:
            app.commands.try_register(
                command_id,
                "Timestamps: " + label.replace("&", ""),
                lambda m=mode: self.podcast_timestamps(m),
                app._binding_for(command_id),
            )

    def _open_transcript_reader(self) -> Any:
        window = getattr(self, "_transcript_window", None)
        if window is not None and window.frame:
            return window.reader
        return None

    def _transcript_options(self) -> Any:
        from quill.ui.podcasts.transcript_actions import _transcript_detail

        reader = self._open_transcript_reader()
        return (
            reader._session.options
            if reader
            else reader_store.load_options(_transcript_detail(self))
        )

    def _sync_transcript_menu(self) -> None:
        if getattr(self, "_cast_display_menus", None) and self._cast_area_enabled(TRANSCRIPT_AREA):
            options = self._transcript_options()
            menu, times = self._cast_display_menus
            menu.Check(self._cast_speaker_row, options.show_speakers)
            times.Check(self._cast_time_rows[options.timestamps], True)

    def _on_transcript_menu(self, event: Any) -> None:
        self._sync_transcript_menu()
        event.Skip()

    def _apply_transcript_options(self, options: Any, message: str) -> None:
        reader = self._open_transcript_reader()
        if reader:
            reader._update(options, message)
        else:
            try:
                reader_store.save_options(options)
            except OSError:
                message = "Could not save this transcript setting."
            self._announce(message)
        self._sync_transcript_menu()

    def podcast_show_speakers(self) -> None:
        settings = self._transcript_options()
        show = not settings.show_speakers
        self._apply_transcript_options(
            replace(settings, show_speakers=show), "Speakers shown." if show else "Speakers hidden."
        )

    def podcast_timestamps(self, mode: str) -> None:
        options = with_time(self.frame, self._transcript_options(), mode)
        if options:
            self._apply_transcript_options(options, time_description(options))
        else:
            self._sync_transcript_menu()

    def podcast_rename_speakers(self) -> None:
        from quill.ui.podcasts.transcript_actions import read_transcript

        pair = self._transcript_episode()
        if pair is not None:
            read_transcript(self, *pair, action="rename")

    # -- what the rows act on ---------------------------------------------- #

    def podcast_make_transcript(self) -> None:
        from quill.ui.podcasts.episode_transcribe import run

        pair = self._transcript_episode(require_result=False)
        if pair is not None:
            run(self, *pair)

    def podcast_make_chapter_transcript(self) -> None:
        from quill.ui.podcasts.recording import choose_chapter

        pair = self._transcript_episode(require_result=False)
        if pair is not None:
            choose_chapter(self, *pair)

    def _transcript_episode(self, *, require_result: bool = True) -> tuple[Any, Any] | None:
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
        from quill.ui.podcasts.transcript_actions import has_transcript

        if require_result and not has_transcript(*pair):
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
