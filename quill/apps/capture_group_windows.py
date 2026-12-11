"""Choose which windows of an app QUILL Capture records (missing.md, app groups).

"All windows from" an app reviewed every window of it; **Choose windows…**
leaves some out. The choice belongs to that one app row: choosing another
screen, or refreshing the sources, records every window again.
"""

from __future__ import annotations

from typing import Any

__all__ = ["CaptureGroupWindows"]


class CaptureGroupWindows:
    """Window-level include and leave-out for an app group."""

    _group_left_out: set[int]

    def _group_spec(self) -> Any:
        return self._window_groups.get(self.target.GetSelection() - 1)  # type: ignore[attr-defined]

    def _kept_group(self, spec: Any) -> tuple[tuple[Any, ...], tuple[str, ...]]:
        """The windows and titles still recorded, in their reviewed order."""
        left_out = getattr(self, "_group_left_out", set())
        keep = [i for i in range(len(spec[0])) if i not in left_out] or [0]
        return tuple(spec[0][i] for i in keep), tuple(spec[1][i] for i in keep)

    def _reset_group(self) -> None:
        """A new screen choice or a refresh records every window again."""
        self.new_windows.SetValue(False)  # type: ignore[attr-defined]
        self._group_left_out = set()

    def _enable_group(self, enabled: bool) -> None:
        grouped = enabled and self._group_spec() is not None
        self.new_windows.Enable(grouped)  # type: ignore[attr-defined]
        self.group_btn.Enable(grouped)  # type: ignore[attr-defined]

    def _choose_group_windows(self) -> None:
        spec = self._group_spec()
        if spec is None:
            self._announce("Choose All windows from an app first.")  # type: ignore[attr-defined]
            return
        import wx

        from quill.ui.capture_group_windows_dialog import GroupWindowsDialog

        app = self.target.GetStringSelection()  # type: ignore[attr-defined]
        app = app.removeprefix("All windows from ").rsplit(" (", 1)[0]
        dialog = GroupWindowsDialog(
            self.frame,  # type: ignore[attr-defined]
            app,
            spec[1],
            getattr(self, "_group_left_out", set()),
            announce=self._announce,  # type: ignore[attr-defined]
        )
        try:
            if self._show_modal_dialog(dialog, dialog.GetTitle()) == wx.ID_OK:
                self._group_left_out = set(dialog.left_out)
                self._show_selection()  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
