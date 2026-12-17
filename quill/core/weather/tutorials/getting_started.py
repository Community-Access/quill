"""Quill Weather, track 1: the first ten minutes.

Add a place, use the main forecast and alerts, and find the everyday shortcuts.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="first-location",
        title="Add your first place",
        track="start",
        minutes=4,
        surfaces=("Quill Weather",),
        summary=(
            "Search for somewhere by ZIP code, town, county or address, pick the "
            "right one out of the results, and give it a name you would actually "
            "say."
        ),
        steps=(
            Step(
                title="Open Add Location",
                body=(
                    "On a fresh installation there is no saved place yet, so this "
                    "is the first thing to do. The main window is the weather "
                    "report for one of your places, and every command lives on "
                    "the menu bar."
                ),
                command="weather.add_location",
                hear=("The Add Weather Location window opens with focus in the search field."),
                note=(
                    "With no place saved, the main window shows a Getting started "
                    "line first. It names this same key and says that finding a "
                    "place uses the internet."
                ),
            ),
            Step(
                title="Search the way you think of the place",
                body=(
                    "A ZIP code, a town and state (Tucson, AZ), a county name, an "
                    "address, or exact coordinates like 32.2, -110.9 all work, in "
                    "any country. Use whichever you have; there is no right form "
                    "to learn. A National Weather Service zone or county code is "
                    "also accepted, and has a lesson of its own."
                ),
                keys=("Enter",),
                hear=(
                    "Searching for what you typed, then a count such as: 3 "
                    "results. Arrow to a place and press Enter to add it."
                ),
                note=(
                    "If nothing matches you hear: No places found for what you "
                    "typed. Try fewer words, a nearby town, or coordinates. "
                    "Emptying the field empties the results."
                ),
            ),
            Step(
                title="Pick the right one out of the results",
                body=(
                    "A search can match more than one place -- there are "
                    "Springfields in Illinois, Missouri and several other states -- "
                    "so the app never guesses. Arrow to the one you meant, and "
                    "choose Add Selected."
                ),
                keys=("Down arrow", "Alt+A"),
                hear="Each result read as a whole place, then: Added, and the name.",
                note=(
                    "If you press Add Selected with nothing chosen you hear: "
                    "Choose a place from the results first. If the place is "
                    "already saved you hear that, and it is added again."
                ),
                check="location-added",
            ),
            Step(
                title="Give it a name you would say out loud",
                body=(
                    "Type a friendly name -- Home, Mom's, Work -- into the name "
                    "field before you add it. The official name of a place is often "
                    "a county and a state you would never use in conversation, and "
                    "this is the name every announcement will use."
                ),
                hear="The place added under your own name for it.",
            ),
            Step(
                title="Know what the first place means",
                body=(
                    "The first place you add becomes your primary location: the one "
                    "Quick Weather answers about, and the one the NOAA Weather Radio "
                    "lookup and the Weather menu's one-place commands use. Choosing "
                    "another place in the Weather Center's Location list makes that "
                    "one primary instead. Add as many more as you like afterwards."
                ),
                hear="Nothing: this is the fact that explains Quick Weather's answer.",
            ),
            Step(
                title="Read the safety note once",
                body=(
                    "Quill Weather is an additional accessible weather tool. "
                    "Delivery can be delayed by network, device or provider "
                    "problems, so keep a NOAA Weather Radio, Wireless Emergency "
                    "Alerts and local emergency instructions as your primary "
                    "channels. That is stated here rather than buried."
                ),
                hear="Nothing: this is the paragraph worth reading twice.",
            ),
        ),
        closing=(
            "One place is enough to start. Everything comes from free, "
            "no-account sources -- the National Weather Service for United States "
            "conditions, forecasts and alerts, Environment Canada, MET Norway and "
            "MeteoAlarm for alerts in their countries, Open-Meteo for the "
            "worldwide forecast, outlook and air quality, and OpenStreetMap for "
            "the search."
        ),
        then=("read-the-weather", "one-line-answer"),
    ),
    Tutorial(
        slug="choose-home-forecast",
        title="Choose a forecast without reading through alerts",
        track="start",
        minutes=3,
        surfaces=("Quill Weather",),
        summary="Use the forecast chooser and open official warnings only when you want them.",
        steps=(
            Step(
                title="Select a saved location",
                body=(
                    "Press Alt+L and choose a saved place. Then press Tab. The Show "
                    "weather chooser announces which kind of report is selected."
                ),
            ),
            Step(
                title="Choose a forecast",
                body=(
                    "Arrow to the report you want, such as Next hour. Focus stays on "
                    "the chooser as the report updates. Tab through to read it."
                ),
            ),
            Step(
                title="Read or skip the alert",
                body=(
                    "If you land on Active alerts, press Enter for the issuer’s full "
                    "text, or Tab to skip to the report. Escape returns you from the "
                    "alert to the control that opened it."
                ),
            ),
            Step(
                title="Read at your own pace",
                body=(
                    "Use the arrow keys to read Weather report. Alt+R goes straight "
                    "to it next time. Press F1 for help with the focused control."
                ),
            ),
        ),
        then=("open-weather-brief",),
    ),
    Tutorial(
        slug="open-weather-brief",
        title="Get the essentials in a Weather Brief",
        track="start",
        minutes=2,
        surfaces=("Quill Weather",),
        summary="Read active alerts, current conditions and next-hour precipitation together.",
        steps=(
            Step(
                title="Open the brief",
                body=(
                    "With a saved place selected, press Ctrl+Shift+B or choose Weather, "
                    "then Weather Brief. Read the alert summary, conditions and "
                    "next-hour precipitation with the arrow keys."
                ),
            ),
            Step(
                title="Refresh if necessary",
                body=(
                    "Press Escape to close. If data is out of date or hasn't been "
                    "checked, press F5 in the main window. Unavailable is not an all-clear."
                ),
            ),
            Step(
                title="Read the full alert",
                body=(
                    "Choose Weather, then Active Alerts, to hear the issuer’s full "
                    "warning. A linked update can say what changed above the full text."
                ),
            ),
        ),
        then=("find-weather-radio",),
    ),
    Tutorial(
        slug="find-weather-radio",
        title="Find a NOAA Weather Radio station",
        track="start",
        minutes=2,
        surfaces=("Quill Weather",),
        summary="Find a local transmitter's frequency and a community stream when one is listed.",
        steps=(
            Step(
                title="Read the county's station list",
                body=(
                    "Choose a saved city or ZIP code, then choose Weather, then "
                    "NOAA Weather Radio. Read the call signs, frequencies and county "
                    "codes. A partial-county code applies only to the named area."
                ),
            ),
            Step(
                title="Listen if a stream is listed",
                body=(
                    "If Listen on GWES is available, activate it to open the listed "
                    "audio in your browser. If there is more than one, choose from "
                    "the list and press Enter. Listed streams can be delayed or offline."
                ),
            ),
            Step(
                title="Keep official alerts on",
                body=(
                    "No online listing is different from a failed lookup. Even without "
                    "a stream, the frequency can help you tune a receiver. Keep "
                    "official alerts enabled separately."
                ),
            ),
        ),
    ),
    Tutorial(
        slug="read-the-weather",
        title="Read everything it knows",
        track="start",
        minutes=6,
        surfaces=("Weather Center", "Quill Weather"),
        summary=(
            "The Weather Center, top to bottom, in the order it is written to be "
            "read: what is dangerous, what it is like now, what is coming, and "
            "where the numbers came from."
        ),
        steps=(
            Step(
                title="Open the Weather Center",
                body=(
                    "It reads top to bottom in priority order, which is the whole "
                    "design: the most urgent thing is the first thing, not the "
                    "prettiest thing."
                ),
                command="weather.now",
                hear=(
                    "The Weather Center opens, and the summary is spoken: Weather "
                    "for Tucson. There is 1 active alert. The most urgent is a "
                    "Heat Advisory."
                ),
                note=(
                    "Settings can turn that spoken summary off, and can stop the "
                    "report refreshing when the window opens. With no place saved "
                    "the status line says so and focus is on Add Location."
                ),
            ),
            Step(
                title="Start with the alerts, if there are any",
                body=(
                    "Watches, warnings and advisories, most severe first. Arrow "
                    "through them and the full official text -- including the "
                    "instructions, which is the part that tells you what to do -- "
                    "appears in the read-only box just below, where you can review "
                    "and copy it."
                ),
                keys=("Down arrow", "Tab"),
                hear="Each alert's headline, then its full text in the box below.",
                note=(
                    "When there are no alerts that box is hidden rather than empty, "
                    "so you never stop on a field with nothing in it."
                ),
            ),
            Step(
                title="Read the current conditions as a paragraph",
                body=(
                    "Temperature, feels-like, sky, humidity, dew point, wind and "
                    "gusts, cloud, pressure, visibility, chance of precipitation, "
                    "sunrise and sunset, the moon, ultraviolet index and air quality "
                    "-- written out as sentences for speech rather than as a table "
                    "of abbreviations. Any extras you have switched on follow, such "
                    "as rain starting soon."
                ),
                keys=("Tab",),
                hear="A warm paragraph, with the observation time in the place's own zone.",
            ),
            Step(
                title="Notice the two clocks",
                body=(
                    "The report leads with the local day and time where you "
                    "searched, the time where you are, and when the reading was "
                    "taken -- checked just now, or the exact minute in your own "
                    "clock for an older one. When both are in the same zone it says "
                    "so once instead of repeating itself."
                ),
                hear="Right now it is Thursday, 9:51 AM in Tucson, and 6:51 AM where you are.",
            ),
            Step(
                title="Walk the forecast",
                body=(
                    "The National Weather Service period forecast -- This "
                    "Afternoon, Tonight, and on. Arrow the list and each period's "
                    "full text appears below, led by its day and temperature so it "
                    "stands alone when read out of order. Settings can hide the box "
                    "with Show detailed forecast text."
                ),
                keys=("Down arrow",),
                hear="Each period's name, then its detail in the box below.",
            ),
            Step(
                title="Look further out, and hour by hour",
                body=(
                    "The daily outlook reaches ten days by default (up to sixteen), "
                    "each day one friendly line. The hourly list gives the time, "
                    "temperature, sky and chance of precipitation for the coming "
                    "24 hours by default (up to 48). Both lengths are set in "
                    "Settings, and 0 switches either one off."
                ),
                keys=("Tab", "Down arrow"),
                hear=(
                    "Monday, July 20: Clear. High 98, low 75 degrees. "
                    "Sunrise 5:42 AM, sunset 7:38 PM."
                ),
            ),
            Step(
                title="Check where the numbers came from",
                body=(
                    "The status line names the National Weather Service office and "
                    "the observation station. Two stations a few miles apart can "
                    "disagree about the wind, and knowing which one you are reading "
                    "is the difference between a puzzle and a fact."
                ),
                keys=("Tab",),
                hear="The office and the station, by name.",
            ),
            Step(
                title="Refresh, and leave",
                body=(
                    "Refresh pulls the latest at any time, and while the window is "
                    "open it refreshes itself on the Refresh every (minutes) "
                    "setting, quietly, speaking only if the alerts change. Close "
                    "leaves the alert "
                    "watch untouched: monitoring keeps running whether or not the "
                    "Weather Center is open."
                ),
                keys=("Alt+R", "Escape"),
                hear=(
                    "Loading weather for the place, then the summary again. On "
                    "Escape, Exited Weather Center."
                ),
                note=(
                    "If a refresh fails the window keeps the earlier reading and "
                    "its status line says so: Could not load weather, Still "
                    "showing the earlier reading, and that Refresh tries again."
                ),
            ),
        ),
        closing=(
            "That is everything the app knows about a place. The next lesson is "
            "the same answer in one line, without opening anything."
        ),
        then=("one-line-answer",),
    ),
    Tutorial(
        slug="one-line-answer",
        title="The one-line answer",
        track="start",
        minutes=3,
        surfaces=("Quill Weather",),
        summary=(
            "Quick Weather speaks a summary of your primary place without opening "
            "a window -- and you decide what goes in it."
        ),
        steps=(
            Step(
                title="Ask, and listen",
                body=(
                    "One key, one sentence, no window. This is the key to keep in "
                    "your fingers: it is the answer to the question people actually "
                    "ask twenty times a day."
                ),
                command="weather.quick",
                hear=(
                    "Getting weather for Tucson. Then: Here is the weather for "
                    "Tucson, Arizona. It is 96 degrees Fahrenheit and mostly "
                    "clear. It feels like 101 degrees. The wind is blowing from "
                    "the west-northwest at 5 miles per hour. There is 1 active "
                    "alert. The most urgent is a Heat Advisory. This reading is 12 "
                    "minutes old. Then the local time."
                ),
                note=(
                    "With no place saved you hear: No weather location yet. Opening Add Location."
                ),
            ),
            Step(
                title="Hear the alert count in it",
                body=(
                    "When something is active, the line says how many alerts there "
                    "are and names the most urgent. That is deliberate: the quick "
                    "answer should never be the one that leaves out the warning. "
                    "With none it says: There are no active alerts. The count "
                    "follows your Settings severity floor and hidden events, as "
                    "Weather Now does."
                ),
                hear="There is 1 active alert. The most urgent is an Excessive Heat Warning.",
            ),
            Step(
                title="Decide what the line says",
                body=(
                    "Settings has a Quick Weather line includes section: "
                    "feels-like, wind, humidity, the active-alert count and the "
                    "data age can each be switched on or off. Humidity is off until "
                    "you switch it on; data age, such as This reading is 12 minutes "
                    "old, is on. A one-line answer that takes eight seconds "
                    "to speak is not a quick answer."
                ),
                command="weather.settings",
                hear=(
                    "Each check box read with its state as you reach it, then, "
                    "on Save: Weather settings saved."
                ),
            ),
            Step(
                title="Jump straight to the alerts instead",
                body=(
                    "Active Alerts opens the Weather Center with focus already on "
                    "the alerts list, which is the fewest keystrokes between you and "
                    "the official text of a warning."
                ),
                command="weather.alerts",
                hear=(
                    "The Weather Center opens with focus on the Active Alerts "
                    "list, and the summary is spoken."
                ),
            ),
        ),
        closing=(
            "Quick Weather for the everyday question, Active Alerts for the "
            "serious one, the Weather Center when you want everything."
        ),
        then=("start-watching",),
    ),
)
