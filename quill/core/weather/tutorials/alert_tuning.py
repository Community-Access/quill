"""Quill Weather, track 2 (continued): tuning the watch.

Four lessons that go through the two windows that decide what an alert costs
you: Alert Choices (which alerts, how you are told, quiet hours, and the
places), and Alert Feed Status (whether the watch can reach its sources). They
sit in the "Being warned" track, after the lesson that introduces them.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="alert-choices-which",
        title="Choose which alerts reach you",
        track="watch",
        minutes=8,
        surfaces=("Alert Choices",),
        summary=(
            "Pick a ready-made set of alerts or build your own by type, kind and "
            "severity, and hear what your choices would do before you save them."
        ),
        steps=(
            Step(
                title="Open Alert Choices",
                body=(
                    "Alert Choices is the one window that decides which alerts are "
                    "told to you, how, and when. It has four pages -- Which alerts, "
                    "Places, How you are told and Quiet hours -- and a Preview "
                    "underneath. Ctrl+Tab moves from page to page."
                ),
                command="weather.alert_choices",
                hear=(
                    "The Alert Choices window opens on the Which alerts page, on "
                    "the chooser Which alerts to be told about."
                ),
                note=(
                    "With no place saved you hear: No weather location yet. Opening "
                    "Add Location. Add a place first."
                ),
            ),
            Step(
                title="Pick a ready-made set",
                body=(
                    "Everything is every alert the National Weather Service issues "
                    "for your places. Essentials is tornado, severe thunderstorm "
                    "and flash flood warnings, and anything Extreme. Safety is all "
                    "warnings, and the watches that are Extreme or Severe. Custom "
                    "lets you build your own. A line under the chooser describes "
                    "the one you are on."
                ),
                keys=("Down arrow",),
                hear="Each set's name, and the description line under it.",
            ),
            Step(
                title="Keep Extreme alerts always on",
                body=(
                    "Always tell me about Extreme alerts is checked by default. An "
                    "Extreme alert is told to you whatever else you choose, so a "
                    "narrow set cannot hide a tornado warning rated Extreme. "
                    "Unchecking it asks first, and the answer is No unless you "
                    "choose Yes."
                ),
                keys=("Space",),
                hear=(
                    "A question: Stop always telling you about Extreme alerts? "
                    "Choosing No leaves it checked."
                ),
            ),
            Step(
                title="Build your own with Custom",
                body=(
                    "Choose Custom and the Custom choices group wakes up; for the "
                    "other sets it is dimmed. In Add a category pick a type such as "
                    "Tornado or Heat and cold, then press Add category. Remove "
                    "category takes the selected one out of the list. An empty "
                    "list means every type."
                ),
                hear="The category name, then: added. Or: removed.",
            ),
            Step(
                title="Include or skip one named alert",
                body=(
                    "Under Specific alert types, pick a Category and then an Alert "
                    "type in it. Include this type always tells you about it, even "
                    "when its category is not chosen; Skip this type never does, "
                    "even when its category is. The Types always included and Types "
                    "skipped lists show what you chose, and the Remove buttons "
                    "under them undo one."
                ),
                hear=(
                    "Flash Flood Watch will always be included. Or: Flash Flood "
                    "Watch will be skipped."
                ),
            ),
            Step(
                title="Narrow by kind and severity",
                body=(
                    "Kinds are Warnings, Watches, Advisories, and Statements and "
                    "other notices; Severity is Extreme, Severe, Moderate and "
                    "Minor. Each is a check box. This severity and above is a "
                    "shortcut that checks one severity and every more serious one. "
                    "Leaving every box checked, or none, means all of them."
                ),
                hear="Severities set.",
            ),
            Step(
                title="Ask what would happen before you save",
                body=(
                    "In the Preview group, Sample alert holds a Tornado Warning, a "
                    "Winter Weather Advisory and so on. Preview says in one "
                    "sentence what your choices would do with it for the selected "
                    "place. Test Alert, beside it, plays the whole alert as a test, "
                    "with the sound for that sample's severity."
                ),
                hear=(
                    "A Tornado Warning (Extreme) at Home would be spoken, "
                    "interrupting your screen reader, with the alert sound. Or: "
                    "would not be spoken or sounded because of your alert choices. "
                    "It would still appear in the alert list."
                ),
            ),
            Step(
                title="Save, and hear it said back",
                body=(
                    "Save keeps every page and says what you chose in one "
                    "sentence. Escape or Cancel closes without changing anything. "
                    "A saved change reaches the running watch at once, with no "
                    "restart."
                ),
                hear=(
                    "Watching 3 of 3 places. Telling you about tornado, severe "
                    "thunderstorm and flash flood warnings, and anything Extreme."
                ),
                note=(
                    "An alert your choices keep quiet is never lost: it stays in "
                    "the Weather Center's alert list and in Alert Feed Status."
                ),
            ),
        ),
        closing=(
            "Start with Essentials or Safety, keep Extreme always on, and use "
            "Preview to check one alert you care about."
        ),
        then=("alert-choices-how", "alert-choices-places"),
    ),
    Tutorial(
        slug="alert-choices-how",
        title="Choose how and when you are told",
        track="watch",
        minutes=7,
        surfaces=("Alert Choices",),
        summary=(
            "Decide whether an alert interrupts or waits, give each severity its "
            "own sound, and set quiet hours for the night."
        ),
        steps=(
            Step(
                title="Open the How you are told page",
                body=(
                    "In Alert Choices, press Ctrl+Tab until you are on How you are "
                    "told, the third page. It holds a delivery chooser and a sound "
                    "for each severity."
                ),
                command="weather.alert_choices",
                keys=("Ctrl+Tab",),
                hear="How should an alert you chose be delivered?",
            ),
            Step(
                title="Pick how a chosen alert is delivered",
                body=(
                    "As before interrupts for urgent alerts and speaks the rest. "
                    "Speak and interrupt interrupts for every one. Speak quietly "
                    "waits its turn. Sound only plays the sound and says nothing. "
                    "Show in the list only is silent. An alert you did not choose "
                    "is never lost: it stays in the alert list."
                ),
                keys=("Down arrow",),
                hear="Each way of being told, read as you arrow.",
            ),
            Step(
                title="Give each severity its own sound",
                body=(
                    "Below, Extreme, Severe, Moderate and Minor each show their "
                    "sound: Standard alert sound, or the path of a .wav file. "
                    "Choose Extreme sound... opens a file chooser; Standard Extreme "
                    "puts the standard sound back. The repeat count still comes "
                    "from Settings."
                ),
                hear=("Extreme sound chosen. Or: Using the standard sound for Extreme alerts."),
            ),
            Step(
                title="Know which sound Test Alert plays",
                body=(
                    "The Test Alert button in this window plays the sound for the "
                    "sample alert's severity, using the sounds as they stand here, "
                    "saved or not. A real alert uses the sound for its own severity "
                    "when you have set one, else the Settings sound. The Test Alert "
                    "command in the Weather menu plays the Severe sound."
                ),
                command="weather.test_alert",
                hear="The sound for that severity, then the Weather Alert window.",
            ),
            Step(
                title="Turn on quiet hours",
                body=(
                    "On the Quiet hours page, Use quiet hours switches it on. Start "
                    "and End are 24-hour times, 22:00 and 07:00 to begin with, and "
                    "may run past midnight. During quiet hours nothing below "
                    "Extreme is spoken or sounded; it stays in the alert list."
                ),
                keys=("Ctrl+Tab",),
                hear="Use quiet hours, with its state, then the two time fields.",
            ),
            Step(
                title="Decide whether Extreme breaks through",
                body=(
                    "Let Extreme alerts break through quiet hours is checked by "
                    "default, so a tornado warning rated Extreme still wakes you. "
                    "Unchecking it asks first, and the answer is No unless you "
                    "choose Yes, because then nothing at all is spoken in those "
                    "hours."
                ),
                keys=("Space",),
                hear=(
                    "A question: Silence Extreme alerts during quiet hours? Choosing "
                    "No leaves it checked."
                ),
            ),
            Step(
                title="Save, and fix a time it will not take",
                body=(
                    "Save says the quiet hours back to you. A time that is not "
                    "hours and minutes, such as 10pm, is refused and focus moves to "
                    "that field, so type 22:00 instead. Nothing is saved until the "
                    "times are right."
                ),
                hear=(
                    "Quiet hours 22:00 to 07:00. Extreme alerts still speak. Or: The "
                    "quiet hours start time must be hours and minutes, like 22:00."
                ),
            ),
        ),
        closing=(
            "Quiet hours with Extreme breaking through is the setting most people "
            "want: sleep, and still be woken for the one that matters."
        ),
        then=("alert-choices-places",),
    ),
    Tutorial(
        slug="alert-choices-places",
        title="Snooze, schedule and group your places",
        track="watch",
        minutes=6,
        surfaces=("Alert Choices",),
        summary=(
            "Switch places on and off, snooze one for an hour, watch another for a "
            "trip, give a place a working-hours schedule, and group places together."
        ),
        steps=(
            Step(
                title="Open the Places page",
                body=(
                    "In Alert Choices, press Ctrl+Tab once to reach Places. Every "
                    "saved place is watched unless you switch it off. Each row says "
                    "its own state, such as Home, watched or Cabin, not watched, "
                    "switched off. Space switches the selected place."
                ),
                command="weather.alert_choices",
                keys=("Ctrl+Tab", "Space"),
                hear=(
                    "The row, then after Space a sentence such as: Watching 2 of 3 "
                    "places. Cabin is not watched, switched off."
                ),
            ),
            Step(
                title="Switch several at once",
                body=(
                    "Watch all watches every place. Watch none switches every place "
                    "off; they stay saved. Invert swaps which are on and which are "
                    "off. Switch this place does what Space does."
                ),
                hear="The same one-sentence summary after each button.",
            ),
            Step(
                title="Snooze a place",
                body=(
                    "Snooze the selected place offers 1 hour, 4 hours, 12 hours and "
                    "Until tomorrow morning (7:00), and End the snooze. A snoozed "
                    "place is still checked but quiet, and an Extreme alert still "
                    "breaks through unless you turned that off in Quiet hours."
                ),
                hear=(
                    "Watching 2 of 3 places. Cabin is snoozed until 6 PM. Later, "
                    "while the watch runs: The snooze for Cabin has ended. It is "
                    "being watched again."
                ),
            ),
            Step(
                title="Watch a switched-off place for a while",
                body=(
                    "Watch the selected place until takes a date and time like "
                    "2026-12-03 18:00; press Set watch until. The place is watched "
                    "until then, stops by itself, and tells you once. Leave the "
                    "field empty and press Set watch until to clear it."
                ),
                hear=(
                    "The row reads watched until, and the time. Or: Use a date and "
                    "time like 2026-12-03 18:00. Or: That time has already passed."
                ),
            ),
            Step(
                title="Give a place a schedule",
                body=(
                    "Schedule for the selected place takes days and hours, such as "
                    "Mon-Fri 08:00-18:00, weekdays 8:00-18:00 or Sat,Sun "
                    "10:00-14:00; press Set schedule. Outside its schedule a place "
                    "is quiet, like a snooze. Empty means always."
                ),
                hear=(
                    "The row reads outside its schedule, with the schedule. Or: Use "
                    "days and hours, like Mon-Fri 08:00-18:00."
                ),
            ),
            Step(
                title="Group places and switch a whole group",
                body=(
                    "Groups for the selected place takes names separated by commas, "
                    "like Family, Travel; press Set groups. Then pick one in Group "
                    "to change and press Watch the group or Stop watching the "
                    "group. A place may be in up to ten groups."
                ),
                hear=(
                    "The row now ends with its groups in brackets. Or, with no group "
                    "picked: Choose a group first."
                ),
            ),
            Step(
                title="Give one place its own choices",
                body=(
                    "Alert choices for the selected place offers Same as everywhere, "
                    "Everything, Essentials and Safety. Pick one and that place "
                    "follows it instead of the first page, so a holiday home can be "
                    "Safety while home stays Everything."
                ),
                hear="The choice read back as you arrow.",
            ),
            Step(
                title="Save, and switch the current place without the window",
                body=(
                    "Save keeps the snoozes, schedules, groups and choices. For your "
                    "primary place, Watch This Place in the Weather menu switches it "
                    "on or off without opening anything. The tray menu also has a "
                    "Watched Places list with a check mark on each place."
                ),
                command="weather.watch_place",
                hear="Watching 2 of 3 places, followed by any place that is not.",
            ),
        ),
        closing=(
            "A place that is snoozed, scheduled or switched off is always said "
            "out loud when the watch starts and in Alert Feed Status, so nothing "
            "is quiet without you being told why."
        ),
        then=("feed-status",),
    ),
    Tutorial(
        slug="feed-status",
        title="Check that alerts can get through",
        track="watch",
        minutes=6,
        surfaces=("Alert Feed Status",),
        summary=(
            "Use Alert Feed Status to tell the difference between a quiet sky and "
            "a watch that cannot reach its alert service."
        ),
        steps=(
            Step(
                title="Open Alert Feed Status",
                body=(
                    "It first says one sentence about the state of the alert feed, "
                    "then opens a read-only report with Copy and Close buttons. The "
                    "report is for the places being watched right now."
                ),
                command="weather.feed_status",
                hear=("A sentence, then the Alert Feed Status window with focus in the report."),
            ),
            Step(
                title="Read the one-sentence state",
                body=(
                    "The feed is working, with the time of the last good check and "
                    "how many alerts it found; the last check failed and it is "
                    "trying again; it cannot reach the service so alerts may be "
                    "missing; it has not checked yet; or network checks are off "
                    "because of Safe Mode."
                ),
                hear=(
                    "The alert feed is working. The last successful check was at "
                    "3:12 PM, and it found no alerts."
                ),
            ),
            Step(
                title="Read the report place by place",
                body=(
                    "Arrow through it. It starts with Overall, then for each place "
                    "its State, Last successful check and Last attempt. When "
                    "something failed, What went wrong says why in plain words and "
                    "how many attempts failed in a row. The alerts the service "
                    "gave come last, marked last known when they are old."
                ),
                keys=("Down arrow",),
                hear="Alert feed status, Overall: Working, then each place by name.",
            ),
            Step(
                title="Find the services and data feeds sections",
                body=(
                    "Below the places, Alert services by place appears when a place "
                    "uses Environment Canada, MET Norway or MeteoAlarm, when a "
                    "service has trouble, or when no service covers a place. Data "
                    "feeds lists history, past dates and station records you have "
                    "used. A place that is snoozed or off is listed as Not watching."
                ),
                hear="Alert services by place, then a line for each place that needs one.",
            ),
            Step(
                title="Copy it, then close it",
                body=(
                    "Copy puts the whole report on the clipboard, ready to paste "
                    "into a message to someone helping you. Close, or Escape, "
                    "returns you to where you were."
                ),
                hear="Alert Feed Status copied.",
            ),
            Step(
                title="Know what you are told without asking",
                body=(
                    "If a place cannot be reached for about ten minutes you hear Weather "
                    "alerts may be missing, with a tray notice, and again every "
                    "half hour while it lasts. When it recovers you hear Weather "
                    "alerts are back. Safe Mode turns the network checks off, which "
                    "is said, and is not a service problem."
                ),
                hear=(
                    "Quill Weather cannot reach the National Weather Service. Alerts "
                    "may be missing. Then the time of the last successful check."
                ),
                note=(
                    "If it keeps failing, check your internet connection and any "
                    "firewall that blocks api.weather.gov, then open Alert Feed "
                    "Status again to see the last attempt time move."
                ),
            ),
        ),
        closing=(
            "A quiet watch is only good news if this window says it is working. "
            "Look once after you start the watch, and again if you hear nothing for "
            "a long time."
        ),
    ),
)
