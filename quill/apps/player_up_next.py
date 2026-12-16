"""QUILL Player's Up Next: the queue in the main window, and what plays next.

player.md section 10. The queue is :class:`quill.core.media.up_next.UpNext`,
which decides every change and its words; this mixin shows it (the list after
the Playlist, :class:`~quill.ui.media.up_next_view.UpNextView`), keeps it
(``player_up_next.json``, saved on every change), and plays from it:

* **Up Next plays first** when a track ends, top to bottom, each item leaving
  as it starts; then the Playlist carries on from where it was. Shuffle and
  repeat are the Playlist's only. Stop after current stops before Up Next too.
* **B** plays the next queued item first; **Z** goes back through what was
  actually heard, Up Next's items included; **X** with nothing open starts Up
  Next.
* **A book** in Up Next starts from its saved place and stays queued, "In
  progress", until it is finished or removed.
* **Q** queues the selected Playlist items (or takes one already queued off
  again, as in Winamp) and **Shift+Q** plays them next; in Up Next, Q takes the
  item off and Shift+Q moves it to the top.

Files reach Up Next from the command line (``--queue`` and ``--play-next``),
from a second launch's hand-over (:mod:`quill.apps.player_address`), from a
drop on the list, from the Book Library (Q and Shift+Q), from Load Playlist into
Up Next, and by voice ("queue this", "play this next", "what's next").

What is moved and undone in both lists is :mod:`quill.apps.player_list_edit`.
Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.media.up_next import UpNext, UpNextEntry, UpNextResult

__all__ = ["PlayerUpNextMixin"]

#: How many items the tray's Up Next submenu lists (player.md 10.3).
_TRAY_ROWS = 10
#: How much of what was heard Z can go back through.
_HEARD_LIMIT = 200


class PlayerUpNextMixin:
    """Up Next in QUILL Player: the list, its file, and the play order around it."""

    frame: Any
    _player: Any
    _playlist: list
    _playlist_index: int
    _up_next: UpNext
    _up_next_view: Any = None
    #: The Up Next entry playing now, or None when the Playlist is playing.
    _up_next_playing: UpNextEntry | None = None
    _starting_from_up_next: bool = False
    _queue_read_failed: bool = False
    _last_queue_warning: str = ""

    # -- building and keeping it --------------------------------------------

    def _build_up_next(self, parent: Any, sizer: Any) -> None:
        import wx

        from quill.core.media.up_next import load_up_next
        from quill.core.paths import app_data_dir
        from quill.ui.dpi import dip_size
        from quill.ui.media.up_next_view import UpNextView

        entries, problem = load_up_next(app_data_dir())
        self._queue_read_failed = bool(problem)
        self._up_next = UpNext(entries, history_limit=0)  # one history over both lists
        self._heard: list[tuple[str, tuple, bool, Any]] = []
        from quill.ui.media.player_drag import bind_list_drag

        view = UpNextView(parent)
        bind_list_drag(self, self._playlist_view, "playlist")
        bind_list_drag(self, view, "up_next")
        view.SetMinSize(dip_size(parent, -1, 80))
        view.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda e: self._play_up_next_row(e.GetIndex()))
        view.Bind(wx.EVT_CONTEXT_MENU, self._on_list_context_menu)
        view.Bind(wx.EVT_SET_FOCUS, self._on_list_focus)
        view.Bind(wx.EVT_KEY_UP, self._on_move_release)
        view.Bind(wx.EVT_KILL_FOCUS, self._on_list_blur)
        self._up_next_view = view
        sizer.Add(view, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._refresh_up_next()
        if problem:
            wx.CallAfter(self._announce, problem)

    def _up_next_has_focus(self) -> bool:
        import wx

        view = self._up_next_view
        try:
            return view is not None and wx.Window.FindFocus() is view
        except Exception:  # noqa: BLE001 - no focus is not Up Next
            return False

    def _save_up_next(self) -> None:
        from quill.core.media.up_next_storage import QueueNotSaved

        try:
            self._write_up_next()
        except QueueNotSaved as error:
            warning = str(error)
            if warning != self._last_queue_warning:
                self._last_queue_warning = warning
                self._queue_notice(warning)
            return
        except OSError:
            return  # Activity has said so, with a Retry (persistence_outcome)

    def _write_up_next(self) -> None:
        """Retry writes the current queue and propagates failures to Activity."""
        from quill.core.media.up_next import save_up_next
        from quill.core.paths import app_data_dir
        from quill.core.persistence_outcome import retry_with

        with retry_with(self._write_up_next):
            backup = save_up_next(
                app_data_dir(), self._up_next.entries, failed_at_launch=self._queue_read_failed
            )
        self._queue_read_failed = False
        self._last_queue_warning = ""
        if backup is not None:
            self._queue_notice(f"Up Next kept the old file as {backup.name} in Player data.")

    def _queue_notice(self, message: str) -> None:
        """Let the queue command finish speaking before the one-time recovery notice."""
        import wx

        if wx.GetApp():
            wx.CallAfter(self._announce, message)
        else:
            self._announce(message)

    def _refresh_up_next(self) -> None:
        view = self._up_next_view
        if view is None:
            return
        from quill.core.media.player_info import format_duration

        playing = self._up_next_playing.path if self._up_next_playing is not None else ""
        lengths = getattr(self, "_lengths", {})
        # The entry focus is on, so a change above it (the top item starting)
        # does not slide the listener onto a different item.
        focused = view.GetFocusedItem() if not view.is_empty else -1
        entries = self._up_next.entries
        was = getattr(self, "_up_next_shown", ())
        focused_entry = was[focused] if 0 <= focused < len(was) else None
        rows = []
        for entry in self._up_next.entries:
            length = lengths.get(entry.path, 0)
            status = []
            if self._is_cut("up_next", entry):
                status.append("Cut")
            if entry.path == playing and self._player.has_media():
                status.append("Playing" if self._player.is_playing() else "Paused")
            elif entry.in_progress:
                status.append("In progress")
            if sound := self._row_sound(entry.path).status():
                status.append(sound)
            rows.append((entry.title, format_duration(length) if length else "", ", ".join(status)))
        view.show_queue(self._up_next.count_words(), rows)
        self._up_next_shown = entries
        if focused_entry is not None:
            row = self._up_next.place_of(focused_entry.path)
            if row >= 0 and row != focused:
                view.select_rows([row])

    def _up_next_changed(self, select: tuple[int, ...] | list[int] = ()) -> None:
        """After any change: keep it, show it, and put the selection where it went."""
        self._forget_lost_cut()
        self._save_up_next()
        self._refresh_up_next()
        self._refresh_playlist()  # its Status column says each item's queue place
        if select and self._up_next_view is not None and not self._up_next_view.is_empty:
            self._up_next_view.select_rows(list(select))

    def _up_next_result(self, before: Any, result: UpNextResult, say: Any = None) -> None:
        """Record a change for Ctrl+Z, show it, and say what the model said."""
        if result.changed:
            self._history.record(before, result.what)
            self._up_next_changed(result.rows)
        if result.said:
            (say or self._announce)(result.said)

    # -- adding: Q and Shift+Q ----------------------------------------------

    def _queue_selection(self, *, play_next: bool) -> None:
        """Q / Shift+Q in a list; in Up Next, Q takes off and Shift+Q goes to the top."""
        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        before = self._lists_state()
        if side == "up_next":
            entries = [self._up_next.entries[row] for row in rows]
            if play_next:
                result = self._up_next.play_next(entries)
            else:
                result = self._up_next.remove(rows)
        else:
            from quill.core.media.player_playlist import up_next_entry

            entries = [up_next_entry(self._playlist[row]) for row in rows]
            if play_next:
                result = self._up_next.play_next(entries)
            elif len(entries) == 1:
                result = self._up_next.toggle(entries[0])
            else:
                result = self._up_next.add(entries)
            result = UpNextResult(result.said, (), result.changed, result.what)
        self._up_next_result(before, result)

    def _queue_paths(self, paths: list[str], *, play_next: bool) -> str:
        """Queue files, folders and addresses (a hand-over, the command line, a
        drop, Load Playlist into Up Next); answers what to say, said by the caller."""
        entries = _entries_for(paths, on_cues=self._register_cues)
        if not entries:
            return "Nothing there that this player can play."
        before = self._lists_state()
        result = self._up_next.play_next(entries) if play_next else self._up_next.add(entries)
        if result.changed:
            self._history.record(before, result.what)
            self._up_next_changed()
        return result.said

    def _queue_book(self, book: Any, play_next: bool) -> None:
        """Q or Shift+Q on a Book Library result: its sections, in order."""
        entries = [
            UpNextEntry(path=section.url, title=f"{book.title}, {section.title}")
            for section in getattr(book, "sections", [])
            if getattr(section, "url", "")
        ]
        if not entries:
            self._announce("That book has no playable audio.")
            return
        before = self._lists_state()
        add = self._up_next.play_next if play_next else self._up_next.add
        self._up_next_result(before, add(entries))

    def _on_load_into_up_next(self, _event: Any = None) -> None:
        """File > Load Playlist into Up Next...: its items queued, the Playlist untouched."""
        import wx

        from quill.core.media.playlist_files import OPEN_WILDCARD

        with wx.FileDialog(
            self.frame,
            "Load a playlist into Up Next",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
        self._queue_inputs([path], play_next=False)

    def _on_save_up_next(self, _event: Any = None) -> None:
        """File > Save Up Next as Playlist...: M3U8 or XSPF."""
        import wx

        from quill.core.media.player_playlist import up_next_item
        from quill.core.media.playlist_files import SAVE_WILDCARD, playlist_file_text
        from quill.core.storage import write_text_atomic

        if not len(self._up_next):
            self._announce("Up Next is empty.")
            return
        with wx.FileDialog(
            self.frame,
            "Save Up Next as a playlist",
            wildcard=SAVE_WILDCARD,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            chosen = Path(picker.GetPath())
            selected = getattr(picker, "GetFilterIndex", lambda: 0)()
        items = [up_next_item(entry) for entry in self._up_next.entries]
        path, text = playlist_file_text(items, chosen, selected=selected)
        if path != chosen and path.exists():
            if (
                self._show_message_box(
                    f"Replace the existing playlist {path.name}?",
                    "Save Playlist",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                != wx.YES
            ):
                return
        try:
            write_text_atomic(path, text)
        except OSError as error:
            self._show_message_box(f"Could not save {path.name}.\n\n{error}", "QUILL Player")
            return
        self._announce(f"Up Next saved as {path.name}")

    def _on_clear_up_next(self, _event: Any = None) -> None:
        """Playlist > Clear Up Next: asks nothing, because Ctrl+Z brings it back."""
        self._up_next_result(self._lists_state(), self._up_next.clear())

    def _on_go_to_up_next(self, _event: Any = None) -> None:
        """Ctrl+Shift+Q, the family's key for the queue: straight to Up Next."""
        view = self._up_next_view
        if view is None:
            return
        if view.GetItemCount() and view.GetFocusedItem() < 0:
            view.Focus(0)
        view.SetFocus()

    # -- playing from it (player.md 10.2) -----------------------------------

    def _up_next_is_book(self, entry: UpNextEntry) -> bool:
        from quill.core.media.player_playlist import BOOK_SUFFIXES

        if entry.in_progress or entry.position_ms > 0:
            return True
        if Path(entry.path).suffix.lower() in BOOK_SUFFIXES:
            return True
        length = getattr(self, "_lengths", {}).get(entry.path, 0)
        return bool(length) and length > self._book_minutes() * 60_000

    def _remember_playback(self, path: str, current: UpNextEntry | None) -> None:
        """Undo can restore edits but must never rewind listening progress."""
        from quill.core.media.up_next import after_playback

        def revise(state: Any) -> tuple:
            playlist, row, queued = state
            return playlist, row, after_playback(queued, current, path)

        self._history.revise(revise)

    def _start_up_next_entry(self, entry: UpNextEntry) -> bool:
        """Consume a track only when the transport accepts it. Keep books until EOF."""
        from quill.core.media.player_playlist import up_next_item

        book = self._up_next_is_book(entry)
        if book and not entry.position_ms and "://" not in entry.path:
            from quill.core.media.positions import PositionStore
            from quill.core.paths import app_data_dir

            entry = replace(
                entry, position_ms=PositionStore(app_data_dir()).position_for(Path(entry.path))
            )
        title, payload = up_next_item(entry)
        self._starting_from_up_next = True
        try:
            if not self._play_payload(payload, title, autoplay=True):
                return False
        finally:
            self._starting_from_up_next = False
        self._wait_or_consume(entry, book=book)
        self._now_playing.SetValue(title)
        return True

    def _play_from_up_next(self) -> UpNextEntry | None:
        """Try each candidate at most once. A missing drive must not empty the list."""
        playing = self._up_next_playing
        skip = playing.path if playing is not None and playing.in_progress else ""
        for entry in self._up_next.entries:
            if entry.path != skip and self._start_up_next_entry(entry):
                return self._up_next_playing
        return None

    def _play_up_next_row(self, row: int) -> None:
        """Enter on a row plays it now. The rest stay queued."""
        entries = self._up_next.entries
        if not entries:
            self._announce("Up Next is empty.")
        elif 0 <= row < len(entries):
            self._start_up_next_entry(entries[row])

    def _play_up_next_entry(self, entry: UpNextEntry) -> None:
        row = self._up_next.place_of(entry.path)
        if row >= 0:
            self._play_up_next_row(row)
        else:
            self._announce(f"{entry.title} is no longer in Up Next.")

    def _after_track_finished(self) -> None:
        """A track ended: Up Next first, then the Playlist from where it was."""
        from quill.core.radio.play_queue import NO_ROW

        finished = self._up_next_playing
        self._up_next_playing = None
        if finished is not None and finished.in_progress and self._up_next.finish(finished.path):
            self._remember_playback(finished.path, None)
            self._up_next_changed()
        queue = self._play_queue()
        if queue.stop_after_current:  # it stops before Up Next too, and clears itself
            queue.stop_after_current = False
            self._sync_order_menu()
            self._announce("Stopped after this track.")
            return
        entry = self._play_from_up_next()
        if entry is not None:
            self._announce(f"Next: {entry.title}.")
            return
        if finished is None:
            super()._after_track_finished()  # type: ignore[misc]
            return
        # Up Next is done: the Playlist carries on after the row it was on.
        row = queue.next_row(self._playlist_index) if self._playlist else NO_ROW
        if row == NO_ROW:
            self._announce("End of Up Next.")
            return
        self._play_row(row)
        self._announce(f"Next: {self._playlist[row][0]}.")

    def _winamp_step(self, direction: int) -> None:
        """B plays Up Next's next item first; Z goes back through what was heard."""
        if direction == 1:
            entry = self._play_from_up_next()
            if entry is not None:
                self._announce(entry.title)
                return
            if self._up_next_playing is not None and self._playlist:
                self._up_next_playing = None
        elif direction == -1 and self._step_back_through_heard():
            return
        super()._winamp_step(direction)  # type: ignore[misc]

    def _step_back_through_heard(self) -> bool:
        heard = self._heard
        if len(heard) < 2 or not (heard[-1][2] or heard[-2][2]):
            return False
        title, payload, from_queue, anchor = heard[-2]
        self._starting_from_up_next = from_queue
        try:
            if not self._play_payload(payload, title, autoplay=True):
                return True
        finally:
            self._starting_from_up_next = False
        # The successful start appended the replay. Keep the original history
        # entry, including its source and Playlist anchor, for another Z.
        del heard[-2:]
        self._playlist_index = next(
            (i for i, item in enumerate(self._playlist) if item is anchor), -1
        )
        if from_queue:
            from quill.core.media.player_playlist import up_next_entry

            entry = up_next_entry((title, payload))
            row = self._up_next.place_of(entry.path)
            self._up_next_playing = self._up_next.entries[row] if row >= 0 else entry
        self._now_playing.SetValue(title)
        self._announce(title)
        self._refresh_playlist()
        self._refresh_up_next()
        return True

    def _note_heard(self, title: str, payload: tuple) -> None:
        """Remember what played and where to continue even for a queued duplicate."""
        if not self._starting_from_up_next:
            self._up_next_playing = None
        row = self._playlist_index
        anchor = self._playlist[row] if 0 <= row < len(self._playlist) else None
        record = (title, payload, self._starting_from_up_next, anchor)
        if getattr(self._player, "awaiting_audio", False) is True:
            self._pending_heard = record
            return
        self._library_heard(title, payload)
        self._commit_heard(record)

    def _commit_heard(self, record: tuple) -> None:
        self._heard.append(record)
        del self._heard[:-_HEARD_LIMIT]

    def _winamp_play(self) -> None:
        """X: with nothing open and something queued, Up Next starts."""
        if not self._player.has_media() and len(self._up_next):
            entry = self._play_from_up_next()
            if entry is not None:
                self._announce(f"Playing {entry.title}")
                return
        super()._winamp_play()  # type: ignore[misc]

    def _keep_up_next_place(self) -> None:
        """The resume clock: an in-progress book in Up Next keeps its place too."""
        playing = self._up_next_playing
        if playing is None or not playing.in_progress or not self._player.has_media():
            return
        position = self._player.playhead_ms()
        if position > 0 and self._up_next.keep_position(playing.path, position):
            self._up_next_playing = replace(playing, position_ms=position)
            self._remember_playback(playing.path, self._up_next_playing)
            self._save_up_next()

    def _up_next_tail(self) -> str:
        """Where Am I?'s last words: "Then: The Storm, and 3 more queued"."""
        playing = self._up_next_playing
        return self._up_next.tail_words(skip_path=playing.path if playing is not None else "")

    # -- the tray (player.md 10.3) -------------------------------------------

    def _append_tray_up_next(self, menu: Any) -> None:
        """Up Next's next ten in the tray; choosing one plays it now."""
        import wx

        submenu = wx.Menu()
        entries = self._up_next.entries[:_TRAY_ROWS]
        if not entries:
            submenu.Append(wx.ID_ANY, "Nothing queued").Enable(False)
        for row, entry in enumerate(entries):
            key = (row + 1) % 10
            item = submenu.Append(wx.ID_ANY, f"&{key} {entry.title.replace('&', '&&')}")
            # A tray command runs after the menu has gone (app_shell, #1465), so
            # it finds its entry then: a track may have ended meanwhile.
            submenu.Bind(
                wx.EVT_MENU, lambda _e, en=entry: wx.CallAfter(self._play_up_next_entry, en), item
            )
        menu.AppendSubMenu(submenu, "&Up Next")

    # -- a second launch, and the command line --------------------------------

    def _take_queue_handover(self, paths: list[str], *, play_next: bool) -> None:
        """Queued from Explorer or the command line: queued, said once, and the
        window left where it is (10.4)."""
        self._announce(self._queue_paths(paths, play_next=play_next))

    # -- voice (player.md 10.4) -----------------------------------------------

    def voice_queue(self) -> None:
        self._voice_queue(play_next=False)

    def voice_play_next(self) -> None:
        self._voice_queue(play_next=True)

    def _voice_queue(self, *, play_next: bool) -> None:
        """ "Queue this" and "play this next": the Playlist's highlighted item, as Q does."""
        view = self._playlist_view
        rows = view.selected_rows() if view is not None else []
        if not rows:
            self._announce("Highlight an item in the Playlist first.")
            return
        from quill.core.media.player_playlist import up_next_entry

        entry = up_next_entry(self._playlist[rows[0]])
        before = self._lists_state()
        result = self._up_next.play_next([entry]) if play_next else self._up_next.add([entry])
        self._up_next_result(before, UpNextResult(result.said, (), result.changed, result.what))

    def voice_whats_next(self) -> None:
        tail = self._up_next_tail()
        self._announce(tail.removeprefix("Then: ") if tail else "Nothing is queued.")


def _entries_for(paths: list[str], *, on_cues: Any = None) -> list[UpNextEntry]:
    """Files, folders (their playable files, in reading order) and https addresses."""
    from quill.apps.player_address import is_web_address, title_for_address
    from quill.apps.player_playlist import folder_files
    from quill.core.media.playable_formats import PLAYABLE_SUFFIXES, PLAYLISTS
    from quill.core.media.player_sources import valid_web_source

    entries: list[UpNextEntry] = []
    for raw in paths:
        if is_web_address(raw):
            if valid_web_source(raw):
                entries.append(UpNextEntry(path=raw, title=title_for_address(raw)))
            continue
        path = Path(raw)
        if path.is_dir():
            entries.extend(UpNextEntry(path=str(f), title=f.stem) for f in folder_files(path))
        elif path.is_file() and path.suffix.lower() in PLAYLISTS:
            from quill.core.media.player_playlist import up_next_entry
            from quill.core.media.playlist_files import read_playlist_text

            try:
                read = read_playlist_text(
                    path.read_text(encoding="utf-8-sig", errors="replace"), path
                )
            except (OSError, ValueError):
                continue
            if on_cues is not None and read.chapters:
                on_cues(read.chapters)
            entries.extend(up_next_entry(item) for item in read.items)
        elif path.is_file() and path.suffix.lower() in PLAYABLE_SUFFIXES:
            entries.append(UpNextEntry(path=str(path), title=path.stem))
    return entries
