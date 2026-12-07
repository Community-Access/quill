"""What Weather Settings says: its categories, its choices, and F1 on each detail.

Split out of ``settings_dialog.py`` under GATE-11 when the one long scrolling
page became categories (2026-12-01). Pure text: no wx.
"""

from __future__ import annotations

__all__ = [
    "CATEGORIES",
    "DETAIL_HELP",
    "DETAIL_ROWS",
    "STARTUP_LABELS",
    "_SEVERITY_LABELS",
]

#: The category list, in order: what each page is called, and what it holds.
#: The name is the list row and the page's group label, so the screen reader
#: says the same words in both places.
CATEGORIES: tuple[tuple[str, str], ...] = (
    ("general", "General"),
    ("report", "Report and Forecast"),
    ("current", "Current Conditions"),
    ("quick", "Quick Weather"),
    ("alerts", "Alerts"),
    ("sound", "Alert Sound"),
)

#: "When Quill Weather starts, show:" -- one label per STARTUP_VIEWS value.
STARTUP_LABELS: dict[str, str] = {
    "report": "The weather report",
    "center": "The Weather Center (lists)",
    "tray": "Nothing: stay in the tray",
}

#: The current-conditions details, in the order their check boxes appear. Only
#: two carry an access key: every other letter in this window is taken (GATE-14),
#: so the rest go without rather than share one.
DETAIL_ROWS: tuple[tuple[str, str], ...] = (
    ("show_feels_like", "Feels-like temperature"),
    ("show_humidity", "Humidity"),
    ("show_dew_point", "Dew point"),
    ("show_wind", "Wind and gusts"),
    ("show_cloud_cover", "Cloud cover"),
    ("show_pressure", "&Barometric pressure"),
    ("show_visibility", "Visibility"),
    ("show_precip_chance", "Chance of precipitation today"),
    ("show_sunrise_sunset", "Sunrise and sunset"),
    ("show_moon", "Moon phase, moonrise and moonset"),
    ("show_uv_index", "Ultraviolet index"),
    ("show_air_quality", "Air &quality"),
    ("show_local_time", "Current local time at the location"),
    ("show_rain_soon", "Rain or snow starting soon"),
    ("show_glance_ahead", "The next four hours at a glance"),
    ("show_daylight_change", "Daylight today against yesterday"),
    ("show_pollen", "Pollen (Europe only)"),
    ("show_marine", "Sea conditions (coastal places only)"),
)

_SEVERITY_LABELS = {
    "all": "Show all alerts",
    "Minor": "Minor and above",
    "Moderate": "Moderate and above",
    "Severe": "Severe and above",
    "Extreme": "Extreme only",
}


#: What F1 says on each current-conditions check box in Settings.
DETAIL_HELP: dict[str, str] = {
    "show_feels_like": (
        "Include the feels-like temperature (heat index or wind chill) in the weather "
        "report's current conditions. It appears only when the station reports one."
    ),
    "show_humidity": ("Include the relative humidity, as a percent, in current conditions."),
    "show_dew_point": (
        "Include the dew point in current conditions. The higher it is, the muggier the air feels."
    ),
    "show_wind": ("Include the wind direction, speed and any gusts in current conditions."),
    "show_cloud_cover": (
        "Include how much of the sky is covered by cloud, as a percent, in current conditions."
    ),
    "show_pressure": ("Include the barometric pressure in current conditions."),
    "show_visibility": ("Include how far you can see, in miles, in current conditions."),
    "show_precip_chance": ("Include today's chance of precipitation in current conditions."),
    "show_sunrise_sunset": ("Include today's sunrise and sunset times in current conditions."),
    "show_moon": (
        "Include the moon's phase, how much of it is lit, and moonrise and moonset in "
        "current conditions."
    ),
    "show_uv_index": ("Include today's ultraviolet index and how careful to be in the sun."),
    "show_air_quality": (
        "Include the air quality index and its category, such as Good or Unhealthy, "
        "in current conditions."
    ),
    "show_local_time": (
        "Start current conditions with the time where the weather is, the time where "
        "you are, and when the reading was checked."
    ),
    "show_rain_soon": (
        "Say when rain or snow is about to start at this place within the next few hours."
    ),
    "show_glance_ahead": (
        "Add a short summary of the next four hours: how the temperature, sky and "
        "rain chance are heading."
    ),
    "show_daylight_change": (
        "Say whether today has more or less daylight than yesterday, and by how much."
    ),
    "show_pollen": (
        "Include pollen counts. Pollen is available only for places in Europe; "
        "elsewhere this has no effect."
    ),
    "show_marine": (
        "Include sea conditions, such as wave height. Available only for coastal "
        "places that have marine data."
    ),
}
