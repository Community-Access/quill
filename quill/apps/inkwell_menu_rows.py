"""Quill Inkwell's Edit menu, and the Abbreviations menu's trust and listening rows.

Split from :mod:`quill.apps.inkwell` under GATE-11. The rows:

* **Edit > Copy Expansion** (Ctrl+C) -- what the selected abbreviation types.
* **Edit > Copy Unconfirmed Text** (Ctrl+Shift+C) -- the text of the last
  expansion whose read-back did not find it (IW-SR-1); dimmed while nothing
  is kept. The sentence an unconfirmed expansion says names these keys.
* **Abbreviations > Test Expansion Here** (Ctrl+T) -- Inkwell steps aside and
  tests the window behind it (IW-SR-1); the Test Expansion key on the Keys
  page does the same from anywhere.
* **Abbreviations > Statistics** (Ctrl+Shift+T) -- this week's expansions and
  the time saved, the most used and those not used in 90 days, as plain text
  (IW-SR-8).
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["InkwellMenuRowsMixin"]


class InkwellMenuRowsMixin:
    """On ``QuillInkwellFrame``: rows its menu builder asks for by name."""

    frame: Any

    def _append_edit_rows(self, edit_menu: Any) -> None:
        self._copy_expansion_id = wx.NewIdRef()
        self._copy_unconfirmed_id = wx.NewIdRef()
        edit_menu.Append(self._copy_expansion_id, "&Copy Expansion\tCtrl+C")
        edit_menu.Append(self._copy_unconfirmed_id, "Copy &Unconfirmed Text\tCtrl+Shift+C")
        bind = self.frame.Bind
        bind(wx.EVT_MENU, lambda _e: self.copy_selected_expansion(), id=self._copy_expansion_id)  # type: ignore[attr-defined]
        bind(wx.EVT_MENU, lambda _e: self.copy_unconfirmed_text(), id=self._copy_unconfirmed_id)  # type: ignore[attr-defined]
        self._keep_menu_ids(self._copy_expansion_id, self._copy_unconfirmed_id)  # type: ignore[attr-defined]

    def _append_listening_rows(self, abbr_menu: Any) -> None:
        test_id, stats_id = wx.NewIdRef(), wx.NewIdRef()
        abbr_menu.Append(test_id, "&Test Expansion Here\tCtrl+T")
        abbr_menu.Append(stats_id, "&Statistics...\tCtrl+Shift+T")
        bind = self.frame.Bind
        bind(wx.EVT_MENU, lambda _e: self.test_expansion_here(), id=test_id)  # type: ignore[attr-defined]
        bind(wx.EVT_MENU, lambda _e: self.open_statistics(), id=stats_id)  # type: ignore[attr-defined]
        self._keep_menu_ids(test_id, stats_id)  # type: ignore[attr-defined]
