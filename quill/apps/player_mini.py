"""The Mini-player window's two handlers, for QUILL Player's frame.

Extracted from ``player.py`` under GATE-11 (2026-12-26), when the Audiobookshelf
wiring needed three lines there. Unchanged: View > Mini-player opens the one
window (``quill.ui.media.mini_player``), or raises it when it is already open,
and closing it lets the next press make a fresh one.
"""

from __future__ import annotations

from typing import Any

__all__ = ["PlayerMiniPlayerMixin"]


class PlayerMiniPlayerMixin:
    def _on_open_mini_player(self, _event: Any) -> None:
        import wx

        from quill.ui.media.mini_player import MiniPlayerFrame

        if self._mini_player:  # type: ignore[has-type]
            self._mini_player.Raise()
            return
        self._mini_player = MiniPlayerFrame(
            self.frame,  # type: ignore[attr-defined]
            self._player,  # type: ignore[attr-defined]
            announce=self._announce,  # type: ignore[attr-defined]
        )
        self._mini_player.Bind(wx.EVT_CLOSE, self._on_mini_close)
        self._mini_player.Show()

    def _on_mini_close(self, event: Any) -> None:
        self._mini_player = None
        event.Skip()
