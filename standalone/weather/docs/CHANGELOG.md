# Changelog

All notable changes to Quill Weather are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## [3.2.5]

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Build 2: one rule for which place you hear about.** Every command in the
  Weather and AI menus is about the place you are showing. Before, Tropical
  Storms, Recent Rain and Weather Brief were, while Next Few Hours, Weather
  Around Me, the other Forecast Sources, Watch This Place, Should I Go Out?
  and the past-weather windows used your primary place. Quick Weather still
  follows your primary place.
- **Build 2: every Weather and Places row is in the Command Palette.** Recent
  Rain, Flood Risk, Storms Nearby, Weather Brief, Check Coastal Water Levels,
  Check Aurora, NOAA Weather Radio and the Places commands were missing.
- **Build 2: turning off an area hides all of it.** With NOAA Weather Radio off
  in Customize Features, **NOAA Weather Radio...** goes too. With Alert
  Monitoring off, its rows leave the Command Palette as well.
- **Build 2: OK instead of Save.** Settings, Alert Choices and Customize Features
  end in **OK** and **Cancel**. OK keeps your choices, as Save did.
- **Build 2: closing a window no longer says "Exited".** Quill Weather said the
  name of each window as it opened and closed, on top of your screen reader. Now
  your screen reader alone says where you are.
- **Build 2: a smaller installer.** It no longer carries the Codex and GitHub
  Copilot engines, which Quill Weather never offered.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0).** Quill Weather moves up from wxPython
  4.3.2, the toolkit that draws its windows, menus and lists. Nothing you use
  has moved and your settings carry over.
- **Closing Quill Weather while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Tab reaches Rain Details and Copy Rain Details.** The two buttons appear
  while Recent Rain is showing, and Tab used to walk past both. Alt+D and Alt+C
  work as before.
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Install and restart now says what it is doing.** Quill Weather closes and a small
  window titled "Updating Quill Weather" follows the update in words and with a
  progress bar: waiting for Quill Weather to close, preparing, closing programs,
  installing the shared runtime or Quill Weather with its percentage, finishing.
  Each new step is spoken at most every thirty seconds. Cancel stops the
  update before anything is changed and is offered only while that is safe;
  when it goes, one sentence says why. Close, or Escape, closes only the
  window and never stops the update. When it is done, Weather opens again and
  says "Updated to 3.2.5."; a failed update goes back to the version you
  had, as before, and says so. The installer runs quietly unless
  Show Each Installer's Full Setup Window is on in QuillVille's Options menu. The
  version you already have starts this window, so you should meet it the first
  time you update from 3.2.5. Portable copies update without it.
- **A quiet first install from QuillVille.** There are no pages to answer. You
  get a desktop icon, and the user guide and release notes are left out; both
  are on quillforall.org. Running the installer yourself still shows every
  choice.

## [3.2.4]

- **Installs and updates are much faster.** Quill Weather now lays down about
  2,400 files instead of about 9,200 when you install it, and about 2,600
  instead of about 11,800 as a portable copy. Installing it, or unzipping a new
  portable copy, over an older one now also removes the files the older version
  left behind. Your places and settings are not touched.

- **Current conditions come from a station that suits your place.** Quill
  Weather used to take the first station on the National Weather Service's
  list, which is ordered from the forecast grid, not from your place, so on a
  mountain it could be a valley airport. It now looks at up to four nearby
  stations, weighs how far away each one is and how much higher or lower it
  sits than your place, and uses the best one with a reading from the last
  hour. Readings from two stations are never mixed. The weather report,
  Current conditions, the home brief and the quick weather line say which
  station measured, how far away it is and how high it is, for example
  "Observed at Asheville Regional Airport (KAVL), December 27 at 2:08 PM
  (National Weather Service). About 27.4 miles from the selected location.
  Station elevation 2,165 feet. About 4,232 feet lower than the selected
  location's estimated terrain elevation (Open-Meteo)." Distances and heights
  follow your units. An old reading says "This is an older observation, not a
  fresh reading.", and when no station has a usable reading you hear "Current
  conditions are temporarily unavailable: no usable station observation."
  instead of a model figure passed off as a measurement.

- **Precipitation is no longer called rain when it may be snow.** NOAA's
  estimate in Recent Rain, and a volunteer gauge's daily total, are the liquid
  equivalent: rain plus melted snow and ice. Recent Rain now says, for example,
  "Gauge-informed NOAA MRMS estimate: about 0.42 inches of liquid-equivalent
  precipitation in the 24 hours ending 7:00 AM Eastern time on December 27,
  2026." A dry day is "no measurable precipitation", and Rain Details adds
  "Precipitation type is not available from these estimates; snowfall depth is
  unknown."

- **Every Recent Rain line says which NOAA estimate it is (build 3).** A
  tester could no longer tell which figure was the gauge-informed one. Each
  line now starts with its estimate, "Gauge-informed NOAA MRMS estimate" or
  "Radar-only NOAA MRMS estimate", so one line heard on its own still says
  which it is. Rain Details labels the gauge-informed values the same way.
  The numbers have not changed.

- **Volunteer gauges give snowfall separately.** Each nearby CoCoRaHS gauge
  in Recent Rain gives its total and its new snowfall, for example
  "Total liquid-equivalent precipitation: 0.42 inches. New snowfall depth: 3.5
  inches. New snow water equivalent: 0.38 inches." An observer who measured no
  new snow gives "zero (observer reported no new snowfall)"; a gauge with no
  snow report says "not reported", which never means it did not snow. The list
  is now called "Nearby volunteer precipitation gauges (CoCoRaHS)", and each
  reading says its full date.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **Back Up Family Settings and Restore Family Settings in the File menu.**
  File > Back Up Family Settings... (Ctrl+Shift+F10) and File > Restore Family
  Settings... (Ctrl+Shift+F11), the same commands and keys as Quill Radio,
  QUILL Cast, QUILL Player and QUILL Scan, and the same file as QuillVille's
  Tools menu: one zip with the settings of every QUILL app on this computer,
  Quill Weather's places, alert choices, watched places and monitoring among
  them. Restore says which apps it changes, writes nothing until you choose
  Yes, and puts the settings back the next time a QUILL app starts with no
  other open. The user guide has a new section, Moving to a new computer.

## [3.2.3]

- **Next hour speaks in clock times.** The forecast comes in 15-minute
  periods that end on the quarter hour, and Next hour used to describe them as
  "the first partial forecast period" and "the final period", which was hard to
  follow. It now names the times, in the place's own time zone: "This forecast
  covers 10:15 AM to 11:15 AM, in four 15-minute periods. The 15 minutes under
  way now, until 10:15 AM, are not counted in the total." When precipitation is
  first forecast, and when the last wet period ends, you hear the clock time
  and the minutes from now, for example "between 10:30 AM and 10:45 AM (23 to
  38 minutes from now)". The amounts and the total are worked out as before.

- **Volunteer gauges name their source.** The nearby rain gauge list in Recent
  Rain now ends with "Source: CoCoRaHS, the Community Collaborative Rain, Hail
  and Snow Network (volunteer observers).", the same way the NOAA estimate
  above it names its source.

## [3.2.2]

- **Recent Rain works again, and "no rain" is no longer "unavailable".** In
  3.2.1, Recent Rain said its data was unavailable for every place, even when
  NOAA had answered. It now gives one of three answers: how much rain fell; "No
  rain in the 24 hours ending" a time you hear; or "unavailable", only when NOAA
  could not be reached or has no estimate for your spot, with the reason.
  Choosing a 7 a.m. window in Rain Details works too.

- **Radar rain amounts are right.** The radar-only figures in Recent Rain were
  read in the wrong unit, so a wet day in Seattle could show 6.80 inches when
  about a quarter of an inch fell. They now match NOAA's gauge-informed estimate
  and nearby gauges. A dry gauge now says "No rain".

- **Every source is named.** The last line of the weather report and of Current
  conditions used to name only the National Weather Service, even when lines
  above it came from Open-Meteo or the NOAA Storm Prediction Center. It now
  lists every source whose figures are shown, once each, and reads as plain
  sentences rather than fields joined by dashes.

## [3.2.1]

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and Quill Weather never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **Nearby volunteer rain gauges.** For a place in the United States, Recent
  Rain also lists up to three CoCoRaHS volunteer gauges within about 25 miles,
  with what each one measured and when, labelled separately from NOAA's
  estimate. Quill Weather asks CoCoRaHS only for your state's daily reports;
  your coordinates stay on your computer. Safe Mode turns it off.

- **Recent Rain is clearer and better labeled.** The summary now leads with the place,
  amount, 24-hour window and local ending time. When available, Quill Weather
  prefers NOAA MRMS gauge-informed Pass 2 estimates and labels radar-only
  fallbacks, time mismatches, missing values and unavailable historical data.
  Rain Details includes coordinates, source, product, raster or item ID, valid
  times and raw units, plus keyboard-accessible Copy Rain Details and 7 a.m.
  local-window selection.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while Quill Weather is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart Quill Weather. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and Quill Weather cannot reach it, Notifications says so once, and Quill Weather still never starts a second voice over your screen reader.

## [3.2.0]

Build 2 fixes an "Out of window IDs" error that could appear when closing
Quill Weather after a long session. After **Install and restart now**, Quill
Weather now opens again reliably when the update also brings a newer QuillVille
Runtime. Build 1 is the first release of 3.2.0, and the list below is
everything new in it.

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

### Tray menu

- You can open the Weather tray menu and check **Watched Places** many
  times. Closing the menu now releases its temporary commands. Earlier
  builds could run out of window IDs during a long session. This change
  leaves the places you watch and their alerts alone.

### Help

- **F1 starts with the control you are on**, then says what the window is
  for, the same in every QUILL app. Check boxes and page tabs have help of
  their own too, in every Weather window.
- **F1 on the page tabs in Alert Choices** explains the four pages (Which
  alerts, Places, How you are told and Quiet hours), says Ctrl+Tab and
  Ctrl+Shift+Tab move between them, and says Save keeps the choices from every
  page.

## [3.1.1] - 2026-12-14

Two fixes for Settings, found the day 3.1.0 came out, and two menu letters that were taken twice.

### Settings

- **Ctrl+Comma opens Settings again.** Ctrl+Comma opens the settings in every QUILL app, and Quill Weather meant it to as well, but in 3.1.0 the key did nothing: the menu row left the shortcut off, so the key was never connected. Weather > Settings... now shows Ctrl+, and the key opens it.
- **Each setting says its own name.** In 3.1.0 several boxes in Settings were read with the name of the box before them, so a screen reader said "Report style" on Forecast periods to show, and the boxes for hourly hours, daily outlook days, refresh minutes and alert sound repeats were misnamed the same way. Each box now reads its own label. In Alert choices, the alert category and alert type lists no longer read both labels at once.

### Menus

- **The Weather menu opens with Alt+A.** In 3.1.0 the Weather menu and the Window menu both answered to W, so Alt+W moved between the two instead of opening either. Window keeps W, as it has in Windows programs generally, and Weather is now Alt+A.
- **Find your Local NOAA Weather Radio Station is L in the Weather menu.** It shared R with Weather Around Me, so pressing R stopped on one of them instead of choosing. Weather Around Me keeps R.

## [3.1.0] - 2026-12-14

### Easier to reach

- **Show weather** (Alt+S) switches between Current conditions, Forecast periods, Hourly forecast, Daily outlook, Next hour and the local reports without moving keyboard focus. Tab reaches it, between Location and the weather report; the Tab order is Location, Show weather, Active alerts (when shown), Weather report.
- **Active alerts** is a button of its own that opens the official alert text, with Previous and Next when several apply. Tab past the button to go straight to the forecast; Escape returns to the control that opened the alert.
- **Enter adds a place.** In Add Location, type a ZIP code or city and press Enter: one match is added at once, and with several, Enter on the chosen one adds it. To give the place a Friendly name (Alt+N), type it before that Enter.

### Reports

- **Weather Brief** (Ctrl+Shift+B, or Weather > Weather Brief) puts active alerts, current conditions and next-hour precipitation in one readable window.
- **Next hour** estimates when rain or snow may start in the coming hour, how heavy it may get and how much may fall, from Open-Meteo's forecast. When that forecast is unavailable, Quill Weather says so rather than calling the hour dry.
- **Active Alerts** can explain what changed in a linked National Weather Service update, while keeping the complete warning available. It can also show an official approximate time when a current severe thunderstorm or tornado warning explicitly names the selected place and gives a time. Quill Weather doesn't estimate its own arrival times.
- **Weather > NOAA Weather Radio** lists county transmitters with call sign and frequency, and **Listen on GWES** opens a matching stream listed by GWES in your browser.

### Local reports

- **Recent Rain** uses NOAA radar estimates for the past hour and day. These are estimates of what already fell, separate from the forecast.
- **Flood Risk** separates official flooding alerts from the Weather Prediction Center's excessive rainfall outlook. A risk area describes a regional outlook, not the expected water level at an address.
- **Storms Nearby**, marked experimental in its own report, checks fresh NOAA reports when you ask and says roughly where storm cells are, or that a storm area overlaps your place, in the lower 48 states. It adds a cell's recent observed movement only when three recent NOAA observations agree; uncertain movement is left out. It does not predict the storm's path or give speed or arrival times, and it is not a warning or an all-clear.
- **Tropical Systems**, **Coastal Water Levels**, and **Aurora** appear in Show weather only when there is relevant information for the selected place. Weather > Forecast Sources > Tropical Storms, Weather > Check Coastal Water Levels and Weather > Check Aurora check them on request. Conditions and coverage vary by source.

### Connections

- **Weather services that wouldn't connect now do.** A service whose address is written with capital letters now connects, and when a service's first address drops the connection, Quill Weather tries its next one, the way a web browser does.

### Not in this release

- **Lightning Nearby** stays experimental and is off, because reading the satellite files still needs testing in the Windows build. Quill Weather does not estimate when a storm might reach you. Neither would ever be an all-clear or replace official warnings.

## [3.0.3] - 2026-12-10

### Suggest My Location

- **Be offered your town instead of typing it.** In Add Weather Location, the new
  **Suggest My Location** button (Alt+M) asks a keyless location service,
  ipapi.co (or ipwho.is if the first does not answer), where your internet
  connection appears to be, and offers that town at the top of the results,
  marked "approximate". Add it like any place, or ignore it: nothing is saved
  unless you choose Add Selected, and nothing is looked up unless you press the
  button.
- **It asks first, and keeps nothing.** The first time, a question says what is
  sent (your internet address, which any website sees, and nothing else), with
  Don't Look Up as the default and a "Don't ask me again" box; **Ask before each
  Suggest My Location request** in Settings, General turns the question back on.
  The internet address is never read or stored, and a place already saved
  nearby is named rather than offered twice. Safe Mode sends nothing.
- **The first-run line mentions it**, in the window and in Weather Now.

## [3.0.2] - 2026-12-10

### Your own AI key keeps working when a model is retired

- **A Google Gemini key works again for new accounts.** Google stopped offering
  Gemini 2.5 Flash, the model Weather asked for by default, to new keys, so a
  good key was answered with "404 ... no longer available" (issue #4156). The
  default is now Gemini 3.5 Flash, and when a provider retires a model, Weather
  asks your account which models it offers and uses the closest one, the same
  kind as before. That choice is remembered for every QuillVille app on this
  computer, so it happens once.
- **OpenRouter says what to change.** An OpenRouter account set to send requests
  only through provider keys added to OpenRouter itself ("BYOK") now hears one
  sentence saying where to turn that off, instead of OpenRouter's message cut
  off mid-sentence, and setup no longer calls such a key ready.

### Choose Your AI lists only what Weather can use

- **Choose Your AI** no longer lists GitHub Copilot or Codex. They are for
  writing and code, and Weather reads forecasts, so the two rows were heard on
  every visit and could never be used here. The list is now QUILL's free AI,
  your ChatGPT plan, your own key and Auto; Auto never picks the two, and AI
  Usage has no line for them.
- **Ask is unavailable while no AI can receive anything:** in Safe Mode, with AI
  turned off, or when the plan or key you chose was signed out or removed.
  Which AI Am I Using, Choose Your AI and Accounts and Usage stay available.

## [3.0.1] - 2026-12-07

### Braille with JAWS: the report boxes are plain text boxes

- A braille user with JAWS found every Weather report blank on the display: a
  cursor on an empty line while speech read the text. Every read-only report
  box in Quill Weather (the home report, the Weather Center details, Weather
  History, Weather on a Past Date, Weather Around Me, Alert Feed Status, the
  Weather Alert window and the Report Fields and Alert Choices boxes) is now a
  plain text box, which JAWS shows in braille line by line. NVDA reads both
  kinds, so nothing changes for NVDA. Long reports still fit in full.

### Every part of the report names its source

- The current conditions say where and when they were measured, for example
  "Observed at Asheville Regional Airport, 2:54 PM (National Weather Service).",
  and which details came from Open-Meteo instead. The forecast, the hourly
  forecast and the daily outlook each name who made them.
- When the report holds figures from more than one source, one line says:
  "Figures in different sections can differ because they come from different
  sources."
- The next few hours no longer say "66 now" under an observed 60. The figure
  is labelled a forecast ("Forecast through 5 PM: 66 this hour, rising to
  70."), and it is left out when a reading less than an hour old is shown
  above it.

### Weather History agrees with the record

- In the United States, "the same date over the years" now comes from the
  same weather station as the record and the normals, so the warmest year in
  the list can no longer be cooler or warmer than the record in a way that
  contradicts it. Elsewhere, and before a station's record began, the years are
  ERA5 reanalysis, and the summary says which source each figure came from.

### Alerts on battery, a forecast that does not blank, failures said

- The background alert check now runs on battery. It was registered with
  Task Scheduler's defaults, which skip a task on battery and stop it when the
  charger is pulled, so a laptop on battery heard no alerts. It is now
  registered to run on battery, keep running on battery, and catch up a missed
  check; a check set up by an earlier version is updated the next time Quill
  Weather starts.
- One empty field in a National Weather Service reply no longer blanks the
  whole forecast. The period with no temperature says "temperature unknown"
  and the rest of the forecast is read as before.
- Turning alert monitoring off and on (or changing which places are watched)
  no longer leaves the old timer behind, and a check still under way from
  before the change is no longer counted in the new one.
- Quick Weather, Listen to NOAA Weather Radio and Update NOAA Weather Radio
  Directory always answer: after "Getting..." you hear the result or why it
  could not be had, never silence.
- Weather data is fetched over HTTPS only, every step of the way: a server
  redirecting to plain HTTP is refused.

### A compact report for braille displays

- **View > Compact Report** (Ctrl+Shift+K), also **Report style** in Settings,
  writes each section as a heading line and then one figure to a line, such
  as "Temperature: 60 degrees Fahrenheit", for a 40-cell braille display.
  Sentences remain the default.

### AI Usage billing help

- The AI Usage window now explains that **Open Billing** opens the selected AI
  provider's billing page where that provider offers one.

## [3.0.0] - 2026-12-02

**Quill Weather 3.0.0 is the first public release**, published on 2 December 2026 as build 2 and then build 3; build 3 was its last build, and 3.0.1 replaces it. Earlier numbers (2.2.0, 2.2.1 and 2.3.0) and the November previews were test copies, never public releases. If you ran one, the release notes explain how to move to 3.0.0 by hand. This section is the complete record of the app, grouped by what you do with it; fixes found during testing are collected under Fixes, and the two builds follow under their own headings.

### The first things you notice

- The home window now opens on the selected place's readable forecast, with a Location chooser and Places menu. Settings are named groups, Ctrl+Comma opens them, and startup can show the report, Weather Center or tray. Quick Weather returns a spoken result or plain-language failure, including from the tray; App Sounds On is clearly a switch; Exit no longer adds redundant speech.
- The Weather Alert window opens for a new alert or one issued while Weather was closed that has never been told. It holds the issuer's full text, keeps focus and caret where the reader is, groups simultaneous alerts with Previous and Next, and offers Copy and Close. A previously told active alert is named in the delayed start summary instead. Filters, quiet hours, snoozes and Safe Mode still govern delivery; Test Alert uses the same window.
- Shared Ask, help, tutorial, About and update reading fields are generously sized, word-wrapped and given spoken names. First-run Ask opens Choose Your AI and saves the recommended model, avoiding the extra sign-in and missing-model error.
- A second launch returns to the running copy, and a single click on the tray icon restores the window with focus. Bare ZIP searches prefer real US postcodes and identify the country. There is no menu for opening the other QuillVille apps, and no keys or tray links for them; hand-offs such as sending a NOAA Weather Radio station to Quill Radio remain.

### The window is the weather

- **The main window shows the weather.** It opens on a **Weather report** for your primary place: active alerts first, then current conditions and the forecasts, as text you read line by line, with a title and a blank line before each part and one forecast period to a paragraph. A **Location** box (Alt+L) above it switches between your saved places at once, and so do **Ctrl+Page Down** / **Ctrl+Page Up** and **Alt+1** to **Alt+9** from anywhere. When the weather arrives it says one short sentence ("Tucson: 96 degrees Fahrenheit, clear. No alerts."), never the whole report. Looking at a place does not change your primary place; **Places > Make This the Primary Place** (Ctrl+Alt+Shift+Home) does. Every command is on the menu bar, with the place commands in a **Places** menu (Refresh is F5).
- **Weather Now** (Ctrl+Shift+W) and **Active Alerts** (Ctrl+Shift+Alt+A) put focus in the report (Active Alerts on its alerts line). The Weather Center, with its lists and detail boxes, is **Places > Open in Weather Center...** (Ctrl+Shift+C).
- **Weather Settings is in categories**, like a browser's settings: General, Report and Forecast, Current Conditions, Quick Weather, Alerts and Alert Sound, each a named group, with Ctrl+Tab between them. The report's details and the Quick Weather line are separate pages, so a check box such as Feels-like temperature always says which one it belongs to.
- **Choose what Quill Weather shows when it starts**, in Settings > General: the weather report, the Weather Center, or nothing (it stays in the tray).
- Read-only text boxes (the report, the Weather Center's detail boxes, Weather Around Me, Alert Feed Status, Weather History, Weather on a Past Date, Report Fields) are sized to show about 80 characters by many lines, measured from the font, and their windows open at three quarters of the screen.

### Alerts you can trust

#### Alert Feed Status, and "no alerts" is never confused with "could not reach the service"

- A failed check is never treated as "no alerts". It does not clear the alerts you already had and never says all clear. If checks keep failing for about ten minutes (sooner while an alert is active), Quill Weather says once, "Quill Weather cannot reach the National Weather Service. Alerts may be missing. The last successful check was at 3:12 PM, and it found no alerts." It repeats only after about half an hour of still failing, and says once when it recovers. The background check shows the same as a notification, and the tray tooltip shows the state. When monitoring starts, a place that could not be checked is named as unchecked rather than counted as clear.
- **Weather menu > Alert Feed Status** (Ctrl+Alt+8) is a report, with Copy, of how the alert feed is doing for each place you watch: the state, the last successful check, the last attempt, what went wrong in plain words, and the last alerts the service provided, marked last known when they are old. It also lists the data feeds behind history, the next few hours, pollen and sea conditions. In Safe Mode it says network checks are off, not that the service is unreachable.

#### Alert Choices: which places and which alerts

- **Weather menu > Alert Choices** (Ctrl+Alt+Shift+C) lets you switch saved places on or off without deleting them, and choose which alerts you hear about: Everything, Essentials (tornado, severe thunderstorm and flash flood warnings, and anything Extreme), Safety (all warnings and Extreme or Severe watches), or your own by category, kind and severity.
- Each choice can speak and interrupt, speak quietly, play a sound only, or show in the list only, with its own sound for each severity. Quiet hours let only Extreme alerts break through.
- If you never open it, nothing changes. Extreme alerts are always told unless you turn that off after a plain warning, and an alert your choices keep quiet is never lost: it stays in the alert list and in Alert Feed Status, which counts how many were hidden. Every save says one sentence about what you chose.
- Its access keys are all different, so every control can be reached with Alt and a letter.
- **Test Alert** in Alert Choices plays the sound set for the sample's severity, using the sounds as set in that window, saved or not, so you can hear each one before it matters.
- **Alert severity to show** and **Hide these alert events** in Weather Settings apply everywhere: the alert list, spoken alerts, sounds, toasts and Quick Weather's count. Alert Feed Status counts what was held back. (Alert Choices never removes an alert from the alert list; these two Settings choices do.)

#### Snooze, schedule and group your places

- A place can be snoozed for 1, 4 or 12 hours or until tomorrow morning, watched until a date and time (a trip), given a schedule such as weekdays 8 to 6, and put in groups such as Family or Travel to watch or stop watching together. A snoozed place is still checked, and Extreme alerts still break through.
- **Weather > Watch This Place** (Ctrl+Alt+Shift+U) and a **Watched Places** submenu in the tray switch places quickly. The start-watching summary and Alert Feed Status say which places are not watched and why.

#### Weather Guardian watches every place you have saved

- Monitoring covers every location in your list, with no extra setup. Each place is checked on the same schedule, and each new alert is spoken with its place named ("A Tornado Warning is in effect for Tucson, Arizona"), plays the alert sound and drops its own tray notification. When monitoring starts, one summary covers all of them ("3 places: Tucson, Boston, and Reno. No active alerts right now."), and says how often it checks ("every minute", "every 2 minutes"). It never says "all clear": an alert app does not claim certainty it does not have.
- Quill Weather does not host Quillins and has no Quillins menu: every alert comes from the official alert services.
- It interrupts speech for the most serious events (tornado, flash flood), tells you when alerts have cleared, keeps watching while minimized to the tray, resumes on launch, checks as often as once a minute while a warning is live and eases off when the sky clears.
- **Start Weather Monitoring** (Ctrl+Alt+Shift+M) and **Pause Alert Checks** (Ctrl+Alt+Shift+P) are on the Weather menu.
- **Test Alert** (Ctrl+Alt+Shift+T) rehearses the whole experience (words, sound, tray notification and alert window), clearly marked as a test, and sends nothing over the internet.
- The alert sound is configurable in Weather Settings: silence it, choose your own `.wav` (with Play and Use Default), and set how many times it repeats (1 to 10). Play, pressed again or with Escape, stops the sound, repeats and all, and closing Settings stops it too; stopping a preview never cuts off a real alert.

#### Alerts for Canada and Norway

- Places in **Canada** get Environment Canada's alerts (in English or French) and places in **Norway** get MET Norway's (in Norwegian or English), with nothing to set up. They join the same Active Alerts list, announcements, Alert Choices, quiet hours and Alert Feed Status as US alerts.
- A service is asked only about places it covers. A service that cannot be reached is said to be unreachable, never counted as "no alerts", and a place no service covers is told so instead of showing all clear. Credits for Environment Canada, MET Norway and Open-Meteo are in Help > About.

#### Alerts for Europe through MeteoAlarm

- Places in most of Europe get their national weather service's warnings through MeteoAlarm, with no setup, account or payment. Each alert's details name its national service and the time it was issued, link to www.meteoalarm.org, and carry MeteoAlarm's notice that delays are possible; the warning's own words are never changed.
- While a European place is watched and Quill Weather is running, it checks every five minutes. It does not claim real-time delivery. The first European place downloads MeteoAlarm's area list (about 30 megabytes) once.

#### Watch a whole US forecast zone or county

- In **Add Location**, type a National Weather Service zone or county code such as `MDZ013` (a forecast zone) or `MDC031` (a county) and press Search. The place is saved with that code, and from then on its alerts are the ones issued for the whole zone or county, so an alert for a boundary neighbour is not missed. The forecast, hourly forecast and observations use the middle of the area. Weather Guardian and the background check use the code too. A code the Weather Service does not know is said plainly, and nothing is saved.

### Weather reports

#### The Weather Center and Quick Weather

- **Weather Now** (Ctrl+Shift+W) opens the Weather Center: active alerts with their full official instructions, a warm current-conditions paragraph, an hour-by-hour forecast, the National Weather Service period forecast, and an extended daily outlook of up to 16 days, all arrow-navigable, copyable text written for speech. It includes moon phase, illumination, moonrise and moonset (computed locally), and a two-clock time summary that gives the local time there and here and says when the reading was checked.
- **Quick Weather** (Ctrl+Shift+Q) speaks a one-line summary of your primary place without opening a window, ending with how old the reading is when Data age is checked in Settings (it is, by default). Its alert count and most urgent alert follow the same Settings choices as Weather Now. **Active Alerts** (Ctrl+Shift+Alt+A) opens the Weather Center with focus on the alerts list.
- A saved place is called by the friendly name you gave it, such as Home or Summer Home, in Weather Now, Quick Weather, the local-time sentence and alert monitoring. If the name is empty, the place name from the search is used.
- The Weather Center keeps your place when it refreshes: each list keeps the alert, period, hour or day you were on, and its details. An alert you were on that expired is named once at the end of the summary, and you land on its neighbour. A slow answer for a place you chose before is ignored, and redrawing after Settings says the summary again only when it changed.
- When Refresh cannot reach the service, the status line says why, that the window still shows the earlier reading (and for which place, if it is not the one chosen), when it was checked, and that Refresh (Alt+R) tries again. The "Right now it is" line says when the reading was checked.
- **Refresh every (minutes)** in Weather Settings makes an open Weather Now refresh on that interval, quietly: it says nothing while it loads and speaks only if the alerts change. **Show detailed forecast text**, when cleared, hides the detail box under the Forecast list.
- Its Close button closes the window, and Weather Center's Remove Location asks first (see Everyday use).

#### Wind in your country's own unit

- A new Quill Weather shows wind in meters per second where that is what the national forecasters use (Norway, Sweden, Finland, Denmark, Iceland, the Baltic states, Russia, Ukraine, Belarus, China, Japan, South Korea and the Netherlands), in miles per hour in the United States and United Kingdom, and in kilometers per hour elsewhere. It follows the country of the first place you save, only until you choose a wind unit in Settings; after that it never changes. The "next few hours" line and the extra report fields use your wind unit too, instead of following the temperature scale. The list of countries follows Kelly Ford's WeatherFast (MIT).

#### The next four hours, rain or snow soon, and the daylight change

- **Weather menu > Next Few Hours** (Ctrl+Shift+U) speaks the next four hours at a glance (the temperature trend, any change in the sky, the highest chance of precipitation and notable wind) and how much more or less daylight there is than yesterday.
- It and Weather Now begin with whether rain or snow is starting in the next 2 hours, from Open-Meteo's 15-minute forecast: "Light rain starting in about 30 minutes", "Moderate rain now, stopping in about 45 minutes", or "No rain or snow expected in the next 2 hours". Outside North America and central Europe, where Open-Meteo estimates the 15-minute steps from hourly data, it says so.
- Weather Now ends with the same glance and daylight lines. Each of the three can be turned off in Settings. All come from one Open-Meteo request inside the same daily budget, and a request that fails is said as such.

#### Report Fields

- **Weather menu > Report Fields** (Ctrl+Shift+E) adds any of 21 extra Open-Meteo details to the end of the current conditions in Weather Now, in the order you choose: wind gusts, snow on the ground, the freezing level, visibility, dew point, wet-bulb temperature, pressure, thunderstorm energy (CAPE), the UV index this hour, sunlight strength, sunshine, low and high cloud, ground temperature, soil moisture, evapotranspiration, vapour pressure deficit, and day or night. Each is said in your units, and they ride the same single request as the next-hours lines.

#### Pollen and sea conditions

- Weather Now adds pollen for places in Europe ("Pollen: birch high, grass low.", from Copernicus CAMS through Open-Meteo, which covers only Europe, so nothing is asked or shown elsewhere) and sea conditions for coastal places ("Sea: waves 10 feet from the west every 14 seconds, swell 10 feet, sea temperature 67 degrees."). An inland place is asked once and then left alone. Each can be turned off in Settings, and a service that cannot be reached is said as such.

#### Weather Around Me, a spoken stand-in for radar

- **Weather menu > Weather Around Me** (Ctrl+Shift+R) checks the current weather at the eight compass points about 25 and 50 miles from your primary place, all in one request, and reads it as lines like "Rain 25 miles west, moving toward you." or "Snow 50 miles east, moving away.", using the wind at each place to judge which way it is heading. The report says once that this is a rough guide, and Copy puts it on the clipboard with the data credit.

#### Forecast Sources

- **Weather menu > Forecast Sources** has seven commands, each also in the Command Palette: Right Now at the Station (Ctrl+Alt+Shift+O), Forecast Discussion (Ctrl+Alt+Shift+D), Hazardous Weather Outlook (Ctrl+Alt+Shift+Z), UV Index Today (Ctrl+Alt+Shift+V), Warmer or Colder Than Usual (Ctrl+Alt+Shift+E), Severe Storm Outlook (Ctrl+Alt+Shift+S) and Tropical Storms (Ctrl+Alt+Shift+G).
- Weather Now adds a line for UV, for a day that is warmer or colder than usual, for a severe storm outlook and for a nearby tropical storm, and only when there is something to say. A severe storm outlook is an outlook, never called a warning.

#### Your local NOAA Weather Radio

- **Find your Local NOAA Weather Radio Station** (Ctrl+Alt+N) finds the transmitter covering your saved place, names it and says where to hear it: Quill Weather has no radio engine, so playing it is Quill Radio's job (Quill Radio and QUILL say Listen). The directory of 1,035 transmitters ships inside the app for offline lookup, and **Update NOAA Weather Radio Directory** (Ctrl+Alt+Shift+N) refreshes it.

### History

#### Weather on a Past Date

- **Weather menu > Weather on a Past Date** (Ctrl+Alt+D) shows any day since 1940 for any saved place, read like the current report and then hour by hour, with how it compared with normal.
- Type the date in plain words: 2011-03-14, March 14, 2011, 3/14/2011 (in your system's order, and it says which order it read), yesterday, 3 days ago, or a year or a month to list every day in it.
- Alt+Left and Alt+Right move a day, with Shift a week, Ctrl+Page Up and Ctrl+Page Down a month, and Ctrl+Shift+Page Up and Ctrl+Shift+Page Down a year; each move says the new date first. It keeps your last 10 dates, copies a day as text, and saves a date range as CSV or text.

#### Weather History

- **Weather menu > Weather History** (Ctrl+Shift+T) looks at today's date or any date over up to 85 years, or a date range, and says in plain words how it compares with normal and what the records are: US station records and 1991 to 2020 normals from NOAA's Regional Climate Centers (RCC-ACIS), and Copernicus ERA5 history through Open-Meteo.
- Every day looked up is kept on your computer. Quill Weather stays well inside Open-Meteo's free limits and waits when asked to slow down. A service that cannot be reached is said as such, never as "no data". A range longer than 366 days, or reaching before 1940 or past today, begins by saying what was left out.

### Everyday use

#### Getting started and Weather Settings

- Before you have a place, the main window shows a **Getting started** line: "No weather location yet. Add Location (Ctrl+Alt+Shift+L) finds a place anywhere in the world by ZIP code, city or address, over the internet." The window opens with focus on it, and the line goes as soon as you have a place. An empty Weather Center shows the same with its own button's key, Alt+A, and opens on Add Location.
- Weather Settings holds its controls in a scrolling area with Save and Cancel always in view, so they stay reachable on a small or high-magnification screen. Every control has its own access key, or none where the window ran out of letters.
- Remove Location asks "Remove ... from your saved locations?" and defaults to No; keeping the place is said aloud.
- The first place you save in a running Quill Weather starts the alert watch, as one saved before launch always did, unless you had turned monitoring off.
- Add Location says plainly when the place could not be saved (a read-only or full data folder) and leaves your list as it was.
- A Settings window that cannot write its file says "Weather settings were not saved: the data folder could not be written. Your choices are still in this window." and stays open.

#### Help, tutorials and finding a command

- **Help > Tutorials** (Ctrl+Alt+F1) holds 25 guided lessons in four tracks: your first ten minutes, being warned (nine lessons about the alert watch), looking further (history, the next few hours, Weather Around Me, Report Fields, pollen and the sea, Forecast Sources, the hourly forecast and the moon), and making it yours. A step names a command, not a key; **Try it** runs it; **Follow me** moves you on when the app can see you have done the step.
- **Help > Command Palette** (Ctrl+Shift+P) finds every Weather command by name, with its key; Escape closes it.
- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser. **Help > Product Requirements** (Alt+Shift+F1) opens the roadmap document, offline. **Help > User Guide** and **Help > Release Notes** open the documents beside the app.
- **Help > Activity** (Shift+F9) lists recent results and any retry; **Repeat Last Result** (F9) speaks the latest important result again.
- F1 in every Weather window says what the window is for and then what the focused control does.

### AI, when you ask for it

- An **AI** menu (Alt+I) holds Ask (Ctrl+Shift+8), Should I Go Out? (Ctrl+Shift+G), Which AI Am I Using (Ctrl+F8), Choose Your AI (Ctrl+Shift+F8) and an **Accounts and Usage** submenu with Use My Own AI Key (Alt+F2), Use My ChatGPT Subscription (Alt+F5), AI Usage (Ctrl+Alt+Shift+F2) and the Privacy Agreement (Ctrl+Alt+Shift+K). The menu reads in the same four groups in every QuillVille app. Quill Weather signs in on its own, as "QUILL Weather", so signing in here does not sign in any other app.
- **Should I Go Out?** answers in plain words from the forecast for your primary place. Any active alert comes first, in the Weather Service's own words; the AI never rewords one.
- **Ask** talks about the forecast: your place's name (never its coordinates), the current conditions, the next hours, the forecast and the alert names go with each message.
- A line in the main window says which AI is in use; Enter on it opens Choose Your AI. Your own key can be OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing.
- Text only: no radar or maps. The alert watch never uses AI, nothing runs on a timer, and Safe Mode turns every AI command off.

### Sound and braille

- **Options > App Sounds Play On** (Ctrl+Shift+S) offers System default, None, or any sound card or headset by name; a weather alert is still spoken when its sound is off. After a change one sound plays on the new card. If that card is unplugged the sounds play on the system default until it is back, and Quill Weather says so once. **Options > App Sounds** (Alt+Shift+M) turns Quill Weather's sounds off and back on.
- Quill Weather plays the QUILL family's sound scheme: Ink (the default) or VS Code Signals, chosen in QUILL or QUILL Lite; anything it has no sound for stays quiet or is spoken instead.
- Everything Quill Weather tells you is written to a connected braille display as well as spoken, through one shared announcement service. A burst of different messages settles into one write, and an error is held on the display. A failure on one channel takes down only that channel.

### The app, the tray and the family

#### Windows, tray and starting at login

- A main window that is the weather report, a menu bar, a system tray icon, and one running copy at a time, so it runs alongside QUILL, Quill Radio and the other apps.
- Closing the window can keep the watch going in the tray; **Options > Start Quill Weather with Windows** begins the watch at sign-in; **Check for alerts in the background** registers a Windows scheduled task that checks on your interval and raises a notification with no Quill Weather process running, now for every watched place. **Options > Customize Features** switches whole areas (Alert Monitoring, NOAA Weather Radio) on or off.
- The app has no system-wide show and hide key until you choose one: **File > Show and Hide Key** lets you type one, or leave it empty, and refuses a key any QuillVille app uses.
- Tray preferences and Windows startup or background choices report a failed change and keep the menu check marks accurate.

#### Editions, installing and updating

- Two complete editions: a **portable ZIP** that keeps settings and places in its own `data` folder and runs fully offline, and a **shared-runtime installer** that installs per user with no administrator prompt and records Weather's own version. A portable copy never adds a Windows startup entry or a scheduled background task.
- **Help > Check for Updates** offers a portable copy the portable ZIP and an installed copy the installer, from the shared Quill release feed, reading only Quill Weather's own downloads.
- Quill Weather handles each monitor's scaling itself, so text stays sharp at 125, 150 and 200 percent. Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off, for diagnosing a display problem.
- Quill Weather has its own icon, a sun behind a cloud on a sky-blue tile.
- The installer's shared runtime includes PyMuPDF, under the AGPL-3.0 licence, for other apps in the family; Quill Weather does not itself expose it. Its exact source, and that of every other GPL, LGPL or AGPL part, is published with each release, and the portable edition leaves it out. See Licences and Notices.

### Fixes

#### Everyday use

- Quick Weather always says something: the line, why the weather could not be had (also for errors that were not the weather service's own), or that there is no place yet. From the tray, with no window open, it also shows the line as a notification, which the screen reader reads.
- Exit, and closing to the tray, no longer speak what the screen reader already says. Exit says nothing and no longer shows a hidden window on its way out; closing to the tray says only "Still watching, in the tray." Closing the Weather Center says "Exited Weather Center" only when announcements of entering and leaving windows are on.
- **Options > App Sounds On** (Alt+Shift+M) is named for what it is, a switch that says "Quill Weather's sounds on" or "off"; **App Sounds Play On...** (Ctrl+Shift+S) is the window that chooses where they play.

#### Alerts

- Alert monitoring used to stop for good, without a word, after one reply from the Weather Service that was cut short. Now that check is missed and the next one runs on time.
- With the app closed, the background check looked only at the first place you watch. It now checks them all, and the alert names its place.
- A settings or watch file Quill Weather cannot use used to stop the app starting or be replaced without a word. A file with a number it cannot use (such as 1e309), or one that is not valid JSON, is now copied beside itself as a `.damaged` file, the defaults are used, and Quill Weather says where the copy is once it is up. Alert feed health reads such a number as unknown, a saved place with an impossible position is left out, and an impossible snooze time is ignored.
- Saving Weather Center's Settings no longer puts back a Close to Tray or Start in Tray choice you changed from the tray while it was open.

#### Weather Center and windows

- The Weather Center's Close button did nothing when the window ran as its own window; it now closes it, and a late announcement after closing no longer fires.
- The Weather Center's status line now has a spoken name, "Weather source and freshness status", and other controls that read as a bare "edit" or "list" now have names.
- "Getting weather" for an AI question used to be followed by nothing when the forecast could not be read; it now says it could not get the weather.
- Starting Quill Weather with the `--safe-mode` option now turns Safe Mode on, as the environment variable already did.

### Build 3: faster searches, reports and a status row

- A five-digit US ZIP code is searched worldwide first; if that finds nothing, times out or fails, Quill Weather looks it up in a US postcode directory and names the country of each result. Every search and weather request ends in a result or a plain failure, never a "Searching..." that goes quiet.
- The parts of a report are fetched at the same time, and a part that could not be had is a note in the report. A place known to be outside the United States no longer waits on the National Weather Service.
- Add Location is the first item in the Weather menu.
- F6 or Shift+F6 moves into a row of status cells: Location, Alerts, Monitoring and AI. Left and Right Arrow, Home and End move along the row, Enter acts on a cell, and Escape, F6 or Shift+F6 takes you back. The cells add no Tab stops.

### Build 2: Exit really exits when an update is applied

- When you install an update right away, Quill Weather now exits completely, even if the Close button keeps monitoring in the tray, so the update can finish and start the new copy. If the update cannot be prepared, the app stays open. The installer is per user and never asks for administrator permission.
- Copies older than build 2 cannot be repaired from the inside: move them to 3.0.0 by hand the first time, as the release notes describe.
