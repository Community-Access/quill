"""Quill Weather, track 4 (continued): two more ways to make a place yours.

Watching a whole National Weather Service zone or county by its code, and the
wind unit that follows the country of your first place until you choose your
own.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="zone-or-county",
        title="Watch a zone or county by its code",
        track="yours",
        minutes=4,
        surfaces=("Add Weather Location",),
        summary=(
            "Save a National Weather Service forecast zone or county, instead of "
            "a point, so the watch asks for the alerts written for that whole area."
        ),
        steps=(
            Step(
                title="Know why you would",
                body=(
                    "Alerts are written for forecast zones and counties. A place "
                    "saved by a point can miss an alert that applies a mile away, "
                    "across a boundary. A place saved by its zone code is asked "
                    "for the alerts for that whole zone. This is for the United "
                    "States only."
                ),
                hear="Nothing: this is why the code is worth the typing.",
            ),
            Step(
                title="Find the code",
                body=(
                    "A forecast zone looks like MDZ013 and a county like MDC031: "
                    "two letters for the state, a Z for a zone or a C for a "
                    "county, and three digits. Once a place is saved, the Weather "
                    "Center's status line names its zone, after Source and the "
                    "office, so you can read the code from there."
                ),
                command="weather.now",
                hear=(
                    "Sources: the National Weather Service office and any other "
                    "source, then Zone and the code, then the observing station."
                ),
            ),
            Step(
                title="Type the code into Add Location",
                body=(
                    "Open Add Location, type the code into the search field and "
                    "press Enter. Capital or small letters both work. It is looked "
                    "up once, to get its name and a point in the middle, so the "
                    "forecast and conditions still work."
                ),
                command="weather.add_location",
                keys=("Enter",),
                hear=(
                    "Searching for the code. With one match, the place is added "
                    "at once and you hear: Added, then its name. Pressing Enter in "
                    "the search box adds the only match, so you need not choose it."
                ),
            ),
            Step(
                title="Name it and add it",
                body=(
                    "To give it a friendly name, type the name in Friendly name "
                    "(Alt+N) before you press Enter in step 3. If the search finds "
                    "more than one match, choose one and press Enter or Add "
                    "Selected (Alt+A). From then on its alerts are asked for by "
                    "zone, and it is watched like any other place."
                ),
                keys=("Alt+A",),
                hear="Added, and the name.",
                check="location-added",
            ),
            Step(
                title="Know what it says when the code is wrong",
                body=(
                    "A code that is not a zone or county is refused in plain "
                    "words, and the search field keeps what you typed so you can "
                    "fix a digit. A code from outside the United States is not "
                    "one the search understands."
                ),
                hear=(
                    "MDZ099 is not a National Weather Service zone or county. Or: "
                    "Could not look up MDZ013: the Weather Service did not answer."
                ),
                note=(
                    "If the service did not answer, wait a minute and press Search "
                    "again; the code itself is probably fine."
                ),
            ),
        ),
        closing=(
            "A zone or county is the same kind of place as any other: switch it on "
            "or off in Alert Choices, and remove it from the Weather Center."
        ),
    ),
    Tutorial(
        slug="wind-unit",
        title="Wind in your own unit",
        track="yours",
        minutes=3,
        surfaces=("Weather Settings",),
        summary=(
            "Hear wind in the unit your own forecaster uses, know why your first "
            "place chose one for you, and choose your own."
        ),
        steps=(
            Step(
                title="Know the country default",
                body=(
                    "Until you choose a wind unit, the first place you save sets it "
                    "from its country: metres per second in Norway, Sweden, "
                    "Finland, Denmark, Iceland, Estonia, Latvia, Lithuania, Russia, "
                    "Ukraine, Belarus, China, Japan, South Korea and the "
                    "Netherlands; miles per hour in the United States and the "
                    "United Kingdom; kilometres per hour in the rest."
                ),
                hear=(
                    "After you add the place: Wind is shown in meters per second "
                    "for this country. Nothing is said when the unit stays as it "
                    "was."
                ),
            ),
            Step(
                title="Open Settings and look at Wind unit",
                body=(
                    "Wind unit offers mph, km/h, kts and m/s, which are miles per "
                    "hour, kilometres per hour, knots and metres per second. It "
                    "applies everywhere wind is spoken: the Weather Center, the "
                    "hourly forecast, Quick Weather and Next Few Hours."
                ),
                command="weather.settings",
                keys=("Alt+W",),
                hear="Wind speed unit, and its current value.",
            ),
            Step(
                title="Choose your own and keep it",
                body=(
                    "Pick a unit and press Save. Choosing one, even the one already "
                    "showing, ends the country default for good: a later place in "
                    "another country never changes it. Wind unit is in Settings "
                    "whenever you want to change it again."
                ),
                hear="The unit as you choose it, then Weather settings saved.",
            ),
            Step(
                title="Hear it in a sentence",
                body=(
                    "Quick Weather says the wind in your unit, so it is the "
                    "quickest check that the setting took."
                ),
                command="weather.quick",
                hear=(
                    "The wind is blowing from the west at 12 kilometers per hour, "
                    "or in the unit you chose."
                ),
            ),
        ),
        closing=(
            "Temperature has its own unit beside it, Fahrenheit or Celsius, and "
            "neither one changes the other."
        ),
    ),
)
