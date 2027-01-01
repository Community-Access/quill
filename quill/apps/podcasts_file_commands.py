"""QUILL Cast's Edit menu rows and the episode verbs with no menu bar of their own.

* **Edit > Copy Files** (Alt+Shift+F), **Copy All Files** (Alt+Shift+A) and
  **Copy Files to a Drive or Folder...** (Alt+Shift+D): downloaded episodes as
  files -- only files, never text -- for File Explorer, a Victor Reader Stream
  or a USB stick (:mod:`quill.ui.podcasts.copy_files`).
* **Hide Episode** and **Show Hidden Episodes...** as commands, so the Command
  Palette reaches them as well as the row menus and the list's Ctrl+Delete
  (:mod:`quill.ui.podcasts.hide_episode`).

A base of ``CastPlaceRoutesMixin`` rather than of the frame, so the frame's
module (at its GATE-11 budget) gains nothing. The Edit menu itself is the
family's shared one (``support_menu.insert_edit_menu``), which asks the host for
``_append_edit_rows`` -- Quill Radio has none, so its Edit menu is unchanged.
"""

from __future__ import annotations

from typing import Any

__all__ = ["CAST_FILE_COMMANDS", "CastFileCommandsMixin"]

#: (command id, palette title, handler name). Keys: ``APP_KEYMAPS["cast"]``.
CAST_FILE_COMMANDS: tuple[tuple[str, str, str], ...] = (
    ("podcasts.copy_files", "Copy Files", "podcast_copy_files"),
    ("podcasts.copy_all_files", "Copy All Files", "podcast_copy_all_files"),
    (
        "podcasts.copy_files_to_folder",
        "Copy Files to a Drive or Folder...",
        "podcast_copy_files_to_folder",
    ),
    (
        "podcasts.export_listening_queue",
        "Export Listening Queue...",
        "podcast_export_listening_queue",
    ),
    (
        "podcasts.export_listening_notes",
        "Export Listening Notes...",
        "podcast_export_listening_notes",
    ),
    ("podcasts.hide_episode", "Hide Episode", "podcast_hide_episode"),
    ("podcasts.show_hidden_episodes", "Show Hidden Episodes...", "podcast_show_hidden_episodes"),
    ("podcasts.start_over", "Start from the Beginning", "podcast_start_over"),
    (
        "podcasts.process_with_auphonic",
        "Process with Auphonic in Quill Converter...",
        "podcast_process_with_auphonic",
    ),
)

#: The Edit menu's rows, in order: (label, command id). Undo, History and
#: Dictate Here keep U, H and D; these take F, A and R. Each follows the area
#: that owns its command, and an export also needs what it exports.
#: Pinned Listening is not offered: its window only keeps a list nothing can
#: play yet (quill/core/pinned_playback.py, whose saved list is left alone).
_EDIT_ROWS: tuple[tuple[str, str], ...] = (
    ("Copy &Files", "podcasts.copy_files"),
    ("Copy &All Files", "podcasts.copy_all_files"),
    ("Copy Files to a D&rive or Folder...", "podcasts.copy_files_to_folder"),
    ("Export Listening &Queue...", "podcasts.export_listening_queue"),
    ("Export Listening &Notes...", "podcasts.export_listening_notes"),
)


_EDIT_ROWS_ALSO_NEED: dict[str, str] = {
    "podcasts.export_listening_queue": "queue",
    "podcasts.export_listening_notes": "notes",
}


class CastFileCommandsMixin:
    """Copy Files, Copy All Files, the folder copy, Hide and Show Hidden on Cast's frame."""

    def _register_cast_file_commands(self) -> None:
        commands = getattr(self, "commands", None)
        if commands is None:
            return
        for command_id, title, handler in CAST_FILE_COMMANDS:
            commands.try_register(
                command_id,
                title,
                getattr(self, handler),
                self._binding_for(command_id),  # type: ignore[attr-defined]
            )

    def _append_edit_rows(self, edit_menu: Any) -> None:
        """Copy Files, Copy All Files and the folder copy, after Undo in the Edit menu."""
        import wx

        from quill.core.podcasts.cast_features import area_for_command
        from quill.ui.podcasts.feature_rows import area_on

        edit_menu.AppendSeparator()
        handlers = {command_id: handler for command_id, _title, handler in CAST_FILE_COMMANDS}
        for label, command_id in _EDIT_ROWS:
            needs = (area_for_command(command_id) or "", _EDIT_ROWS_ALSO_NEED.get(command_id, ""))
            if not all(area_on(self, area) for area in needs):
                continue
            item_id = wx.NewIdRef()
            self._keep_menu_ids(item_id)  # type: ignore[attr-defined]
            edit_menu.Append(item_id, self._menu_label(label, command_id))  # type: ignore[attr-defined]
            run = getattr(self, handlers[command_id])
            self.frame.Bind(wx.EVT_MENU, lambda _e, r=run: r(), id=item_id)  # type: ignore[attr-defined]

    # -- the handlers ------------------------------------------------------------- #

    def podcast_copy_files(self) -> int:
        """Edit > Copy Files: the selected episodes' downloaded files."""
        from quill.ui.podcasts.copy_files import copy_selection

        return copy_selection(self)

    def podcast_copy_all_files(self) -> int:
        """Edit > Copy All Files: every downloaded file in the list you are in."""
        from quill.ui.podcasts.copy_files import copy_all

        return copy_all(self)

    def podcast_copy_files_to_folder(self) -> bool:
        """Edit > Copy Files to a Drive or Folder...: the selection's files."""
        from quill.ui.podcasts.copy_files import copy_files_to_folder

        return copy_files_to_folder(self)

    def podcast_export_listening_queue(self) -> bool:
        """Export the current Cast queue as an ordered XSPF playlist."""
        from quill.ui.podcasts.copy_files import export_listening_queue

        return export_listening_queue(self)

    def podcast_export_listening_notes(self) -> bool:
        """Export timestamped Cast listening notes as Markdown or accessible HTML."""
        from datetime import UTC, datetime

        from quill.core.listening_notes import ListeningNote
        from quill.core.podcasts.episode_notes import load_episode_notes
        from quill.ui.podcasts.listening_notes_export import export_listening_notes

        notes: list[ListeningNote] = []
        for note in load_episode_notes():
            show = self._podcast_library.find_show(note.show_id)
            episode = show.find_episode(note.episode_guid) if show is not None else None
            if episode is None:
                continue
            notes.append(
                ListeningNote(
                    identity=f"{note.show_id}:{note.episode_guid}:{note.note_id}",
                    source_title=show.title,
                    source_kind="podcast",
                    position_ms=note.position_ms,
                    text=note.text or "Bookmark",
                    created_at=(
                        datetime.fromisoformat(note.created_at)
                        if note.created_at
                        else datetime.now(UTC)
                    ),
                    replay_url=episode.audio_url,
                    recording_path=episode.downloaded_path,
                )
            )
        if not notes:
            self._announce("No podcast listening notes to export.")
            return False
        return export_listening_notes(self, notes)

    def podcast_hide_episode(self) -> None:
        """Hide Episode on the selected episode row (or rows)."""
        from quill.ui.podcasts.hide_episode import hide_selected

        if self._selected_episode() is None:  # type: ignore[attr-defined]
            self._announce("Select an episode to hide.")  # type: ignore[attr-defined]
            return
        hide_selected(self)

    def podcast_show_hidden_episodes(self) -> None:
        """Show Hidden Episodes... for the selected podcast, or the open one."""
        from quill.ui.podcasts.hide_episode import show_hidden

        show = self._podcast_for_selection()
        if show is None:
            self._announce("Select a podcast, or one of its episodes, first.")  # type: ignore[attr-defined]
            return
        show_hidden(self, show)

    def podcast_start_over(self) -> int:
        """Start from the Beginning on the selected episode rows (or the one row)."""
        from quill.ui.podcasts.start_over import start_over_many

        rows = getattr(self, "_selected_rows", None)
        in_list = bool(getattr(self, "_content_is_list", lambda: False)())
        selection = rows() if callable(rows) and in_list else []
        episodes = [episode for _index, _show, episode in selection]
        if not episodes:
            pair = self._selected_episode()  # type: ignore[attr-defined]
            episodes = [pair[1]] if pair is not None else []
        if not episodes:
            self._announce("Select an episode first.")  # type: ignore[attr-defined]
            return 0
        return start_over_many(self, episodes)

    def podcast_process_with_auphonic(self) -> bool:
        """Episode > Process with Auphonic in Quill Converter...: queues, uploads nothing."""
        from quill.ui.podcasts.auphonic_handoff import send_selection

        return send_selection(self)

    def _on_library_delete_key(self, event: Any) -> None:
        """Delete in the library tree: Ctrl+Delete hides an episode, as in a list.

        Plain Delete keeps its meaning (Unfollow a podcast, delete a folder).
        """
        if event.ControlDown():
            if self._selected_episode() is not None:  # type: ignore[attr-defined]
                from quill.ui.podcasts.hide_episode import hide_selected

                hide_selected(self)
            return
        self._on_library_remove()  # type: ignore[attr-defined]

    def _podcast_for_selection(self) -> Any:
        """The podcast the selection belongs to: the row itself, or an episode's."""
        show = self._selected_show()  # type: ignore[attr-defined]
        if show is not None:
            return show
        pair = self._selected_episode()  # type: ignore[attr-defined]
        if pair is not None:
            return pair[0]
        return getattr(self, "_current_show", None)
