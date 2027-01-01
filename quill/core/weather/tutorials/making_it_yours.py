"""Quill Weather, track 3: making it yours.

Three lessons about the parts you meet after the first week: several places
rather than one, the settings that change how the weather reads, and living
beside the rest of the family.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="more-than-one-place",
        title="More than one place",
        track="yours",
        minutes=4,
        surfaces=("Weather Center", "Quill Weather"),
        summary=(
            "Add the places you care about, switch between them, and know which "
            "of them the watch covers and which one Quick Weather answers about."
        ),
        steps=(
            Step(
                title="Add a second place",
                body=(
                    "Add each place you care about, such as work, a parent's town or the city "
                    "you are flying to. Add each one the same way, and name each one the way "
                    "you would say it."
                ),
                command="weather.add_location",
                hear="The place added, under your name for it.",
                check="location-added",
            ),
            Step(
                title="Switch between them",
                body=(
                    "In the main window, Alt+L moves to Location. Arrow to a place and its "
                    "weather loads. From anywhere in the window, Next Place and Previous Place "
                    "go through your list, and Alt+1 to Alt+9 go straight to the first nine."
                ),
                hear="The place's name, then a short summary when its weather arrives.",
                keys=("Alt+L", "Ctrl+PgDn", "Ctrl+PgUp"),
                note=(
                    "Move This Place Earlier and Move This Place Later, in the Places menu, "
                    "change the order."
                ),
            ),
            Step(
                title="Know which one Quick Weather answers about",
                body=(
                    "Quick Weather always answers for your primary place, which is the first "
                    "one you added. To choose another, show it and press Ctrl+Alt+Shift+Home, "
                    "or choose Make This the Primary Place in the Places menu. Looking at a "
                    "place does not change it."
                ),
                command="weather.quick",
                hear="The primary place, named at the start of the line.",
            ),
            Step(
                title="Know which ones the watch covers",
                body=(
                    "All of them, unless you switch one off in Alert Choices or with Watch This "
                    "Place. The start summary names them, and every alert names its own place "
                    "in the Weather Alert window."
                ),
                hear=(
                    "Weather monitoring on for 3 places: Tucson, Boston, and Reno. No active "
                    "alerts right now."
                ),
            ),
            Step(
                title="Remove one you no longer need",
                body=(
                    "Show the place, then choose Remove This Place in the Places menu, or press "
                    "Delete in Location. You are asked first, and the answer is No unless you "
                    "choose Yes, so Enter or Escape keeps the place. The watch stops covering a "
                    "place you remove."
                ),
                keys=("Ctrl+Shift+Del", "Delete"),
                hear=(
                    "A Remove Location question: Remove the place from your "
                    "saved locations? Then either Removed, and the name, or Kept "
                    "the location."
                ),
            ),
        ),
        closing=(
            "Places are cheap: the watch covers all of them at once, and only "
            "Quick Weather needs to know which one is first."
        ),
        then=("how-the-weather-reads",),
    ),
    Tutorial(
        slug="how-the-weather-reads",
        title="Decide how the weather reads",
        track="yours",
        minutes=5,
        surfaces=("Weather Settings",),
        summary=(
            "Units, how much forecast, and which details are in the paragraph -- "
            "the settings that decide how long the app takes to tell you "
            "something."
        ),
        steps=(
            Step(
                title="Open Settings and start with units",
                body=(
                    "Settings opens on a list of categories, with General first. Press Tab for "
                    "its settings: temperature in Fahrenheit or Celsius, and wind in miles per "
                    "hour, kilometers per hour, knots or meters per second. Ctrl+Tab moves to "
                    "the next category from anywhere. Save and Cancel are always at the bottom."
                ),
                command="weather.settings",
                hear="The Categories list, on General. Then each unit as you reach it.",
            ),
            Step(
                title="Decide how much forecast you want",
                body=(
                    "In the Report and Forecast category, set Forecast periods to show (1 to "
                    "14), Extended daily outlook in days (0 to 16) and Hourly forecast in hours "
                    "(0 to 48). Setting the outlook or the hourly forecast to 0 removes that "
                    "list. Report style here chooses sentences, or one figure to a line."
                ),
                hear="Each length read back as you change it.",
            ),
            Step(
                title="Choose what is in the conditions paragraph",
                body=(
                    "The Current Conditions category has a check box for each detail: "
                    "feels-like, humidity, dew point, wind, cloud, pressure, visibility, chance "
                    "of precipitation, sunrise and sunset, the moon, ultraviolet index, air "
                    "quality and local time. Below them are rain starting soon, the next four "
                    "hours, daylight, pollen and the sea. Temperature and sky always show."
                ),
                hear="Each detail and its state as you check or uncheck it.",
                note="Every box you leave checked adds to what you hear in every report.",
            ),
            Step(
                title="Keep the moon, or drop it",
                body=(
                    "Moon phase, moonrise and moonset is one of the Current Conditions check "
                    "boxes. It is worked out on your own computer, so it needs no internet "
                    "connection. Uncheck it for a shorter report."
                ),
                hear=(
                    "In the report, a sentence such as: The moon is a waxing gibbous, 82 "
                    "percent lit. It rises at 3:10 PM and sets at 1:20 AM."
                ),
            ),
            Step(
                title="Turn off the second clock if you never travel",
                body=(
                    "Current local time at the location adds the time there and the time where "
                    "you are to each report. If all your places share your time zone, uncheck "
                    "it to make every report shorter."
                ),
                hear=(
                    "One fewer sentence at the top of every reading, and on the "
                    "end of Quick Weather."
                ),
                note="Save keeps every choice and says: Weather settings saved.",
            ),
        ),
        closing=(
            "Nothing here changes what the app can tell you. It changes how long "
            "it takes to tell you, which is the setting that matters most when "
            "you ask twenty times a day."
        ),
        then=("weather-and-the-family",),
    ),
    Tutorial(
        slug="weather-and-the-family",
        title="Weather beside the other apps",
        track="yours",
        minutes=4,
        surfaces=("Quill Weather",),
        summary=(
            "Turning off whole areas you never use, keeping the app current, "
            "and where its help lives."
        ),
        steps=(
            Step(
                title="Turn off an area you never use",
                body=(
                    "Customize Features, in the Options menu, turns off a whole area and most "
                    "of its commands: Alert Monitoring, or NOAA Weather Radio. Nothing is "
                    "deleted. Check it again and it comes back."
                ),
                keys=("Ctrl+Alt+F",),
                hear=(
                    "Each area with a short description of what it covers. After "
                    "saving: Feature settings saved. Menu changes take effect the "
                    "next time you open Quill Weather."
                ),
            ),
            Step(
                title="Find the help that is already here",
                body=(
                    "The Help menu has the User Guide, Release Notes, What's New, Changelog and "
                    "Key Card. They open in your browser, so you can read them by heading. If "
                    "QuillVille installed Quill Weather for you, the User Guide and Release "
                    "Notes are on quillforall.org instead."
                ),
                keys=("Ctrl+Alt+G", "Ctrl+Alt+R"),
                hear="The document opening in your browser.",
            ),
            Step(
                title="Press F1 wherever you are standing",
                body=(
                    "F1 answers for the control under focus: first what this "
                    "control does and how to drive it, then what this window is "
                    "for, in a field you can arrow through and copy. Escape puts "
                    "you back exactly where you were."
                ),
                keys=("F1",),
                hear="The control's own help, then the window's purpose.",
            ),
            Step(
                title="Stay current",
                body=(
                    "Check for Updates, in the Help menu, looks for a newer Quill Weather. When "
                    "there is one, choose Install and restart now. Quill Weather closes, a "
                    "small window says what the update is doing, and Quill Weather opens again "
                    "by itself."
                ),
                keys=("Ctrl+Alt+U",),
                hear=(
                    "What is available, or that you are up to date. After an update: Updated "
                    "to, and the version you now have."
                ),
                note=(
                    "Cancel in that window stops the update, and is there only while stopping "
                    "is safe. Close or Escape hides the window and the update keeps going. A "
                    "portable copy updates without the window."
                ),
            ),
        ),
        closing=(
            "Quill Weather is deliberately small. Everything it does not do, "
            "another app in the family does, and each one opens on its own from "
            "the Start menu."
        ),
    ),
)
