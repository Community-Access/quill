# Quill Weather User Guide

Quill Weather is a small, standalone, screen-reader-first weather app. It reads
you the weather for the places you save, and it watches those places for official
weather alerts and speaks each new one as it is issued, even while the window is
hidden in the system tray. This guide covers Quill Weather 3.2.0.

The first half of this guide covers the app itself: its window, the tray, how
monitoring and alert choices work, its menus, help and updates. The second half,
"Weather features -- full reference", covers each weather feature in detail. Quill
Radio carries the same Weather menu, so the features behave the same there.

## What's new in 3.2

- **Browse Weather Alerts** by region or by searching for a place. Filter by
  severity, hazard category, event, area, or issuer, save filter defaults, open a
  hazard digest, and read or copy the official warning and instructions.
- **Browse Countries** offers bundled cities in Add Location. Duplicate saved
  places are detected, and **Move This Place Earlier** and **Move This Place
  Later** save a new order while keeping your current place selected.
- **Compact Report** applies to hourly and daily outlooks, Weather Center
  details, past-date reports and copies, and Weather Around Me.
- Missing wind speed, incomplete precipitation coverage, and unavailable alert
  data have distinct messages. The alert browser identifies the source and check
  time and labels earlier results retained after a failed refresh.

See the [3.2.0 release notes](release-notes-3.2.html) for a full walkthrough.

## What's new in 3.1

Quill Weather 3.1 is a free update. Nothing you saved changes.

- **Show weather** (Alt+S) chooses what the report shows -- current conditions,
  forecast periods, the hourly forecast, the daily outlook or **Next hour** --
  without moving keyboard focus. Tab reaches it from **Location**: the Tab
  order is Location, Show weather, Active alerts (when shown), Weather report.
  See "The weather report and the Places menu".
- **Enter adds a place.** In **Add Weather Location**, type a ZIP code or city
  and press Enter: a single match is added at once, and with several, Enter on
  the chosen one adds it. Type a Friendly name (Alt+N) before that Enter if you
  want one. See "Adding a location".
- **Active alerts** is a button of its own that opens the official text, with
  Previous and Next when several apply; Escape returns to the button. A linked
  National Weather Service update can say what changed, above the full warning.
- **Weather Brief** (**Ctrl+Shift+B**, Weather menu): active alerts, current
  conditions and the next-hour forecast in one window. See "Read a Weather Brief".
- **Next hour**, **Recent Rain** and **Flood Risk**: a model forecast of the
  coming hour, NOAA's radar estimate of what already fell, and official flood
  alerts kept apart from the regional rainfall outlook.
- **Storms Nearby** says where NOAA recently detected storm cells around a place
  in the lower 48 states and, when three recent observations agree, how a cell
  recently moved. It never predicts a path, speed or arrival time.
- **Tropical Systems**, **Coastal Water Levels** and **Aurora** appear in the
  chooser only when they matter for the selected place; the Weather menu checks
  them on request. See "What the local reports tell you".
- **Weather > NOAA Weather Radio** lists the county's transmitters with call
  sign and frequency, and **Listen on GWES** opens a matching stream where one
  is listed. See "Find a NOAA Weather Radio station".
- **Weather services that wouldn't connect now do.** A service whose address
  is written with capital letters now connects, and when a service's first
  address drops the connection, Quill Weather tries its next one, the way a web
  browser does.

Storms Nearby labels itself experimental. Satellite lightning is not part of
this release, and Quill Weather does not estimate when a storm might reach you.
Missing, stale or out-of-coverage data is never an all-clear.

## What's new in 3.0.3

Quill Weather 3.0.3 is a free update. Nothing you saved changes.

- **Suggest My Location.** Not sure what to type to add your town? In **Add
  Weather Location**, press **Suggest My Location** (Alt+M). Quill Weather offers
  the town your internet connection appears to come from, marked "approximate",
  at the top of the results. Add it like any other place, or ignore it. It asks
  you first, looks nothing up unless you press the button, and keeps nothing.
  See "Suggest My Location" under "Adding a location".

## What's new in 3.0.2

Quill Weather 3.0.2 is a free update. Nothing you saved changes.

- **Your own AI key keeps working when a model is retired.** A Google Gemini
  key works again for new accounts: when a provider retires the model Weather
  asks for, Weather uses the closest model your account offers instead.
- **OpenRouter says what to change** when an account only allows its own
  provider keys ("BYOK").
- **Choose Your AI lists only what Weather can use**: GitHub Copilot and Codex
  are no longer listed.

## What's new in 3.0.1

Quill Weather 3.0.1 is a free update for everyone on 3.0.0. Nothing you saved
changes: your places, alert choices and settings carry over.

- **Reports in braille with JAWS.** Every read-only report box is now a plain
  text box, so JAWS shows the report on a braille display line by line. See
  "Reading reports in braille" under "How Quill Weather talks to you".
- **A compact report.** Press **Ctrl+Shift+K** (View > Compact Report) for one
  figure to a line, sized for a 40-cell display.
- **Every part of the report names its source.** The current conditions say
  which station measured them and when; the forecast, hourly forecast and daily
  outlook say who made them. See "The weather report and the Places menu".
- **Weather History agrees with the record** in the United States, because the
  years now come from the same station as the record.
- **Alerts on battery.** The background alert check now runs on a laptop that
  is not plugged in. See "Weather Monitoring (Weather Guardian)".
- **A forecast that does not blank.** One empty field in a National Weather
  Service reply no longer empties the whole forecast: that period says
  "temperature unknown" and the rest reads as usual.
- **Every command answers.** Quick Weather and the two NOAA Weather Radio
  commands always follow "Getting..." with the result or the reason it could
  not be had.
- **HTTPS all the way.** A weather server that tries to redirect to plain HTTP
  is refused.

## Starting the app

Launch **Quill Weather** from the Start Menu, or run `QuillWeather.exe` from the
portable folder. To start it:

1. Open Quill Weather. On the very first run there is no saved place yet, so the
   window opens with focus on a read-only line called **Getting started**. It
   reads: "No weather location yet. Add Location (Ctrl+Alt+Shift+L) finds a place
   anywhere in the world by ZIP code, city or address, over the internet, and its
   Suggest My Location button offers the town your internet connection is in." The key in that line is
   the key your copy actually uses, so if you have rebound Add Location it says
   your key.
2. Press **Ctrl+Alt+Shift+L**, or choose **Weather menu > Add Location...**.
3. Search by ZIP code, city, county, or address, and choose a result, or press
   **Suggest My Location** (Alt+M) to be offered your town. Adding your
   first place is described step by step under "Adding a location" in the full
   reference below.
4. The **Getting started** line disappears as soon as you have a place, and from
   then on the window opens on that place's **Weather report**. Saving your
   first place also starts the alert watch for it, even though the app is already
   running (unless you have turned the watch off before, or Safe Mode is on).

If Quill Weather starts hidden in the tray with no place saved, it says the same
line once out loud, because there is no window to read it from.

The main window is the weather itself. From top to bottom it holds:

- the **Getting started** line, only while there is no saved place;
- **Location** (Alt+L), a list of your saved places;
- **Show weather** (Alt+S), a native chooser reached with Tab after Location, offering
  **Current conditions**, **Forecast periods**, **Hourly forecast**, **Daily outlook**,
  **Next hour**, and supported local reports. Changing the selection updates the
  report without moving focus;
- **Active alerts**, a button available when there are matching alerts. Press
  Enter to open the full alert text. Tab to skip directly to the weather report;
- **Weather report** (Alt+R), the selected view for the place chosen in Location.
  Read the text line by line with the arrow keys;
- a status line, "Quill Weather -- monitoring is on for Tucson." or "...is off.",
  which says "for 3 places" when you watch several;
- a read-only **AI** line saying which AI is in use (see "Asking the AI about the
  weather").

Every command is on the menu bar: **File**, **Places**, **Weather**, **View**,
**Options**, **AI**, **Help** and **Window**. Alt plus the underlined letter
opens each.

## Browse Weather Alerts

Press **Ctrl+Alt+Shift+B**, or choose **Browse Weather Alerts...** from the
Weather menu (Alt+A, then E) or Command Palette.
Select all National Weather Service areas, a U.S. state or territory, Canada,
a MeteoAlarm country, Norway, or **Search for a place**. Place search accepts a
city, postal code, address, named place, forecast zone, or coordinates. If
several matches come back, choose the intended place before checking alerts.

Select **Load Alerts** to check that scope. The status gives the source, the
checked time and any coverage or provider problem. On a failed refresh, the
browser labels earlier results with the time of their last check.

Filter by severity, hazard type, or words in the hazard, affected area,
headline, or issuer. **Hazard Summary** counts alerts by hazard and lists the
earliest known end. Press Enter on a result or use **Open Full Alert** to read
and copy the issuer's alert and instructions. For MeteoAlarm, the browser fetches
the full alert when opened and labels cases where only the summary is available.
**Save Filters as Default** remembers browser filters between sessions.
Alert Choices still controls what your monitor delivers.

**Browse Countries** in Add Location uses the bundled city list. Pick a
country, then select a city to save. Use the regular search for other places.

## The weather report and the Places menu

### From a ZIP code to the forecast

1. If the place isn't saved yet, press Ctrl+Alt+Shift+L to open **Add Weather Location**. Search for a
   ZIP code such as 85746 or a city such as Tucson, Arizona. Choose the result
   with the right city and region and save it. For a saved place, press Alt+L
   and choose it in **Location**.
2. Press Tab to **Show weather**. With JAWS, listen for the control name and
   selected view. Use Up and Down to choose, for example, **Hourly forecast**.
   The report updates but focus stays in **Show weather**. It doesn't read the
   whole report aloud while you choose.
3. Press Tab. With an alert, focus is on **Active alerts**: listen for the
   count and most urgent event. Press Enter to read the full official alert,
   including its instructions. If there's more than one, use Previous and Next.
   Press Escape to return to the alert button, then Tab to **Weather report**.
   No alert button? Tab from the chooser takes you directly to the report.
4. In the read-only **Weather report**, use Up and Down to read line by line,
   or Ctrl+Home to return to the start. Alt+R goes straight to the report.
   Shift+Tab goes back through the same controls in reverse order. Press F1
   for help with the focused control.
5. The report's last line lists every source whose figures it shows, each
   once: for example "Sources: National Weather Service, Open-Meteo and NOAA
   Storm Prediction Center." Lines in the report still say where they came from,
   such as "Observed at Asheville Regional Airport (KAVL), December 27 at 2:08
   PM (National Weather Service). About 27.4 miles from the selected location.
   Station elevation 2,165 feet." In the United States, Quill Weather looks at
   up to four nearby stations and uses the one that best fits your place by
   distance and height, with a reading from the last hour. The line also says
   how much higher or lower the station is than your place, and an older
   reading says "This is an older observation, not a fresh reading."

When the window first opens for a saved place, focus is already in **Weather
report**. Listen for a short current-weather summary when data arrives, then
read the pane at your own pace. Full alerts no longer sit above the forecast.
Urgent notices and Weather Guardian still work separately. No visible alert
button does not mean it's safe: alert coverage can be incomplete or unavailable.

### Read a Weather Brief

Choose your location and press **Ctrl+Shift+B** or choose **Weather > Weather Brief**. A read-only window puts any matching active alerts first, then current conditions and the next-hour precipitation forecast. Read with the arrow keys, and press Escape to close. It uses your latest loaded report. If it says a section is unavailable or out of date, close the brief and press **F5** to check again.

Open **Weather > Active Alerts** for the complete warning. If Quill Weather has seen both versions of a linked National Weather Service update, it may describe a change above the full text, such as an extended end time, changed area, or new instructions. Never use the short summary in place of the issuer’s instructions.

### Find a NOAA Weather Radio station

With a city or ZIP code selected, choose **Weather > NOAA Weather Radio**. Read the call signs, frequencies, and county codes listed by the National Weather Service. A partial-county code applies only to the named part of the county, and a county listing doesn't guarantee you can receive the signal indoors.

If you hear **Listen on GWES**, press it to open the listed GWES community stream in your browser. A listing is not a playback check; the stream can be delayed or offline independently of the transmitter. If several streams are available, choose one. “No matching online stream is currently listed by GWES” describes that provider, not every possible source. If the provider is unavailable, you can still read the listed frequencies. This isn't a substitute for official alerts.

### What the local reports tell you

- **Next hour** is for the walk you're about to take. It estimates when
  precipitation may start, how heavy it may get, and how much may fall. The
  model forecasts in 15-minute periods that end on the quarter hour, and Next
  hour names them by clock time in the place's own time zone. Checked at 10:07,
  for example, it says "This forecast covers 10:15 AM to 11:15 AM, in four
  15-minute periods. The 15 minutes under way now, until 10:15 AM, are not
  counted in the total." It then tells you when precipitation is first
  forecast, such as "between 10:30 AM and 10:45 AM (23 to 38 minutes from
  now)", and when the last wet period ends. That is a forecast, not a
  countdown or a radar observation. An unavailable forecast does not mean dry
  weather.
- **Recent Rain** looks backward. NOAA estimates what fell near the saved
  point in the past hour or 24 hours. Check when the period ended; your own
  rain gauge may differ. NOAA's figure is the liquid equivalent: rain plus
  melted snow and ice, so it does not say whether it rained or snowed. It
  gives one of three answers. If anything fell, you hear how much, for example
  "Gauge-informed NOAA MRMS estimate: about 0.26 inches of liquid-equivalent
  precipitation in the 24 hours ending 6:00 AM Pacific time on December 27,
  2026". If nothing fell, you hear "Gauge-informed NOAA MRMS estimate: no
  measurable precipitation in the 24 hours ending 9:00 AM Eastern time on
  December 27, 2026". If NOAA could not be reached, or it has no
  estimate for your spot, you hear "Recent rain is unavailable" and the reason.
  "Unavailable" never means it stayed dry. NOAA makes two estimates, and every
  line starts with the one it comes from: "Gauge-informed NOAA MRMS estimate"
  is the radar figure checked against rain gauges, usually the closer of the
  two, and "Radar-only NOAA MRMS estimate" is radar alone, for the past hour
  and 24 hours. The last line names the NOAA estimates it used. While Recent Rain is
  showing, **Rain Details** below the report names the source, the exact
  times and the place it measured, and lets you choose a 24-hour window that
  ends at 7 a.m. to match a morning gauge reading. For a place in the United
  States, Recent Rain also lists up to three nearby CoCoRaHS volunteer
  precipitation gauges within about 25 miles, with what each measured and
  when. Those are people's own daily readings, labelled separately from
  NOAA's estimate. Each gives its total and, separately, its new snowfall, for
  example "Total liquid-equivalent precipitation: 0.42 inches. New snowfall
  depth: 3.5 inches." "Not reported" means the observer did not measure snow,
  never that none fell. The list ends with its own source line: "Source:
  CoCoRaHS, the Community Collaborative Rain, Hail and Snow Network (volunteer
  observers)."
  **Copy Rain Details** puts the same text on the clipboard.
- **Flood Risk** puts any applicable official flood alert first; **Weather >
  Active Alerts** opens the full alert and its instructions. A regional outlook
  below it might say, for example, “Slight risk of excessive rainfall, valid
  through Tuesday morning.” Read the actual validity period shown. An outlook
  is advance notice, not a warning or a prediction that your address will flood.

### Check a report that isn't in the chooser

The picker is intentionally short. Select the place first, then use **Weather**
to explicitly check a report that's not showing. For example:

- **Weather > Forecast Sources > Tropical Storms** (Ctrl+Alt+Shift+G): a relevant system can put
  **Tropical Systems** in the chooser, and an official alert can matter inland.
  “No relevant systems in the latest report” means none matched the selected
  place in that feed, not no storm danger. A distance to a storm center is not
  a local wind, rain, or surge forecast.
- **Weather > Check Coastal Water Levels**: a covered coastal location can
  show **Coastal Water Levels** with measured levels and predicted tides clearly
  separated. Inland Tucson may have no applicable station; that's different
  from an eligible station reporting no current reading.
- **Weather > Check Aurora**: **Aurora** can appear when the NOAA estimate is
  relevant to that place. A fresh estimate with no local signal is not the same
  as an unavailable estimate. Even with a signal, darkness, cloud, and an open
  horizon matter.

“Outside coverage” means a report isn't offered for that place. “Unavailable”
means it couldn't provide a current answer, for example because the source was
offline or out of date. Neither is an all-clear. Keep official alerts enabled.

**Storms Nearby** is in **Show weather** and the **Weather** menu. It
checks on demand for the selected place in the lower 48 U.S. states. A fresh
NOAA report might say “Tracked storm cell about 18 miles southwest,” or that
a tracked storm area overlaps your location. Southwest says where the cell
was detected. If three recent NOAA observations match reliably, a separate
line can say “Recently moved east over about 4 minutes.” Both can be true:
the cell is southwest of you now, and it moved east in those observations.
If the movement is uncertain, you’ll get the location without that extra
line. This is not a prediction that the storm is headed toward you, nor a
speed or arrival estimate.
“None detected nearby” describes that fresh report, not an all-clear. An old
or missing report gives no current answer. Keep official alerts enabled.

In **Active alerts**, a current National Weather Service tornado or severe
thunderstorm warning may include an approximate time for your selected place.
QUILL shows that line when the warning explicitly names the place and gives a
time. The full warning and its instructions are still there. QUILL doesn't
calculate an arrival time, and no timing line doesn't mean you're clear.

#### Keyboard and F1 quick reference

| Keys | What they do |
|---|---|
| Alt+L | Focus Location. |
| Alt+S | Focus Show weather. |
| Tab or Shift+Tab | Move between Location, Show weather, any Active alerts button, and Weather report. |
| Arrow keys in Show weather | Select the view. The report changes while focus stays in the chooser. |
| Enter on Active alerts | Open the issuer's full text. |
| Escape in alert details | Return to the control that opened the alert. |
| Alt+R | Focus Weather report. |
| F1 | Ask about the focused control. |

**Why a figure in the next few hours can differ from the current
temperature.** The current conditions are a reading at a weather station, up
to about an hour old. The next few hours are a forecast. So the glance ahead
says "Forecast through 5 PM: 66 this hour, rising to 70." and, when a reading
less than an hour old is shown above it, leaves its own figure for this hour
out: "Forecast through 5 PM: rising to 70."

Settings controls which fields and how many forecast periods each view includes.

**A compact report for braille.** To read one figure to a line, press
**Ctrl+Shift+K** or choose **View > Compact Report**. Each section then starts
with a heading line, followed by lines such as "Temperature: 60 degrees
Fahrenheit" and "Humidity: 50 percent", and the forecast gives one line per
period. On a 40-cell braille display each figure fits in one or two pans.
Press Ctrl+Shift+K again to go back to sentences. The same choice is
**Report style** in Settings, on the Report and Forecast page; the setting is
saved as `report_style`. Compact shows the same details as sentences, in the
same order, and your Report Fields follow one to a line. Copying from the
report copies it in the style it is shown in.

**Changing places.** Arrow in **Location** and the weather for that place loads
at once. Your screen reader already says the place's name, so Quill Weather says
nothing more until the weather arrives, and then only the short sentence. From
anywhere in the window:

- **Ctrl+Page Down** and **Ctrl+Page Up** move to the next or previous saved
  place, round the list, and say "Getting weather for Denver." first;
- **Alt+1** to **Alt+9** go straight to the first nine places.

Looking at a place never changes your **primary place**, the one Quick Weather
follows. Every saved place is watched for alerts either way.

The **Places** menu (Alt+P) holds:

- **Next Place** (Ctrl+PgDn) and **Previous Place** (Ctrl+PgUp);
- **Refresh** (F5) -- fetches the weather again and says the short sentence;
- **Make This the Primary Place** (Ctrl+Alt+Shift+Home) -- says "Denver is now
  your primary place. Quick Weather follows it.";
- **Move This Place Earlier** and **Move This Place Later** save the order
  used by the Location list and the next and previous place commands.
  The location you are reading stays selected.
- **Remove This Place...** (Ctrl+Shift+Del, or Delete in Location) -- asks
  first, and No is the default;
- **Open in Weather Center...** (Ctrl+Shift+C) -- the same weather as lists,
  each with a detail box (see "Weather Now");
- one row per saved place, **1** to **9**, with a mark on the one showing and
  "(primary)" after your primary place.

While the window is open the report refreshes itself at the **Refresh every**
interval in Settings, quietly: it speaks only when the alerts change. If a fetch
fails it says why, for example "Could not load weather for Tucson: the service
did not answer. Refresh (F5) tries again.", and keeps showing the last report.
In Safe Mode the report says that weather is turned off in Safe Mode.

## The window, the tray, and starting at login

Quill Weather is built to keep running.

**The status bar.** The bottom of the window has four cells: Location, Alerts,
Monitoring and AI. Press **F6** (or **Shift+F6**) to move into them, the Left
and Right arrows to go from cell to cell, and Home or End to jump to the first
or last. Press Enter on a cell to act on it: Alerts opens the active alerts,
and AI opens Choose Your AI. Press Escape, F6 or Shift+F6 to go back to where
you were. The cells are not Tab stops, so Tab still moves only among the
window's own controls.

- **Minimize to Tray** (File menu, or Ctrl+W) tucks the window into the system
  tray; monitoring keeps going. Your screen reader says where focus went, so
  Quill Weather says only what it cannot: "Still watching, in the tray." (or "In
  the tray." when monitoring is off). **Exit** says nothing: the window simply
  closes.
- **A key to show and hide Quill Weather from anywhere.** You can choose one
  key that works from any program, even when Quill Weather does not have focus.
  Press it once to hide the window to the tray (monitoring keeps running); press
  it again to bring the window back and focus it. Quill Weather says "hidden to
  the tray" or "shown" so you know which happened, and you never have to go
  looking for the tray icon.

  There is no key until you choose one. To choose it:

  1. Open **File > Show and Hide Key...** (Ctrl+Alt+Shift+H).
  2. In the **Show and Hide Key** window, type the key into the **Key** box, for
     example Ctrl+Alt+Shift+K, or press **Record Key...** (Alt+R), press the
     combination, and it is written into the box. Leave the box empty for no key.
  3. Press Enter (OK).

  If another QuillVille app already uses the key you type, Quill Weather tells
  you in a message and shows the box again so you can try another, so the apps
  never fight over a key. If some other program already has it, Quill Weather
  says so and keeps the key you had. It is Windows-only, and the tray icon
  always works too.
- By default, **closing the window** also goes to the tray rather than quitting
  (so a stray Alt+F4 does not end your watch). Only **Exit** (File menu, Ctrl+Q,
  or the tray) truly quits. You can change this in **Options > Close button keeps
  monitoring in the tray** (Ctrl+Alt+C); it says "Closing the window will keep
  monitoring in the tray." or "Closing the window will exit Quill Weather."
- **Options > Start Quill Weather with Windows** (Ctrl+Alt+W) launches the app at
  sign-in. **Options > Start minimized when Windows starts** (Ctrl+Alt+L, on
  by default) applies only to that sign-in launch. What every other launch
  shows is **When Quill Weather starts, show** in **Weather Settings > General**:
  **The weather report** (the default), **The Weather Center (lists)**, or
  **Nothing: stay in the tray**. With the tray, it comes up already watching,
  with no window, and says "Quill Weather started in the tray." If you had
  turned on the old Start minimized to the tray option, it becomes Nothing:
  stay in the tray.
- **Options > Check for alerts in the background (even when Quill Weather is
  closed)** (Ctrl+Alt+B) registers a Windows scheduled task that checks for new
  alerts every 10 minutes (the monitor interval) and shows a notification, with
  the alert sound if you have it on, when it finds a new one -- so you are covered
  even with no Quill Weather process running at all. It says "Quill Weather will
  check for alerts in the background, even when closed." when it is set up.
- In a **portable copy** the two start-with-Windows rows and the background check
  stay off: they would leave startup entries or scheduled tasks on the computer
  you are visiting, so Quill Weather says an installed copy is needed.
- The **Window** menu lists Quill Weather's open windows, such as the Weather
  Center, so you can jump between them (Ctrl+1 to Ctrl+9).

## The system tray menu

Quill Weather's icon is a gold sun behind a white cloud, on a sky-blue tile. Every
app in the family has its own icon: the same rounded tile shape and the same gold
accent throughout, but its own colour and its own picture each, so two apps never
look alike in the tray or the taskbar.

To use the tray menu, find the Quill Weather icon in the notification area and
right-click it (or focus it and press the Applications key). The rows, top to
bottom, are:

1. **Show Quill Weather** (Alt+S) -- brings the window back.
2. **Monitoring: on** or **Monitoring: off** -- a status line you can read but not
   choose.
3. **Show the Weather Report** -- shows the window with focus in the weather
   report.
4. **Quick Weather** -- speaks the one-line summary for your primary place.
   With the window hidden it also shows the line as a notification, which your
   screen reader reads, so it is heard even when no Quill Weather window is open.
5. **Start Monitoring** or **Stop Monitoring** -- present unless you turned Alert
   Monitoring off in Customize Features.
6. **Watched Places** -- present once you have a saved place. It is a submenu with
   one row per saved place, each with a check mark when that place is watched.
   Choosing a row switches that place on or off, the same as **Weather > Watch
   This Place** does for your primary place, and says a sentence like "Watching 2
   of 3 places."
7. **Exit Quill Weather** (Alt+E) -- quits for real.

Left-double-click the icon to bring the window back.

## Weather Monitoring (Weather Guardian)

**Weather menu > Start Weather Monitoring** (Ctrl+Alt+Shift+M) watches your saved
places' official alerts and shows each new one as it is issued in the **Weather
Alert** window, with the alert sound. The same row then reads **Stop Weather
Monitoring**. **Weather > Pause Alert Checks** (Ctrl+Alt+Shift+P) pauses the checks
without turning monitoring off, and then reads **Resume Alert Checks**; it is
greyed out until monitoring is on. By default it checks every 10 minutes, and every
minute while an alert is active.

To turn monitoring on:

1. Add at least one place (see "Starting the app").
2. Press **Ctrl+Alt+Shift+M**, press **Start Monitoring** in the main window
   (Alt+M), or choose **Weather > Start Weather Monitoring**.
3. You hear "Turning on weather monitoring for Tucson." and, a moment later, the
   start summary, such as "Weather monitoring on for Tucson. No active alerts
   right now. Checking every 10 minutes, or every minute while an alert is
   active." If there is no place yet, you hear "No weather location yet." and Add
   Location opens instead.

Quill Weather remembers that monitoring is on and starts it again the next time
you open the app. The very first time you open it with a saved place and no
earlier choice, monitoring starts by itself. If you turned it off yourself, it
stays off. Monitoring is off in Safe Mode, and Quill Weather says so.

**Alerts on a laptop running on battery.** When you turn on the background
alert check, Quill Weather registers it with Windows Task Scheduler. Before
3.0.1 that task used Task Scheduler's defaults, which skip a task on battery
and stop it when the charger is pulled, so a laptop on battery heard no alerts.
From 3.0.1 the task runs on battery, keeps running when you unplug, and catches
up a check it missed while the computer was asleep. You do not need to do
anything: a check set up by an earlier version is updated the next time Quill
Weather starts.

**Turning monitoring off and on.** Stopping and starting monitoring, or changing
which places are watched, starts one fresh timer. A check that was still under
way from before the change is not counted in the new one, so you never get a
doubled check or a stale summary.

**Alerts already in effect when the watch starts.** An alert issued while Quill
Weather was closed -- a Wind Advisory sent at 2 AM when you open the app at 6 --
is new to you, so it is shown exactly like a new alert: the alert sound plays and
the **Weather Alert** window opens with it. An alert Quill Weather already told you
about in an earlier session is not shown again; the start summary names it
instead, with when it ends: "Weather monitoring on for Tucson. Active: Wind
Advisory until 11 AM Wednesday. Checking every 10 minutes, or every minute while
an alert is active." With several places it says "Active at Tucson: ..." for each
place that has alerts, and after three alerts at one place it says "and 2 more".
The start summary waits about a second and a half, so your screen reader first
says the window you are in, and when an alert window is open it waits until you
close it. It is said also when Quill Weather starts in the tray. Your Alert
Choices, the Settings alert filters, quiet hours and snoozed places hold these
alerts back exactly as they hold back new ones.

**The Weather Alert window.** Each alert the watch would tell you about opens one
window, also when Quill Weather is in the tray (the main window stays where it
is). It comes to the front with focus in a large read-only text field, so your
screen reader says the title, such as "Weather Alert: Wind Advisory", and the text;
Quill Weather speaks nothing over it. The text is the alert in the issuer's own
words, never reworded, in the order you need it when reading line by line: the
event and your watched place ("Watched place: Tucson"); the headline and when the
hazard ends; the full description; the instructions; and then the area, the
severity, urgency and certainty, when it was issued, takes effect, begins and when
the message expires (in the time of the place the alert is for), and who sent it.
A blank line separates the paragraphs. Read it with the arrow keys.

- **Several alerts share one window**, newest first. The field is then named
  "Alert 1 of 3", and **Previous** (Alt+P) and **Next** (Alt+N) move between them;
  they are unavailable when there is only one. Alerts found by the same check
  (for two of your places, say) arrive together. A new alert that arrives later,
  while the window is open, goes first without moving you: the page and the line
  you are reading stay where they are, and you hear "New alert: Tornado Warning,
  alert 1 of 2. Previous, Alt+P, goes back to it."
- **Copy** (Alt+C) puts the alert's whole text on the clipboard.
- **Close**, or Escape, closes the window. The watch keeps running. For half a
  second after the window comes to the front Escape is ignored, so a key you meant
  for the program you were in cannot close an alert you have not read.
- If Windows will not let the window come to the front (another program is
  holding the foreground), you hear "Weather alert for Tucson: Wind Advisory. Its
  window is open behind this one; press Alt+Tab to find Weather Alert.", and a
  tray notification is shown as well.
- A start summary held while the alert window is open is said when you close it,
  unless more than a minute has passed.
- If the window cannot be shown at all, the alert is spoken and shown as a
  system-tray notification instead, as before. The background check that runs
  with no Quill Weather window open (see below) always uses a notification.
- All-clear messages ("Weather alerts for Tucson have cleared.") are still spoken.

If the file that holds the alert-watch settings or the Weather settings is damaged
(it is there but is not valid), Quill Weather does not write over it. It keeps a
copy beside it named like `weather_monitor.damaged-20261130-101500.json`, uses the
defaults, and says once, when it starts, "Some of your Quill Weather alert watch
settings could not be read, so Quill Weather is using its defaults for them. Your
file was kept as ..., in ...", naming the file and its folder (for the Weather
settings file it says "settings" in place of "alert watch settings").

The alert sound is set in **Weather > Settings...** (Ctrl+,): **Play a
sound when a new alert is announced**, **Choose...** your own .wav file, **Play**
to hear it, **Use Default**, and **Play the alert sound this many times** (1 to 10).
The same window has two alert filters that the watch obeys as Weather Now does:
**Alert severity to show**, and **Hide these alert events** (one exact event name
per line). An alert either one excludes is not spoken, sounded or shown as a
notification, and it is left out of the Weather Center's alert list and Quick Weather's count; Alert Feed Status counts it as hidden.
Use **Weather > Test Alert (preview sound, tray, and dialog)** (Ctrl+Alt+Shift+T)
to rehearse a whole alert: it plays your sound and opens the **Weather Alert**
window with a sample alert titled "Weather Alert: Test Alert", marked as a test,
which you close with Close or Escape. It uses no network and does not touch the
real watch.

**Every place you have saved is watched, not just one.** You do not have to
choose or configure anything: if you have added home, work, and your daughter's
town, all three are covered. Each place is checked on the same schedule, and each
new alert names its place in the Weather Alert window ("Watched place: Reno"), so
you always know where as well as what. When monitoring starts you hear one combined
summary rather than a line per place -- for example, "Weather monitoring on for 3
places: Tucson, Boston, and Reno. No active alerts right now. Checking every 10
minutes, or every minute while an alert is active." The status line and the main
window say either the one place's name or "for 3 places". (You can switch places
off, snooze them and more in **Alert Choices**, below.)

### How do I know alerts are working?

Silence from a weather watcher can mean two very different things: there are no
alerts, or Quill Weather could not reach the National Weather Service. Quill
Weather tells them apart, and it never treats a check that failed as "no alerts".

- **Weather menu > Alert Feed Status...** (Ctrl+Alt+8) first says one
  sentence, such as "The alert feed is working. The last successful check was at
  3:12 PM, and it found no alerts.", then opens an **Alert Feed Status** window with
  a read-only report.
  To read it:
  1. Open the report. Focus is in the report box, which you read with the arrow
     keys.
  2. Press **Copy** (Alt+C) to put the whole report on the clipboard. Press Escape
     or **Close** to leave.

  For each place you watch the report gives the state (Working, Having trouble,
  Cannot be reached, Not checked yet), the last successful check, the last
  attempt, what went wrong in plain words, and the last alerts the service
  provided. Alerts from before a failed check are marked **last known**. After the
  places it lists the places that are not watched and why, the alert services by
  place (when a place is covered by Environment Canada or MET Norway, it says which
  service had trouble, and a place no service covers is listed as such), and a
  **Data feeds** section for the forecast services you have used.
- If checks keep failing for about ten minutes (three tries in a row; sooner, after
  about two minutes, while an alert is active), you hear once: "Quill Weather cannot
  reach the National Weather Service. Alerts may be missing. The last successful
  check was at 3:12 PM, and it found no alerts." A notification shows the same
  words. You are reminded ("Quill Weather still cannot reach...") only after about
  half an hour of still failing, and told once when it recovers: "Quill Weather can
  reach the National Weather Service again. Alert checks are working." The
  background check says the same with a notification, and the tray tooltip shows the
  state.
- When monitoring starts, a place that could not be checked is named as unchecked
  instead of being counted as clear.
- In Safe Mode the report says network checks are off. That is a choice you made,
  not a service problem.

### Choosing which alerts and places

**Weather menu > Alert Choices...** (Ctrl+Alt+Shift+C) decides which places Weather
Guardian watches, which alerts it tells you about, and how. If you never open it,
nothing changes: every saved place is watched and you are told about every alert.
With no saved place, it says "No weather location yet." and opens Add Location.

The **Alert Choices** window is a tabbed window with four pages -- **Which alerts**,
**Places**, **How you are told** and **Quiet hours** -- and, below them, a
**Preview** box with a **Preview** button and a **Test Alert** button, then **Save**
and **Cancel**. Press Ctrl+Tab to move between pages. The first two pages scroll
when the window is small. Nothing is kept until you press **Save**; Escape or
**Cancel** throws your changes away. To change what you are told about:

1. Press Ctrl+Alt+Shift+C.
2. On **Which alerts**, choose **Everything**, **Essentials** (tornado, severe
   thunderstorm and flash flood warnings, and anything Extreme), **Safety** (all
   warnings, and Extreme or Severe watches), or **Custom**. A line under the list
   says what the choice means.
3. Only if you chose **Custom**, the **Custom choices** group becomes available:
   - Pick a category in **Add a category** and press **Add category** (Alt+C):
     Tornado, Severe thunderstorm, Flash flood and flood, Winter weather, Heat and
     cold, Wind, Fire weather, Hurricane and tropical, Coastal and marine, Air
     quality, or Other. **Remove category** takes the selected one out. An empty
     list means every type.
   - To include or skip one alert type, choose its category and the **Alert type**,
     then press **Include this type** (always told, even if its category is not
     chosen) or **Skip this type** (never told). **Remove from included** and
     **Remove from skipped** take one back out.
   - **Kinds** are four check boxes: warnings, watches, advisories, and statements
     and other notices.
   - **Severity** is four check boxes (Extreme, Severe, Moderate, Minor), and **This
     severity and above** sets them for you: Extreme only, Severe and above,
     Moderate and above, or Every severity.
4. Leave **Always tell me about Extreme alerts** (Alt+E) checked unless you really
   want your other choices to be able to hide an Extreme alert. Unchecking it asks
   first, "Stop always telling you about Extreme alerts?", with No as the default.
5. Press **Save**. Quill Weather says one sentence, such as "Watching 3 of 5 places.
   Cabin is snoozed until 6 PM. Telling you about tornado, severe thunderstorm and
   flash flood warnings, and anything Extreme." If the data folder cannot be
   written, it says "Alert choices were not saved" and the window stays open with
   your choices in it.

To see what a choice would do before you rely on it, pick a **Sample alert** in the
Preview box (for example Tornado Warning (Extreme)) and press **Preview** (Alt+P).
It says, for the place selected on the Places page, whether that alert would be
spoken, sounded or only listed, and why. **Test Alert** (Alt+T) plays the whole
alert experience, marked as a test, using the sound you set for the sample's
severity on **How you are told** (even before you save it), so you can hear each
severity's sound.

**Places page.** Each row in the list says its own state, like "Home, watched" or
"Cabin, not watched, switched off", so there is nothing to look for in a second
column. To change places:

1. Open the **Places** page and arrow to a place.
2. Press Space (or **Switch this place**, Alt+S) to watch or stop watching it.
   **Watch all**, **Watch none** and **Invert** change every place together. Each
   change says how many places are now watched. Switching a place off keeps it saved.
3. With the place selected you can also set, one box at a time:
   - **Snooze the selected place** for 1 hour, 4 hours, 12 hours or until tomorrow
     morning (7 AM), or choose **End the snooze**. You are told when a snooze ends.
   - **Watch the selected place until** a date and time such as 2026-12-03 18:00
     (empty to clear), then press **Set watch until**. A switched-off place is then
     watched until that time, such as for a trip, and stops by itself and says so
     once. A time that has passed, or in another form, is refused with a sentence.
   - **Schedule for the selected place**, like Mon-Fri 08:00-18:00 (empty for always),
     then **Set schedule**.
   - **Groups for the selected place**, names separated by commas such as Family,
     Travel, then **Set groups**. To watch or stop watching a whole group, pick it in
     **Watch or stop watching a whole group** and press **Watch the group** or
     **Stop watching the group**.
   - **Alert choices for the selected place**: Same as everywhere, or Everything,
     Essentials or Safety just for that place.

A snoozed place, or one outside its schedule, is still checked, but stays quiet
like quiet hours. You can also switch places without opening the window:
**Weather > Watch This Place** (Ctrl+Alt+Shift+U) switches your primary place on or
off and says the summary sentence, and the tray's **Watched Places** submenu does it
for any place. A change takes effect at once; you do not need to restart monitoring.

**How you are told.** Choose how the alerts you chose are delivered: **As before:
interrupt for urgent alerts, speak the rest**, **Speak and interrupt**, **Speak
quietly**, **Sound only**, or **Show in the list only**. Under it, each severity
(Extreme, Severe, Moderate, Minor) has its own sound: **Choose Extreme sound...**
picks a .wav file and **Standard Extreme** goes back to the standard alert sound.

**Quiet hours.** Check **Use quiet hours** (Alt+Q) and set **Start** and **End** in
24-hour form, like 22:00 and 07:00; a time that is not hours and minutes is refused
with a sentence and focus returns to the box. Between those times nothing below
Extreme is spoken or sounded. **Let Extreme alerts break through quiet hours** is
on by default; unchecking it asks first, because nothing at all would then be
spoken, tornado warnings included. The same rule applies to snoozed places and
places outside their schedule.

**Nothing is lost.** An alert your Alert Choices keep quiet still appears in Active
Alerts and in Alert Feed Status, which says how many were hidden by your settings. An
alert that Weather Settings' severity floor or hidden-events list excludes is left out
of the Weather Center's alert list, but Alert Feed Status still counts it as hidden.
The start-watching summary says which places are not watched and why, and how many
alerts your settings hid.

## Customizing features

**Options > Customize Features...** (Ctrl+Alt+F) lists the app's switchable areas --
**Alert Monitoring** and **NOAA Weather Radio** (from the National Oceanic and
Atmospheric Administration, NOAA) -- each with a short description. To trim the
app to what you use:

1. Choose **Options > Customize Features...**. The **Customize Quill Weather
   Features** window opens with a **Search features** box and one check box for
   each area, named "Enable Alert Monitoring" and "Enable NOAA Weather Radio".
2. Uncheck the areas you do not want (Space toggles the focused box).
3. Press **Save**. Quill Weather says "Feature settings saved. Menu changes take
   effect the next time you open Quill Weather."
4. Close and reopen Quill Weather. An area you turned off no longer has its menu
   items: Alert Monitoring covers Start Weather Monitoring, Pause Alert Checks and
   the tray's Start/Stop Monitoring row; NOAA Weather Radio covers the two NOAA rows
   on the Weather menu, **Find your Local NOAA Weather Radio Station** (Ctrl+Alt+N)
   and **Update NOAA Weather Radio Directory** (Ctrl+Alt+Shift+N), and their rows in
   the Command Palette. Check the box again to bring them back. (This is the same
   customization Quill Radio offers.)

**Find your Local NOAA Weather Radio Station** finds the NOAA transmitter nearest
your primary place. Quill Weather has no radio player, so it only finds it: you
hear "Finding your local NOAA Weather Radio station for ...", then a message names
the station and tells you to open it in Quill Radio to listen. Quill Radio's and
QUILL's own Weather menus play it ("Listen to your Local NOAA Weather Radio").

## Quillins

**Quillins** -- QUILL's small, sandboxed, permission-gated add-ons -- are not
loaded by Quill Weather. This app has no Quillins menu, so every alert you hear
comes from the official alert services
named in Alert Feed Status (the National Weather Service, Environment Canada, MET
Norway, MeteoAlarm). A Quillin installed in Quill Radio or QUILL does not add
alerts here.

## How Quill Weather talks to you

Everything Quill Weather tells you -- a new warning, the all-clear, "monitoring
on for 3 places", a setting you just saved -- goes out on more than one channel
at the same time, so you receive it the way you actually read.

- **Speech.** Your screen reader speaks it. Urgent messages interrupt whatever
  is being read; routine confirmations wait their turn.
- **Braille.** The same message is written to a connected braille display. If
  you keep speech turned down and read by touch, you still receive every Quill
  Weather message. Two things keep the display
  readable: when several different messages arrive in a rush they settle into a
  single write rather than flashing past faster than your fingers can follow
  (the first one still appears immediately, so nothing feels slow), and an error
  message is held on the display instead of being wiped by the next routine
  update. Braille is written through your screen reader, so it works wherever
  NVDA or JAWS is driving your display.
- **The status line** at the bottom of the window keeps the last message, so you
  can go back and read it with your review cursor.

If one channel fails -- a display unplugged mid-sentence, a screen reader that
went away -- only that channel is affected; the message still reaches you the
other ways.

These preferences are shared with QUILL, because the apps use one settings store
on a machine: **Preferences > Accessibility** in QUILL controls whether
announcements are brailled at all, the braille wording style, how long an
identical repeat is suppressed before it may take the display again, whether
errors stay on the display, and whether the companion apps play sound cues.
Change them once in QUILL and Quill Weather follows.

### Reading reports in braille

Every read-only box in Quill Weather -- the report on the home screen, the
Weather Center details, Weather History, Weather on a Past Date, Weather Around
Me, Alert Feed Status, the Weather Alert window, and the Report Fields and Alert
Choices boxes -- is a plain multi-line text box. A braille user with JAWS 2027
found the earlier rich text boxes blank on the display (a cursor on an empty
line while speech read the text), and a test on a real display showed the plain
boxes correct every time. NVDA brailles both kinds, so nothing changes for NVDA
users. Long reports still load in full.

For the shortest lines on a small display, turn on the compact report
(**Ctrl+Shift+K**): each section starts with a heading line and then gives one
"Label: value" per line, such as "Temperature: 60 degrees Fahrenheit".

## Where Quill Weather's own sounds play

Quill Weather makes short sounds of its own, such as the one that marks a new weather alert. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns Quill Weather's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Options > App Sounds On** is that same switch, with a check mark that shows whether they are on; it opens no window.
- **Options > App Sounds Play On... (Ctrl+Shift+S)** lets you pick where they play:
  - **System default**. This is where it starts. The sounds go where Windows sends sound.
  - **None (no sounds)**. Quill Weather makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and Quill Weather tells you once. When the device comes back, the sounds go back to it by themselves.

This changes Quill Weather only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved. A weather alert is still spoken when its sound is off.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and Quill Weather plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## Reaching the other apps

Quill Weather and the other QuillVille apps are separate apps. Quill Weather
has no menu or tray row that opens another app: open each one yourself, from
the Start menu or its desktop shortcut. If Quill Radio is already running, its
own system-wide key, Ctrl+Alt+Shift+R, brings it to the front from anywhere.

For example, to dictate a note about tomorrow's forecast into your email, open
QUILL Transcribe from the Start menu, then go to your email and press its start
and stop key (Alt+Shift+Backslash unless you changed it).

On the same machine the QuillVille apps share one data store, so a location you
saved in one is there in the others.

## Editions and the QuillVille Runtime

Quill Weather shares one Python runtime -- the **QuillVille Runtime** -- with
every other QuillVille app (QUILL, Quill Radio, QUILL Audio Studio and the rest). It is
installed once per user and reused by all of them, so once any Quill app has
installed it, every app you add afterward starts instantly. The runtime is
reference-counted: it is removed only when the last app that needs it is
uninstalled.

There are two downloads. Pick the one that fits how you want to run Quill
Weather:

- **Portable** (`Quill-Weather-Portable-<version>.zip`) is
  fully self-contained: it runs from a USB stick with no installation and no
  internet, and it carries a genuine, unmodified copy of Python. Weather is a
  small app, so this build is already compact. Extract it anywhere and run
  `QuillWeather.exe`. A `data` folder next to the exe (holding a
  `storage-mode.json` marker set to portable) keeps everything on the stick.
- **Shared installer** (`Quill-Weather-Setup-Shared-<version>.exe`) runs per
  user, without an administrator prompt. It includes the shared runtime and
  installs it if it is not already present, plus the app, with a Start Menu
  entry and an uninstaller. Setup offers **Create a desktop icon**; it starts
  unchecked, and an update keeps whatever you chose last time. The last page
  has **Launch Quill Weather now**, already checked, so Quill Weather opens
  when you choose **Finish**.

Both downloads include the runtime they need and work without a first-launch
runtime download. The portable launcher also stays offline if its bundled
runtime is damaged: extract a fresh copy to repair it.

The installed copy can start with Windows in the tray and register a scheduled
background alert check through the Options menu. A portable copy does neither:
those choices would leave startup entries or scheduled tasks on the host PC, so
Weather explains that installation is required and leaves its menu checks off.

**Help > Activity...** (Shift+F9) opens the **Activity** window with recent results
and, for the one you select, **Retry**, **Undo**, **Open** and **Open Folder** when
they apply. **Help > Repeat Last Result** (F9) speaks the latest important result
again, and says "Nothing to repeat yet" when there is none. These commands use the
same result history as the other Quill apps.

**A note on antivirus:** the app's launcher is a genuine, tiny native program, and
the bundled Python is the official unmodified build. Nothing is renamed or
patched, so the Quill apps are far less likely to be flagged by antivirus tools
that distrust modified interpreters.

## Help

The **Help** menu (Alt+H), top to bottom: **Tutorials...** (Ctrl+Alt+F1), **User
Guide...** (Ctrl+Alt+G), **Release Notes...** (Ctrl+Alt+R), **What's New**
(Ctrl+Shift+F1), **Product Requirements...** (Alt+Shift+F1), **Activity...**
(Shift+F9), **Repeat Last Result** (F9), **Command Palette...** (Ctrl+Shift+P),
**Check for Updates...** (Ctrl+Alt+U), **Release Channel...**, **Get Help from
Support...** (Ctrl+Alt+F2) and **About Quill Weather** (Ctrl+Alt+A). In any window,
F1 explains that window and then the control you are on.

**Help > User Guide...** opens this document, and **Help > Release Notes...** opens
the notes for the version you are running. Both ship inside Quill Weather, so they
work with no internet connection. They open in your browser, which means you can
read them with the screen-reader navigation you already know -- headings, links,
and find-in-page. If a document cannot be found, Quill Weather says so.

**Help > Product Requirements... (Alt+Shift+F1)** opens the Product Requirements
document the same way. It is the roadmap: what Quill Weather is for, what it does
today, and what later releases add. Alt+Shift+F1 is the same key Quill Radio and
Quill Converter use for their own.

**Help > Command Palette... (Ctrl+Shift+P)** finds any Quill Weather command by
name. To use it:

1. Press Ctrl+Shift+P.
2. Type a few letters; the list narrows. Each row shows the command's key, so it
   also teaches you the key for next time. For example, type `quick` and the list
   narrows to **Weather: Quick Weather**.
3. Press Enter to run the highlighted command. Here you hear the one-line summary,
   exactly as if you had pressed Ctrl+Shift+Q. Escape closes the palette without
   running anything.

It lists only Quill Weather's own commands, not those of the other QuillVille
apps.

**Help > What's New (Ctrl+Shift+F1)** opens what is new in the version you have,
in your browser. If your copy has no page for its version, it asks whether to open the full
changelog instead: Yes, the default, opens it, and No closes the question.

**Help > Changelog (Alt+Shift+F12)** opens Quill Weather's changelog: every
version's changes, grouped by subject. Every QuillVille app has the same two
doors on the same keys. If your copy has no changelog, it opens the Quill
Weather changelog on quillforall.org instead and says so.

**Help > Get Help from Support... (Ctrl+Alt+F2)** opens a form that reaches a
person who can reply. **Help > About Quill Weather (Ctrl+Alt+A)** shows the version
with its build number, what the app is, and the data sources and licences it
credits.

## Tutorials

**Help > Tutorials... (Ctrl+Alt+F1)** opens 25 guided tutorials -- 152 steps,
about 128 minutes of material -- covering every feature Quill Weather has, in the order somebody
would actually learn it. They are not a second copy of this guide. A guide
answers "what does this do"; it cannot answer "what do I do now", because a
document cannot see what you have already done. This window can.

- **They show the keys you have.** A step names the *command* it is about, and
  the key is rendered when the step is drawn. Rebind something and the tutorial
  says your key.
- **Try it runs the step.** Any step that names a command can be performed from
  the lesson, so a tutorial can open a window for you and then talk you through
  what you are standing in.
- **Follow me notices that you did it.** Check **Follow me** and the lesson
  watches the app -- once a second, and it watches *what changed*, never which
  key you pressed -- so however you do the step, it says what it saw ("Done:
  the watch is running") and reads you the next one. It never takes the keyboard, and
  nothing is graded: every step still has **Next**, and a check that never comes
  true costs you one keypress.

The Tutorials window is a **real window, not a wizard**: leave it open, move to
the app, do the step there, and hear the lesson move on behind you. A modal
dialog would own the keyboard for the whole lesson, which is the wrong shape
for teaching somebody to use the thing underneath it.

**The contents.** Four tracks, in teaching order: your first ten minutes, being warned, looking further, and making it yours. Each row says how many
steps it has, roughly how long it takes, and whether you have finished it. The
filter box narrows the list -- every word you type has to appear somewhere in a
tutorial -- and typing **here** narrows it to the tutorials about the window you
came from.

**Your place is kept.** Close a lesson half way through and it opens there
again. Finishing one is remembered separately from where you are in it. **Forget
my progress** clears the lot and changes nothing else. Nothing about your
progress leaves this computer.

**Reading rather than doing.** **Read it all** shows a whole tutorial as one
page of text, and **The whole book as a document** opens all 25 of them as
one page -- generated from the same lessons the window teaches from, so the two
cannot disagree. It also ships beside this guide as the Tutorials document. The document states the
keys the app ships with; only the window can know the ones you rebound.

## Updating

Help > About shows your version with a build number, such as 3.0.1 (build 2) or 3.1.0 (build 1). The
build number tells you which build of a version you have: when a fix comes out
without a new version number, it is a newer build, and Check for Updates offers it.

**Help > Check for Updates** knows whether you run the installer or the portable
build and downloads the matching one. Each QuillVille product has its own signed
release feed, and Weather looks only at Weather's download, so a Radio release
can never be offered as a Weather update. Weather updates on its own schedule,
separate from Radio. Because the QuillVille Runtime is shared, an app update is
usually just the small app itself; the large runtime is downloaded only when a
new one is required, and again with a fully accessible progress bar.

When you choose **Install and restart now**, Quill Weather closes and a small window
opens in its place, titled "Updating Quill Weather". It says what the update is doing,
for example "Waiting for Quill Weather to close", "Installing the shared runtime: 40
percent" or "Finishing", with a progress bar beside it, and you hear each new
step, at most every thirty seconds. The installer runs quietly, with no pages
to answer.

- **Cancel** stops the update before anything is changed, and Weather opens
  again as it was. It is there only while stopping is safe. Once the update is
  replacing files it is turned off, and you hear why: stopping part-way could
  leave Weather broken.
- **Close**, or Escape, closes only that window. The update keeps going.

When it is done, Weather opens again by itself and says, for example,
"Updated to 3.2.5." If the new version cannot be installed or does not start,
Weather goes back to the version you had and tells you what happened; nothing
of yours is changed. An update that brings a new QuillVille Runtime makes
Windows close the small window part-way. The update carries on, and Weather
still opens again when it is done.

If you would rather answer the installer's own pages, turn on **Show Each
Installer's Full Setup Window** in QuillVille's Options menu. A portable copy
updates without this window: Weather closes, its folder is swapped for the new
one, and it opens again.

**Help > Release Channel...** chooses Stable, Beta or Dev for Weather. Opening
it changes nothing. A move to Beta or Dev explains the risk and saves a copy
of Weather's settings before anything changes. Each QuillVille app keeps its own
channel, so Weather can be on Stable while another app is on Beta.

## Moving to a new computer

Quill Weather's File menu has the two commands for it:

- **File > Back Up Family Settings...** (Ctrl+Shift+F10) saves one ordinary zip
  file with the settings of every QUILL app on this computer, not only Quill
  Weather's. Choose where to save it, such as a memory stick, an email to
  yourself or a cloud folder. From Quill Weather it carries your places, the
  alerts you chose, the places you watch, your alert monitoring and the dates
  you looked up, as well as its settings.
- **File > Restore Family Settings...** (Ctrl+Shift+F11) reads that file back on
  the new computer. It says which apps the backup changes, asks you to close any
  other QUILL app that is open, and writes nothing until you choose Yes. Then
  close Quill Weather: the settings are put back the next time a QUILL app
  starts while no other QUILL app is open, and that app says which apps it
  restored.

You can also make and restore the same file from any other QUILL app: **Tools >
Back Up Family Settings...** in QuillVille (Ctrl+Shift+B), the File menu of
QUILL, QUILL Lite, QUILL Player or QUILL Scan, the Station menu of Quill Radio
or the Podcasts menu of QUILL Cast. A backup made in any of them restores in any
other.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

## Asking the AI about the weather

Quill Weather can ask an AI (artificial intelligence) about your forecast, if you want it to. Nothing
is sent anywhere until you press one of these keys, and nothing runs on a timer.
The menu is called AI, and Alt+I opens it.

| What | Key |
|---|---|
| Ask | Ctrl+Shift+8 |
| Which AI Am I Using | Ctrl+F8 (press it twice quickly to open Choose Your AI) |
| Choose Your AI | Ctrl+Shift+F8 |
| Should I Go Out? | Ctrl+Shift+G |
| Use My ChatGPT Subscription | Alt+F5 |
| Use My Own AI Key | Alt+F2 |
| AI Usage | Ctrl+Alt+Shift+F2 |
| Privacy Agreement | Ctrl+Alt+Shift+K |

Ctrl+1 to Ctrl+9 already switch windows here, so the keys for Ask, Which AI
and Choose Your AI are the same ones Quill Radio, QUILL Cast and QUILL
Transcribe use, rather than QUILL's Ctrl+6, Ctrl+8 and Ctrl+4.

**Choose Your AI** is where you pick where the answers come from: QUILL's free
AI, your ChatGPT plan, or your own OpenAI or Gemini key. GitHub Copilot and
Codex are for writing and code, so Quill Weather does not offer them.
Quill Weather signs in on its own, as "QUILL Weather". Signing in here does not
sign in QUILL or any other app, and signing in somewhere else does not sign in
Quill Weather. If you already use your own key in QUILL, its provider and model
are copied over once, so you do not have to set them again. The key itself
stays in the Windows credential store.

**The AI cell.** The status bar at the bottom of the window says which AI is
in use, like "AI: ChatGPT plan". Press **F6** to enter the status bar, arrow to
the AI cell, and press Enter to open Choose Your AI.

**Should I Go Out?** (Ctrl+Shift+G) gets the forecast for your primary place
and asks for a plain answer: whether the next few hours are a good time to be
outside, what to wear or bring, and a better time if there is one. The answer
is read to you and stays in a window you can copy from. If there is an active
alert, it comes first, word for word as the Weather Service wrote it. The AI
is never allowed to reword an alert.

**Ask** (Ctrl+Shift+8) opens a conversation about the weather. With every
message go your primary place's name, the current conditions, the next hours,
the forecast and the names of any active alerts. Your place's coordinates never
go. The Quick questions list starts with "Do I need a coat at 5?" and "When is
the rain coming?". "What can I do here?" is answered from this guide's own
help, on your computer, and sends nothing.

A few things stay the same no matter what:

- The alert watch never uses AI. Alerts are spoken exactly as issued.
- Everything is text. There are no radar pictures or maps.
- The forecast is fetched only when you ask, the same way Weather Now gets
  it, and kept for ten minutes.
- In Safe Mode every AI command says "AI is off in Safe Mode." and does
  nothing.
- Your choice is kept in `weather-ai.json` in Quill Weather's data folder. It
  holds names, never a key or a password.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, Quill Weather can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while Quill Weather is in the background. When Quill Weather is in front, it tells you the usual way instead.
- Quill Weather never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Weather features -- full reference

This is the full reference for the weather features, shared by the standalone
**Quill Weather** app and Quill Radio's **Weather** menu (they run the same
code). It brings official weather to you as clear, screen-reader-first
text: current conditions, the forecast, an extended daily outlook, and -- most
importantly -- active watches, warnings, and advisories for the places you care
about. **Forecasts and current conditions work worldwide.** Alerts come from the
service that covers your place, with nothing to set up: the **National Weather
Service** for the United States, **Environment Canada** for Canada, **MET
Norway** for Norway, and **MeteoAlarm** for most of the rest of Europe. The period forecast list and the hourly
forecast list are for the United States only (they come from the National
Weather Service). For any other place, Weather Now shows the Open-Meteo current
conditions and daily outlook instead, and its last line says "Source:
Open-Meteo". For a place that no alert service covers, Quill Weather
says so plainly. It does not say "no
alerts", because it cannot know.

Everything comes from free, no-account, no-key sources: the **National Weather
Service** (api.weather.gov) for observations, the forecast, and US alerts;
**Environment Canada** (api.weather.gc.ca) for Canadian alerts; **MET Norway**
(api.met.no) for Norwegian alerts; **MeteoAlarm** for European alerts; the
**Storm Prediction Center** and the **National Hurricane Center** for severe
storm outlooks and tropical storms; **Open-Meteo** for the extended daily
outlook, the air-quality index, UV, usual temperatures, the next few hours,
Weather Around Me, pollen, sea conditions and past weather; the **NOAA Regional
Climate Centers (RCC-ACIS)** for US station normals and records; and
**OpenStreetMap** for searching locations. A service is asked only about places
it covers. Nothing is sent anywhere except your request for weather at a place
you choose.

**Safe Mode.** Weather is a network service. With Safe Mode on (the
`--safe-mode` option or `QUILL_SAFE_MODE=1`), every command that needs the
internet shows the message "Weather is a network service and is turned off in
Safe Mode. Restart without Safe Mode to use it." and does nothing else. That
covers Weather Now, Active Alerts, Quick Weather, Add Location, Next Few Hours,
Weather Around Me, Weather on a Past Date, Weather History, every Forecast
Sources command, Start Weather Monitoring and both NOAA Weather Radio commands.
Settings, Report Fields, Alert Choices, Watch This Place, Alert Feed Status and
Test Alert use only files on your computer, so they still open.

### A safety note first

Quill Weather is an **additional** accessible weather tool. Delivery can be
delayed or interrupted by network, device, or provider problems. Do not rely on
it as your only source of emergency information. Keep a NOAA Weather Radio,
Wireless Emergency Alerts, and local emergency instructions as your primary
safety channels.

### Adding a location

1. Open the **Weather** menu and choose **Add Location...** (Ctrl+Alt+Shift+L),
   or open **Weather Now...** and press its **Add Location...** button (Alt+A).
   The **Add Weather Location** window opens with focus in the search box. In
   Safe Mode it shows the Safe Mode message instead.
2. Type a **ZIP code**, a **city and state** (`Tucson, AZ`), a **county name**,
   an **address**, or a place anywhere in the world (`Brno, Czech Republic`),
   then press **Enter** or the **Search** button (Alt+S). You can also type
   exact **coordinates** like `32.2, -110.9`: those are used exactly as typed,
   with no search and no internet request. If you press Search with the box
   empty, it says "Type a ZIP code, city, county, or address to search."
   Clearing the box empties the results list.
3. Quill Weather says "Searching for ..." and, when it finishes, "3 results.
   Arrow to a place and press Enter to add it." (or "No places found for ...").
   Focus moves to the **Results** list (Alt+R) with the first match selected.
   When you pressed Enter and the search finds **exactly one** place, it is
   added at once, so typing a ZIP code and pressing Enter is enough; type a
   Friendly name (Alt+N) before that Enter if you want one. With several
   matches, **Enter** on the chosen one adds it, from the list or the search box.
   Because a search can match more than one place -- there are Springfields in
   Illinois, Missouri, and more -- **arrow to the right one**. Optionally type a
   **Friendly name (optional)** first (Alt+N), like `Home` or `Mom's`. Left
   empty, the place's full name from the search result is used.
4. Press **Add Selected** (Alt+A in this window; Enter on the list or a
   double-click does the same). It says "Added Home." and closes. If the same
   spot is already saved it says so first and adds it again anyway. Cancel or
   Escape closes without saving.
5. The first location you add becomes your primary location. Add as many as you
   like and switch between them with the **Location** chooser in Weather Now.
   Quick Weather, Next Few Hours, Weather Around Me and the Forecast Sources
   commands always report on the primary place. A new primary place in a country
   with its own wind unit also sets your wind unit, and says so: "Wind is shown
   in meters per second for this country." (see **Units** under Settings).

#### Suggest My Location

If you would rather not type, press **Suggest My Location** (Alt+M), beside
Search. Quill Weather offers the town your internet connection appears to come
from, as a suggestion you can add or ignore.

1. The first time, a question explains what happens: "Suggest your location from
   your internet address?" Quill Weather asks a location service, ipapi.co (or,
   if it does not answer, ipwho.is), where your internet address is. Like any
   website, the service sees your internet address. Nothing else is sent. Choose
   **Look Up** to go ahead, or **Don't Look Up** (the default, and what Enter and
   Escape choose) to send nothing. Check **Don't ask me again** before Look Up to
   skip the question next time. To be asked again, turn on **Ask before each
   Suggest My Location request** under Settings, General.
2. It says "Finding your approximate location." About a second later focus moves
   to the **Results** list, on the suggestion, which your screen reader reads,
   for example "Tucson, Arizona, United States (approximate)". Then Quill
   Weather adds "Suggested from your internet address. Add Selected saves it."
3. Press **Add Selected** (or Enter) to save it, after typing a **Friendly name**
   such as `Home` if you like. Or search instead: a search replaces the list.
   Nothing is saved unless you add it.

How close is it? Usually your own town or a nearby one, because it is the town
your internet provider connects you from, not your street. With a VPN, a work
network or a mobile hotspot it can be somewhere else entirely, so listen to the
name before you add it. If a place you have already saved is within about 25 km
(15 miles), it says so instead of offering a second copy: "Your approximate
location, Tucson, Arizona, United States, is near Home, which is already one of
your places."

If it cannot tell, it says why and leaves the window as it was: "Could not reach
the location service. Check your connection, or search for your town instead.",
"The location services are busy. Search for your town instead." or "Your
internet address did not give a location. Search for your town instead." In
Safe Mode pressing it says Weather is turned off in Safe Mode, and nothing is
sent. If you name the place yourself, it is saved under that name; otherwise
under the town's name, without "(approximate)". Quill Weather keeps nothing
from the lookup -- not your internet address, not the place -- unless you add
the place.

**If it fails.** If the search service cannot be reached the window says "Could
not search for 'x'." and keeps what you typed. Try again, or type coordinates,
which never need the internet. If the data folder cannot be written, it says
"Could not save Home: ... Nothing was added." and the window stays open.

**Watching a whole zone or county.** Instead of a place, you can type a National
Weather Service **zone code** (a forecast zone such as `MDZ013`) or a **county
code** (such as `MDC031`) in the same box. The code is two letters for the
state, then Z for a zone or C for a county, then three digits. Search shows the
one area it names, for example "Montgomery, MD (county MDC031)". Add it like
any place. Its alerts are then the ones issued for the whole zone or county,
rather than for a point, which matters near a boundary. The forecast and
observations use the middle of the area. Codes are not case-sensitive (`mdz013`
works). If the Weather Service does not know the code, the window says "MDZ099
is not a National Weather Service zone or county." and nothing is saved; if it
cannot be reached it says "Could not look up MDZ013: the Weather Service did not
answer." Zones and counties are in the United States only.

The friendly name is what Weather uses in Current conditions, Quick Weather,
local time, the Location chooser, and spoken monitoring messages. For example,
save two places as **Home** and **Summer Home** and each report names the place
you chose. Leave the name blank to use the search result's place name.

**Removing a location:** in Weather Now, select it in the Location chooser and
press **Remove Location** (Alt+M), or press the **Delete** key while the chooser
has focus. Quill Weather first asks "Remove Home from your saved locations?"
The default answer is **No**, so Enter or Escape keeps the place and says "Kept
the location." Choose Yes and it says "Removed Home." and shows the next place.
When the last place is removed the window empties and says how to add one.

### Weather Now

In the Quill Weather app, **Weather menu > Weather Now** (or **Ctrl+Shift+W**)
brings the window forward and focuses **Current conditions** in the Weather
report, and fetches again when the report is older than
the refresh interval. The **Weather Center** described here is still there, as
**Places > Open in Weather Center...** (Ctrl+Shift+C), for when you would rather
arrow through lists, and Settings can open it at start.

In Quill Radio, **Weather Now...** opens the **Weather Center** window. There it
is an ordinary window, not a modal dialog: **Escape** or **Ctrl+W** closes it.
(In QUILL it is a dialog and Escape closes it too.) It says "Exited Weather
Center" only if you have turned on announcements of entering and leaving
windows; otherwise your screen reader's own report of where focus lands is all
you hear.

1. If you have no places yet, it says "No weather location yet." and names its
   **Add Location...** button (Alt+A), and focus goes to that button.
2. Otherwise, unless you turned **Refresh automatically when Weather Now
   opens** off in Settings, it says "Loading weather for Home." and fetches the
   primary place. When the report arrives it says a summary, unless you turned
   **Announce the summary when Weather Now opens** off: "Weather for Home.
   There are 2 active alerts. The most urgent is a Heat Warning. 96 degrees
   Fahrenheit and clear, wind ..." or "There are no active alerts."
3. The window has, from the top: **Location** (Alt+L) with the buttons
   **Refresh** (Alt+R), **Add Location...** (Alt+A), **Remove Location** (Alt+M)
   and **Settings...** (Alt+S); then the lists and boxes below, each with its
   own access key. Choosing a different place in **Location** makes it your
   primary place and loads it right away.

The report reads top to bottom in priority order:

1. **Active Alerts** (Alt+I) -- a list of any watches, warnings, and advisories,
   most severe first, titled with the count ("Active Alerts (2):"). Each row is
   the event, the area and its tier. Arrow through them; the full official text,
   including the **instructions**, appears in the read-only **Selected alert**
   box (Alt+T) just below (so you can read and copy it). When there are no
   alerts, the list shows "No active alerts." and that box is hidden, so you
   don't stop on an empty field. Alerts below the **Alert severity to show**
   choice, or named in **Hide these alert events**, in Settings are not listed
   here. (Alert Choices decides only what the Weather Guardian speaks; it never
   removes an alert from this list.)
2. **Current conditions** (Alt+C) -- a read-only box, opening "Weather for Home.",
   then the local-time line (see below), then a complete, warm paragraph from the
   nearest station: temperature, feels-like, sky, humidity, dew point, wind and gusts,
   cloud cover, barometric pressure, visibility, chance of precipitation,
   sunrise, sunset, the ultraviolet index, and air quality. Every value is
   written out for speech, and the observation time is shown in the location's
   own time zone. You choose which of these details appear in Settings. After it,
   Weather Now adds what has something to say: today's UV, when today is
   warmer or colder than usual, a severe storm outlook when one covers you, and
   a tropical storm when one is near. See "More from the forecasters", below.
   Added at the end, in this order, each only when you have it turned on in
   Settings and it has something to say: rain or snow starting soon, the next
   four hours at a glance, today's daylight, your Report Fields, pollen, sea
   conditions, and then the forecasters' lines (UV, warmer or colder than
   usual, severe storm outlook, tropical storms). If one of
   those services cannot be reached, a sentence says so ("Pollen: Quill Weather
   could not get this from Open-Meteo's air quality service: could not connect,
   or the connection timed out. This is not the same as no data. Try again in a
   few minutes.") instead of the line silently going missing. If the current
   observation is unavailable it says "Current conditions are unavailable right
   now."
3. **Forecast** (Alt+F) -- the National Weather Service period forecast ("This
   Afternoon", "Tonight", ...), as many periods as **Forecast periods to show**
   (1 to 14, default 14). Arrow the list; each period's full detailed text
   appears in **Selected period** (Alt+P) below, led by its day and temperature
   so it stands alone. Outside the United States this list says "Forecast
   unavailable."
4. **Hourly forecast** (Alt+U) -- one row per coming hour with the temperature,
   sky and, when it is above 0, the chance of precipitation ("3 PM: 72 degrees
   Fahrenheit, sunny. 10 percent chance of precipitation."), as many hours as
   **Hourly forecast (hours)** (0 to 48, default 24; 0 removes it). The highlighted hour is repeated in **Selected hour**
   (Alt+H). United States only; elsewhere "Hourly forecast unavailable."
5. **Daily outlook (extended)** (Alt+O) -- an at-a-glance list reaching 10 days
   out by default (0 to 16 in Settings; 0 removes it), each day a friendly line:
   "Monday, July 20: Clear. High 98, low 75 degrees. Sunrise 5:42 AM, sunset
   7:38 PM." Arrow the list to read each day in **Selected day** (Alt+D) below.
6. A **status line** naming every source whose figures are shown, once each,
   then the zone, the observation station and when it was checked ("Sources:
   National Weather Service office TSA and Open-Meteo. Zone OKZ062. Observed at
   KTUL. Checked July 20 at 2:00 PM."), or "Source: Open-Meteo" outside the
   United States, followed by any notes about data that could not be fetched.
   You reach it by Tab; it is read-only.

Press **Refresh** (Alt+R) at any time to pull the latest. **Close** closes the
window and leaves any radio you are playing and the alert watch untouched.
While the window is open it also refreshes itself every **Refresh every
(minutes)** (Settings, default 15). That refresh is quiet: it redraws the lists
and speaks only if the alerts changed. Your place in each list is kept.

**If a refresh fails.** The status line says "Could not load weather for Home:
the reason. Still showing the earlier reading, checked at 2:10 PM. Refresh
(Alt+R) tries again." and says the same aloud. The lists keep the last good
report and are not called current. If it was for a different place than the one
you chose, it says which place the screen still shows.

A refresh never moves you. In each list your cursor stays on the alert,
forecast period, hour or day you were reading, and its detail box shows that
row. When the alert you were on has expired or been cancelled, the summary
ends with "The ... is no longer in the list.", and you are on the alert that
took its place. If you choose another place before the last one has finished
loading, the late answer for the old place is ignored. After you change
Settings, the summary is said again only if what it says has changed.

### Quick Weather

**Weather menu > Quick Weather** (or **Ctrl+Shift+Q**) speaks a one-line summary
of your primary location without opening a window -- for example:

> Here is the weather for Home. It is 96 degrees Fahrenheit and mostly
> clear. It feels like 101 degrees. The wind is blowing from the west-northwest
> at 5 miles per hour. There is one active alert. The most urgent is an Excessive
> Heat Warning.

Step by step:

1. Choose **Weather > Quick Weather** or press **Ctrl+Shift+Q**. It says
   "Getting weather for Home." (If you have no place yet it says "No weather
   location yet. Opening Add Location." and opens Add Location.)
2. A moment later it speaks the line. It always opens "Here is the weather for
   Home." and the temperature and sky. After that come only the parts you left
   on under **Quick Weather line includes** in Settings: feels-like (on by
   default), wind (on), humidity (off by default), the active-alert count
   (on) and the data age (on). Wind is left out when the air is calm. Unless you turned off **Current
   local time at the location**, the "Right now it is ..." time line follows.
3. If it fails it says "Could not get weather." and the reason. Quick Weather
   does not fetch the hourly forecast, so it is quicker than Weather Now.

The alert count follows the Settings **Alert severity to show** and **Hide these
alert events**, as Weather Now does. By default the line ends with how old the
reading is ("This reading is 12 minutes old.", or "from just now"); turn off
**Data age** to leave it out.

### Next Few Hours, rain starting soon, and daylight

**Weather menu > Next Few Hours** (or **Ctrl+Shift+U**) speaks three things for
your primary location without opening a window:

- **Rain or snow starting soon**, from Open-Meteo's 15-minute forecast: "Light
  rain starting in about 30 minutes", "Moderate rain now, stopping in about 45
  minutes", or "No rain or snow expected in the next 2 hours". Open-Meteo has
  true 15-minute data only over North America and central Europe. Elsewhere the
  sentence ends "This is estimated from hourly data here."
- **The next four hours at a glance**: the temperature now and where it is
  heading, any change in the sky, the highest chance of precipitation, and the
  strongest wind when it is notable. For example: "Through 7 PM: 49 now, falling
  to 46. Sky: overcast now, then light rain from 5 PM. Chance of precipitation up
  to 60 percent."
- **Daylight**: how long the sun is up today, and how many minutes more or less
  than yesterday, for example "8 hours 51 minutes of daylight today, 2 minutes
  less than yesterday."

Press **Ctrl+Shift+U**. It says "Getting the next few hours for Home." and then
speaks the three lines together in one go. (With no place saved it opens Add
Location instead.) If Open-Meteo cannot be reached, it says why in the same way
as every other Open-Meteo feed ("Quill Weather could not get this from
Open-Meteo's forecast service: ... This is not the same as no data.") rather
than saying nothing. If Quill Weather has already used its own daily limit of
Open-Meteo requests, or Open-Meteo asked it to slow down, it says that (see
"Where the data comes from, and fair use").

The rain and snow look-ahead is the next two hours in 15-minute steps. All three
lines come from one Open-Meteo request. The same lines are added to the end of
the current conditions in Weather Now, and there you can turn each one off in
Settings; this command always speaks all three. The glance uses your wind unit
and says wind only when it is about 15 miles per hour or more.

### Weather Around Me

**Weather menu > Weather Around Me...** (or **Ctrl+Shift+R**, R for radar) is a
spoken stand-in for radar. Quill Weather checks the current weather at the eight
compass points about 25 and 50 miles from your primary location (40 and 80
kilometres, and said in kilometres, when your temperature unit is Celsius), all in
one request, and opens a short report you can read with the arrow keys:

> Dry here now.
> Rain 25 miles west, moving toward you.
> Snow 50 miles east, moving away.
> Dry in every other direction.
> Movement is judged from the wind at each place, so treat it as a rough guide.

Step by step:

1. Press **Ctrl+Shift+R**. It says "Checking the weather around Home." (With no
   place saved it opens Add Location instead.)
2. The **Weather Around Me** window opens with its report box focused. Its
   first line says what it covers: "Rain and snow within about 50 miles of
   Home, and which way it is heading." The box (Weather around you) holds the
   lines above and ends "Sources:" with the Open-Meteo credit.
3. For each of the eight directions it names the nearest place with rain, snow,
   showers, drizzle, freezing rain or thunderstorms, how far, and whether it is
   moving toward you, away, in some other direction, or barely moving. Directions
   heading toward you come first. When fewer than four directions are dry it
   names them ("Dry to the north and east."). If nothing wet is found it says
   "No rain or snow within about 50 miles in any direction."
4. **Copy** (Alt+C) puts the whole report and the credit on the clipboard and
   says "Weather Around Me copied." **Close** or Escape closes it.

The direction it is heading comes from the wind at each of those places, so the
report always ends by saying it is a rough guide. It counts as 17 of
Open-Meteo's daily calls. If Open-Meteo cannot be reached it says so (and why)
instead of opening the window, and Alert Feed Status shows it under Data feeds.

### Report Fields

**Weather menu > Report Fields...** (or **Ctrl+Shift+E**) adds extra details from
Open-Meteo to the end of the current conditions in Weather Now, such as wind
gusts, snow on the ground, the freezing level, thunderstorm energy (CAPE), soil
moisture or sunlight strength. Choose a field in **Field to add** and press
**Add**. The fields you have added are listed in the order they are read. Use
**Move Up**, **Move Down** and **Remove** on the selected one. **Meaning**,
after those buttons, says what the chosen field means. Each value is said in your units, for
example "Wind gusts: 22 miles per hour."

How it works:

1. Press **Ctrl+Shift+E**. The **Report Fields** window opens with **Field to
   add** (Alt+F, a drop-down of the fields you have not added), **Add** (Alt+A),
   **Fields in the report** (Alt+R, a list), **Move Up** (Alt+U), **Move Down**
   (Alt+D), **Remove** (Alt+M), a read-only **Meaning** box (Alt+N), **OK** and
   **Cancel**. At first the list is empty.
2. Choose a field and press Add. It says "Added Wind gusts." and the field goes
   to the end of the list and out of the drop-down. Move Up and Move Down say
   "Moved Wind gusts to 2 of 3." and Remove says "Removed Wind gusts." Buttons
   that cannot act (Move Up on the first row) are dimmed, and focus returns to
   the list when the button you were on goes dim. The **Meaning** box shows what
   the drop-down's field, or the list's selected field, means.
3. Press **OK**. It says "Report fields saved. 3 extra fields." (or "No extra
   fields."). Cancel or Escape changes nothing. If the settings file cannot be
   written it says "Could not save the report fields." and the reason.
4. The fields are read at the end of the Weather Now current conditions, after
   the next-hours lines and before pollen and sea, from the next refresh. Each
   value comes from one Open-Meteo request together with the next-hours lines.
   A field Open-Meteo has no value for is simply left out.

The 21 fields to choose from are: Wind gusts; Precipitation in the last 15
minutes; Snowfall in the last 15 minutes; Snow on the ground; Freezing level;
Visibility; Dew point; Wet-bulb temperature; Sea-level pressure; Surface
pressure; Thunderstorm energy (CAPE); UV index right now; Sunlight strength;
Sunshine this hour; Low cloud; High cloud; Ground surface temperature; Soil
moisture near the surface; Evapotranspiration; Vapour pressure deficit; and Day
or night. Values Weather Now already shows (temperature, humidity, wind,
cloud cover) are not offered a second time. Report Fields also opens in Safe
Mode, but the fields are only fetched when Weather Now is.

### Pollen and the sea

Weather Now also includes, when they apply:

- **Pollen**, for places in Europe only, for example "Pollen: birch high, grass
  low." This comes from Copernicus CAMS through Open-Meteo, which covers only
  Europe, so elsewhere no pollen line is shown.
- **Sea conditions**, for coastal places, for example "Sea: waves 10 feet from
  the west every 14 seconds, swell 10 feet, sea temperature 67 degrees." Inland
  places have no sea line.

Turn either off in Settings.

### Weather on a Past Date

**Weather menu > Weather on a Past Date...** (or **Ctrl+Alt+D**) shows one past
day's weather for any saved place, read like the current report. It needs the
internet (it shows the Safe Mode message in Safe Mode).

1. Choose the command or press **Ctrl+Alt+D**. The **Weather on a Past Date**
   window opens with focus in the **Date** field (Alt+D). **Place** (Alt+P)
   holds your saved places, starting on the primary one. With no saved places it
   says "No saved places yet. Add one with Weather, Add Location." and the Go
   button is off.
2. Type a date and press Enter, or press **Go** (Alt+G). It says "Getting
   Monday, March 14, 2011..." and then the date and the day in brief. The
   Date field then shows the day as `2011-03-14`.
3. Read the whole day in **Weather that day** (Alt+W), a read-only box, and each
   hour in **Hour by hour** (Alt+H), a list with the columns Time, Conditions,
   Temperature, Feels like, Precipitation and Wind.
4. Press **Close** or Escape when done.

The Date field is plain text, not a calendar, and it understands:

- `2011-03-14`, `14 March 2011`, `March 14, 2011`
- `3/14/2011`, in the order your system writes dates (month first or day first).
  Quill Weather says which order it read, and a date only one order allows, such
  as `14/3/2011`, is read that way.
- `yesterday`, `3 days ago`, `last week`, `last month`, `a year ago today`
- a year alone, such as `2011`, or a month and year, such as `March 2011` or
  `2011-03`, which lists every day in it, oldest first, under **Days in this
  span** (Alt+S; columns Date, Conditions, High, Low, Precipitation). Focus moves
  to that list and it says how many days it found. Press Enter on a day to open
  it. A span is cut to the days from 1940 to today.

If a date cannot be used, Quill Weather says why, in the status line and aloud,
and keeps what you typed: it is in the future ("... is in the future. Weather on
a Past Date shows days up to today; Weather Now has the forecast."), it is before
1940 ("... Open-Meteo's history starts on January 1, 1940."), or it was not
understood ("Quill Weather did not understand that date. Try 2011-03-14, March
14, 2011, 3 days ago, or a year such as 2011."). A date in the last 5 days
works, and Quill Weather says it uses Open-Meteo's recent data, because the
archive runs about 5 days behind. If the lookup itself fails (no internet,
Open-Meteo busy, or its daily budget used) the box and the status line say
"Could not get ..." with the reason, and a failed request is never reported as
"no data".

**Weather that day** reads the summary line, the high and low, what it felt
like, precipitation and snow, wind, sunrise, sunset and the length of daylight,
and then a **Compared with normal** line. For US places that compares the high
with the nearest weather station's 1991 to 2020 normal and gives that station's
records for the date. Elsewhere it compares with the average for the date over
the 10 years before. **Hour by hour** lists each hour: time, sky, temperature,
feels like, precipitation and wind.

Moving between days. Each move says the new date first, then the day in brief:

| To move | Press |
|---|---|
| A day back or on | Alt+Left or Alt+Right. Page Up or Page Down also work, except in the Weather that day box, the lists and the Place list, where they keep their usual meaning. |
| A week back or on | Alt+Shift+Left or Alt+Shift+Right, or Shift+Page Up or Shift+Page Down (with the same exceptions) |
| A month back or on | Ctrl+Page Up or Ctrl+Page Down |
| The same day last year or next year | Ctrl+Shift+Page Up or Ctrl+Shift+Page Down, or the Same Day Last Year and Same Day Next Year buttons |
| Back to the Date field | Ctrl+G |
| Save a date range | Ctrl+S |

Moving before you have gone to a date says "Go to a date first. Type one in the
Date field and press Enter." The buttons **Back a Day** (Alt+B), **Forward a
Day** (Alt+F), **Same Day Last Year** (Alt+L), **Same Day Next Year** (Alt+X)
and **Copy Day** stay dimmed until a day is showing. A move that would land in
the future or before 1940 says why and stays where it is.

**Place** chooses another saved place for the same date. **Recent dates**
(Alt+R) lists the last 10 dates you looked at, newest first, each with its place;
press Enter on one to open it again (if that place was removed, it says so and
shows the date for the place selected now). **Copy Day** (Alt+C) puts the day,
every hour and the data credits on the clipboard and says "Day copied."

The **Save Range...** button (access key V), or the key Ctrl+S, opens **Save Weather for a Date Range**:
**From** (Alt+F, starts at the first of the month showing) and **To** (Alt+T,
starts at the day showing) take the same dates as the Date field, **Format**
(Alt+O) is Spreadsheet (CSV), the default, or Plain text, and **Save...** (Alt+S)
asks where to put the file, suggesting a name like `weather Home 2011-03-01 to
2011-03-31.csv`. It says "Getting the days..." and then "Saved 31 days to
weather Home ....csv." Dates are put in order if reversed, a future end is
saved up to today and a start before 1940 starts on January 1, 1940, and it
says so. A range is at most 366 days. If some days could not be fetched it
says "Some days could not be fetched and are not in the file." The file is in
your units with the credits as the last line (CSV) or the end (text).

### Weather History

**Weather menu > Weather History...** (or **Ctrl+Shift+T**) looks up the weather
of the past for any saved place. It needs the internet (Safe Mode shows the Safe
Mode message instead of opening it). The window opens on the primary place with
**Place** (Alt+P) and **Kind of lookup** (Alt+K). With no saved places it says
"No saved places yet. Add one with Weather, Add Location." and Look Up is off.
Choose one of three kinds:

- **On this day, over the years** (the default): today's date in each of the
  last N years, N being **Years to look back** (Alt+Y), from 1 to 85, starting at
  20. Whatever you choose is remembered for next time.
- **Another date, over the years**: choose the **Month** (Alt+M) and **Day**
  (Alt+D, 1 to 31, both starting on today) and **Years to look back**. A date that
  does not exist ("February has no day 30.") is refused and focus goes to Day.
- **A date range**: type the **From** (Alt+F, starts at the first of this month)
  and **To** (Alt+T, starts today) dates as year-month-day, for example
  2024-06-01. Anything else says "The From date needs to be year-month-day, like
  2024-06-01." and focus goes to the field. A range is at most 366 days (a year);
  a longer one is cut to its first 366 days, and dates are clipped to 1940
  through today. The Summary then starts by saying so ("A range can be at most 366
  days, so only the first 366 days, 2020-01-01 to 2020-12-31, were looked up. Look
  up the rest as a second range.").

Only the fields the chosen kind uses are shown. Press **Look Up** (Alt+U, or
Enter). It says "Looking up weather history for Home.", and when the answer
lands "20 days found." followed by the first sentences of the summary. Only the
newest lookup fills the window.

The **Go to Date...** button (access key G), or the key Ctrl+G, opens Weather on a Past Date for the day
chosen in Day by day, or for today if none is chosen, and pressing Enter on a day
does the same.

The **Summary** says what the numbers mean, in plain words. For example:

> November 27 in Tucson. Today's forecast high of 77 degrees is 7 degrees above
> the 1991 to 2020 normal of 70 at Tucson International Airport, where the normal
> low is 44. Records at Tucson International Airport since 1946: warmest high 92
> in 2017, coldest low 26 in 1984. Rain or snow fell on this date in 3 of 19
> years.

**Where the figures come from.** In the United States the records, the
normals and each year's figures all come from the same nearby weather station,
through the NOAA Regional Climate Centers, so the warmest year in the list can
never be warmer than the record. Elsewhere, and for years before the station's
record began, each year's figures are ERA5 reanalysis from Open-Meteo: a
model's estimate for the area, which often runs a few degrees cooler than a
station's thermometer. The summary ends with a line for each source, for
example "Records and normals: Tucson International Airport (NOAA Regional
Climate Centers)." and "Each year's figures: ERA5 reanalysis for this location
(Open-Meteo)." When the summary holds both kinds, it adds "Figures in different
sections can differ because they come from different sources."

The **Summary** (Alt+S) is a read-only box that ends with the data sources.
**Day by day** (Alt+B) lists every day found, newest first, with its conditions,
high, low and precipitation. **Copy** (Alt+C) puts the summary, every day as a
sentence and the data credits on the clipboard and says "Weather history
copied." **Close** or Escape closes the window. If a lookup fails the window
says "Could not look that up." and the reason, and clears the old answer so it is
never read as the new one. Days that could not be fetched are counted in the
summary.

Where the data comes from:

- **The last 92 days** come from Open-Meteo's forecast service, so yesterday is
  there today.
- **Older dates, back to 1940**, come from Open-Meteo's historical weather
  service, which uses the Copernicus ERA5 reanalysis.
- **For US places**, the 1991 to 2020 normals and the records come from the
  nearest long-running weather station, through the NOAA Regional Climate
  Centers' ACIS service. Outside the US there are no station records, so the
  summary compares with the years it looked up and never calls them records.

Every day looked up is saved on your computer for that place, so a second look
costs no internet request. If a service cannot be reached, the summary says so
and gives the reason. It never treats a failed request as "no data". Alert Feed
Status lists these data services too, under **Data feeds**.

### Alerts from Canada and Norway

Alerts for a place in Canada come from **Environment Canada**, and alerts for a
place in Norway come from **MET Norway**. You do not turn them on. If you save a
place in one of those countries, its alerts join the same list as every other
alert: **Active Alerts**, Weather Guardian announcements, the tray notification,
**Alert Choices**, quiet hours, and **Alert Feed Status**. A place outside a
service's country is never asked, so nothing is said about it.

- **Your language.** Environment Canada writes every alert in English and in
  French, and Quill Weather reads you the one that matches your Windows language.
  MET Norway writes in Norwegian and English. Everything else works the same in
  either language: your Alert Choices still sort a French "avertissement de neige"
  as a winter weather warning.
- **How serious it is.** Environment Canada colours each alert yellow, orange or
  red. Quill Weather treats yellow as Moderate, orange as Severe and red as
  Extreme, and a higher stated impact can raise that but never lower it. MET Norway's
  own Moderate, Severe and Extreme levels are used as they are. Quill Weather never
  invents a score.
- **The words are theirs.** An alert's text is read exactly as the service wrote
  it. Quill Weather only adds where it came from.
- **Warning, watch or advisory.** Where the service does not say, Quill Weather
  follows what it asks you to do: monitor is an advisory, prepare is a watch, and
  act is a warning. A Severe or Extreme alert is never called less than a warning,
  so choosing "warnings only" cannot hide it.
- **Test alerts are never shown.** MET Norway publishes practice alerts. They are
  ignored.
- **If a service cannot be reached**, that is a failed check. It is never "no
  alerts", and Alert Feed Status and the spoken warning name the service. If
  MET Norway's feed works but one alert's full text cannot be fetched, the alert is
  still told from the feed's own headline.
- **Fair use.** MET Norway asks for no more than one alert check every ten minutes,
  so a place there is checked at most that often, and each alert's full text is
  fetched once and kept. Environment Canada's answers are kept for a minute. Every
  request says plainly that it comes from Quill.

### Alerts from Europe (MeteoAlarm)

For a place in Europe, Quill Weather shows the warnings of that country's
national weather service as **MeteoAlarm** publishes them (EUMETNET -
MeteoAlarm, www.meteoalarm.org). It needs no setup, no account and no payment,
and it covers the countries MeteoAlarm has warning areas for: Austria, Belgium,
Bosnia and Herzegovina, Bulgaria, Croatia, Cyprus, Czechia, Denmark, Finland,
France, Germany, Greece, Hungary, Iceland, Ireland, Italy, Latvia, Lithuania,
Malta, Moldova, Montenegro, the Netherlands, North Macedonia, Poland, Portugal,
Romania, Serbia, Slovakia, Slovenia and Spain. Norway has its own fuller service
(see above). Places in other European countries, such as Sweden, Switzerland and
the United Kingdom, are told that no alert service covers them yet. That is not
the same as no alerts.

Like every other alert, they appear in **Active Alerts**, in Weather Guardian
announcements and in **Alert Choices**, and **Alert Feed Status** names MeteoAlarm.

- **Whose words.** An alert's event name, headline, description and instructions
  are the national service's own, in your Windows language when it publishes it,
  otherwise in English. They are never changed. Quill Weather only adds a name
  that Alert Choices use to sort it.
- **What is added.** The alert's details end with who issued it (the national
  service, for example GeoSphere Austria), that it is shown through MeteoAlarm,
  the time it was issued in the issuer's own time zone, a link to
  www.meteoalarm.org, and this notice, word for word: "Time delays between this website and the www.meteoalarm.org website are possible. For the most up-to-date awareness information as published by the participating National Meteorological and Hydrological Services, please refer to www.meteoalarm.org."
- **How often it checks.** MeteoAlarm asks that warnings reach people within five
  minutes on average and never more than ten. Quill Weather cannot promise that
  the way a website can. While it is running and you watch a place in Europe, it
  checks every five minutes. While it is not running, it checks nothing, and a
  check that could not reach MeteoAlarm is reported as that. Do not rely on Quill
  Weather as real-time delivery. For the latest information, go to
  www.meteoalarm.org.
- **A one-time download.** MeteoAlarm warns by named areas, not by points. The
  first time a European place is checked, Quill Weather downloads MeteoAlarm's
  list of areas, about 30 megabytes, finds your place's area, and keeps a small
  copy for its country. Later places in the same country need no download. After
  that, each check is one request for your country's warnings, which can still be
  a few megabytes for Germany.

### More from the forecasters

**Weather menu > Forecast Sources** has seven commands. Each is also in the Command
Palette, and each says in a sentence what Weather Now may say in passing. Nothing
here opens in a new window except the two long forecaster texts.

Every one works the same way. It reports on your **primary** place (with no place
saved it says "No weather location yet. Opening Add Location." and opens Add
Location). It first says what it is fetching, for example "Getting the UV index
for Home.", does the fetch in the background so you can keep working, and then
says the answer. In Safe Mode it shows the Safe Mode message instead. The
sources are asked only about places they cover: for a place outside the United
States, Right Now at the Station, the two forecaster texts, the Severe Storm
Outlook and Tropical Storms answer with one sentence saying they cover the
United States (for example "The severe storm outlook covers the United States.")
instead of failing.

- **Right Now at the Station** (Ctrl+Alt+Shift+O): the latest reading from the
  nearest National Weather Service station, for example "Right now at Dulles: 41
  degrees, light rain, wind northwest 12 miles per hour." A station can leave a
  field empty, and that field is simply left out. A reading can be twenty minutes
  old, so when it is not fresh the sentence ends "As of 2:52 PM." If the first
  station has no temperature, the next nearest is tried. United States only.
- **Forecast Discussion** (Ctrl+Alt+Shift+D) and **Hazardous Weather Outlook**
  (Ctrl+Alt+Shift+Z): the forecasters' own text for your area, cleaned up to read
  aloud. The section marks are gone, and shorthand such as QPF, kt and "from the NW"
  is spelled out. They open in a read-only window with Copy. They are long, so they
  are never part of the default summary. United States only. A window titled
  "Area Forecast Discussion" or "Hazardous Weather Outlook" opens with the text
  in a read-only box, focused, and a **Copy** button (Alt+C) that says "... copied."
  Close or Escape closes it. If the text is short enough to have no paragraph
  breaks it is simply spoken instead.
- **UV Index Today** (Ctrl+Alt+Shift+V): for example "UV 8, very high, from 11 AM to
  3 PM." The hours are when the UV is 3 or more, when sun protection is advised.
  When clouds are expected, it also says how high it would be under a clear sky.
  Worldwide.
- **Warmer or Colder Than Usual** (Ctrl+Alt+Shift+E): compares today's forecast high
  with the usual high for the date, from the last fifteen years. The usual
  temperatures are worked out once for each place and then kept, so later visits
  use no request. Weather Now mentions it only when the difference is at least a
  few degrees. Worldwide.
- **Severe Storm Outlook** (Ctrl+Alt+Shift+S): the Storm Prediction Center's outlook
  for the next three days for your place, for example "Day 2: slight risk of severe
  storms, level 2 of 5." The levels are marginal (1), slight (2), enhanced (3),
  moderate (4) and high (5). **An outlook is not a warning.** It says severe weather
  could develop, not that it is happening. Weather Now mentions it only when some
  level of risk covers your place. United States only.
- **Tropical Storms** (Ctrl+Alt+Shift+G): the National Hurricane Center's active
  storms with their distance and direction from your place, for example "Hurricane
  Ian is 320 miles southwest of you, moving north at 10 miles per hour." Weather
  Now mentions a storm only when it is within about a thousand miles. Positions are
  for awareness only, not for navigation. United States only.

If a service cannot be reached, the command says so and why, and **Alert Feed
Status** lists it under Data feeds. A failure is never reported as "nothing to
report".

### Where the data comes from, and fair use

Alerts for the United States, the Storm Prediction Center outlook and the
National Hurricane Center storms are United States government data. Alerts for
Canada are from **Environment and Climate Change Canada**, under its Data Servers
End-use Licence: "Data Source: Environment and Climate Change Canada. Contains
information licenced under the Data Server End-use Licence of Environment and
Climate Change Canada." Alerts for Norway are from **MET Norway** (The Norwegian
Meteorological Institute), under Creative Commons 4.0 BY and the Norwegian Licence
for Open Government Data. Alerts for the rest of Europe are from the national
weather services, through **MeteoAlarm** (EUMETNET - MeteoAlarm), on terms
equivalent to Creative Commons 4.0 BY. Quill Weather changes how they are shown: they are in
your language and sorted by your Alert Choices. The same credits are in Help > About
Quill Weather.

Forecast, history, pollen and sea data is by **Open-Meteo.com**, under the CC BY
4.0 licence. Historical weather is the **Copernicus Climate Change Service ERA5**
reanalysis. US station records and normals are from the **NOAA Regional Climate
Centers (RCC-ACIS)**. None of these needs an account or a key. Open-Meteo is free
for non-commercial use up to about 10,000 requests a day, so Quill Weather keeps
well under that. It saves what it fetches for good, asks for one day per year rather than
whole decades, and counts every request to any Open-Meteo service (forecast,
air quality, marine, history). It makes at most **2,500 Open-Meteo calls a day**
on your computer (Weather Around Me counts as 17, a long date range as one per
two weeks). Past that it stops asking and says "Quill Weather has made as many
Open-Meteo requests today as it allows itself, to stay within the free service's
fair-use limit. Saved results still work; new ones resume tomorrow." If
Open-Meteo itself asks it to slow down, it waits 15 minutes (or what Open-Meteo
asks for, doubling up to 6 hours if it keeps asking) and says "Open-Meteo asked
Quill Weather to slow down. It will try again in about 12 minutes." Both are
reported as failed requests, never as "no data", and they show in Alert Feed
Status under Data feeds.
The same credits are in Help > About Quill Weather.

### Active Alerts

In Quill Weather, press the main window’s **Active alerts** button or choose
**Weather > Active Alerts** (**Ctrl+Shift+Alt+A**). The selected location’s
alerts open with the issuer’s full text ready to read. Use Previous and Next
when there is more than one; Escape returns to the invoking alert button.
With no current result, the app says it has not checked this location.
If the alert feed could not be checked or does not cover the place, the app
says so rather than saying there are no alerts.

In Quill Radio and QUILL this command opens Weather Center with focus on the
alerts list. It loads the primary place first; arrow through the list and read
each alert’s text in the box below. If automatic refresh is off, press
**Refresh** (Alt+R). With no saved place it focuses Add Location instead. In
Safe Mode it shows the Safe Mode message.

### Settings

**Weather menu > Settings...** (**Ctrl+,**, the key that opens settings in
every QuillVille app, or the **Settings...**
button in the Weather Center, Alt+S) opens **Weather Settings**. It works in Safe
Mode too. It is laid out like a web browser's settings: a **Categories** list
(Alt+C) on the left, and the settings of the chosen category beside it, as a
group named for the category, so moving into it says where you are. Focus
starts in the list; arrow to a category, then Tab into its settings.
**Ctrl+Tab** and **Ctrl+Shift+Tab** (or **Ctrl+Page Down** and **Ctrl+Page Up**)
move to the next or previous category from anywhere and put focus on its first
setting. The categories are:

1. **General** -- Temperature unit, Wind unit and, in the Quill Weather app,
   **When Quill Weather starts, show** (Alt+O), and **Ask before each Suggest My
   Location request** (on by default; no Alt key, as every letter here is taken,
   so Tab to it). See "Suggest My Location" under "Adding a location".
2. **Report and Forecast** -- Forecast periods to show, Show detailed forecast
   text, Hourly forecast, Extended daily outlook, Refresh every, Refresh
   automatically when the weather is opened, and Announce a short summary when
   the weather loads.
3. **Current Conditions** -- the details the report's current conditions
   include.
4. **Quick Weather** -- what the one-line Quick Weather summary includes. These
   are a separate choice from Current Conditions: Feels-like temperature can be
   on in the report and off in Quick Weather.
5. **Alerts** -- Alert severity to show, and Hide these alert events.
6. **Alert Sound** -- Play a sound when a new alert is announced, the sound
   file, and how many times it plays.

Each page scrolls on its own, and **Save** and **Cancel** stay at the bottom.
Save writes every page at once, says "Weather settings saved." and closes, and
the weather report redraws with the new choices. Cancel or Escape changes nothing. If the
settings file cannot be written it says "Weather settings were not saved: the
data folder could not be written. Your choices are still in this window." and
stays open. If a Weather settings file (or the alert watch's settings file)
exists but is not valid, Quill Weather keeps a copy beside it with ".damaged"
and a date in its name, starts from the defaults, and says so once after it
opens, instead of quietly overwriting it. Category by category, the controls are:

- **Temperature unit** (Alt+T): Fahrenheit (the default) or Celsius.
  **Wind unit** (Alt+W): mph, km/h, kts or m/s (miles per hour, kilometers per
  hour, knots, or meters per second). Until you choose a wind unit,
  it follows the country of the first place you save, the unit that country's own
  forecasters use: meters per second in Norway, Sweden, Finland, Denmark, Iceland,
  Estonia, Latvia, Lithuania, Russia, Ukraine, Belarus, China, Japan, South Korea
  and the Netherlands; miles per hour in the United States and the United Kingdom;
  kilometers per hour everywhere else. Quill Weather says which when it sets it.
  Once you choose a unit here, a new place never changes it, and settings saved by
  an earlier version count as your choice. Every wind speed, from every source, is
  said with its unit in words ("12 meters per second"). Temperature stays
  Fahrenheit until you change it.
- **Forecast periods to show** (Alt+F, 1 to 14, default 14) -- how many periods
  the Forecast list holds. **Extended daily outlook (days, 0 = off)** (Alt+E, 0
  to 16, default 10) -- 0 removes the outlook. **Hourly forecast (hours, 0 =
  off)** (Alt+U, 0 to 48, default 24) -- 0 removes the hourly list.
- **Alert severity to show** (Alt+S) -- **Show all alerts** (the default),
  **Minor and above**, **Moderate and above**, **Severe and above** or **Extreme
  only**. Alerts below it are left out of the Weather Now alerts list and summary,
  the Quick Weather count, and what the Weather Guardian speaks, sounds and puts
  in a tray notification. They stay in Alert Feed Status, which counts them as
  hidden.
- **Refresh every (minutes)** (Alt+R, 1 to 180, default 15) -- how often an
  open Weather Now fetches fresh weather by itself. The refresh is quiet and
  speaks only if the alerts change. The alert watch has its own cadence (see
  Weather monitoring).
- Three check boxes, all on by default: **Show detailed forecast text** (Alt+D),
  **Announce a short summary when the weather loads** (Alt+A) and **Refresh
  automatically when the weather is opened** (Alt+M). The first shows the box under the
  Forecast list with the full text of the highlighted period (clear it to hide
  that box; each period's one-line forecast stays). The second turns the spoken "Weather for Home. There are no active
  alerts..." line on or off, and the third turns the automatic load on opening
  off, leaving the lists empty until you press Refresh.
- **Current-conditions details to include (temperature and sky always show)**,
  a check box each, all on by default: Feels-like temperature, Humidity, Dew
  point, Wind and gusts, Cloud cover, Barometric pressure (Alt+B), Visibility,
  Chance of precipitation today, Sunrise and sunset, Moon phase, moonrise and
  moonset, Ultraviolet index, Air quality (Alt+Q), and Current local time
  at the location. Five more cover the next-hours lines and the rest: Rain or
  snow starting soon, The next four hours at a glance, Daylight today against
  yesterday, Pollen (Europe only), and Sea conditions (coastal places only).
  Only some of these have an access key, because there are not enough free
  letters in this window; the rest are reached with Tab or the arrow keys.
- **Quick Weather line includes**: Feels-like temperature (Alt+K, on), Wind
  (Alt+N, on), Humidity (off by default), Active alert count (on) and
  Data age (Alt+G, on). Data age ends the line with how old the reading is
  ("This reading is 12 minutes old."). The alert count follows Alert severity
  to show and Hide these alert events.
  Every check box in this window answers F1 with a sentence about what it does.
- **Play a sound when a new alert is announced** (Alt+Y, on by default), then
  the read-only **Alert sound** box (it reads "(default chime)" until you
  choose a file) with three buttons: **Choose...** (Alt+H) picks a `.wav` file
  from anywhere on your computer (it is not copied; if the file later moves or
  is deleted the default chime plays), **Play** (Alt+P) and **Use Default**
  (Alt+L). Then **Play the alert sound this many times** (Alt+I, 1 to 10,
  default 1). Play uses the sound and the count as they are in the window,
  before you save, and says "Playing the alert sound." Press Play again, or
  Escape, to stop it, repeats and all ("Alert sound stopped."); Escape then
  leaves the window open. If a real alert is sounding, Play says "An alert
  sound is playing. Try again when it ends." Closing Weather Settings stops it
  too. Alert Choices can give each severity its own sound, which overrides this
  one for that severity.
- **Hide these alert events (one per line, exact event name)** (Alt+V) -- a
  multi-line box, empty by default. Type each event name exactly as it appears
  in the alerts list, such as `Rip Current Statement`; case does not matter.
  Those events are left out of the Weather Now alerts list and summary, the
  Quick Weather count, and what the Weather Guardian speaks, sounds and puts in a
  tray notification. They stay in Alert Feed Status.

### The hourly forecast, the moon, and local time

Weather Now (and the Weather Center) show three more things:

- **Hourly forecast** -- an **Hourly forecast** list you arrow through (Alt+U in
  Weather Now), giving the temperature, sky, and chance of precipitation for each
  coming hour (from the NWS hourly product, so United States places only). Set
  its length, or turn it off, in Settings.
- **The moon** -- current conditions and every day of the outlook include the
  moon's phase, how full it is (percent illuminated), and that day's moonrise and
  moonset -- all computed on your own machine, no extra internet lookup. For
  example "The moon is a waxing crescent, 23 percent lit. It rises at 9:14 AM and
  sets at 8:40 PM." Turn it off with **Moon phase, moonrise and moonset** in
  Settings.
- **Two clocks and a check time** -- the report leads with a plain-spoken time
  summary: the current local day and time in the place you searched, the current
  local time **where you are**, and **when the reading was taken** ("checked just
  now", or the exact minute in your own time for an older reading). For example:
  "Right now it is Thursday, April 27, 9:51 AM in Tucson, Arizona, and 6:51 AM
  where you are. This reading was checked just now." When you and the place you
  searched are in the same time zone, it says so once instead of repeating the
  clock. Turn the local-time line off with **Current local time at the
  location** in Settings if you prefer. Quick Weather adds the same line.
  When a report is shown again later (after Settings, say) the line says the
  real time it was checked ("This reading was checked at 2:10 PM, your time.")
  rather than "just now".

### Weather monitoring (Weather Guardian)

**Weather menu > Start Weather Monitoring** (or **Ctrl+Alt+Shift+M**) watches your
saved locations' official watches, warnings, and advisories and **opens each new
one in the Weather Alert window the moment it is issued**, in front of whatever
you are doing, even from the tray -- and tells you when they all clear.

1. Choose **Weather > Start Weather Monitoring** or press **Ctrl+Alt+Shift+M**.
   The item then reads **Stop Weather Monitoring**. It says "Turning on weather
   monitoring for Home." (or "... for 3 places: Tucson, Boston, and Reno.").
2. After its first check, an alert in effect that no earlier session told you
   about (one issued while Quill Weather was closed) opens the Weather Alert
   window with the alert sound, like a new alert. Then, about a second and a half
   later -- or once you close the alert window -- it speaks one summary:
   "Weather monitoring on for Home. No active alerts right now. Checking every
   10 minutes, or every minute while an alert is active." With alerts it names
   them and when they end ("Active: Wind Advisory until 11 AM Wednesday.", or
   "Active at Tucson: ..." per place), how many your Alert Choices held back,
   and which places are not being watched and why. A place whose first check
   failed is never counted as clear: the summary says "Could not check Reno
   just now, so its alerts are unknown."
3. From then on it tells you only changes. Each new alert plays your alert sound
   (Settings, or the sound you gave that severity in Alert Choices) and opens the
   **Weather Alert** window (see "The Weather Alert window" above): its title,
   such as "Weather Alert: Heat Warning", and the alert's own text are what your
   screen reader says, and several alerts share the one window. When everything
   clears it says "Weather alerts for Home have cleared. No active alerts now."
   Only if the window cannot be shown is the alert spoken instead ("New weather
   alert for Home: Heat Warning for ..."), interrupting other speech at the
   Urgent tier or above, with a "Weather alert: <event>" notification in the tray.
4. If a place cannot be reached for a while you hear one notice that alerts may
   be missing, and one more when it recovers; see Alert Feed Status.
5. **Stop Weather Monitoring** says "Weather monitoring off for Home." and turns
   it off for good.

If you have no saved place it says "No weather location to monitor yet. Opening
Add Location." If every place is switched off it says "None of your places is
being watched. Open Alert Choices to switch one on." In Safe Mode it shows the
Safe Mode message. In the Quill Weather app the first place you save, even
while the app is running, starts the watch for you (when you have never changed
the watch yourself), and says so. Quill Weather does not load Quillins, so it
watches only the official services described in this guide. In the Quill Weather app, the Start/Stop Weather Monitoring
and Pause Alert Checks items appear only while the **Alert Monitoring** area is
on in Options > Customize Features (on by default).

- **Every saved location is watched at once**, with no setup: home, work, and
  family are all covered. Each alert names its place in the Weather Alert window
  ("Watched place: Tucson"). Starting the watch speaks a single combined summary across
  the places ("3 places: Tucson, Boston, and Reno. No active alerts right now."), and
  turning it off or reading the status line says either the one place's name or
  "for 3 places". Choosing a subset of your saved places is in **Alert Choices**.
- It keeps working while the app is **minimized to the tray**, and in the Quill
  Weather app it starts again automatically, silently, the next time you launch
  (choose **Stop Weather Monitoring** to turn it off for good). Quill Radio and
  QUILL, which offer "Open the Quill Weather App", do not resume the watch
  themselves; the Quill Weather app owns it.
- It normally checks every 10 minutes. While an alert is active it checks much
  more often (every minute) so you hear about changes quickly, then eases back
  when the weather clears. A place in Europe is checked at least every 5
  minutes (MeteoAlarm's own rule), and a place in Norway is asked for alerts no
  more than once every 10 minutes.
- **Weather menu > Pause Alert Checks** (**Ctrl+Alt+Shift+P**) snoozes it
  temporarily without turning it off: it says "Weather alert checks paused.
  Choose Resume Alert Checks to continue." The same item then reads **Resume Alert
  Checks**, and choosing it says "Resuming weather alert checks." and checks at
  once. The item is dimmed while monitoring is off.
- Changing which places are watched (Alert Choices, **Watch This Place**,
  Ctrl+Alt+Shift+U) restarts the watch at once so the change applies now.

### Test Alert

**Weather menu > Test Alert** shows you exactly what a real alert is like -- the
sound (using your sound settings) and the Weather Alert window -- clearly marked
as a **test**. It sends nothing over the internet and does not touch your real
monitoring.

Choose **Weather > Test Alert (preview sound, tray, and dialog)** or press
**Ctrl+Alt+Shift+T**. Your alert sound plays (unless you turned it off in
Settings) and the **Weather Alert** window opens in front, titled "Weather Alert:
Test Alert", with focus in its text: "Test Alert", the area "Your area (test)",
sample severity, urgency and certainty values, "This is a TEST of Quill Weather
alerts. No action is needed.", a description of what a real alert shows, and
"Instructions: This is only a test." Close it with **Close** or Escape. If no
window can be shown, the old preview runs instead: "Test weather alert. ..." is
spoken, a tray notification titled "[TEST] Weather alert" appears and a **Test
Weather Alert** message box opens. It works in Safe Mode, because it uses no
network. In Alert Choices, the **Test Alert** button runs the same test with the severity
of the sample alert chosen there, and plays the sound you set for that severity
(as it is in that window now, saved or not), so you can hear each one.

### Alert Feed Status

**Weather > Alert Feed Status...** (**Ctrl+Alt+8**) says a one-sentence
state of the alert feed and opens the **Alert Feed Status** report: a read-only
box you read with the arrow keys, with **Copy** (Alt+C) and **Close**. It lists,
for each watched place, whether alerts could be reached, the last successful
check, the last attempt, what went wrong in plain words and the last alerts
provided (marked last known when old); the places not watched and why; the alert
service for each place; and a **Data feeds** section for the Open-Meteo,
RCC-ACIS, National Weather Service and storm-center services you have used (Weather
History, Past Date, Around Me, pollen, sea and the Forecast Sources). It works in
Safe Mode, where it says that network requests are off. Its chord is Ctrl+Alt+8;
Ctrl+Alt+Shift+H belongs to File > Show and Hide Key.

### The Quill Weather app -- alerts even when everything else is closed

Quill Weather is a small companion app whose only job is to keep the alert watch
running on its own:

- It lives in the **system tray**; closing its window tucks it back to the tray
  and it keeps watching. Only **Exit** quits it.
- **Options > Start Quill Weather with Windows** (with **Start minimized to the
  tray**) makes it watch from the moment you sign in, without opening a window.
- **Options > Check for alerts in the background (even when Quill Weather is
  closed)** goes further: Windows itself wakes a quick check on your interval,
  looks for new warnings, and shows a toast if it finds one -- so you are covered
  even with no program running at all.

If you also use Quill Radio, its own **Station > Start Quill Radio with Windows**
launches Quill Radio when you sign in. That item is on Quill Radio's menu, not on
Quill Weather's.

### Your local NOAA Weather Radio

NOAA Weather Radio is the National Weather Service's own broadcast voice --
continuous forecasts, conditions, and warnings from real VHF (very high frequency) transmitters.
Quill Radio carries the authoritative directory of those transmitters and
their internet re-streams:

- **Weather menu > Find your Local NOAA Weather Radio Station**
  (**Ctrl+Alt+N**; Quill Radio and QUILL call it Listen, because they play it) -- finds the transmitter covering your primary Weather
  location: your county's transmitter first, or the nearest one whose coverage
  includes you. It says "Finding your local NOAA Weather Radio station for
  Home..." If you have not set a Weather location yet it says so and opens Add
  Location. If no station is found a message box says "Could not find a NOAA
  Weather Radio station near Home."
  - **In Quill Radio**, it then plays the station ("Playing ...") and asks
    "Add ... to Favorites?" (Yes or No) when it is not already a favorite. Once
    playing, it is a normal station -- favorite it, record it, schedule it.
  - **In the Quill Weather app**, which has no audio player, it shows a message
    box naming your nearest station ("Your nearest NOAA Weather Radio station
    is ... Playing it needs the radio engine, which this app does not include --
    open it in Quill Radio to listen.") and plays nothing.
- **Weather menu > Update NOAA Weather Radio Directory**
  (**Ctrl+Alt+Shift+N**) -- pull the newest directory on demand. It says
  "Updating the NOAA Weather Radio directory...", fetches in the background,
  and announces "NOAA Weather Radio directory updated: N stations, N states, as
  of <date>." On failure it says "Could not update the NOAA Weather Radio
  directory." with the reason and leaves your existing data untouched. The
  complete directory ships inside the app (1,035 transmitters in 55 states and
  territories), so browsing and the local lookup work even fully offline; an
  update simply layers fresher data on top, and the bundled copy always remains
  as the floor. Both commands are off in Safe Mode. In the Quill Weather app they
  appear only while the **NOAA Weather Radio** area is on in Options > Customize
  Features (on by default); the next launch applies a change, and both also
  leave the Command Palette when the area is off.
- **In Quill Radio, Browse Stations > Weather / NOAA** -- the same directory as
  a browsable state-by-state tree; see the Station menu chapter of the Quill
  Radio User Guide. Quill Weather itself has no Browse Stations window.

The audio stream is a companion to the text weather above, not a replacement
for a dedicated NOAA Weather Radio receiver with alert tones.

### What's coming later

This release shows weather as **text** (there are no radar pictures or maps;
Weather Around Me is the spoken stand-in), watches your saved places for alerts
in the background, lets you choose which places and which alerts the watch tells
you about (Alert Choices), and finds your local NOAA Weather Radio station
(playing it needs Quill Radio). None of the following exists yet: spoken weather
with its own voices and interruption rules per feed and per alert, and
continuously generated weather channels. They are plans, not features. See the
Product Requirements document (Help > Product Requirements) for the roadmap.


## Licences and notices

Quill Weather is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About Quill Weather, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and Quill Weather's own licence, LICENSE.txt,
are also in the folder where Quill Weather is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: Quill Weather works
the same without it. Once QuillVille is installed, the line and the button go
away.

## Getting help

Support is run by **Community Access**, and the address is
**support@community-access.org**. A person reads it, and replies come back by
email.

The quickest way there is **Help > Get Help from Support...** (Ctrl+Alt+F2),
which every app in the family answers with the same form: what kind of message
this is, a subject, what happened, and -- if you want an answer -- an email
address to reply to. What you expected and how to reproduce it are optional,
and worth more than anything else when you can give them.

Press Send and your **own mail program opens with the whole message already
written**, addressed to support, with Quill Weather's name and version and your Windows
version filled in at the bottom. Nothing is sent until you send it there, so you
can read it over, add anything, or change your mind.

If this machine has no mail program set up -- webmail only, say -- the app puts
the whole message on your clipboard and tells you the address, so nothing you
typed is lost. And writing to **support@community-access.org** yourself always
works just as well: there is no form you have to use. Say which app you were
using and what happened.
