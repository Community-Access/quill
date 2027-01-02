"""Quill Weather, track 3: looking further.

Weather on other days (a past date, and the same date over the years), the next
few hours, the weather around you, the extra report fields, pollen and the sea,
the forecasters' own text, and the hourly forecast with the moon. Every lesson
is one command or one window and stands alone.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="past-date",
        title="Weather on a past date",
        track="more",
        minutes=8,
        surfaces=("Weather on a Past Date",),
        summary=(
            "Look up what the weather was on any day since 1940, move a day, a "
            "week, a month or a year at a time, and save a run of days to a file."
        ),
        steps=(
            Step(
                title="Open Weather on a Past Date",
                body=(
                    "It opens on the place you are showing, with focus in the Date field. "
                    "The Place chooser at the top holds every saved place, and "
                    "changing it shows the same date for that place."
                ),
                command="weather.past_date",
                hear=("The Weather on a Past Date window, with focus in the Date field."),
                note=(
                    "With no place saved you hear: No saved places yet. Add one "
                    "with Weather, Add Location. The Go button is dimmed."
                ),
            ),
            Step(
                title="Type a date and press Enter",
                body=(
                    "Say it the way you would: 2011-03-14, March 14, 2011, 14 March "
                    "2011, 3/14/2011, yesterday, 3 days ago, last week or a year "
                    "ago today. It is a plain text field, not a calendar, so a "
                    "screen reader reads it normally. What you typed stays in the "
                    "field if it cannot be used."
                ),
                keys=("Enter",),
                hear=(
                    "The long date, then the day in brief: Monday, March 14, 2011, "
                    "and the sky, high and low."
                ),
                note=(
                    "If it cannot read the date you hear what to type instead, "
                    "such as Type a date first, such as 2011-03-14 or yesterday."
                ),
            ),
            Step(
                title="Read the day",
                body=(
                    "Weather that day holds the whole day as sentences: the sky, "
                    "high and low, feels like, rain and snow, wind, sunrise and "
                    "sunset, and how it compared with normal. Hour by hour is a "
                    "list with Time, Conditions, Temperature, Feels like, "
                    "Precipitation and Wind."
                ),
                keys=("Tab", "Down arrow"),
                hear="Each hour as a row.",
            ),
            Step(
                title="Move a day, a week, a month or a year",
                body=(
                    "Alt+Left and Alt+Right move a day, and Shift adds a week. Page "
                    "Up and Page Down also move a day when focus is not in the text "
                    "box, a list or the Place chooser. Ctrl+Page Up and Ctrl+Page "
                    "Down move a month; add Shift for the same day a year earlier "
                    "or later. Buttons do the same: Back a Day, Forward a Day, "
                    "Same Day Last Year and Same Day Next Year."
                ),
                keys=("Alt+Left", "Alt+Right", "Ctrl+Page Up", "Ctrl+Shift+Page Up"),
                hear="The new date first, then the day in brief.",
            ),
            Step(
                title="Browse a whole year or month",
                body=(
                    "Type just 2011, or March 2011, and press Enter. Days in this "
                    "span lists every day, oldest first, with Conditions, High, Low "
                    "and Precipitation. Press Enter on a day to open it."
                ),
                keys=("Enter",),
                hear="How many days, then the list.",
            ),
            Step(
                title="Return to the date field, or to a recent date",
                body=(
                    "Ctrl+G jumps back to the Date field from anywhere in the "
                    "window. Recent dates holds the last ten you looked at, newest "
                    "first, with their places; Enter on one opens it again."
                ),
                keys=("Ctrl+G", "Enter"),
                hear="The date opened again, with its place.",
            ),
            Step(
                title="Copy the day or save a range",
                body=(
                    "Copy Day puts the day, every hour and the data credits on the "
                    "clipboard. Save Range (Ctrl+S) asks for a From and To date, up "
                    "to a year apart, and a format -- a spreadsheet file or plain "
                    "text -- then Save... asks where."
                ),
                keys=("Ctrl+S",),
                hear="Saved 31 days to the file's name.",
            ),
            Step(
                title="Know the limits",
                body=(
                    "The history starts on January 1, 1940, and runs to today. The "
                    "last few days come from more recent data and say so. A date "
                    "that is in the future, or before 1940, is not shown and you "
                    "are told why."
                ),
                hear=(
                    "March 14, 2031 is in the future. Weather on a Past Date shows "
                    "days up to today; Weather Now has the forecast."
                ),
                note=(
                    "If a lookup fails you hear: Could not get the date, and why. "
                    "Alert Feed Status shows whether the history feed can be reached."
                ),
            ),
        ),
        closing=(
            "Weather History, in the next lesson, finds the same date across many "
            "years and opens any one of its days here."
        ),
        then=("history",),
    ),
    Tutorial(
        slug="history",
        title="Weather History: the same day over the years",
        track="more",
        minutes=5,
        surfaces=("Weather History",),
        summary=(
            "Compare today, or any date, with the same date in earlier years, or "
            "summarize a run of days, and read how it compares with normal."
        ),
        steps=(
            Step(
                title="Open Weather History",
                body=(
                    "It opens on the place you are showing, with the Kind of lookup set to "
                    "On this day, over the years. Place and Kind of lookup are the "
                    "first two fields."
                ),
                command="weather.history",
                hear="The Weather History window, with focus on the Place chooser.",
                note=(
                    "With no place saved you hear: No saved places yet. Add one "
                    "with Weather, Add Location. Look Up is dimmed."
                ),
            ),
            Step(
                title="Look up today over the years",
                body=(
                    "Years to look back runs from 1 to 85 and starts at 20; the "
                    "data goes back to 1940. Press Look Up, or Enter. Every year "
                    "looked up is saved, so asking again costs nothing."
                ),
                keys=("Enter",),
                hear=(
                    "Looking up weather history for the place, then how today compares with normal."
                ),
            ),
            Step(
                title="Choose another date",
                body=(
                    "Set Kind of lookup to Another date, over the years. Month and "
                    "Day appear, and Years to look back stays. Pick the month, set "
                    "the day from 1 to 31, and press Look Up."
                ),
                hear="Or, for a day that does not exist: April has no day 31.",
            ),
            Step(
                title="Look up a date range",
                body=(
                    "Set Kind of lookup to A date range. From and To appear, as "
                    "year-month-day, like 2024-06-01 and 2024-06-30; a range can be "
                    "up to 366 days, from 1940 to today. A range that is longer, or "
                    "reaches outside those dates, is cut and the answer says so "
                    "first. The fields for years and day are hidden, so Tab "
                    "never stops on one that does nothing."
                ),
                hear=(
                    "Or: The From date needs to be year-month-day, like 2024-06-01. "
                    "Or, for a cut range: A range can be at most 366 days, so only "
                    "the first 366 days were looked up."
                ),
            ),
            Step(
                title="Read the summary and the days",
                body=(
                    "Summary says it in plain words: how the day compares with "
                    "normal, the records, and how often it rained or snowed. Day by "
                    "day lists one row a day with Date, Conditions, High, Low and "
                    "Precipitation, newest first. The data credits are under it."
                ),
                keys=("Tab", "Down arrow"),
                hear="The summary, then each day's row as you arrow.",
            ),
            Step(
                title="Open one day hour by hour",
                body=(
                    "Press Enter on a day in the list, or Go to Date... (Ctrl+G). "
                    "That opens Weather on a Past Date for that day, where each "
                    "hour is a row."
                ),
                keys=("Enter", "Ctrl+G"),
                hear="The Weather on a Past Date window, on that date.",
            ),
            Step(
                title="Copy the whole lookup",
                body=(
                    "Copy puts the summary, every day and the data credits on the "
                    "clipboard. Close or Escape returns you to where you were."
                ),
                hear="Weather history copied.",
                note=(
                    "If Copy has nothing yet you hear: Nothing to copy yet. Look "
                    "something up first."
                ),
            ),
        ),
        closing=(
            "Use On this day for a feel for what is normal, and a date range when "
            "you need the numbers for a report."
        ),
    ),
    Tutorial(
        slug="next-hours",
        title="The next few hours",
        track="more",
        minutes=6,
        summary=(
            "Hear whether rain or snow is about to start, how the next four hours "
            "look, and whether the days are getting longer, in one key."
        ),
        steps=(
            Step(
                title="Ask for the next few hours",
                body=(
                    "Next Few Hours speaks for the place you are showing without opening a "
                    "window, a little like Quick Weather but looking ahead. It "
                    "answers with up to three short parts, one after another."
                ),
                command="weather.next_hours",
                hear=(
                    "Getting the next few hours for the place, then the parts "
                    "below as one announcement."
                ),
                note=(
                    "With no place saved you hear: No weather location yet. Opening Add Location."
                ),
            ),
            Step(
                title="Listen for rain or snow starting",
                body=(
                    "The first part looks at the next two hours in fifteen-minute "
                    "steps. It says when rain or snow starts or stops, how heavy it "
                    "is, or that none is expected. Outside North America and "
                    "central Europe the steps are worked out from hourly data, and "
                    "it says so."
                ),
                hear=(
                    "Light rain starting in about 30 minutes. Or: No rain or snow "
                    "expected in the next 2 hours."
                ),
            ),
            Step(
                title="Listen to the four-hour glance",
                body=(
                    "The second part says where the temperature is heading, when "
                    "the sky changes, the highest chance of precipitation when it "
                    "is 20 percent or more, and the wind when it is notable, all in "
                    "your own units."
                ),
                hear=(
                    "Forecast through 5 PM: 61 this hour, falling to 55. Sky: cloudy this hour, "
                    "then light rain from 3 PM."
                ),
            ),
            Step(
                title="Listen to the daylight line",
                body=(
                    "The last part says how long the day is and how that compares "
                    "with yesterday, so you can tell the days are getting longer or "
                    "shorter."
                ),
                hear=("10 hours 15 minutes of daylight today, 2 minutes less than yesterday."),
            ),
            Step(
                title="Choose which lines the report carries",
                body=(
                    "In Settings, the Current Conditions category has three check boxes: Rain "
                    "or snow starting soon, The next four hours at a glance, and Daylight today "
                    "against yesterday. All are checked at first. They decide which of these "
                    "lines end your weather report. The Next Few Hours command always says all "
                    "three."
                ),
                command="weather.settings",
                hear="Each box and its state as you reach it.",
            ),
            Step(
                title="Know what a failure sounds like",
                body=(
                    "If the forecast service cannot be reached, it says so and that "
                    "this is not the same as no data. A missing line is never a "
                    "silent all clear."
                ),
                hear=(
                    "Quill Weather could not get this from Open-Meteo, and the "
                    "reason. This is not the same as no data. Try again in a few "
                    "minutes."
                ),
            ),
        ),
        closing=(
            "Quick Weather is the answer for now, Next Few Hours is the answer for "
            "whether to go out in the next hour."
        ),
    ),
    Tutorial(
        slug="around-me",
        title="Weather Around Me",
        track="more",
        minutes=5,
        surfaces=("Weather Around Me",),
        summary=(
            "A spoken stand-in for radar: where rain or snow is near you, how far, "
            "and which way it is heading."
        ),
        steps=(
            Step(
                title="Ask what is around you",
                body=(
                    "Weather Around Me samples the weather in eight directions on "
                    "two rings around the place you are showing, about 25 and 50 miles "
                    "out, plus the place itself, in one request. It opens a report "
                    "window with focus in the text."
                ),
                command="weather.around",
                hear=(
                    "Checking the weather around the place. Then the Weather "
                    "Around Me window: Rain and snow within about 50 miles of the "
                    "place, and which way it is heading."
                ),
                note=(
                    "With no place saved you hear: No weather location yet. Opening Add Location."
                ),
            ),
            Step(
                title="Read it line by line",
                body=(
                    "Arrow down. The first line is here and now. Then one line for "
                    "each direction with rain or snow, the ones heading toward you "
                    "first, then which directions are dry. If nothing is wet it "
                    "says so."
                ),
                keys=("Down arrow",),
                hear=(
                    "Dry here now. Rain 30 miles west, moving toward you. Dry to "
                    "the north and east."
                ),
            ),
            Step(
                title="Know how far it looks, and in what units",
                body=(
                    "It looks out about 50 miles, or 80 kilometres when your "
                    "temperature unit is Celsius. It reports the nearest wet point "
                    "in each of the eight directions."
                ),
                hear=(
                    "No rain or snow within about 50 miles in any direction. Or 80 "
                    "kilometres if you use Celsius."
                ),
            ),
            Step(
                title="Remember it is a rough guide",
                body=(
                    "Which way rain is moving is judged from the wind at each "
                    "point, which is only a rough guide to a storm's path. The "
                    "report says so in its last line."
                ),
                hear=(
                    "Movement is judged from the wind at each place, so treat it as a rough guide."
                ),
            ),
            Step(
                title="Copy it, then close it",
                body=(
                    "Copy puts the report and its sources on the clipboard. Close "
                    "or Escape returns you to where you were. If the forecast "
                    "service cannot be reached you are told so instead of getting "
                    "an empty report."
                ),
                hear="Weather Around Me copied.",
            ),
        ),
        closing=(
            "It does not replace radar or an official warning: use it for a "
            "quick sense of what is coming, then read the alerts."
        ),
    ),
)
