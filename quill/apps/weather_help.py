"""Quill Weather's Help menu: its documents, its tutorials, and its About box.

Extracted from ``quill/apps/weather.py`` under GATE-11 (extract, never
rebaseline) when Help > Tutorials arrived. All three are the same kind of
thing -- a door on the Help menu to something written down -- so they live
together and the app shell keeps three one-line methods.
"""

from __future__ import annotations

from typing import Any

#: Which document each Help-menu item opens, by its file stem.
DOC_TITLES: dict[str, str] = {
    "userguide": "Quill Weather User Guide",
    "release-notes-3.2": "Quill Weather 3.2.0 Release Notes",
    "release-notes-3.1": "Quill Weather 3.1 Release Notes",
    "release-notes-3.0": "Quill Weather 3.0 Release Notes",
    "tutorials": "Quill Weather Tutorials",
    "prd": "Quill Weather Product Requirements",
}

ABOUT_BODY = (
    "The accessible weather watcher from Quill.\n\n"
    "Keeps an eye on official weather alerts for your places (the National "
    "Weather Service in the United States, Environment Canada in Canada, MET "
    "Norway in Norway) and speaks new warnings as they are issued -- even while "
    "minimized to the system tray.\n\n"
    "Weather data by Open-Meteo.com, under the CC BY 4.0 licence. Historical "
    "weather: Copernicus Climate Change Service ERA5 reanalysis, via Open-Meteo. "
    "US station records and 1991 to 2020 normals: NOAA Regional Climate Centers, "
    "RCC-ACIS. Forecasts and alerts for the United States: the National Weather "
    "Service, the Storm Prediction Center and the National Hurricane Center.\n\n"
    "Data Source: Environment and Climate Change Canada. Contains information "
    "licenced under the Data Server End-use Licence of Environment and Climate "
    "Change Canada.\n\n"
    "Warnings for Europe: the national weather services, through MeteoAlarm "
    "(EUMETNET - MeteoAlarm, www.meteoalarm.org), on terms equivalent to Creative "
    "Commons 4.0 BY. Time delays between this website and the www.meteoalarm.org "
    "website are possible. For the most up-to-date awareness information as "
    "published by the participating National Meteorological and Hydrological "
    "Services, please refer to www.meteoalarm.org.\n\n"
    "Data from MET Norway (The Norwegian Meteorological Institute), licensed under "
    "Creative Commons 4.0 BY and the Norwegian Licence for Open Government Data. "
    "Changes: alerts are shown in your language and sorted by your alert "
    "choices.\n\nSupport: support@community-access.org"
)


def open_doc(host: Any, stem: str) -> None:
    """Open a bundled doc (``docs\\`` beside the exe, or a dev checkout)."""
    host.open_app_document(
        host._doc_candidates("quill-weather", stem),
        title=DOC_TITLES.get(stem, stem),
        cache_name="app-docs",
    )


def append_key_card(host: Any, help_menu: Any) -> None:
    """Help > Key Card (#2217): the one-page card of the keys used most."""
    from quill.ui.key_card import append_key_card_row

    card = "&Key Card\tAlt+Shift+/"  # K: free on this menu
    append_key_card_row(
        host, help_menu, card, standalone_folder="weather", app_name="Quill Weather"
    )


def open_tutorials(host: Any, slug: str = "") -> None:
    """Open the Tutorials window, optionally straight into one lesson."""
    from quill.ui.weather.tutorials import open_tutorials as show

    show(host, slug=slug)


def show_about(host: Any, wx: Any, title: str, version: str) -> None:
    """The About box, with Licences and Notices, through the app shell's modal path."""
    del wx  # kept in the signature for the shell's one-line caller
    from quill.ui.about_notices import show_app_about

    show_app_about(host, f"{title} {version}\n{ABOUT_BODY}", app="weather", app_name=title)


class WeatherHelpDocsMixin:
    """Help > User Guide, Release Notes and Tutorials, for ``WeatherAppFrame``.

    Moved out of ``quill/apps/weather.py`` under GATE-11 (extract, never
    rebaseline) when File > Back Up and Restore Family Settings arrived.
    """

    def _open_weather_doc(self, stem: str) -> None:
        """A bundled document, in the browser."""
        open_doc(self, stem)

    def open_weather_tutorials(self, slug: str = "") -> None:
        """Help > Tutorials...: the guided lessons."""
        open_tutorials(self, slug)
