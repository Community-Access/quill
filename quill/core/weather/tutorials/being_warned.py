"""Quill Weather, track 2: being warned.

This is what the app is actually for. Five lessons: start the watch,
understand exactly what it does and does not promise, rehearse an alert
without waiting for weather, tune what gets through, and keep the watch
running when nothing else is.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="start-watching",
        title="Start the watch",
        track="watch",
        minutes=5,
        surfaces=("Quill Weather",),
        summary=(
            "Turn on Weather Monitoring, hear what it says as it starts, and know "
            "precisely what it is watching and how often."
        ),
        steps=(
            Step(
                title="Turn it on",
                body=(
                    "Weather Monitoring -- the Weather Guardian -- watches your "
                    "saved places' official watches, warnings and advisories and "
                    "opens each new one in the Weather Alert window the moment it "
                    "is issued, in front even from the tray. An alert issued while "
                    "Quill Weather was closed opens it too when the watch starts; "
                    "one it told you about before is named in the start summary "
                    "instead. The same key turns it off, and the menu item says "
                    "which it will do."
                ),
                command="weather.monitor_toggle",
                hear=(
                    "At once: Turning on weather monitoring for 3 places: Tucson, "
                    "Boston, and Reno. A moment later, one combined summary: "
                    "Weather monitoring on for 3 places: Tucson, Boston, and Reno. "
                    "No active alerts right now. Then how often it checks. With "
                    "an alert in effect it names it: Active: Wind Advisory until "
                    "11 AM Wednesday."
                ),
                note=(
                    "With no place saved you hear: No weather location to monitor "
                    "yet. Opening Add Location. If every place is switched off: "
                    "None of your places is being watched. Open Alert Choices to "
                    "switch one on. In Safe Mode the watch is off. The first place "
                    "you save in a running Quill Weather starts the watch for you, "
                    "unless you have turned it off before."
                ),
                check="monitoring-on",
            ),
            Step(
                title="Know that it watches all of them",
                body=(
                    "Every saved place is watched at once, with no setup: home, "
                    "work and family are all covered. Each alert names its place "
                    "in the Weather Alert window, so you never have to work out "
                    "which town a warning is for."
                ),
                hear=(
                    "The window's title, such as Weather Alert: Winter Storm "
                    "Warning, then its text: the event, Watched place: Boston, "
                    "the headline, and the alert in the Weather Service's own words."
                ),
            ),
            Step(
                title="Hear what an urgent one sounds like",
                body=(
                    "The most serious events -- a tornado warning, a flash flood "
                    "warning -- interrupt whatever your screen reader is saying. "
                    "Everything else waits its turn. That distinction is the whole "
                    "reason interrupting speech exists, and it is used sparingly on "
                    "purpose."
                ),
                hear=(
                    "The alert sound, an announcement that interrupts your screen "
                    "reader, and a tray notice titled Weather alert."
                ),
            ),
            Step(
                title="Understand the rhythm",
                body=(
                    "While a warning is active it checks much more often -- as fast "
                    "as once a minute -- so you hear about changes quickly, then "
                    "eases back when the weather clears. You do not set that; it "
                    "follows the weather."
                ),
                hear="Nothing: this is what you will not notice happening.",
            ),
            Step(
                title="Snooze it without switching it off",
                body=(
                    "Pause Alert Checks stops the checking temporarily; the same "
                    "item then reads Resume Alert Checks. Use it for the hour you "
                    "are in a meeting rather than turning the watch off and "
                    "forgetting to turn it back on."
                ),
                command="weather.monitor_pause",
                hear=(
                    "Weather alert checks paused. Choose Resume Alert Checks to "
                    "continue. The menu item then reads Resume Alert Checks."
                ),
                note=(
                    "The item is dimmed until the watch is on. Pressed with the "
                    "watch off you hear: Weather monitoring is not on. Choose "
                    "Start Weather Monitoring first. Resuming says Resuming "
                    "weather alert checks and checks at once."
                ),
                check="monitoring-paused",
            ),
            Step(
                title="Know the difference between quiet and cannot reach",
                body=(
                    "Alert Feed Status says whether Quill Weather can reach the "
                    "alert service for each place, when the last check worked, "
                    "and the last alerts it was given. A check that failed is "
                    "never treated as no alerts: if checks keep failing for ten "
                    "minutes you are told that alerts may be missing, told again "
                    "every half hour, and told when it recovers. The Alert Feed "
                    "Status lesson goes through the report."
                ),
                command="weather.feed_status",
                hear=(
                    "A one-sentence state, such as: The alert feed is working. The "
                    "last successful check was at 3:12 PM, and it found no alerts. "
                    "Then the report window."
                ),
            ),
            Step(
                title="Know that it comes back by itself",
                body=(
                    "Monitoring keeps running while the window is in the tray, and "
                    "starts again automatically the next time you launch. Choosing "
                    "Stop Weather Monitoring is what turns it off for good."
                ),
                hear=(
                    "At the next launch, once the first check lands: the same "
                    "combined summary as when you started it."
                ),
            ),
        ),
        closing=("The watch is the app. Everything else here is about making sure it reaches you."),
        then=("rehearse-an-alert", "what-gets-through"),
    ),
    Tutorial(
        slug="rehearse-an-alert",
        title="Rehearse an alert",
        track="watch",
        minutes=3,
        surfaces=("Quill Weather",),
        summary=(
            "See and hear exactly what a real warning will be like, at a moment of "
            "your choosing rather than at three in the morning."
        ),
        steps=(
            Step(
                title="Send yourself a test",
                body=(
                    "Test Alert shows you the whole thing: the sound for a Severe "
                    "alert (the one you set for Severe in Alert Choices, else your "
                    "Settings sound) and the Weather Alert window, in front, with "
                    "focus in the alert's text. It is clearly marked as a test."
                ),
                command="weather.test_alert",
                hear=(
                    "The alert sound, then the window: Weather Alert: Test Alert, "
                    "and its text: Test Alert, then the headline, This is a TEST of "
                    "Quill Weather alerts. Arrow down for the description and "
                    "the instructions."
                ),
            ),
            Step(
                title="Dismiss it the way you will dismiss a real one",
                body=(
                    "The window closes with Close or Escape. Practising that "
                    "once, calmly, is worth more than reading about it -- the real "
                    "one arrives while you are doing something else."
                ),
                keys=("Escape",),
                hear="The window closing, and focus back where you were.",
            ),
            Step(
                title="Know what it did not do",
                body=(
                    "It sends nothing over the internet and does not touch your "
                    "real monitoring. Nothing you do here can cost you a genuine "
                    "warning, which is what makes it safe to try whenever you like."
                ),
                hear="Nothing: this is the promise behind the button.",
            ),
            Step(
                title="Try it again after changing the sound",
                body=(
                    "This is also the right way to audition an alert sound: change "
                    "it in Settings, come back and test, and hear it in the exact "
                    "form a real alert will use, repeats included. The test plays "
                    "the Severe sound; the Test Alert button inside Alert Choices "
                    "plays the sound for the sample alert you picked."
                ),
                command="weather.settings",
                hear="Your chosen sound, the number of times you asked for.",
            ),
        ),
        closing=(
            "Rehearse once when you set the app up, and again any time you change "
            "the sound or the severity filter."
        ),
        then=("what-gets-through",),
    ),
    Tutorial(
        slug="what-gets-through",
        title="Decide what gets through",
        track="watch",
        minutes=7,
        surfaces=("Weather Settings", "Quill Weather"),
        summary=(
            "Severity, event names, the sound and how often it repeats -- the four "
            "settings that decide whether the watch is useful or noisy."
        ),
        steps=(
            Step(
                title="Choose which alerts and places",
                body=(
                    "Alert Choices decides which saved places are watched and which "
                    "alerts reach you: Everything, Essentials, Safety or your own. "
                    "Extreme alerts are always told unless you turn that off. "
                    "Anything your choices keep quiet stays in the alert list."
                ),
                command="weather.alert_choices",
                hear=(
                    "The Alert Choices window opens on its Which alerts page. The "
                    "three lessons after this one go through it."
                ),
            ),
            Step(
                title="Open Settings",
                body=(
                    "Four things here decide what an alert costs you. Everything "
                    "else in this window is about how the weather reads; this is "
                    "about how it interrupts. The window scrolls, and Save and "
                    "Cancel stay at the bottom."
                ),
                command="weather.settings",
                hear="The Weather Settings window opens on the units.",
            ),
            Step(
                title="Set the severity floor",
                body=(
                    "Alert severity to show: Show all alerts, Minor and above, "
                    "Moderate and above, Severe and above, or Extreme only. "
                    "Somewhere on the coast a Small Craft Advisory is news; two "
                    "hundred miles inland it is noise, and the app cannot know "
                    "which you are. This floor holds back the speech, sound and "
                    "tray notice, and leaves the alert out of the Weather Center's "
                    "list; Alert Feed Status still lists it."
                ),
                hear="The severity choice read back as you change it.",
            ),
            Step(
                title="Hide the events you never want",
                body=(
                    "Hide these alert events is a box of specific event names, one "
                    "per line, spelled as the Weather Service spells them, for "
                    "example Rip Current Statement. This is the finer tool: keep "
                    "every severity but never hear about one event again, without "
                    "dropping the floor and losing something else. Alerts held "
                    "back here are not spoken, sounded or shown in a tray notice."
                ),
                hear="Nothing spoken: the effect shows up the next time one of those is issued.",
            ),
            Step(
                title="Choose the sound, and hear it",
                body=(
                    "Play a sound when a new alert is announced switches the sound "
                    "off. Choose picks a .wav file of your own; Play lets you hear "
                    "it before committing (press it again to stop it); Use Default "
                    "goes back to the built-in chime."
                ),
                hear=(
                    "Alert sound chosen, or Using the default alert sound; on Play: "
                    "Playing the alert sound."
                ),
            ),
            Step(
                title="Decide how insistent it is",
                body=(
                    "Play the alert sound this many times is one to ten. Once is "
                    "polite; five is what you want if you are in another room and "
                    "the tornado siren is the point of owning this app."
                ),
                hear="The repeat count read back as you change it.",
            ),
            Step(
                title="Know when the report refreshes",
                body=(
                    "The Weather Center refreshes when you press Refresh, when it "
                    "opens if Refresh automatically when Weather Now opens is "
                    "checked, and while it is open every Refresh every (minutes), "
                    "1 to 180, 15 at first. That refresh is quiet: it speaks only "
                    "if the alerts change. Alert checking is the watch's own job "
                    "and runs regardless. Save keeps everything."
                ),
                hear="Weather settings saved.",
            ),
        ),
        closing=(
            "A watch you have tuned is a watch you leave on. That is the only "
            "measure that matters here."
        ),
        then=("alert-choices-which", "always-watching"),
    ),
    Tutorial(
        slug="always-watching",
        title="Keep the watch running",
        track="watch",
        minutes=5,
        surfaces=("Quill Weather",),
        summary=(
            "The tray, the global key, starting with Windows, and the background "
            "check that works with no Quill Weather running at all."
        ),
        steps=(
            Step(
                title="Send the window to the tray",
                body=(
                    "Minimize to Tray tucks the window away and monitoring keeps "
                    "going. Quill Weather is built to keep running: the window is a "
                    "way of asking it things, not the app itself."
                ),
                keys=("Ctrl+W",),
                hear="Quill Weather is monitoring in the system tray.",
            ),
            Step(
                title="Get it back from anywhere",
                body=(
                    "Quill Weather has no show and hide key until you choose one, so "
                    "it never takes a key another program needs. Show and Hide Key, "
                    "in the File menu (Ctrl+Alt+Shift+H), asks for the key you "
                    "want, typed or recorded. "
                    "After that, the key shows and hides Quill Weather from any "
                    "program."
                ),
                hear=(
                    "A Show and Hide Key box asking you to type the key, and saying "
                    "what it is now. After OK: the key, now shows and hides Quill "
                    "Weather."
                ),
                note=(
                    "If another QuillVille app already uses the key you type, Quill "
                    "Weather says whose it is and asks again. Until you choose one, "
                    "the tray icon brings the window back."
                ),
            ),
            Step(
                title="Make closing safe",
                body=(
                    "By default the close button also goes to the tray rather than "
                    "quitting, so a stray Alt+F4 does not end your watch. Only Exit "
                    "truly quits. Options > Close button keeps monitoring in the "
                    "tray is the switch if you would rather close mean close."
                ),
                keys=("Ctrl+Alt+C",),
                hear=(
                    "Closing the window will keep monitoring in the tray, or "
                    "Closing the window will exit Quill Weather."
                ),
            ),
            Step(
                title="Start watching at sign-in",
                body=(
                    "Start Quill Weather with Windows launches it when you sign in. "
                    "Pair it with Start minimized when Windows starts and the watch "
                    "is on from the moment you sit down, with no window in your "
                    "way. For every other launch, Weather Settings, General, "
                    "When Quill Weather starts, show chooses the weather report, "
                    "the Weather Center, or nothing at all (the tray)."
                ),
                keys=("Ctrl+Alt+W", "Ctrl+Alt+L"),
                hear=(
                    "Quill Weather will start with Windows. Quill Weather will "
                    "start minimized to the tray when Windows starts."
                ),
                note=(
                    "A portable copy refuses both and says so; Windows may also "
                    "refuse: Windows did not allow that startup change."
                ),
            ),
            Step(
                title="Be covered with nothing running at all",
                body=(
                    "Check for alerts in the background registers a Windows "
                    "scheduled task that checks every ten minutes and shows a toast "
                    "if it finds something -- so you are covered even with no Quill "
                    "Weather process running."
                ),
                keys=("Ctrl+Alt+B",),
                hear=(
                    "Quill Weather will check for alerts in the background, even "
                    "when closed. Turning it off says: Background alert checks "
                    "are off."
                ),
                note=(
                    "A portable copy cannot add a scheduled task and says so. "
                    "Windows may also refuse: Windows did not allow that "
                    "background check change."
                ),
            ),
            Step(
                title="Know what the tray menu holds",
                body=(
                    "Press Windows+B to reach the notification area, arrow to the "
                    "Quill Weather icon, then press Shift+F10 or the Applications "
                    "key. The menu holds the monitoring status, Open Weather "
                    "Center, Quick Weather, Start or Stop Monitoring, a Watched "
                    "Places list with a check mark on each place being watched, "
                    "Show and Exit."
                ),
                keys=("Windows+B", "Shift+F10"),
                hear="The menu, led by Monitoring: on or Monitoring: off.",
            ),
        ),
        closing=(
            "Between the tray, the startup entry and the background task, there "
            "is no state of your computer in which the watch quietly is not "
            "running without your having chosen that."
        ),
        then=("noaa-radio-voice",),
    ),
    Tutorial(
        slug="noaa-radio-voice",
        title="Find your local NOAA Weather Radio",
        track="watch",
        minutes=3,
        surfaces=("Quill Weather",),
        summary=(
            "Find the National Weather Service's own broadcast voice for your "
            "area, hear it in Quill Radio, and know what it is and is not a "
            "substitute for."
        ),
        steps=(
            Step(
                title="Find your local transmitter",
                body=(
                    "Find your Local NOAA Weather Radio Station, in the Weather menu, "
                    "finds the transmitter covering your primary "
                    "place: your county's first, or the nearest one whose coverage "
                    "includes you. If you have not saved a place yet it says so "
                    "and opens Add Location instead of failing silently."
                ),
                command="weather.noaa_listen",
                hear=(
                    "Finding your local NOAA Weather Radio station for the place. "
                    "Then a box called NOAA Weather Radio: Your nearest NOAA Weather "
                    "Radio station is the station's name."
                ),
                note=(
                    "If none is found: Could not find a NOAA Weather Radio station "
                    "near the place. This command and Update NOAA Weather Radio "
                    "Directory are in the Weather menu and the Command Palette only "
                    "while Customize Features has NOAA Weather Radio on."
                ),
            ),
            Step(
                title="Know that Quill Weather finds it and Quill Radio plays it",
                body=(
                    "Quill Weather has no audio player. The box says that playing "
                    "it needs the radio engine and tells you to open it in Quill "
                    "Radio. In Quill Radio the same command is called Listen to your "
                    "Local NOAA Weather Radio, and plays the "
                    "station at once, and offers to add it to your Favorites."
                ),
                hear=(
                    "In Quill Radio: Playing, then the station's name, then Add the "
                    "station to Favorites?"
                ),
            ),
            Step(
                title="Open Quill Radio yourself",
                body=(
                    "Quill Radio is its own app, and Quill Weather has no menu row "
                    "that opens it. Open it from the Start menu or its desktop "
                    "shortcut. If it is already running, Ctrl+Alt+Shift+R shows it "
                    "from anywhere in Windows."
                ),
                hear="Nothing in Quill Weather. Quill Radio's own window opens.",
            ),
            Step(
                title="Know it works offline",
                body=(
                    "The complete directory -- 1,035 transmitters across every "
                    "state and territory -- ships inside the app, so finding your "
                    "transmitter works with no internet at all."
                ),
                hear="Nothing: this is what you will not notice going wrong.",
            ),
            Step(
                title="Refresh the directory when you want to",
                body=(
                    "Update NOAA Weather Radio Directory pulls the newest list on "
                    "demand, off the UI thread, and announces the result. A failure "
                    "leaves your existing data untouched, and the bundled copy is "
                    "always the floor."
                ),
                command="weather.noaa_update",
                hear=(
                    "Updating the NOAA Weather Radio directory, then: NOAA Weather "
                    "Radio directory updated, with the number of stations and "
                    "states and the date. On failure: Could not update the NOAA "
                    "Weather Radio directory."
                ),
            ),
            Step(
                title="Know what it is not",
                body=(
                    "The audio stream is a companion to the text weather, not a "
                    "replacement for a dedicated NOAA Weather Radio receiver with "
                    "alert tones. An internet re-stream depends on the internet, "
                    "which is exactly what a storm takes away."
                ),
                hear="Nothing: this is the sentence that matters on the worst day.",
            ),
        ),
        closing=(
            "The broadcast voice for company, the alert watch for warnings, and a "
            "real receiver for the day the power goes."
        ),
    ),
)
