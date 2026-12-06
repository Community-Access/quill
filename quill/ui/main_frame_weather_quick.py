"""WeatherQuickMixin -- Quick Weather: one spoken line, with no window opened.

Moved out of ``main_frame_weather.py`` under GATE-11 when it was fixed. A
listener reported that Quick Weather "doesn't do anything", and three paths
really did end in silence:

* **A failure that was not a weather error.** The fetch was submitted with
  ``on_failure=None``, so anything other than ``WeatherError`` -- a network
  library error, a bug in a parser -- went to the log and nowhere else.
* **An answer that was neither.** A result that was not a report and not an
  error fell through both branches and said nothing.
* **The tray.** Quick Weather from the tray exists to speak without a window,
  but a reader may drop an announcement from an app that has no window on
  screen. When the window is hidden the line is also shown as a notification,
  which every Windows screen reader reads (and brailles) on its own.

Every outcome now says something: the line, why it could not be had, or that
there is no place yet.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

__all__ = ["WeatherQuickMixin"]


class WeatherQuickMixin:
    frame: Any
    _wx: Any
    _safe_mode: bool
    _task_manager: Any

    def weather_quick(self) -> None:
        """Speak a one-line summary for the primary location, without opening a
        window (PRD 6.2). Opens Add Location if none exist yet."""
        if self._weather_blocked_in_safe_mode():  # type: ignore[attr-defined]
            return
        from quill.core.weather import locations as loc_store
        from quill.core.weather import nws
        from quill.core.weather import settings as settings_mod

        data_dir = self._weather_data_dir()  # type: ignore[attr-defined]
        store = loc_store.load_locations(data_dir)
        location = store.primary()
        if location is None:
            self._weather_quick_say("No weather location yet. Opening Add Location.")
            self.open_weather_add_location()  # type: ignore[attr-defined]
            return
        settings = settings_mod.load_settings(data_dir)
        self._announce(f"Getting weather for {location.label}.")  # type: ignore[attr-defined]

        def _work(**_kwargs: Any) -> object:
            try:
                return nws.fetch_report_worldwide(
                    location,
                    safe_mode=self._safe_mode,
                    hourly_hours=0,  # Quick Weather is a one-liner; skip the hourly pull
                    temperature_unit=settings.temperature_unit,
                    data_dir=data_dir,
                )
            except nws.WeatherError as exc:
                return exc

        def _ok(_op: str, result: object) -> None:
            self._wx.CallAfter(self._weather_quick_done, result, settings)

        def _failed(_op: str, error: BaseException) -> None:
            self._wx.CallAfter(self._weather_quick_done, error, settings)

        try:
            self._task_manager.submit("weather-quick", _work, on_success=_ok, on_failure=_failed)
        except RuntimeError as error:
            self._weather_quick_done(error, settings)

    def _weather_quick_done(self, result: object, settings: Any) -> None:
        from quill.core.weather.models import WeatherReport

        if not isinstance(result, WeatherReport):
            import re

            why = str(result).strip().rstrip(".") if isinstance(result, BaseException) else ""
            why = re.sub(r"\[QUILL-[A-Z0-9-]+\]\s*", "", why)  # a code is for a bug report
            self._weather_quick_say(
                f"Could not get weather. {why}." if why else "Could not get weather."
            )
            return
        try:
            line = self._weather_quick_line(result, settings)
        except Exception:  # noqa: BLE001 - a bad report must still be answered
            import logging

            logging.getLogger(__name__).exception("Quick Weather could not read the report")
            self._weather_quick_say("Could not read the weather report.")
            return
        self._weather_quick_say(line)

    @staticmethod
    def _weather_quick_line(result: Any, settings: Any) -> str:
        from quill.core.weather import render

        line = render.quick_weather_line(result, settings)
        if settings.show_local_time and result.time_zone:
            place = result.location.label
            local_time = render.time_summary(datetime.now(UTC), result.time_zone, place=place)
            if local_time:
                line = f"{line} {local_time}"
        return line

    def _weather_quick_say(self, text: str) -> None:
        """Say *text*. With no window on screen it is a notification instead, which
        the screen reader reads and brailles itself -- announcing it as well would
        have it heard twice (GATE-13). The status bar keeps it either way."""
        frame = getattr(self, "frame", None)
        try:
            hidden = frame is not None and not frame.IsShown()
        except Exception:  # noqa: BLE001 - a frame mid-teardown counts as hidden
            hidden = True
        if not hidden:
            self._announce(text, force=True)  # type: ignore[attr-defined]
            return
        set_status = getattr(self, "_set_status", None)
        if callable(set_status):
            set_status(text)  # Repeat Last Result and Activity still have it
        self._show_weather_toast("Quick Weather", text)  # type: ignore[attr-defined]
