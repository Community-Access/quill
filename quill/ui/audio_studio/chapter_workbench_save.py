"""Save without stranding the player (Chapter Workbench).

An in-place save has to release the audio file first, which shuts the player
down. Save keeps the Workbench open, so the player must come back afterwards --
whether the write worked or not -- at the place the listener was.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import wx


class PlayerSaveMixin:
    def _save_releasing_player(
        self, title: str, work: Callable[[], object], done_message: str, where: Path
    ) -> None:
        """Release the file for an in-place save, then bring the player back.

        Save keeps the Workbench open, so the player must come back whether the
        write worked or not -- at the place the listener was, not the start.
        """
        resume_ms = self.player.playhead_ms()
        self.player.shutdown()

        def guarded(*_progress: object) -> object:
            try:
                return work()
            finally:
                wx.CallAfter(self._reload_player, resume_ms)

        self._run_save(title, guarded, done_message, where)

    def _reload_player(self, resume_ms: int) -> None:
        if not self or getattr(self, "_place_kept", False):  # closed while it saved
            return
        self.player.load(str(self._book.path), self._book.chapters, resume_ms=resume_ms)
