"""What every Quill Weather window is *for* -- the F1 help's closing paragraph.

Quill Radio authored this first (:mod:`quill.core.radio.surface_help`,
2026-08-23), QUILL Cast followed (2026-08-24), and the F1 engine has been
family-wide since the start -- but Quill Weather answered F1 with the generic
sentence, which is true and useless. This module is Weather's half: the
wx-free catalogue of surface purposes keyed by window title, composed by
:mod:`quill.ui.app_context_help` exactly as Radio's and Cast's are.

Keyed by **window title** for the same reasons the siblings are: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report. Weather's titles are static (no live data in them), so
almost everything here resolves exactly.

The catalogue is **gated** (GATE-WEATHER-HELP,
``quill/tools/weather_help_audit.py``): every ``wx.Frame``/``wx.Dialog``
title constructed in the weather UI must resolve here, so a new surface
cannot ship without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the listener ("your locations"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus, and the menu labels carry every shortcut.
"""

from __future__ import annotations

# Re-exported so Weather's help code and tests need one import, matching the
# Radio and Cast catalogues.
from quill.core.control_help import (
    compose_control_body as compose_control_body,
)
from quill.core.control_help import (
    role_usage as role_usage,
)

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Show and Hide Key": (
        "Choose one key that shows and hides Quill Weather from any program. Type it, "
        "for example with Ctrl, Alt and Shift held, or leave the box empty for "
        "no key. A key another QuillVille app already uses is refused, and you "
        "are told whose it is."
    ),
    # -- the windows -------------------------------------------------------------
    "Quill Weather": (
        "The weather for one of your saved places, as text you read line by "
        "line: active alerts first, then current conditions and the forecasts. "
        "The Location box switches places (so do Ctrl+Page Down and Ctrl+Page "
        "Up, and Alt+1 to Alt+9), F5 fetches again, and the Places menu makes a "
        "place your primary one or removes it. Every other command is on the "
        "menu bar. F6 or Shift+F6 enters the status bar: arrow among Location, "
        "Alerts, Monitoring and AI, Home and End jump to an end, and Escape, F6 "
        "or Shift+F6 returns here. In the background it watches official alerts for every "
        "saved place and speaks new warnings, even from the system tray. Until "
        "you have a place, a line at the top says how to add one; closing the "
        "window keeps monitoring in the tray by default."
    ),
    "Ask": (
        "A conversation about the weather, on whichever AI is in use: your primary "
        "place's name, never its coordinates, the current conditions, the next hours, "
        "the forecast and any active alerts by their official names go with every "
        "message. Type in Your message and send it with Enter, or Control+Enter if you chose "
        "that; the reply is read aloud and "
        "added to the conversation above. Quick questions holds Do I need a coat at 5? "
        "and a few more."
    ),
    "Should I Go Out?": (
        "The AI's answer to Should I Go Out?, in plain words, from the forecast for "
        "the place you are showing. Any active alert comes first, in the Weather Service's own "
        "words, never reworded by the AI. Copy puts the answer on the clipboard."
    ),
    "Choose Your AI": (
        "Choose where Quill Weather's AI comes from: QUILL's free AI, your ChatGPT plan, "
        "GitHub Copilot or your own key. Quill Weather signs in on its own, as "
        "QUILL Weather. The list says which is in use; Enter uses the selected one or "
        "signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page. "
        "Open Billing opens its billing page where available."
    ),
    "Quill Weather Tutorials": (
        "Guided lessons, one step at a time, that can run the step for you and "
        "notice when you have done it. The contents list is grouped by track and "
        "remembers where you stopped; typing 'here' in the filter box narrows it "
        "to the tutorials about the window you came from. Follow me watches what "
        "the app is doing -- never which key you pressed -- and moves you on by "
        "itself."
    ),
    "Alert Choices": (
        "Choose which saved places Weather Guardian watches, which alerts it tells you "
        "about, how it tells you, and when it stays quiet. Which alerts picks a ready-made "
        "set (Everything, Essentials, Safety) or your own; Places switches places on or off, "
        "snoozes them, watches one for a while, or sets a schedule; How you are told chooses "
        "speech and a sound for each severity; Quiet hours holds back everything below "
        "Extreme, unless you let Extreme alerts break through. Alerts these choices hide "
        "are never lost: they stay in the alert list and in Alert Feed Status. Preview says "
        "what would happen to a sample alert, Test Alert plays the whole alert for the "
        "sample's severity with the sound you set for it, and OK keeps your choices; "
        "Cancel changes nothing."
    ),
    "Alert Feed Status": (
        "Whether Quill Weather can reach the services that give it alerts, and the last "
        "alerts it was given. For each place you watch it says the state, the last successful "
        "check, the last attempt and, when a check failed, what went wrong in plain words. "
        "A check that failed is never the same as no alerts: alerts shown from before are "
        "marked last known. Copy puts the report on the clipboard."
    ),
    "Recent Rain Details": (
        "Review the source and exact evidence behind Recent Rain. The window-end "
        "choice selects a 24-hour observation window, including 7 a.m. local time "
        "for a common morning gauge reading. The read-only details name the place "
        "and coordinate basis, sample point, NOAA source and product, raster or item "
        "ID, accumulation window, local and UTC valid times, and raw and displayed "
        "units. NOAA estimates liquid-equivalent precipitation, not rain-only or snowfall "
        "depth, and does not provide precipitation type. Nearby CoCoRaHS volunteer gauge "
        "totals may include melted snow; new snowfall depth is separate, and missing snow "
        "observations are not zero. Each station has its own observation time. Copy "
        "Rain Details puts the same evidence on the clipboard."
    ),
    "Weather Center": (
        "The full text weather report for one location at a time, in "
        "reading order: active alerts first, then current conditions, the "
        "period forecast, the hourly forecast, and the extended daily "
        "outlook. Each list pairs with a read-only detail box below it that "
        "follows your selection, so arrowing a list reads the full official "
        "text; a box with nothing to show is hidden, and the period box is also "
        "hidden when Show detailed forecast text is cleared in Settings. The "
        "Location chooser switches places, Refresh re-pulls (and it refreshes "
        "quietly by itself at the Settings interval), Remove Location (or Delete in the "
        "chooser) asks first and keeps the place unless you answer Yes, and Add "
        "Location and Settings open their own windows."
    ),
    "Add Weather Location": (
        "Save a new place to watch. Type a ZIP code, city, county, address, or "
        "a forecast zone code such as MDZ013 and press Search; the matching "
        "places, anywhere in the world, come back as a list so same-named towns "
        "are told apart. A five-digit US ZIP can use a second keyless postal "
        "service when OpenStreetMap is empty, times out or fails. Add Selected "
        "saves the one you choose. A bare latitude,longitude pair resolves to "
        "that exact point with no search."
    ),
    "Weather Settings": (
        "Every weather preference, in categories: the list on the left holds "
        "General (units, and in Quill Weather what it shows when it starts), "
        "Report and Forecast, Current Conditions, Quick Weather, Alerts and "
        "Alert Sound, and the chosen category's settings appear beside it as a "
        "named group. Ctrl+Tab and Ctrl+Shift+Tab move between categories from "
        "anywhere. OK applies every page at once; Cancel changes nothing."
    ),
    "Weather History": (
        "The weather of the past for one of your places: today's date over many "
        "years, another date over many years, or a date range, with a summary in "
        "plain words of how it compares with normal and the records. Look Up runs "
        "it; Go to Date (Ctrl+G) opens one day from the list hour by hour. Every day "
        "looked up is saved on your computer, so a second look needs no internet."
    ),
    "Weather on a Past Date": (
        "One past day's weather, read like the current report: the high and low, "
        "rain and snow, wind, sunrise and sunset, then each hour, and how the day "
        "compared with normal. Type a date in the Date field and press Enter, then "
        "move a day, a week, a month or a year at a time with the buttons or the keys "
        "their help names; Ctrl+G returns to the Date field and Ctrl+S saves a range."
    ),
    "Save Weather for a Date Range": (
        "Save every day between two dates, up to a year, as a spreadsheet file (CSV) "
        "or as plain text, in your units, with the data credits. Save asks where to "
        "put the file; Close leaves without saving."
    ),
    "Weather Brief": (
        "Read current conditions, next-hour precipitation, and active alerts for "
        "the selected place in one report. Close and press F5 to check again. "
        "Use Active Alerts for the issuer’s complete warning."
    ),
    "NOAA Weather Radio": (
        "Read the county’s listed NOAA transmitters and frequencies. If a listed "
        "station has a matching stream listed, Listen on GWES opens it in your "
        "browser. Keep official weather warnings separate."
    ),
    "Listen on GWES": (
        "Choose a listed community weather radio stream and press Enter to open "
        "it in your browser. Escape closes without opening a stream."
    ),
    "Weather Around Me": (
        "Rain and snow within about 50 miles (80 kilometres) of the place you are showing, one "
        "line for each direction, and whether it is moving toward you. It comes from the "
        "current weather at the eight compass points around you, not from radar."
    ),
    "Tropical Systems": (
        "Read official tropical alerts for this place first, followed by nearby "
        "storm-center information when available. A storm center is not an arrival "
        "forecast. Escape closes this report."
    ),
    "Coastal Water Levels": (
        "Read the latest measured level and any available predictions at a nearby "
        "NOAA tide station. The report names the station and its reference level. "
        "This is not a flood warning. Escape closes this report."
    ),
    "Aurora": (
        "Read local NOAA aurora model guidance. Darkness and a favorable model "
        "signal do not guarantee a sighting. Escape closes this report."
    ),
    "Report Fields": (
        "Choose extra details from Open-Meteo to add to the end of the current "
        "conditions in Weather Now, and the order they are read in. Add puts a "
        "field on the list, Move Up and Move Down reorder it, Remove takes one "
        "out, and OK saves."
    ),
    "Area Forecast Discussion": (
        "The forecasters' own written discussion of the forecast, from the National "
        "Weather Service office for the place you are showing, cleaned up to read aloud. "
        "Read it with the arrow keys; Copy puts it on the clipboard."
    ),
    "Hazardous Weather Outlook": (
        "The forecasters' own outlook of hazardous weather expected over the coming "
        "days, from the National Weather Service office for the place you are showing. Read "
        "it with the arrow keys; Copy puts it on the clipboard."
    ),
    # -- the shared shell dialogs, as this app titles them -----------------------
    "Customize Quill Weather Features": (
        "Turn whole areas of Quill Weather on or off -- alert monitoring, "
        "NOAA Weather Radio. Turning one off removes its menu items and "
        "Command Palette rows at the next launch; nothing you have saved is "
        "deleted."
    ),
}

# Release channels: the shared windows (quill/ui/updates) take their titles and
# purposes from one place, so a title can never ship without its F1 paragraph.
from quill.core.updater.wording import window_titles as _channel_windows  # noqa: E402

PURPOSES.update(_channel_windows("Quill Weather"))

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Weather Alert Browser",
        "Browse official weather alerts for a region or search for a place. "
        "Load Alerts checks the chosen scope. Filter by severity, hazard, area or "
        "issuer, then press Enter on a result to read or copy the full alert.",
    ),
    (
        "Weather Hazard Summary",
        "Read how many matching alerts and affected areas the browser found for "
        "each hazard, along with the earliest known end. Close returns to the browser.",
    ),
    (
        "Official Weather Alert Details",
        "Read the selected alert and its instructions with the arrow keys. "
        "Copy saves the text to the clipboard. Escape returns to the alert list.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
    (
        # "Weather Alert: Wind Advisory", "Weather Alert: Wind Advisory, 2 of 3".
        "Weather Alert",
        "A weather alert, in the issuer's own words, opened the moment the watch "
        "found it -- also when Quill Weather is in the tray, and at startup for an "
        "alert issued while it was closed. Read the text field with the arrow keys; "
        "Previous and Next move between alerts when there are several, newest "
        "first. Close or Escape closes it, and the watch keeps running.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface in the weather tree; it
#: exists so a shared-shell or brand-new window still answers F1 with
#: something true rather than nothing.
GENERIC_PURPOSE = (
    "A Quill Weather window. Tab moves between its controls, Escape closes "
    "it, and F1 on any control explains that control."
)


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty)."""
    stripped = title.strip()
    exact = PURPOSES.get(stripped)
    if exact:
        return exact
    for prefix, purpose in PREFIX_PURPOSES:
        if stripped.startswith(prefix):
            return purpose
    return GENERIC_PURPOSE


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    stripped = title.strip()
    if stripped in PURPOSES:
        return True
    return any(stripped.startswith(prefix) for prefix, _p in PREFIX_PURPOSES)
