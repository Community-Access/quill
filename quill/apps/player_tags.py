"""Player bindings for single-file and batch tag edits, including open Windows files."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.media.player_playlist import item_path


class PlayerTagMixin:
    _pending_tags: Any = None
    _editing_tags = False

    def _tag_target(self) -> Path | None:
        from quill.core.speech.audio_tag_patch import FORMATS

        name = self._sound_path()
        if name and "://" not in name and Path(name).suffix.lower() in FORMATS:
            return Path(name)
        return None

    def _on_edit_selected_tags(self, _event: Any = None) -> None:
        rows = self._playlist_view.selected_rows()
        if not rows or not all(0 <= r < len(self._playlist) for r in rows):
            self._announce("Select tracks in the playlist first.")
            return
        names = [item_path(self._playlist[r]) for r in rows]
        if any("://" in name or not name for name in names):
            self._announce("Select local files only. Web tracks cannot be edited.")
            return
        self._edit_player_tags([Path(name) for name in names])

    def _edit_player_tags(self, paths: list[Path]) -> None:
        from quill.core.media.player_tags import inspect_tracks, save_selection
        from quill.ui.media.player_tags_dialog import PlayerTagsDialog

        if self._editing_tags or getattr(self, "_saving_chapters", False):
            self._announce("An edit is already in progress.")
            return
        if self._pending_tags:
            self._announce("Pause the track to finish the pending tag edit first.")
            return
        if any(d.path in paths for d in self._dirty_chapters()):
            self._announce("Save the chapter changes for this file before changing its tags.")
            return
        self._editing_tags = True

        def failed(_op: Any, error: BaseException) -> None:
            self._editing_tags = False
            self._announce(f"Could not edit tags. {error}")

        def saved(_op: Any, result: Any) -> None:
            self._editing_tags = False
            self._pending_tags = result.pending
            self._announce(result.message())
            if result.errors:
                self._show_report("Tag Results", "\n".join(result.errors), "&Files to check:")
            self._check_pending_tags()

        def edit(_op: Any, selection: Any) -> None:
            with PlayerTagsDialog(self.frame, selection, self) as dialog:
                if self._show_modal_dialog(dialog, "Edit Player Tags") != self._wx.ID_OK:
                    self._editing_tags = False
                    self._announce("Tag edits cancelled.")
                    return
                changes = dialog.edits
            playing = self._sound_path()
            self._task_manager.submit(
                "player-save-tags",
                lambda **_: save_selection(selection, changes, playing),
                on_success=saved,
                on_failure=failed,
            )

        self._task_manager.submit(
            "player-read-tags",
            lambda **_: inspect_tracks(paths),
            on_success=edit,
            on_failure=failed,
        )

    def _check_pending_tags(self, *, closing: bool = False, stopped: bool = False) -> None:
        work = self._pending_tags
        if not work:
            return
        panel = self._player
        active = os.path.normcase(self._sound_path()) == os.path.normcase(work.path)
        if active and not (closing or stopped) and panel.is_playing():
            return
        item = panel.item if active and panel.has_media() else None
        position = 0 if stopped or not item else panel.playhead_ms()
        if item:
            self._discard_mix()
            try:
                panel.shutdown()  # Workbench release, not rewind to zero
            except OSError:
                self._announce(f"Could not release the track. Edited copy at {work.copy}.")
                return
        self._pending_tags = None
        try:
            try:
                done = work.install()
            except OSError:
                done = False
            if done:
                self._announce(f"Tags written to {work.path.name}.")
            else:
                self._show_message_box(
                    "The original could not be replaced safely. "
                    f"Your edited copy is at {work.copy}.",
                    "Keep Edited Copy",
                )
        finally:
            if item and not closing:
                self._reopen_edited(item, position, False, list(panel._chapters))

    def _reopen_edited(self, item: Any, position: int, playing: bool, chapters: list[Any]) -> None:
        panel = self._player
        panel.prepare_item(replace(item, explicit_ms=position))
        if not panel.load(item.path, chapters, resume_ms=position, autoplay=playing):
            self._announce("Could not reopen this track. Use Open File to try again.")
