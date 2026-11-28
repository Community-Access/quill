"""WeatherSourcesMixin -- the Weather menu's commands for the keyless sources:
the station reading, the forecasters' own text, UV, warmer or colder than usual,
the severe storm outlook and tropical storms.

Thin wx glue over ``quill.core.weather.area_sources``, which asks each source,
records how it went with data-feed health and words the answer. Every command
here is also something Weather Now says in passing; these are the same sentences
on request, each with its own key and its own entry in the Command Palette. The
Area Forecast Discussion and Hazardous Weather Outlook are long, so they open in
the read-only report window with Copy rather than being spoken in full.

Alerts from Environment Canada and MET Norway need no command of their own: they
join the same Active Alerts list, Guardian announcements and Alert Feed Status as
every other alert. Mixed into ``WeatherMixin``.
"""

from __future__ import annotations

from typing import Any

#: (command id, menu label, handler name). Keys are in ``app_keymaps_weather``.
SOURCE_ROWS = (
    ("weather.right_now", "Right &Now at the Station\tCtrl+Alt+Shift+O", "weather_right_now"),
    (
        "weather.forecast_discussion",
        "Forecast &Discussion...\tCtrl+Alt+Shift+D",
        "weather_forecast_discussion",
    ),
    (
        "weather.hazard_outlook",
        "&Hazardous Weather Outlook...\tCtrl+Alt+Shift+Z",
        "weather_hazard_outlook",
    ),
    ("weather.uv_index", "&UV Index Today\tCtrl+Alt+Shift+V", "weather_uv_index"),
    (
        "weather.usual_temperature",
        "Warmer or &Colder Than Usual\tCtrl+Alt+Shift+E",
        "weather_usual_temperature",
    ),
    (
        "weather.severe_outlook",
        "&Severe Storm Outlook\tCtrl+Alt+Shift+S",
        "weather_severe_outlook",
    ),
    (
        "weather.tropical_storms",
        "&Tropical Storms\tCtrl+Alt+Shift+G",
        "weather_tropical_storms",
    ),
)

_DISCUSSION_HELP = (
    "The forecasters' own words, cleaned up to read aloud. Use the arrow keys to read it, "
    "or Copy to put it on the clipboard."
)


class WeatherSourcesMixin:
    frame: Any
    _wx: Any
    _safe_mode: bool

    def _announce(  # provided by host
        self, message: str, *, force: bool = False, sound: str = ""
    ) -> None: ...
    @staticmethod
    def _weather_data_dir() -> Any: ...
    def _weather_blocked_in_safe_mode(self) -> bool: ...
    def _weather_primary_place(self) -> tuple[Any, Any] | None: ...
    def _weather_in_background(self, name: str, work: Any, done: Any) -> None: ...
    def _weather_data_health(self) -> Any: ...
    def _weather_data_health_save(self) -> None: ...

    # -- menu ----------------------------------------------------------------------

    def _append_weather_sources_items(self, menu: Any) -> None:
        wx = self._wx
        sub = wx.Menu()
        for _command_id, label, handler_name in SOURCE_ROWS:
            item_id = wx.NewIdRef()
            sub.Append(item_id, label)
            handler = getattr(self, handler_name)
            self.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
        menu.AppendSubMenu(sub, "Forecast Sour&ces")

    def _weather_watches_meteoalarm_place(self) -> bool:
        from quill.core.weather import coverage

        return any(
            coverage.METEOALARM in coverage.alert_sources_for(loc.latitude, loc.longitude)
            for loc in getattr(self, "_weather_monitor_locations", [])
        )

    def _weather_poll_seconds(self, config: Any, has_active_alerts: bool) -> int:
        """Seconds to the next poll: the watch's own cadence, but never slower than
        MeteoAlarm's five minutes while a European place is watched (its terms)."""
        from quill.core.weather import meteoalarm

        seconds = max(1, config.poll_seconds(has_active_alerts))
        if self._weather_watches_meteoalarm_place():
            seconds = min(seconds, meteoalarm.POLL_SECONDS)
        return seconds

    def weather_source_lines(self) -> list[str]:
        """The "Alert services by place" section of Alert Feed Status: which
        service is having trouble, and the places no service covers."""
        import time

        from quill.core.weather import locations as loc_store
        from quill.core.weather import source_health

        data_dir = self._weather_data_dir()
        places = [
            (loc.label, loc.latitude, loc.longitude)
            for loc in loc_store.load_locations(data_dir).locations
        ]
        health = source_health.shared(data_dir, safe_mode=self._safe_mode)
        return health.status_lines(places, time.time())

    # -- one place to run a source ---------------------------------------------------

    def _weather_run_source(self, name: str, working: str, ask: Any, show: str = "") -> None:
        """Ask a source for the primary place off the UI thread, then say or show
        the answer. ``ask(location, settings, ctx)`` returns an ``area_sources.Spoken``."""
        if self._weather_blocked_in_safe_mode():
            return
        place = self._weather_primary_place()
        if place is None:
            return
        location, settings = place
        self._announce(working.format(place=location.label))
        from quill.core.weather import area_sources

        ctx = area_sources.Context(
            data_dir=self._weather_data_dir(), health=self._weather_data_health()
        )

        def _work(**_kwargs: Any) -> object:
            return ask(location, settings, ctx)

        def _done(result: object) -> None:
            self._weather_data_health_save()
            if isinstance(result, BaseException):
                self._announce(f"Quill Weather could not get that. {result}")
                return
            text = str(getattr(result, "text", "") or "")
            if show and not getattr(result, "failed", False) and "\n\n" in text:
                self._weather_show_text(show, text)
                return
            self._announce(text or "There is nothing to report.")

        self._weather_in_background(name, _work, _done)

    def _weather_show_text(self, title: str, text: str) -> None:
        from quill.ui.weather.feed_status_dialog import FeedStatusDialog

        self._announce(f"{title}.")
        FeedStatusDialog(
            self.frame,
            text=text,
            announce_cb=self._announce,
            title=title,
            intro=f"{title}, from the National Weather Service forecast office for your place.",
            box_name=f"{title} text",
            box_help=_DISCUSSION_HELP,
        ).show()

    # -- the commands ----------------------------------------------------------------

    def weather_right_now(self) -> None:
        from quill.core.weather import area_sources

        self._weather_run_source(
            "weather-right-now",
            "Getting the latest station reading near {place}.",
            area_sources.right_now,
        )

    def weather_forecast_discussion(self) -> None:
        from quill.core.weather import area_sources, nws_extra

        self._weather_run_source(
            "weather-discussion",
            "Getting the forecast discussion for {place}.",
            lambda loc, _s, ctx: area_sources.forecaster_text(loc, nws_extra.AFD, ctx),
            show="Area Forecast Discussion",
        )

    def weather_hazard_outlook(self) -> None:
        from quill.core.weather import area_sources, nws_extra

        self._weather_run_source(
            "weather-hazard-outlook",
            "Getting the hazardous weather outlook for {place}.",
            lambda loc, _s, ctx: area_sources.forecaster_text(loc, nws_extra.HWO, ctx),
            show="Hazardous Weather Outlook",
        )

    def weather_uv_index(self) -> None:
        from quill.core.weather import area_sources

        self._weather_run_source(
            "weather-uv",
            "Getting the UV index for {place}.",
            lambda loc, _s, ctx: area_sources.uv_line(loc, ctx),
        )

    def weather_usual_temperature(self) -> None:
        from quill.core.weather import area_sources

        def _ask(loc: Any, settings: Any, ctx: Any) -> Any:
            return area_sources.compared_with_usual(
                loc, settings, ctx, area_sources.forecast_for(loc, settings), always=True
            )

        self._weather_run_source(
            "weather-usual",
            "Comparing today with the usual weather for {place}.",
            _ask,
        )

    def weather_severe_outlook(self) -> None:
        from quill.core.weather import area_sources

        self._weather_run_source(
            "weather-severe-outlook",
            "Getting the severe storm outlook for {place}.",
            lambda loc, _s, ctx: area_sources.severe_outlook_text(loc, ctx, always=True),
        )

    def weather_tropical_storms(self) -> None:
        from quill.core.weather import area_sources

        self._weather_run_source(
            "weather-storms",
            "Getting the active tropical storms near {place}.",
            lambda loc, s, ctx: area_sources.storms_text(loc, s, ctx, always=True),
        )
