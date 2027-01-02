"""WeatherNoaaMixin -- Weather > Find/Listen to your Local NOAA Weather Radio and
Update NOAA Weather Radio Directory. Split from ``main_frame_weather`` (GATE-11).

A host with the radio engine (Quill Radio, QUILL) plays the station it finds; Quill
Weather has none, so it finds the station and says where to hear it (#3936).
"""

from __future__ import annotations

from typing import Any

from quill.core.radio import wxindex
from quill.core.radio.models import RadioStation
from quill.core.radio.wxindex_models import local_noaa_radio_station


class WeatherNoaaMixin:
    frame: Any
    _wx: Any
    _safe_mode: bool
    _task_manager: Any

    def _announce(  # provided by host
        self, message: str, *, force: bool = False, sound: str = ""
    ) -> None: ...
    def _show_message_box(self, message: str, caption: str, style: int) -> int:
        return 0

    def listen_local_noaa_radio(self) -> None:
        """Weather > Listen to your Local NOAA Weather Radio: resolve the
        nearest station for the place showing and play it through
        the shared Internet Radio controller, offering to pin it to
        Favorites. Opens Add Location when no location is saved yet."""
        if self._weather_blocked_in_safe_mode():
            return
        from quill.core.weather import locations as loc_store

        data_dir = self._weather_data_dir()
        store = loc_store.load_locations(data_dir)
        location = self._weather_place_showing(store)  # type: ignore[attr-defined]
        if location is None:
            self._announce("No weather location yet. Opening Add Location.")
            self.open_weather_add_location()
            return
        self._announce(f"Finding your local NOAA Weather Radio station for {location.label}...")

        def _work(**_kwargs: Any) -> object:
            return local_noaa_radio_station(
                latitude=location.latitude,
                longitude=location.longitude,
                safe_mode=self._safe_mode,
            )

        def _ok(_op: str, result: object) -> None:
            self._wx.CallAfter(self._play_local_noaa_station, result, location.label)

        def _failed(_op: str, error: BaseException) -> None:
            self._wx.CallAfter(self._play_local_noaa_station, error, location.label)

        try:
            self._task_manager.submit(
                "weather-noaa-local", _work, on_success=_ok, on_failure=_failed
            )
        except RuntimeError as error:
            self._play_local_noaa_station(error, location.label)

    def _play_local_noaa_station(self, result: object, location_label: str) -> None:
        if not isinstance(result, RadioStation):
            self._show_message_box(
                f"Could not find a NOAA Weather Radio station near {location_label}.",
                "NOAA Weather Radio",
                self._wx.OK | self._wx.ICON_INFORMATION,
            )
            return
        controller = getattr(self, "_radio_controller", None)
        if controller is None:
            # A host without the radio engine (e.g. the standalone Quill Weather
            # app) can find the station but cannot play it -- say so rather than
            # letting the menu item do nothing.
            self._show_message_box(
                f"Your nearest NOAA Weather Radio station is {result.name}. "
                "Playing it needs the radio engine, which this app does not include -- "
                "open it in Quill Radio to listen.",
                "NOAA Weather Radio",
                self._wx.OK | self._wx.ICON_INFORMATION,
            )
            return
        controller.play_station(result)
        self._announce(f"Playing {result.name}")
        favorites = getattr(self, "_radio_favorites", None)
        if favorites is None or favorites.contains(result):
            return
        answer = self._show_message_box(
            f"Add {result.name} to Favorites?",
            "NOAA Weather Radio",
            self._wx.YES_NO | self._wx.ICON_QUESTION,
        )
        if answer == self._wx.YES:
            favorites.add(result)
            save_favorites = getattr(self, "_save_radio_favorites", None)
            if save_favorites is not None:
                save_favorites()
            self._announce(f"Added {result.name} to Favorites")

    def update_noaa_radio_directory(self) -> None:
        """Weather > Update NOAA Weather Radio Directory: force a live pull of
        the whole WeatherIndex directory (states + stations) off-thread, then
        announce the refreshed counts. Errors are reported honestly rather
        than silently falling back to a stale cache (matches
        ``wxindex.refresh_directory``'s own contract)."""
        if self._weather_blocked_in_safe_mode():
            return
        self._announce("Updating the NOAA Weather Radio directory...")

        def _work(**_kwargs: Any) -> object:
            try:
                return wxindex.refresh_directory(safe_mode=self._safe_mode)
            except wxindex.WxIndexError as exc:
                return exc

        def _ok(_op: str, result: object) -> None:
            self._wx.CallAfter(self._noaa_radio_directory_updated, result)

        def _failed(_op: str, error: BaseException) -> None:
            self._wx.CallAfter(self._noaa_radio_directory_updated, error)

        try:
            self._task_manager.submit(
                "weather-noaa-directory-update",
                _work,
                on_success=_ok,
                on_failure=_failed,
            )
        except RuntimeError as error:
            self._noaa_radio_directory_updated(error)

    def _noaa_radio_directory_updated(self, result: object) -> None:
        if isinstance(result, wxindex.RefreshResult):
            self._announce(
                f"NOAA Weather Radio directory updated: {result.station_count} stations, "
                f"{result.state_count} states, as of {result.generated_at}."
            )
            return
        self._announce(f"Could not update the NOAA Weather Radio directory. {result}")
