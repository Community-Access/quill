"""Quill Weather's commands, by name: the palette table, and the tutorials' door.

Weather drove its whole menu from bound menu items and had no command ids at
all, which cost it two things. The **Command Palette** -- which every app in
the family carries -- could not reach a single weather verb, so the one surface
built for "do a thing by name" was the one surface that could not do the thing
this app is for. And a **tutorial step could not name a verb**, because a step
names a command and there were none; every lesson would have had to hard-code a
key and go stale the first time somebody rebound one.

The ids are registered with the keys the menu labels already advertise
(``APP_KEYMAPS["weather"]``), so nothing about the menus changes. They simply
have names now.
"""

from __future__ import annotations

from typing import Any


def _register(host: Any, command_id: str, title: str, handler: Any, key: str = "") -> None:
    binding = host._binding_for(command_id) or key or None
    host.commands.try_register(command_id, title, handler, binding, feature_id="core.weather")


def register_home_commands(host: Any) -> None:
    """Every Weather verb, and the rows Quill Weather's own window adds to its menus.

    Recent Rain, Flood Risk and Storms Nearby were on the menu and not here until
    Weather 3.2.5 build 2. ``test_weather_palette_rows.py`` now reads the real menu
    bar against the palette, so a new row cannot be left out again.
    """
    from quill.ui.weather import home_brief, home_context, home_hazards, home_weather_radio

    register_weather_commands(host)
    _register(
        host,
        "weather.brief",
        "Weather: Weather Brief...",
        lambda: home_brief.open_brief(host),
        "Ctrl+Shift+B",
    )
    for view, title in home_hazards.views():
        _register(
            host,
            f"weather.{view}",
            f"Weather: {title}",
            lambda key=view: home_hazards.open_view(host, key),
        )
    for view, title in home_context.menu_choices():
        _register(
            host,
            f"weather.check_{view}",
            f"Weather: Check {title}",
            lambda key=view: home_context.choose_context(host, key),
        )
    if host._weather_area_enabled("noaa_radio"):
        _register(
            host,
            "weather.noaa_stations",
            "Weather: NOAA Weather Radio...",
            lambda: home_weather_radio.show(host),
        )
    for command_id, title, handler, key in (
        ("next_place", "Next Place", lambda: host.home_next_place(1), "Ctrl+PgDn"),
        ("previous_place", "Previous Place", lambda: host.home_next_place(-1), "Ctrl+PgUp"),
        ("refresh", "Refresh", lambda: host.home_refresh(say_place=True), "F5"),
        (
            "make_primary",
            "Make This the Primary Place",
            host.home_make_primary,
            "Ctrl+Alt+Shift+Home",
        ),
        ("place_earlier", "Move This Place Earlier", lambda: host.home_move_place(-1), ""),
        ("place_later", "Move This Place Later", lambda: host.home_move_place(1), ""),
        ("remove_place", "Remove This Place...", host.home_remove_place, "Ctrl+Shift+Del"),
        (
            "weather_center",
            "Open in Weather Center...",
            host.open_weather_center_lists,
            "Ctrl+Shift+C",
        ),
    ):
        _register(host, f"weather.{command_id}", f"Places: {title}", handler, key)


def register_weather_commands(host: Any) -> None:
    """Put every Weather verb in the app's command palette."""
    watching = host._weather_area_enabled("monitoring")
    for command_id, title, handler in (
        ("weather.now", "Weather: Weather Now...", host.open_weather_center),
        ("weather.quick", "Weather: Quick Weather", host.weather_quick),
        (
            "weather.alerts",
            "Weather: Active Alerts...",
            lambda: host.open_weather_center(focus_alerts=True),
        ),
        (
            "weather.alert_browser",
            "Weather: Browse Weather Alerts...",
            host.open_weather_alert_browser,
        ),
        ("weather.add_location", "Weather: Add Location...", host.open_weather_add_location),
        ("weather.settings", "Weather: Settings...", host.open_weather_settings),
        ("weather.test_alert", "Weather: Test Alert", host.weather_test_alert),
        (
            "weather.feed_status",
            "Weather: Alert Feed Status...",
            host.open_weather_feed_status,
        ),
        ("weather.alert_choices", "Weather: Alert Choices...", host.open_weather_alert_choices),
        ("weather.watch_place", "Weather: Watch This Place", host.toggle_weather_current_place),
        (
            "weather.monitor_toggle",
            "Weather: Start or Stop Weather Monitoring",
            host.toggle_weather_monitoring,
        ),
        (
            "weather.monitor_pause",
            "Weather: Pause or Resume Alert Checks",
            host.toggle_weather_monitoring_pause,
        ),
        ("weather.tutorials", "Weather: Tutorials...", host.open_weather_tutorials),
        ("weather.past_date", "Weather: Weather on a Past Date...", host.open_weather_past_date),
        ("weather.history", "Weather: Weather History...", host.open_weather_history),
        ("weather.next_hours", "Weather: Next Few Hours", host.weather_next_hours),
        ("weather.right_now", "Weather: Right Now at the Station", host.weather_right_now),
        (
            "weather.forecast_discussion",
            "Weather: Forecast Discussion...",
            host.weather_forecast_discussion,
        ),
        (
            "weather.hazard_outlook",
            "Weather: Hazardous Weather Outlook...",
            host.weather_hazard_outlook,
        ),
        ("weather.uv_index", "Weather: UV Index Today", host.weather_uv_index),
        (
            "weather.usual_temperature",
            "Weather: Warmer or Colder Than Usual",
            host.weather_usual_temperature,
        ),
        ("weather.severe_outlook", "Weather: Severe Storm Outlook", host.weather_severe_outlook),
        ("weather.tropical_storms", "Weather: Tropical Storms", host.weather_tropical_storms),
        ("weather.report_fields", "Weather: Report Fields...", host.open_weather_report_fields),
        ("weather.around", "Weather: Weather Around Me...", host.weather_around_me),
        (
            "weather.family_backup",
            "Weather: Back Up Family Settings...",
            host.back_up_family_settings,
        ),
        (
            "weather.family_restore",
            "Weather: Restore Family Settings...",
            host.restore_family_settings,
        ),
        (
            "weather.report_style",
            "Weather: Compact Report On or Off",
            host.toggle_report_style,
        ),
    ):
        if command_id.startswith("weather.monitor_") and not watching:
            continue  # Customize Features turned Alert Monitoring off: no rows for it
        host.commands.try_register(
            command_id, title, handler, host._binding_for(command_id), feature_id="core.weather"
        )
    # The NOAA rows exist only where the radio half is installed and enabled,
    # which is the same condition their menu items are built under.
    if getattr(host, "listen_local_noaa_radio", None) is None:
        return
    if not host._weather_area_enabled("noaa_radio"):
        return  # Customize Features turned NOAA Weather Radio off: no palette rows either
    # Quill Weather has no radio engine, so it finds the station and cannot play it:
    # its row says "Find", where Radio and QUILL, which play it, say "Listen".
    listen_title = (
        "Weather: Listen to your Local NOAA Weather Radio"
        if getattr(host, "_NOAA_CAN_PLAY", True)
        else "Weather: Find your Local NOAA Weather Radio Station"
    )
    for command_id, title, handler in (
        (
            "weather.noaa_listen",
            listen_title,
            host.listen_local_noaa_radio,
        ),
        (
            "weather.noaa_update",
            "Weather: Update NOAA Weather Radio Directory",
            host.update_noaa_radio_directory,
        ),
    ):
        host.commands.try_register(
            command_id, title, handler, host._binding_for(command_id), feature_id="core.weather"
        )
