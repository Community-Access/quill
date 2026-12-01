"""The Weather Center's timer: Settings > Refresh every (minutes).

Split out of ``weather_center_dialog.py`` under GATE-11. While the window is
open the report is re-fetched on the interval the user chose; the fetch itself
is quiet (see ``WeatherCenterDialog._refresh``).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["AutoRefresh"]


class AutoRefresh:
    """A repeating timer on the window, restarted when the interval changes."""

    def __init__(self, wx: Any, window: Any, fire: Callable[[], None]) -> None:
        self._timer = wx.Timer(window)
        window.Bind(wx.EVT_TIMER, lambda _e: fire(), self._timer)

    def restart(self, minutes: int, has_places: bool) -> None:
        """(Re)start from the saved minutes; stopped when there is no place."""
        self._timer.Stop()
        if has_places:
            self._timer.Start(max(1, minutes) * 60_000)

    def stop(self) -> None:
        self._timer.Stop()

    def is_running(self) -> bool:
        return bool(self._timer.IsRunning())

    def interval_ms(self) -> int:
        return int(self._timer.GetInterval())
