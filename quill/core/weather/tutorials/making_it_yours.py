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
                    "Home is rarely the only place that matters -- work, a parent's "
                    "town, the city a flight lands in tomorrow. Add each one the "
                    "same way, and name each one the way you would say it."
                ),
                command="weather.add_location",
                hear="The place added, under your name for it.",
                check="location-added",
            ),
            Step(
                title="Switch between them",
                body=(
                    "The Location chooser at the top of the Weather Center moves "
                    "between your saved places, and everything below it -- alerts, "
                    "conditions, forecast, outlook -- follows."
                ),
                command="weather.now",
                hear=(
                    "Loading weather for the place you chose, then its summary. "
                    "Choosing a place also makes it your primary place."
                ),
            ),
            Step(
                title="Know which one Quick Weather answers about",
                body=(
                    "Quick Weather always answers for your primary place: the "
                    "first one you added, until you choose another in the Weather "
                    "Center's Location list. That is what makes it a one-key "
                    "answer: it never has to ask which place you meant."
                ),
                command="weather.quick",
                hear="The primary place, named at the start of the line.",
            ),
            Step(
                title="Know which ones the watch covers",
                body=(
                    "All of them, unless you switch one off in Alert Choices or "
                    "with Watch This Place. Starting the watch says so as one "
                    "sentence across the places -- Weather monitoring on for 3 "
                    "places: Tucson, Boston, and Reno. No active alerts right now -- and "
                    "every alert names its own place in the Weather Alert window."
                ),
                hear="The combined summary, naming each place.",
            ),
            Step(
                title="Remove one you no longer need",
                body=(
                    "Select it in the Location chooser and press Remove Location "
                    "(Alt+M), or the Delete key in the list. You are asked first, "
                    "and the answer is No unless you choose Yes, so Enter or "
                    "Escape keeps the place. The watch stops covering a place you "
                    "remove."
                ),
                keys=("Delete",),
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
                    "Temperature in Fahrenheit or Celsius; wind in miles per hour, "
                    "kilometres per hour, knots or metres per second. Set these "
                    "first, because every other number in the app is read in them. "
                    "Settings is one long window that scrolls, with Save and Cancel "
                    "always at the bottom."
                ),
                command="weather.settings",
                hear="Each unit read back as you reach it.",
            ),
            Step(
                title="Decide how much forecast you want",
                body=(
                    "Forecast periods to show (1 to 14), extended daily outlook in "
                    "days (0 to 16) and hourly forecast in hours (0 to 48). Setting "
                    "the outlook or the hourly forecast to 0 turns that list off "
                    "entirely rather than leaving an empty control to arrow past."
                ),
                hear="Each length read back as you change it.",
            ),
            Step(
                title="Choose what is in the conditions paragraph",
                body=(
                    "A check box each for feels-like, humidity, dew point, wind and "
                    "gusts, cloud cover, pressure, visibility, chance of "
                    "precipitation, sunrise and sunset, the moon, the ultraviolet "
                    "index, air quality and the current local time there, and for "
                    "the newer lines: rain or snow starting soon, the next four "
                    "hours at a glance, daylight against yesterday, pollen and "
                    "sea conditions. Temperature and sky always show."
                ),
                hear="Each detail and its state as you check or uncheck it.",
                note=(
                    "This is a speech setting wearing a display setting's clothes: "
                    "every box you leave checked is a clause you hear on every "
                    "reading, for the rest of your life with the app."
                ),
            ),
            Step(
                title="Keep the moon, or drop it",
                body=(
                    "Moon phase, moonrise and moonset, with how full it is, are "
                    "computed on your own machine with no extra lookup, so keeping "
                    "them costs no time and no network -- only the seconds it "
                    "takes to speak them. The box is called Moon phase, moonrise "
                    "and moonset."
                ),
                hear=(
                    "In the Weather Center, a sentence such as: The moon is a "
                    "waxing gibbous, 82 percent lit. It rises at 3:10 PM and sets "
                    "at 1:20 AM."
                ),
            ),
            Step(
                title="Turn off the second clock if you never travel",
                body=(
                    "The local-time line is there because a forecast for somewhere "
                    "two zones away is easy to misread. If all your places share "
                    "your clock, switching it off makes every reading shorter."
                ),
                hear=(
                    "One fewer sentence at the top of every reading, and on the "
                    "end of Quick Weather."
                ),
                note=(
                    "The box is called Current local time at the location. Save "
                    "keeps every choice and says: Weather settings saved."
                ),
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
            "Reaching QUILL and Quill Radio, turning off whole areas you never "
            "use, keeping the app current, and where its help lives."
        ),
        steps=(
            Step(
                title="Open the family",
                body=(
                    "The QuillVille menu opens the other apps -- QUILL, Quill "
                    "Radio, and the rest -- and none of them takes another's keys. "
                    "Quill Weather never launches something you did not ask for."
                ),
                keys=("Alt+Q",),
                hear="The other apps, listed by name.",
            ),
            Step(
                title="Turn off an area you never use",
                body=(
                    "Customize Features, in the Options menu, leaves out a whole "
                    "area and every command under it: Alert Monitoring, or NOAA "
                    "Weather Radio if you never listen. Nothing is deleted; check "
                    "it again and it comes back."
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
                    "The User Guide and the Release Notes ship beside the app and "
                    "open from the Help menu, as do What's New and Product "
                    "Requirements. They open in your browser, so the app can be "
                    "closed to the tray meanwhile."
                ),
                keys=("Ctrl+Alt+G", "Ctrl+Alt+R"),
                hear="The document opening in your browser.",
            ),
            Step(
                title="Press F1 wherever you are standing",
                body=(
                    "F1 answers for the control under focus: what this window is "
                    "for, then what this control does and how to drive it, in a "
                    "field you can arrow through and copy. Escape puts you back "
                    "exactly where you were."
                ),
                keys=("F1",),
                hear="The window's purpose, then the control's own help.",
            ),
            Step(
                title="Stay current",
                body=(
                    "Check for Updates, in the Help menu, compares your version "
                    "with the newest Quill Weather release and, when there is one, "
                    "downloads it with spoken progress and offers to install it. "
                    "Being current matters more here than in most apps: this one is "
                    "watching for warnings."
                ),
                keys=("Ctrl+Alt+U",),
                hear=(
                    "Checking for updates, then either what is available or that "
                    "you are up to date."
                ),
            ),
        ),
        closing=(
            "Quill Weather is deliberately small. Everything it does not do, "
            "another app in the family does -- and it will open that app for you."
        ),
    ),
)
