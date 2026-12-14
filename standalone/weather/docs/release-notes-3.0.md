# Quill Weather 3.2 — Release Notes

*Version 3.2.0 (build 1) is a test build made on 14 December 2026 and is not yet published; the published release is 3.0.3 (build 1), 10 December 2026. Help > About shows the exact build you have.*

## What's new in 3.2

*Quill Weather 3.2 is in testing and has not been released. The work previewed as 3.1 ships as 3.2.0.*

**Choose what you want to read.** Tab from **Location** to **Show weather**. Choose current conditions, forecast periods, an hourly or daily forecast, or **Next hour**. The report changes without moving keyboard focus. Tab through to read it.

**Alerts have their own button.** Press Enter on **Active alerts** to see the official text, or Tab past it to the report. Use Previous and Next when several alerts apply. Escape returns you to the control that opened the details. Urgent announcements remain separate.

**Get the essentials together.** Press Ctrl+Shift+B or choose **Weather > Weather Brief**. Read active alerts, current conditions, and the next-hour forecast in one window. It uses the latest saved report and tells you when part of it is unavailable. Close it and press F5 if you need a fresh check.

**Find out what changed in a warning.** A linked National Weather Service update can say, for example, that a flood warning was extended until 8 p.m. Read the full alert in the same window for the official instructions.

**Find where storms were detected.** Choose **Storms Nearby** in **Show weather** or the **Weather** menu to check on demand for a place in the lower 48 U.S. states. A fresh NOAA report can give approximate direction *from you* and distance, or say a tracked storm area overlaps your location. If three recent observations agree, a separate line tells you the direction the cell recently moved. It leaves that line out if movement is uncertain. It does not say where the storm is headed or estimate speed or arrival time. No detection is not an all-clear.

**Know which way in time you're looking.** **Next hour** is a model forecast for estimated precipitation timing and amounts. **Recent Rain** uses NOAA radar estimates for what fell. **Flood Risk** lists local official flood alerts and the Weather Prediction Center outlook separately.

**Find your weather radio station.** Choose **Weather > NOAA Weather Radio** for local listings, including the call sign and frequency. **Listen on GWES** opens a matching stream listed by that provider in your browser. If no stream is listed, the frequency is still there for your receiver.

**More when it matters to your place.** The preview includes work on tropical systems, coastal water levels, and aurora. The picker stays focused on reports with relevant local information. An explicit Weather menu check can explain why a view is not shown. Tropical storm center distance is not a local impact forecast; observed coastal levels differ from tide predictions; aurora estimates depend on darkness and cloud.

Satellite lightning and storm movement are still being tested and aren't promised in a public build. More secure sites connect: a weather service address with capital letters in its name now connects, and a service whose first address drops the connection is tried at its next address, the way a web browser does.

Quill Weather is not an emergency service. Missing, stale, or out-of-coverage data is never an all-clear.

## What's new in 3.0.3

**Suggest My Location.** Adding your town no longer means knowing what to type.
In **Add Weather Location**, press **Suggest My Location** (Alt+M): Quill Weather
asks a keyless location service, ipapi.co (or ipwho.is if the first does not
answer), where your internet connection appears to be, and offers that town at
the top of the results, marked "approximate". Add it like any place, give it a
friendly name such as Home, or ignore it and search instead.

It is a suggestion, never a decision. Nothing is looked up unless you press the
button; the first time, a question says what is sent (your internet address,
which any website sees, and nothing else), with **Don't Look Up** as the
default. Nothing is kept: not your internet address, and not the place unless
you add it. The town is usually yours or a nearby one; with a VPN it is wherever
the VPN is. A place you already saved nearby is named instead of offered again,
and Safe Mode sends nothing.

Updating works as for 3.0.1 below: **Help > Check for Updates** (Ctrl+Alt+U),
or by hand with `Quill-Weather-Setup-Shared-3.0.3.exe` or
`Quill-Weather-Portable-3.0.3.zip`.

## What's new in 3.0.2

*Version 3.0.2, published 10 December 2026 as build 1. 3.0.3 replaces it.*

**A Google Gemini key works again for new accounts.** Google stopped offering
Gemini 2.5 Flash, the model Weather asked for by default, to new keys, so a
good key was refused. The default is now Gemini 3.5 Flash, and when a provider
retires a model, Weather asks your account which models it offers and uses the
closest one, once, for every QuillVille app on this computer.

**OpenRouter says what to change.** An OpenRouter account set to use only its
own provider keys ("BYOK") now hears one sentence saying where to turn that
off, instead of OpenRouter's message cut off mid-sentence.

**Choose Your AI lists only what Weather can use.** GitHub Copilot and Codex are
for writing and code, so they are no longer listed. Ask is unavailable while no
AI can receive anything: in Safe Mode, with AI turned off, or when the plan or
key you chose was signed out or removed.

Updating works as for 3.0.1 below: **Help > Check for Updates** (Ctrl+Alt+U),
or by hand with `Quill-Weather-Setup-Shared-3.0.2.exe` or
`Quill-Weather-Portable-3.0.2.zip`.

## What's new in 3.0.1

*Version 3.0.1, published 7 December 2026 as build 2. 3.0.2 replaces it.*

### Braille, sources and a compact report

**Reports in braille with JAWS.** Every read-only report box in Quill Weather
is now a plain text box. A braille user with JAWS found the report blank on
the display, a cursor on an empty line, while speech was right; a test on a
real display showed plain boxes read correctly and the previous kind did not.
NVDA reads both, so nothing changes for NVDA.

**Each part of the report names its source.** The current conditions say
where and when they were measured, for example "Observed at Asheville Regional
Airport, 2:54 PM (National Weather Service).", and the forecast, the hourly
forecast and the daily outlook name who made them. When figures come from more
than one source, one line says so: "Figures in different sections can differ
because they come from different sources." The next few hours now label their
first figure a forecast ("Forecast through 5 PM: 66 this hour, rising to 70.")
and leave it out when a fresh reading is shown above it.

**Weather History agrees with the record.** In the United States the years in
"the same date over the years" now come from the same weather station as the
record, so the two cannot contradict each other.

**A compact report.** Press Ctrl+Shift+K, or choose View > Compact Report, to
read one figure to a line, such as "Temperature: 60 degrees Fahrenheit". It
suits a 40-cell braille display. The same choice is Report style in Settings.

### Alerts you can rely on

**Alerts on battery.** The background alert check was registered with Task
Scheduler's defaults, which skip a task on battery and stop it when the
charger is pulled, so a laptop on battery heard no alerts. It now runs on
battery, keeps running when you unplug, and catches up a missed check. A check
set up by an earlier version is updated the next time Quill Weather starts.

**A forecast that does not blank.** One empty field in a National Weather
Service reply used to blank the whole forecast. Now that period says
"temperature unknown" and the rest is read as before.

**Monitoring restarts cleanly.** Turning monitoring off and on, or changing
which places are watched, no longer leaves the old timer running, and a check
still under way from before is not counted in the new one.

**Every command answers.** Quick Weather, Listen to NOAA Weather Radio and
Update NOAA Weather Radio Directory always follow "Getting..." with the result
or the reason it could not be had, never silence.

**HTTPS all the way.** Weather data was already fetched over HTTPS; now every
redirect must stay on HTTPS too, and a server pointing to plain HTTP is
refused.

### AI Usage billing help

The AI Usage window now explains that **Open Billing** opens the selected
provider's billing page where available.

## Updating to 3.0.1

**Help > Check for Updates** (Ctrl+Alt+U) offers 3.0.1 to copies on 3.0.0
build 2 or 3. Your places, settings and alert choices
carry over, and the update picks the installer or the portable ZIP to match
your copy. To update by hand, use **File > Exit** first, then run
`Quill-Weather-Setup-Shared-3.0.1.exe` over an installed copy, or extract
`Quill-Weather-Portable-3.0.1.zip` into a new folder and copy your old `data`
folder into it. Do not run Setup to update a portable copy.

## 3.0.0: the first public release

*Version 3.0.0, published 2 December 2026 as build 2 and then build 3. Build 3 was its last build; 3.0.1 replaces it. Help > About shows the exact build you have.*

Quill Weather watches the sky for you and speaks up when it matters. It is built for screen-reader use: every report is plain text you can read with the arrow keys, every command has a key and a name in the Command Palette, and everything it says also reaches a braille display.

The most important part of this release is trust. Quill Weather tells "there are no alerts" apart from "I could not reach the service", lets you choose which places and which alerts you hear about, and gets alerts for Canada, Norway and most of Europe as well as the United States.

### The weather is the first thing you see

- **The main window is a readable forecast**, with active alerts first, then current conditions and forecasts. Its Location box (Alt+L) switches places without changing your primary place. Ctrl+Page Up and Ctrl+Page Down move between places; F5 refreshes. Places and watch commands live on the menu bar, and Ctrl+Comma opens Settings.
- **Settings are grouped by task**, including the report, Quick Weather, alerts and sounds. Each group has a spoken name. You can choose to start on the report, in the Weather Center, or in the tray. Quick Weather now gives a result or a plain-language failure, including when Weather is in the tray. App Sounds On is a switch, while App Sounds Play On chooses the sound device.
- **An alert you have never been told about opens a Weather Alert window**, even if it was issued while Weather was closed or the app is in the tray. The sound plays; the window comes forward with focus in a large read-only field containing the issuer's full text. Previous and Next move between several alerts, Copy takes the whole alert, and Close or Escape dismisses the window without stopping the watch. An alert already told in an earlier session is named in the start summary instead of interrupting you again. Alert Choices, filters, quiet hours and snoozes still apply. Test Alert opens the same window with a clearly marked sample.
- **Shared reading windows are larger and word-wrapped.** The answer to Ask, F1 help, tutorials, About and update details show more text as you arrow down, and their fields have spoken names.
- **First-run Ask takes one choice and one sign-in.** Choose Your AI opens when no AI is set up; the recommended model is saved before the first question. Weather's alert watch itself never uses AI.
- **Starting and returning are reliable.** A second launch brings the running copy forward; one click on the tray icon restores it with focus. A bare US ZIP search lists real postcodes first and names each country. The QuillVille cross-app menu, its open-app shortcuts and the tray's other-app links are gone; feature hand-offs such as NOAA Weather Radio to Quill Radio remain.

### Alerts you can trust

- **"No alerts" is never confused with "could not reach the service".** If checks keep failing for about ten minutes, Quill Weather says so once, with the time of the last good check, and says once when it recovers. **Weather > Alert Feed Status** (Ctrl+Alt+8) is a report, with Copy, of how the feed is doing for each place you watch.
- **Alert Choices** (Ctrl+Alt+Shift+C) lets you switch places on or off and pick Everything, Essentials, Safety or your own alerts by category, kind and severity, with a way to hear each one (speak and interrupt, speak quietly, sound only, or list only) and quiet hours. If you never open it, nothing changes, and Extreme alerts always get through unless you turn that off.
- **Snooze, schedule and group places.** Snooze a place for 1, 4 or 12 hours or until tomorrow morning, watch it until a date and time, give it a schedule such as weekdays 8 to 6, or group places such as Family and Travel. **Watch This Place** (Ctrl+Alt+Shift+U) and the tray's Watched Places submenu switch places quickly.
- **Weather Guardian watches every saved place**, names the place in each alert, and gives one summary when monitoring starts.
- **Canada, Norway and Europe.** Places in Canada (Environment Canada), Norway (MET Norway) and most of Europe (MeteoAlarm) get their own services' alerts, with no setup or account. A place no service covers is told so, never shown as all clear.
- **Watch a whole US zone or county.** In Add Location, type a code such as MDZ013 or MDC031 to get the alerts issued for the whole area.

### Weather reports

- **Weather Now** (Ctrl+Shift+W) opens the Weather Center: alerts with their official instructions, current conditions, an hourly forecast, the period forecast, a daily outlook of up to 16 days, and the moon. **Quick Weather** (Ctrl+Shift+Q) speaks one line.
- **Next Few Hours** (Ctrl+Shift+U) speaks the next four hours, whether rain or snow is starting in the next two hours, and how much more or less daylight there is than yesterday.
- **Report Fields** (Ctrl+Shift+E) adds up to 21 extra details, such as wind gusts, dew point and UV, to Weather Now, in the order you choose.
- **Pollen** for places in Europe and **sea conditions** for coastal places appear in Weather Now, and can be turned off in Settings.
- **Weather Around Me** (Ctrl+Shift+R) is a spoken stand-in for radar: the weather 25 and 50 miles away in eight directions, and whether it is moving toward you or away. It is a rough guide, and says so.
- **Forecast Sources** has seven more commands, such as the Forecast Discussion and Severe Storm Outlook, each with a key and a name in the Command Palette.
- **Wind starts in your country's unit**: meters per second where the national forecasters use it, miles per hour in the United States and United Kingdom, kilometers per hour elsewhere, until you choose a unit in Settings.
- **Settings that you choose are kept.** Refresh every (minutes) refreshes an open Weather Now quietly, the severity and hidden-event choices hold back spoken alerts, sounds and toasts as well as the list, and a damaged settings file is kept beside itself and reported once.
- **The start summary never says "all clear"**; with no alerts it says "No active alerts right now".
- **NOAA Weather Radio:** Weather > Find your Local NOAA Weather Radio Station (Ctrl+Alt+N) names your nearest station and says where to hear it; Quill Radio plays it.
- Places are called by the friendly name you gave them, such as Home or Summer Home.

### History

- **Weather on a Past Date** (Ctrl+Alt+D) shows any day since 1940 for a saved place, hour by hour, and how it compared with normal. Type the date in plain words, such as March 14, 2011 or 3 days ago, and move by day, week, month or year with the keys it describes.
- **Weather History** (Ctrl+Shift+T) says how today's date, or any date or range up to 85 years back, compares with normal and what the records are, from NOAA station records and Copernicus ERA5.

### Everyday use

- **Before your first place**, the window says how to add one, with the key.
- **Settings keep Save and Cancel in view** on a small or high-magnification screen, **Remove Location asks first** (default No), and a failed refresh says what the window is still showing and when it was checked.
- **Help > Tutorials** (Ctrl+Alt+F1) holds guided lessons; **Command Palette** (Ctrl+Shift+P) finds any command by name; **Activity** (Shift+F9) lists recent results and **Repeat Last Result** (F9) says the latest again; F1 in any window explains it.
- **Your own sounds, where you want them.** **Options > App Sounds Play On** (Ctrl+Shift+S) sends Weather's sounds to the system default, any sound card or headset by name, or nowhere; Alt+Shift+M turns them off and on.
- **No system-wide show and hide key** until you choose one, under File > Show and Hide Key.

### AI, when you ask for it

The AI menu (Alt+I) does nothing until you use it.

- **Should I Go Out?** (Ctrl+Shift+G) answers in plain words from the forecast for your primary place. Any active alert comes first, in the Weather Service's own words; the AI never rewords one.
- **Ask** (Ctrl+Shift+8) lets you ask about the forecast. Your place's name goes with the question, never its coordinates.
- **Choose Your AI** (Ctrl+Shift+F8) picks the free AI, your ChatGPT subscription (Alt+F5) or your own key (Alt+F2).
- Text only: no radar or maps. The alert watch never uses AI, and Safe Mode turns every AI command off.

### Two complete editions

- **The installer** runs per user with no administrator prompt and includes the runtime it needs. **The portable ZIP** keeps settings and places in its own `data` folder. Both include the program and runtime; weather reports and alerts need an internet connection.
- **Check for Updates** offers a portable copy the portable ZIP and an installed copy the installer.
- A portable copy never adds a Windows startup entry or a background task; install Weather to use those two Windows features.
- Text stays sharp at 125, 150 and 200 percent display scaling, and Weather has its own sun-and-cloud icon.

### Build 3: faster searches, reports and a status row

- A five-digit US ZIP code is searched worldwide first; if that search finds
  nothing, times out or fails, Quill Weather looks the ZIP code up in a US
  postcode directory instead and names the country of each result. Every
  search and every weather request now ends in a result or a plain failure, so
  you never hear "Searching..." or "Loading..." and then nothing.
- The parts of a report are fetched at the same time, and a part that could
  not be had is a note in the report rather than a reason to show nothing. A
  place known to be outside the United States no longer waits on the National
  Weather Service.
- Add Location is the first item in the Weather menu.
- F6 or Shift+F6 moves into a row of status cells: Location, Alerts,
  Monitoring and AI. Left and Right Arrow, Home and End move along the row,
  Enter acts on a cell, and Escape, F6 or Shift+F6 takes you back to where you
  were. The cells add no Tab stops.

### Build 2: Exit really exits when an update is applied

When you install an update right away, Quill Weather now exits completely, even
if the Close button is set to keep monitoring in the tray, so the update can
finish and start the new copy. If the update cannot be prepared, the app stays
open. Installing never asks for administrator permission: the installer is per
user.

### Updating a preview or development copy

Before 3.0.0 some people ran preview and development copies, numbered 2.2 or
dated 28, 29 and 30 November. 3.0.0 build 1 had the same problem build 2 fixed.
These copies cannot be repaired from the inside, so move them to 3.0.0 by hand
the first time:

1. Use **File > Exit** to quit Quill Weather completely. Closing the window
   may only send it to the tray.
2. For an installed copy, run the new installer over it. It installs for your
   Windows user only, with no administrator prompt.
3. For a portable copy, back up the whole old folder, extract the new ZIP into
   a new folder, and copy your old `data` folder into the new `QuillWeather`
   folder before you start it. Do not run Setup to update a portable copy.
4. Start the new copy and check your places, settings and alert choices before
   you delete the old one.

A 2.2.0 portable copy offers the installer and asks for administrator
permission when you choose Check for Updates; use the portable ZIP by hand
instead. The 28 and 29 November previews can update themselves with **Help >
Check for Updates** (Ctrl+Alt+U), except when your Windows user name or Weather
folder contains accented or other non-English letters: then update by hand. The
30 November preview updates itself normally. **Help > Release Channel** shows
your channel.

### Download and install

- `Quill-Weather-Portable-3.0.0.zip`: extract it and run `QuillWeather\QuillWeather.exe` from the extracted folder.
- `Quill-Weather-Setup-Shared-3.0.0.exe`: run the installer for a Start Menu entry, uninstaller and shared QuillVille Runtime.

Quill Weather and Quill Radio share weather code but update independently. For setup and everyday use, open **Help > User Guide**. For the complete record, open **Help > What's New**.

### Known limits

- Weather Around Me is a rough guide, not radar. History before 1940 is not available, and station records and normals are US only.
- Pollen is Europe only; the zone and county codes are US only.
- Quill Weather does not host Quillins.
