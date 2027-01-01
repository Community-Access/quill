"""Quill Weather, track 3 (continued): looking further.

Alerts anywhere, recent rain, the extra report fields, pollen and the sea, the
forecasters' own text, and the hourly forecast with the moon. Split from
``looking_further`` to keep each module inside its line budget (GATE-11); the
lessons run on from that module.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="browse-alerts",
        title="Look up alerts anywhere",
        track="more",
        minutes=5,
        surfaces=("Weather Alert Browser",),
        summary=(
            "Check official alerts for a region or any place, without saving it, and "
            "narrow a long list to the ones that matter."
        ),
        steps=(
            Step(
                title="Open Browse Weather Alerts",
                body=(
                    "Browse Weather Alerts is in the Weather menu. It looks up alerts when "
                    "you ask. It does not change your saved places or what the alert watch "
                    "tells you."
                ),
                command="weather.alert_browser",
                hear="The Weather Alert Browser window opens.",
            ),
            Step(
                title="Choose where to look",
                body=(
                    "Scope offers every National Weather Service area, one U.S. state or "
                    "territory, Canada, a MeteoAlarm country or Norway, or Search for a "
                    "place. For a state, type its two-letter code, such as AZ. For a place, "
                    "type a city, postal code or address."
                ),
                keys=("Alt+S", "Alt+P"),
                hear="Each scope as you arrow, then the field it needs.",
            ),
            Step(
                title="Load the alerts",
                body=(
                    "Press Load Alerts, then read the Check status line. It names the source "
                    "and the time. It also tells you when a place is not covered or the "
                    "service could not be reached, which is not the same as no alerts."
                ),
                keys=("Alt+L",),
                hear="What was found, where it came from and when it was checked.",
            ),
            Step(
                title="Narrow the list",
                body=(
                    "Severity keeps one level. Hazard type keeps one category or event. "
                    "Filter by hazard, area or issuer keeps alerts that contain your words, "
                    "such as a county name. Hazard Summary counts the matching alerts by "
                    "hazard."
                ),
                keys=("Alt+V", "Alt+H", "Alt+F", "Alt+M"),
                hear="Fewer rows in Results as you filter.",
                note=(
                    "Save Filters as Default keeps your filters for next time. You hear: "
                    "Saved the default alert browser filters."
                ),
            ),
            Step(
                title="Read one in full",
                body=(
                    "In Results, arrow to an alert and press Enter. The issuer's own words "
                    "and instructions open in a window you can read line by line and copy. "
                    "Escape brings you back to the list."
                ),
                keys=("Alt+R", "Enter"),
                hear="The alert's full text.",
            ),
        ),
        closing="Use it for a trip, or for family somewhere else.",
        then=("recent-rain",),
    ),
    Tutorial(
        slug="recent-rain",
        title="How much rain or snow fell",
        track="more",
        minutes=4,
        surfaces=("Quill Weather", "Recent Rain Details"),
        summary=(
            "Hear how much rain and melted snow fell near a place in the United States, "
            "and check the details behind the figure."
        ),
        steps=(
            Step(
                title="Choose Recent Rain",
                body=(
                    "Show the place you want, then press Alt+S and arrow to Recent Rain, or "
                    "choose Recent Rain in the Weather menu. It covers the lower 48 U.S. "
                    "states."
                ),
                keys=("Alt+S",),
                hear="Recent Rain, as the selected report.",
            ),
            Step(
                title="Read the answer",
                body=(
                    "Press Alt+R and arrow through the report. It gives an amount, says that "
                    "nothing measurable fell, or says that the figure is unavailable and "
                    "why. Unavailable never means it stayed dry. The amount is rain plus "
                    "melted snow and ice."
                ),
                keys=("Alt+R", "Down arrow"),
                hear=(
                    "An amount with the time its 24 hours ended, or a sentence that says why "
                    "there is none."
                ),
            ),
            Step(
                title="Compare it with nearby gauges",
                body=(
                    "Further down are up to three volunteer gauges within about 25 miles, "
                    "with what each one measured and when. New snow is given separately. Not "
                    "reported means the observer did not measure snow, not that none fell."
                ),
                keys=("Down arrow",),
                hear="Each gauge's total and its new snowfall.",
            ),
            Step(
                title="Open Rain Details",
                body=(
                    "Press Alt+D for the source, the exact times and the place measured. The "
                    "24-hour window end chooser can end the window at midnight, 7 AM or 10 "
                    "AM, to match a morning gauge reading. Alt+C copies the details."
                ),
                keys=("Alt+D", "Alt+2"),
                hear="The Recent Rain Details window.",
                note="Both buttons appear only while Recent Rain is showing.",
            ),
        ),
        closing="For what is coming, choose Next hour in Show weather instead.",
    ),
    Tutorial(
        slug="report-fields",
        title="Choose extra Report Fields",
        track="more",
        minutes=5,
        surfaces=("Report Fields",),
        summary=(
            "Add extra fields to the Weather Center's current conditions, such as "
            "wind gusts, snow on the ground or the freezing level, and choose the "
            "order they are read in."
        ),
        steps=(
            Step(
                title="Open Report Fields",
                body=(
                    "It lists extra fields from Open-Meteo that Weather Now does not "
                    "already say. The ones you add are read in the order you put "
                    "them, at the end of the current conditions."
                ),
                command="weather.report_fields",
                hear=(
                    "The Report Fields window: Extra fields from Open-Meteo to add "
                    "to the Weather Now report, read in this order."
                ),
            ),
            Step(
                title="Choose a field and read what it means",
                body=(
                    "Field to add is a chooser of the fields you have not added, "
                    "for example Wind gusts, Snow on the ground, Freezing level, "
                    "Visibility, Thunderstorm energy (CAPE), UV index right now or "
                    "Day or night. The Meaning box says what the chosen one is."
                ),
                keys=("Down arrow",),
                hear="Each field's name, then its meaning in the Meaning box.",
            ),
            Step(
                title="Add it",
                body=(
                    "Press Add and the field goes to the end of Fields in the "
                    "report. Add several; each one you add leaves the chooser."
                ),
                hear="Added Wind gusts.",
            ),
            Step(
                title="Put the fields in your order",
                body=(
                    "Select one in Fields in the report and press Move Up or Move "
                    "Down. The fields are read from the top. Remove takes the "
                    "selected one out."
                ),
                hear=("Moved Wind gusts to 1 of 3. Or: Removed Wind gusts."),
            ),
            Step(
                title="Save with OK",
                body=(
                    "OK keeps the list and says how many extra fields you have; "
                    "Cancel closes without changing anything. The Weather Center "
                    "uses the fields from its next refresh."
                ),
                hear=(
                    "Report fields saved. 3 extra fields. Or: Report fields saved. No extra fields."
                ),
                note=(
                    "If the settings file cannot be written you hear: Could not save "
                    "the report fields, and why. Your list stays in the window."
                ),
            ),
            Step(
                title="Find them in the report",
                body=(
                    "Weather Now brings you to the weather report with Current conditions "
                    "showing. Press F5 to refresh. The fields follow the current conditions, in "
                    "your order. A field the service has no value for is left out. They are in "
                    "the Weather Center too."
                ),
                command="weather.now",
                hear=(
                    "The weather report. Arrow down to the extra sentences after the current "
                    "conditions."
                ),
            ),
        ),
        closing=(
            "Add only what you will use: every field is a sentence you hear on every refresh."
        ),
    ),
    Tutorial(
        slug="pollen-and-sea",
        title="Pollen and the sea",
        track="more",
        minutes=5,
        surfaces=("Weather Settings",),
        summary=(
            "Hear the pollen count in Europe and the state of the sea on the coast, "
            "and know why you hear nothing anywhere else."
        ),
        steps=(
            Step(
                title="Know where each one appears",
                body=(
                    "Pollen comes from a European forecast and is read only for places in "
                    "Europe. Sea conditions are read only for coastal places where Open-Meteo "
                    "has sea data. Anywhere else the line is left out."
                ),
                hear="Nothing is spoken for this step.",
            ),
            Step(
                title="Check they are switched on",
                body=(
                    "Settings has Pollen (Europe only) and Sea conditions (coastal "
                    "places only), both checked at first, among the current "
                    "conditions details. Uncheck one to drop it from every reading."
                ),
                command="weather.settings",
                hear="Each box and its state as you reach it.",
            ),
            Step(
                title="Read them in the report",
                body=(
                    "Weather Now brings you to the weather report with Current conditions "
                    "showing. Pollen and Sea are at the end, after the other extras. They are "
                    "in the same place in the Weather Center."
                ),
                command="weather.now",
                hear=(
                    "Pollen: birch high, grass low. Sea: waves 10 feet from the "
                    "west every 14 seconds, swell 10 feet, sea temperature 67 "
                    "degrees."
                ),
            ),
            Step(
                title="Know the quiet answers",
                body=(
                    "With no pollen in the air it says Pollen: none in the air "
                    "right now. Heights follow your unit: feet with Fahrenheit, "
                    "metres with Celsius. An inland place is remembered for the "
                    "session so it is not asked again."
                ),
                hear="Pollen: none in the air right now.",
            ),
            Step(
                title="Know what a failure sounds like",
                body=(
                    "If the service cannot be reached, the line says so, starting "
                    "with Pollen or Sea conditions, and that this is not the same "
                    "as no data. It never turns into a silent all clear."
                ),
                hear=(
                    "Sea conditions: Quill Weather could not get this from "
                    "Open-Meteo, and the reason."
                ),
            ),
        ),
        closing=(
            "Both are extras: if you do not need them, switch them off and the reading is shorter."
        ),
    ),
    Tutorial(
        slug="forecast-sources",
        title="Hear the forecasters: Forecast Sources",
        track="more",
        minutes=8,
        surfaces=("Area Forecast Discussion", "Hazardous Weather Outlook"),
        summary=(
            "Seven commands, on the Weather menu's Forecast Sources submenu, that "
            "answer one question each: the station reading, the forecasters' own "
            "words, UV, how unusual today is, and the storm outlooks."
        ),
        steps=(
            Step(
                title="Find the Forecast Sources submenu",
                body=(
                    "Open the Weather menu, then Forecast Sources. Each command has its own key "
                    "and is in the Command Palette. The first six answer for your primary "
                    "place. Tropical Storms answers for the place you are showing."
                ),
                hear="The submenu with seven items, each showing its key.",
                note=(
                    "With no place saved you hear: No weather location yet. Opening "
                    "Add Location. Outside the United States the National Weather "
                    "Service commands tell you they cover the United States."
                ),
            ),
            Step(
                title="Right Now at the Station",
                body=(
                    "The latest reading from the observing station near you, with "
                    "its age, so you know how fresh it is. It is spoken, not shown "
                    "in a window."
                ),
                command="weather.right_now",
                hear=(
                    "Getting the latest station reading near the place. Then: Right "
                    "now at the station's name: 72 degrees, clear, wind west 5 miles "
                    "per hour, with its age when it is not fresh."
                ),
            ),
            Step(
                title="Forecast Discussion",
                body=(
                    "The Area Forecast Discussion is what the forecasters write to "
                    "each other about the forecast and how sure they are. It is "
                    "long, so it opens in a read-only window with Copy and Close "
                    "rather than being spoken in full."
                ),
                command="weather.forecast_discussion",
                hear=(
                    "Getting the forecast discussion for the place. Then Area "
                    "Forecast Discussion, and the window."
                ),
            ),
            Step(
                title="Hazardous Weather Outlook",
                body=(
                    "The Hazardous Weather Outlook is the forecasters' look at "
                    "hazards over the next several days, in the same kind of "
                    "window as the discussion."
                ),
                command="weather.hazard_outlook",
                hear=(
                    "Getting the hazardous weather outlook for the place. Then "
                    "Hazardous Weather Outlook, and the window."
                ),
            ),
            Step(
                title="UV Index Today",
                body=(
                    "How strong the sun is today and the hours when sun protection "
                    "matters, in one sentence, for any place in the world."
                ),
                command="weather.uv_index",
                hear=(
                    "Getting the UV index for the place. Then: UV 9, very high, from 10 AM to 4 PM."
                ),
            ),
            Step(
                title="Warmer or Colder Than Usual",
                body=(
                    "Today's forecast high against the normal for this date. It "
                    "always answers, even when today is ordinary, and says what is "
                    "usual."
                ),
                command="weather.usual_temperature",
                hear=(
                    "Comparing today with the usual weather for the place. Then how "
                    "much warmer or colder, or: Today is about as warm as usual."
                ),
            ),
            Step(
                title="Severe Storm Outlook",
                body=(
                    "The three-day risk of severe storms from the Storm Prediction "
                    "Center, for the United States. Weather Now only mentions it when "
                    "there is a risk; this command always answers, including on a "
                    "quiet day."
                ),
                command="weather.severe_outlook",
                hear=(
                    "Getting the severe storm outlook for the place. Then: No severe "
                    "storms are in the Storm Prediction Center outlook for your area "
                    "for the next three days. Or: The severe storm outlook covers "
                    "the United States."
                ),
            ),
            Step(
                title="Tropical Storms",
                body=(
                    "Checks the National Hurricane Center for storms that matter to the place "
                    "you are showing, in the United States. If Tropical Systems is already in "
                    "Show weather, the report changes to it. If not, a window opens with the "
                    "answer."
                ),
                command="weather.tropical_storms",
                hear=(
                    "Checking tropical systems for the place. Then focus moves to the report, "
                    "or to a window with the answer."
                ),
                note=(
                    "No relevant systems means none matched this place in the latest report. It "
                    "is not an all-clear. Keep official alerts on."
                ),
            ),
            Step(
                title="Know what a failure sounds like",
                body=(
                    "If a service cannot be reached you hear Quill Weather could "
                    "not get that, and the reason, never a quiet nothing to report. "
                    "Alert Feed Status then lists which feed is having trouble."
                ),
                hear="Quill Weather could not get that, and the reason.",
            ),
        ),
        closing=(
            "These are the same sentences Weather Now says in passing, on request, "
            "each on its own key."
        ),
    ),
    Tutorial(
        slug="hourly-and-moon",
        title="The hourly forecast and the moon",
        track="more",
        minutes=4,
        surfaces=("Weather Center", "Weather Settings"),
        summary=(
            "Read the hour-by-hour forecast, choose how many hours it covers, and "
            "find the moon in the daily outlook and the conditions."
        ),
        steps=(
            Step(
                title="Open the Weather Center and find the hourly list",
                body=(
                    "Open the Weather Center from the Places menu, then press Alt+U. Hourly "
                    "forecast shows one line for each of the coming 24 hours at first. Selected "
                    "hour, under it, repeats the one you are on."
                ),
                keys=("Ctrl+Shift+C", "Alt+U"),
                hear="Hourly forecast, then the first hour's line.",
            ),
            Step(
                title="Arrow through the hours",
                body=(
                    "Each line gives the time, the temperature with its scale, the "
                    "sky and, when above zero, the chance of precipitation. The "
                    "highlighted hour repeats in Selected hour, which you can copy."
                ),
                keys=("Down arrow",),
                hear=(
                    "4 PM: 77 degrees Fahrenheit, partly cloudy. 20 percent chance "
                    "of precipitation."
                ),
            ),
            Step(
                title="Choose how many hours",
                body=(
                    "In Settings, Hourly forecast (hours, 0 = off) takes 0 to 48, "
                    "24 at first. At 0 the list and its box disappear. After saving, "
                    "press Refresh to fetch the new length."
                ),
                command="weather.settings",
                hear="The number as you change it, then Weather settings saved.",
            ),
            Step(
                title="Find the moon in the daily outlook",
                body=(
                    "Each line of Daily outlook (extended), Alt+O, includes that "
                    "day's moon phase and how full it is, and moonrise and moonset, "
                    "after the sunrise and sunset."
                ),
                keys=("Alt+O", "Down arrow"),
                hear=("Moon waxing gibbous, 82 percent lit. Moonrise 3:10 PM, moonset 1:20 AM."),
            ),
            Step(
                title="Find the moon in today's conditions",
                body=(
                    "The Current conditions paragraph says it for today when Moon "
                    "phase, moonrise and moonset is checked in Settings. It is "
                    "worked out on your own computer, so it needs no connection and "
                    "may be a few minutes off for the rise and set."
                ),
                hear=(
                    "The moon is a waxing gibbous, 82 percent lit. It rises at "
                    "3:10 PM and sets at 1:20 AM."
                ),
            ),
        ),
        closing=(
            "Hourly for the next day, the daily outlook for the next week and "
            "beyond, and the moon for the evening."
        ),
    ),
)
