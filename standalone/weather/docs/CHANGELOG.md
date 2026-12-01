# Changelog

All notable changes to Quill Weather are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

**Quill Weather 3.0.0 is the first public release.** The earlier 2.x numbers
(2.2.0, 2.2.1 and 2.3.0) were used while the app was built and never released,
so there is no 2.x history to upgrade from; the sections below that carry those
numbers record how the app was built.

- **Fixes found while writing the 3.0.0 guide** (2026-11-30).
  - **Alert Feed Status is now Ctrl+Alt+Shift+R.** It shared Ctrl+Alt+Shift+H with
    File > Show and Hide Key, so one of the two never answered the key.
  - **Refresh every (minutes) now works.** While Weather Now is open it refreshes on that
    interval, quietly: it says nothing while it loads, and speaks only if the alerts change.
  - **Show detailed forecast text now works.** Clear it to hide the detail box under the
    Forecast list.
  - **Quick Weather ends with how old the reading is** when Data age is checked (it is, by
    default). Its alert count and the most urgent alert now follow Alert severity to show
    and Hide these alert events, the same as Weather Now.
  - **Alert severity to show and Hide these alert events now apply to spoken alerts,
    sounds and toasts**, as their help always said. A hidden alert stays in the alert list
    and in Alert Feed Status.
  - **The start summary** says "every minute" and "every 2 minutes", not "every 1 minute(s)".
  - **Weather History says when a long range was cut.** A range over 366 days, or reaching
    before 1940 or past today, now begins by saying what was left out.
  - **Wording:** nothing says Weather is US-only any more (place search is worldwide, and
    alerts come from more than the National Weather Service), and the hourly forecast help
    no longer promises wind in each row.
  - **F1 help** on every check box in Settings.

- **Wind starts in your country's own unit** (2026-11-28). A new Quill Weather
  now shows wind in meters per second where that is what the national forecasters
  use (Norway, Sweden, Finland, Denmark, Iceland, the Baltic states, Russia,
  Ukraine, Belarus, China, Japan, South Korea and the Netherlands), in miles per hour
  in the United States and United Kingdom, and in kilometers per hour elsewhere. It
  follows the country of the first place you save, only until you choose a wind
  unit in Settings; after that it never changes, and settings from an earlier
  version count as chosen. The "next few hours" line and the extra report fields
  now use your wind unit too, instead of following the temperature scale. The list
  of countries follows Kelly Ford's WeatherFast (MIT).
- **A failed refresh says what is still on screen** (2026-11-28). When Refresh cannot
  reach the service, the status line says why, that the window still shows the
  earlier reading (and for which place, if it is not the one chosen), the time
  it was checked, and that Refresh (Alt+R) tries again. The "Right now it is"
  line also says when the reading was checked, not "checked just now" every time
  it is redrawn (FUX-13).
- **Watch a whole US forecast zone or county** (2026-11-28). In **Add Location**,
  type a National Weather Service zone or county code such as `MDZ013` (a
  forecast zone) or `MDC031` (a county) and press Search. The place is saved with
  that code, and from then on its alerts are the ones issued for the whole zone
  or county, not just the point in the middle, so an alert for a boundary
  neighbour is not missed. The forecast, hourly forecast and observations use the
  middle of the area. Weather Guardian and the background check use the code
  too. A code the Weather Service does not know is said plainly, and nothing is
  saved.
- **Alerts for Europe through MeteoAlarm** (2026-11-28). Places in most of Europe
  now get their national weather service's warnings, through MeteoAlarm, with no
  setup, account or payment. They join Active Alerts, announcements, Alert Choices
  and Alert Feed Status. Each alert's details name its national service and the time
  it was issued, link to www.meteoalarm.org, and carry MeteoAlarm's notice that
  delays are possible; the warning's own words are never changed. While a European
  place is watched and Quill Weather is running, it checks every five minutes. It
  does not claim real-time delivery. The first European place downloads MeteoAlarm's
  area list (about 30 megabytes) once.
- **Alerts for Canada and Norway, and more from the forecasters** (2026-11-28).
  Quill Weather now has alerts for places in **Canada** (from Environment Canada,
  in English or French) and **Norway** (from MET Norway, in Norwegian or English),
  with nothing to set up. They join the same Active Alerts list, Weather Guardian
  announcements, Alert Choices, quiet hours and Alert Feed Status as US alerts. A
  service is asked only about places it covers, and a service that cannot be
  reached is said to be unreachable, never counted as "no alerts". A place no
  service covers is told so instead of showing all clear. **Weather menu >
  Forecast Sources** adds seven commands, each also in the Command Palette: Right
  Now at the Station (Ctrl+Alt+Shift+O), Forecast Discussion (Ctrl+Alt+Shift+D),
  Hazardous Weather Outlook (Ctrl+Alt+Shift+Z), UV Index Today
  (Ctrl+Alt+Shift+V), Warmer or Colder Than Usual (Ctrl+Alt+Shift+E), Severe Storm
  Outlook (Ctrl+Alt+Shift+S) and Tropical Storms (Ctrl+Alt+Shift+G). Weather Now
  adds a line for UV, for a day that is warmer or colder than usual, for a severe
  storm outlook and for a nearby tropical storm, and only when there is something
  to say. A severe storm outlook is an outlook, never called a warning. Credits
  for Environment Canada, MET Norway and Open-Meteo are in Help > About.
- **Weather Around Me, a spoken stand-in for radar** (2026-11-28). **Weather menu >
  Weather Around Me** (Ctrl+Shift+R) checks the current weather at the eight
  compass points about 25 and 50 miles from your primary place, all in one
  request, and reads it as lines like "Rain 25 miles west, moving toward you." or
  "Snow 50 miles east, moving away.", using the wind at each place to judge which
  way it is heading. The report says once that this is a rough guide, and Copy
  puts it on the clipboard with the data credit.
- **Choose extra fields for the report** (2026-11-28). **Weather menu > Report
  Fields** (Ctrl+Shift+E) adds any of 21 extra Open-Meteo details to the end of the
  current conditions in Weather Now, in the order you choose: wind gusts, snow on
  the ground, the freezing level, visibility, dew point, wet-bulb temperature,
  pressure, thunderstorm energy (CAPE), the UV index this hour, sunlight strength,
  sunshine, low and high cloud, ground temperature, soil moisture,
  evapotranspiration, vapour pressure deficit, and day or night. Each is said in
  your units. They ride the same single request as the next-hours lines.
- **Pollen and sea conditions** (2026-11-28). Weather Now adds pollen for places
  in Europe ("Pollen: birch high, grass low.", from Copernicus CAMS through
  Open-Meteo, which covers only Europe, so nothing is asked or shown elsewhere) and
  sea conditions for coastal places ("Sea: waves 10 feet from the west every 14
  seconds, swell 10 feet, sea temperature 67 degrees."). An inland place is asked
  once and then left alone. Each can be turned off in Settings, and a service that
  cannot be reached is said as such.
- **Rain or snow starting soon, in words** (2026-11-28). Next Few Hours
  (Ctrl+Shift+U) and Weather Now now begin with whether rain or snow is starting in
  the next 2 hours, from Open-Meteo's 15-minute forecast: "Light rain starting in
  about 30 minutes", "Moderate rain now, stopping in about 45 minutes", or "No rain
  or snow expected in the next 2 hours". Outside North America and central Europe,
  where Open-Meteo estimates the 15-minute steps from hourly data, it says so. It
  rides the same single request as the glance ahead, and can be turned off in
  Settings.
- **A damaged Weather file no longer stops Quill Weather** (2026-11-28). If the
  alert-watch settings hold a number Quill Weather cannot use (such as 1e309), it
  now keeps its defaults, keeps your file beside itself, and says where once it is
  up, as Weather Settings already did; it used to fail to start. Alert feed health
  reads such a number as unknown, a saved place with an impossible position is left
  out, and an impossible snooze time is ignored.
- **The next four hours and the daylight change** (2026-11-28). **Weather menu >
  Next Few Hours** (Ctrl+Shift+U) speaks the next four hours at a glance (the
  temperature trend, any change in the sky, the highest chance of precipitation and
  notable wind) and how much more or less daylight there is than yesterday. Weather
  Now ends with the same two lines, and each can be turned off in Settings. Both
  come from one Open-Meteo request, inside the same daily budget, and a request
  that fails is said as such.
- **Weather on a Past Date and Weather History** (2026-11-28). **Weather menu >
  Weather on a Past Date** (Ctrl+Alt+D) shows any day since 1940 for any saved
  place, read like the current report and then hour by hour, with how it compared
  with normal. Type the date in plain words: 2011-03-14, March 14, 2011, 3/14/2011
  (in your system's order, and it says which order it read), yesterday, 3 days
  ago, or a year or a month to list every day in it. Alt+Left and Alt+Right move a
  day, with Shift a week, Ctrl+Page Up and Ctrl+Page Down a month, and
  Ctrl+Shift+Page Up and Ctrl+Shift+Page Down a year; each move says the new date
  first. It keeps your last 10 dates, copies a day as text, and saves a date range
  as CSV or text. **Weather History** (Ctrl+Shift+T) looks at today's date or any
  date over up to 85 years, or a date range, and says in plain words how it
  compares with normal and what the records are: US station records and 1991 to
  2020 normals from NOAA's Regional Climate Centers (RCC-ACIS), and Copernicus
  ERA5 history through Open-Meteo. Every day looked up is kept on your computer,
  Quill Weather stays well inside Open-Meteo's free limits and waits when asked
  to slow down, and a service that cannot be reached is said as such, never as
  "no data"; Alert Feed Status now lists these data feeds too.
- **Choose which places and which alerts** (2026-11-27). The new **Weather menu >
  Alert Choices** (Ctrl+Alt+Shift+C) lets you switch saved places on or off
  without deleting them, and choose which alerts you hear about: Everything,
  Essentials (tornado, severe thunderstorm and flash flood warnings, and anything
  Extreme), Safety (all warnings and Extreme or Severe watches), or your own by
  category, kind and severity. Each choice can speak and interrupt, speak quietly,
  play a sound only, or show in the list only, with its own sound for each
  severity, and quiet hours let only Extreme alerts break through. If you never
  open it, nothing changes. Extreme alerts are always told unless you turn that
  off after a plain warning, and an alert your choices keep quiet is never lost: it
  stays in the alert list and in Alert Feed Status, which counts how many were
  hidden. Every save says one sentence about what you chose.
- **Snooze, schedule and group your places** (2026-11-27). A place can be snoozed
  for 1, 4 or 12 hours or until tomorrow morning, watched until a date and time
  (a trip), given a schedule such as weekdays 8 to 6, and put in groups such as
  Family or Travel to watch or stop watching together. A snoozed place is still
  checked, and Extreme alerts still break through. **Weather > Watch This Place**
  (Ctrl+Alt+Shift+U) and a **Watched Places** submenu in the tray switch places
  quickly. The start-watching summary and Alert Feed Status say which places are
  not watched and why.

- **You can tell "no alerts" from "could not reach the service"** (2026-11-27).
  Before, a failed check was silent, which sounded exactly like a quiet sky. Now
  a failed check is never treated as no alerts: it does not clear the alerts you
  already had and it never says all clear. If checks keep failing for about ten
  minutes (sooner while an alert is active), Quill Weather says once, "Quill
  Weather cannot reach the National Weather Service. Alerts may be missing. The
  last successful check was at 3:12 PM, and it found no alerts." It repeats only
  after about half an hour of still failing, and says once when it recovers. The
  background check shows the same as a notification, and the tray tooltip shows
  the state. When monitoring starts, a place that could not be checked is named
  as unchecked rather than counted as clear.
- **Weather menu > Alert Feed Status** (Ctrl+Alt+Shift+R) is a new report, with
  Copy, of how the alert feed is doing for each place you watch: the state, the
  last successful check, the last attempt, what went wrong in plain words, and
  the last alerts the service provided, marked last known when they are old. In
  Safe Mode it says network checks are off, not that the service is unreachable.

- **Before the first place, the window says how to add one** (FUX-09,
  2026-11-24). It used to speak "Add a weather location to begin monitoring."
  while the window was still being built. Now a **Getting started** line says
  "No weather location yet. Add Location (Ctrl+Alt+Shift+L) finds a US place
  by ZIP code, city or address, over the internet.", and the window opens
  with focus on it, and goes as soon as you have a place. An empty Weather
  Center shows the same with its own button's key, Alt+A, and opens on Add
  Location.
- **The Weather Center keeps your place** (FUX-06, 2026-11-23). Refresh used
  to empty all four lists and put each detail box on the first row with
  nothing selected. Now each list keeps the alert, period, hour or day you
  were on, and its details. An alert you were on that expired is named once at
  the end of the summary, and you land on its neighbour. A slow answer for the
  place you chose before is ignored, and redrawing after Settings says the
  summary again only when it changed.
- **The alert sound's Play button stops** (FUX-08, 2026-11-24). In Weather
  Settings, **Play** pressed again, or Escape, stops the alert sound, repeats
  and all, and Escape then leaves the window open. Closing Weather Settings
  stops it too. Before, with a repeat count above one, the sound could not be
  stopped, it went on after the window closed, and each press of Play started
  another set of repeats on top. Stopping a preview never cuts off a real
  alert.

## [2.2.1] - 2026-10-08

Current build: **2.2.1 (build 2)**. Build 2 keeps everything in build 1 and
adds the work marked "build 2" below, together with everything recorded since
(the Command Palette and Product Requirements doors, What's New, QUILL
Transcribe on the QuillVille menu, and the user guide corrections).

### Settings that could not be saved say so (2026-11-23)

- If Weather Settings cannot write its file, Save now says "Weather settings
  were not saved: the data folder could not be written. Your choices are
  still in this window." and leaves the window open. It used to say nothing.

### Weather Center's Settings keep your tray choices (2026-11-20)

- Saving Weather Center's Settings no longer puts back a Close to Tray or
  Start in Tray choice you changed from the tray while Weather Center was
  open. Settings now saves onto the file as it is, so the newest choice
  wins.

### A damaged settings file no longer stops Weather starting (2026-11-20)

A settings file with a number Quill Weather cannot use, such as a refresh
interval too large to count, used to stop the app starting. Now that value
keeps its default, the file is copied beside itself, and Weather says once
where the copy is.

### AI menu (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.

### Sound scheme (2026-11-02)

- **A second sound scheme: VS Code Signals** (2026-11-02). Quill Weather plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and Quill Weather plays
  it from the next time it starts. Anything it has no sound for stays quiet,
  or is spoken instead.

### AI, when you ask for it (2026-11-01)

- **Choose Your AI comes to Quill Weather.** A new AI menu (Alt+I) holds Ask
  (Ctrl+Shift+8), Which AI Am I Using (Ctrl+F8; press it twice to open the
  window), Choose Your AI (Ctrl+Shift+F8), Use My ChatGPT Subscription
  (Alt+F5), Use My Own AI Key (Alt+F2), AI Usage (Ctrl+Alt+Shift+F2) and the
  Privacy Agreement (Ctrl+Alt+Shift+K). Quill Weather signs in on its own, as
  "QUILL Weather", and keeps its choice in `weather-ai.json`.
- **Should I Go Out?** (Ctrl+Shift+G) answers in plain words from the forecast
  for your primary place. Any active alert comes first, in the Weather
  Service's own words; the AI never rewords one.
- **Ask** talks about the forecast: your place's name (never its coordinates),
  the current conditions, the next hours, the forecast and the alert names go
  with each message.
- **An AI line** in the main window says which AI is in use; Enter on it opens
  Choose Your AI.
- Text only: no radar or maps. The alert watch stays AI-free, nothing runs on a
  timer, and Safe Mode turns every AI command off.

### Since build 2 (2026-10-30 and 2026-10-31)

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Weather does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". The Weather Center's status line now says "Weather source and freshness status".
- **Sharp text at any display scaling** (2026-10-31). Quill Weather now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702).
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so Quill Weather's third-party notices list it.

### Places and conditions

- Current conditions, Quick Weather, and local time use the saved friendly name when one is set. (build 2)

### Help, tutorials and finding a command

- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser,
  on the same key as every other QuillVille app.
- **Help > Command Palette... (Ctrl+Shift+P).** Since 2.2.1 every Quill Weather command has had a name the Command Palette can find, but nothing in the app opened the palette, so the notes promised a door that was not there. It is now on the Help menu, on the same key as in Quill Radio and QUILL Cast. Type a few letters of what you want and press Enter: for example, press Ctrl+Shift+P, type `pause`, and the list narrows to **Weather: Pause or Resume Alert Checks**; Enter runs it. The palette lists only Quill Weather's own commands, each with its key, and Escape closes it without doing anything.
- **Help > Product Requirements... (Alt+Shift+F1).** The user guide has always sent you to the Product Requirements for the roadmap -- spoken weather, weather channels, choosing which places the watch covers -- and the Help menu had no such item. It opens the document that ships in the `docs` folder beside the app, in your browser, with no internet connection needed. Alt+Shift+F1 is the same key Quill Radio and Quill Converter use for their own.
- Help exposes Activity and Repeat Last Result, with the same F9 and Shift+F9 keys as the other apps. (build 2)
- **Help > Tutorials... (Ctrl+Alt+F1)** -- 11 guided tutorials, 60 steps, in
  three tracks: your first ten minutes, being warned, and making it yours. The
  middle track is the app's whole reason for existing, so it is five lessons:
  start the watch, rehearse an alert, decide what gets through, keep the watch
  running, and NOAA Weather Radio.
- **A step names a command, not a key**; **Try it** runs it; and **Follow me**
  watches the app once a second and moves you on when it can see you have done
  the step -- your saved places growing, the watch starting, alert checks
  pausing. It watches state rather than keystrokes, so the menu, the key, the
  tray and the palette all count.
- **Quill Weather has command ids at all now.** Every weather verb was a bound
  menu item and nothing else, so the Command Palette -- which this app carries
  -- could not reach a single one of them, and a tutorial step could not name
  one. The ids are registered with the keys the menu labels already advertise,
  so the menus are unchanged; they simply have names now.

### Sound

- **Where Quill Weather's own sounds play, and Alt+Shift+M to turn them off.** **Options > App Sounds Play On...** (Ctrl+Shift+S) offers System default, None (no sounds), or any sound card or headset by name; a weather alert is still spoken when its sound is off. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and Quill Weather says so once. **Alt+Shift+M** turns Quill Weather's sounds off and back on where they were, and **Options > App Sounds** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis. (build 2)

### Keys, the tray and the QuillVille menu

- **No show and hide key until you choose one** (2026-10-05). The app
  registered Ctrl+Alt+Shift+W system-wide, and other QuillVille apps use that key for
  menu commands, so while this app ran theirs never fired. It now has no key by
  default; **File > Show and Hide Key...** (Ctrl+Alt+Shift+H) lets you type
  one, or leave it empty for none, and refuses a key any QuillVille app uses as
  a command or as its own show and hide key, in one sentence naming the app.
  Somebody who had the old key is moved to none and told once, at the next
  launch; a key somebody chose is kept (`quill/core/family_chords.py`,
  `quill/core/show_hide_keys.py`, `quill/ui/show_hide_key_picker.py`).
- **QUILL Transcribe on the QuillVille menu and the tray.** QUILL Transcribe, which types what you say into any program, is released on 1 November 2026. The **QuillVille** menu (Alt+Q) now lists every released app with its letter and key: QUILL (Q, Ctrl+Alt+Shift+F7), Quill Radio (R, F8), Quill Converter (V, F9), Quill Inkwell (I, F10) and QUILL Transcribe (T, Ctrl+Alt+Shift+F11). The tray menu adds **Open QUILL Transcribe** after QUILL and Quill Radio. If it is not installed yet, Quill Weather offers to download it once it is published, and nothing is downloaded until you say yes. The user guide's "Reaching the other apps" listed only QUILL and Quill Radio; it now lists them all, with an example.
- Tray preferences and Windows startup/background choices report failed changes and keep their menu checks accurate. (build 2)

### The user guide

- **The user guide now teaches the right key for Start Weather Monitoring.** It said Ctrl+Shift+M, which Quill Weather has never bound; the key is **Ctrl+Alt+Shift+M**, as the Weather menu shows.
- **The user guide no longer describes a Quillins menu.** Quill Weather does not load Quillins yet and has no Quillins menu; the guide said it did. The section now says what is true today.
- **Radio-only commands in the guide are marked as Quill Radio's.** "Station > Start Quill Radio with Windows" and "Browse Stations > Weather / NOAA" are on Quill Radio's menus, not Quill Weather's, and the guide pointed at a Station menu chapter it does not have.

### Downloads and installing

- Distribution uses the shared installer and portable zip; updates choose between those two editions. (build 2)
- The per-user installer records Weather's version independently of the shared runtime. Portable Weather keeps its launcher offline and does not register host startup entries or background tasks. (build 2)

### Fixes and under the hood

- **Quill Weather has its own icon.** It used to ship a byte-identical copy of Quill Radio's broadcast-wave icon, carried over when the app was scaffolded, so two different products wore one face in the taskbar, in Alt+Tab and in the tray. Quill Weather's icon is now a sun behind a cloud on a sky-blue tile -- the same rounded shape and amber accent as the rest of the QuillVille family, with its own silhouette and its own colour.
- **The book is generated from the lessons** (`docs/tutorials.md`, GATE-TUTDOC).

## [2.2.0] - 2026-08-12

2.2.0 was never published, so everything that had accumulated under "Unreleased" is part of it rather than a release after it. The headline: the alert watch now covers **every** place you have saved rather than only your primary one, the app is delivered on the shared QuillVille Runtime with two much lighter downloads, and everything Quill Weather says now reaches a braille display as well as speech.

### Added

- **Weather Guardian now watches every place you have saved, not just one.** Before this, the alert watch covered your primary location and nothing else, so a warning for your workplace, your daughter's town, or the house you are travelling to went unheard. Now, with no extra setup, monitoring covers every location in your list -- home, work, and family all at once. Each place is checked on the same schedule, and each new alert is spoken with its place named ("A Tornado Warning is in effect for Tucson, Arizona"), plays the alert sound, and drops its own tray notification, so you always know *where* as well as *what*. When monitoring starts, Quill Weather speaks a single warm summary across all of them instead of one line per place -- for example, "3 places: Tucson, Boston, and Reno. All clear right now." The status line, the Start/Stop announcements, and the main window all say either the one place's name or "for 3 places". Fine-grained per-location picking (watch these three, skip that one) is still to come; today it is all of them.
- **The user guide and release notes are finally reachable from inside the app.** Quill Weather's installer has always shipped both documents next to the program, and nothing in the app could open them -- the Help menu offered only Check for Updates and About. **Help > User Guide** and **Help > Release Notes** now open them in your browser, so you can read them with the screen-reader navigation you already know, with no internet connection needed. (The same fix reaches the other QuillVille apps: running any of them from a source checkout used to find no documentation at all, because the app looked for it in a folder layout that stopped existing when the apps moved into one repository.)
- **A QuillVille menu -- every app in the family is one menu away.** Quill Weather carries a top-level **QuillVille** menu listing the other apps in the family ("Open QUILL", "Open Quill Radio"), each opening in its own window. The same menu, in the same place, appears in every QuillVille app, so moving around the suite becomes muscle memory instead of a hunt. The system tray menu offers the same list.
- **If a companion app is not installed yet, Quill Weather offers to get it.** Choosing "Open QUILL" or "Open Quill Radio" used to dead-end at "not installed". Now Quill Weather asks warmly -- "Quill Radio isn't installed yet. It's a free companion app that works hand in hand with this one. Would you like to download and install it now?" -- and, if you say yes, downloads and verifies it in the background, then opens it. If the download cannot be reached, it offers the web release page instead. Nothing is downloaded without your yes.
- **Announcements now reach your braille display, not just your speech.** Everything Quill Weather tells you -- a new warning, the all-clear, "monitoring on for 3 places", a setting you just changed -- is written to a connected braille display as well as spoken. Previously the standalone apps sent announcements to speech only, so a braille reader with speech turned down received nothing at all. Two refinements keep the display readable rather than frantic: a **burst of different messages settles into one write** instead of flashing past faster than fingers can follow (the first message writes through immediately, so nothing feels delayed), and an **error is held on the display** rather than being wiped by the next routine message. Braille is written through your screen reader, so it works wherever NVDA or JAWS is driving the display; Narrator has no braille call here because it brailles the notification Quill Weather already posts.
- **One announcement service behind every message.** All of Quill Weather's spoken messages now travel through the same shared announcement plumbing QUILL uses, so a message reaches speech, braille, the status line, and the accessibility test capture together instead of speech alone. A failure on one channel -- a display unplugged mid-sentence, a screen reader that went away -- takes down only that channel; you still hear the message. The related preferences (whether to braille announcements at all, the braille style, how long an identical repeat is suppressed, whether errors stick, and whether apps play sound cues) live in QUILL's Preferences and are shared: set them once in QUILL and Quill Weather follows, because the apps share one settings store on the same machine.
- **The QuillVille Runtime -- install Python once, and every Quill app starts instantly.** Every QuillVille app (QUILL, Quill Radio, Quill Weather, and QUILL Audio Studio) now shares one Python runtime, the QuillVille Runtime, installed once per user and reused by all of them. Install it a single time and every app you add afterward launches immediately. The runtime is reference-counted: it is removed only when the last app that needs it is uninstalled. Alongside the existing full portable and full installer builds, two new lightweight editions arrive that ride the shared runtime:
  - **Companion edition** (`Quill-Weather-Companion-<version>.zip`, about 2 MB) -- feather-light: just the app and its docs. The first time you launch it, if the QuillVille Runtime is not already installed, it offers to download and install it (about 230 MB, once) with a fully accessible progress bar; after that, this app and every other QuillVille app start instantly.
  - **Thin installer** (the `-Lite` setup) -- a tiny installer that downloads the shared runtime only if it is not already present, then installs the app.
  - The **full portable** edition (`Quill-Weather-Portable-<version>.zip`, about 82 MB) is fully self-contained: it runs from a USB stick with no installation and no internet, bundling a genuine, unmodified copy of Python. Weather is a small app, so this build is already compact. The **full installer** (`Quill-Weather-Setup-Shared-<version>.exe`) installs the shared runtime, if it is not already present, plus the app.
- **Accessible runtime downloads.** Whenever the QuillVille Runtime is downloaded -- by an installer or by an app's own first launch -- it shows a fully accessible progress bar that works with NVDA, JAWS, and Narrator, announcing progress as a percentage.
- **Fewer antivirus false positives.** The app's launcher is now a genuine, tiny native program, and the bundled Python is the official unmodified build. Earlier versions used a renamed and modified copy of Python's `pythonw.exe` as the launcher, which some antivirus tools flagged as a false positive. That pattern is completely gone, so the Quill apps are far less likely to be flagged.

### Changed

- **Quill Weather's download is less than half the size it was.** The portable ZIP dropped from about 176 MB to 79 MB, and the installer from about 123 MB to 52 MB. The build was quietly carrying libraries Quill Weather never runs -- a translation build tool, a PDF stack, data-science and video libraries -- pulled in by a broad packaging rule rather than by anything the app does. They are gone. Nothing was removed from the app itself.
- **Updates now come from one shared release feed, with each app taking only its own.** Quill Weather's **Help > Check for Updates...** looks at the single Quill release feed but reads only the Quill Weather downloads from it, so a Quill Radio release is never mistaken for a Quill Weather one. Each app in the family still updates entirely on its own schedule -- this only changes where the update is looked up, not who decides when you update.
- **Reaching the other apps moved from the File menu to the QuillVille menu.** "Open QUILL" and "Open Quill Radio" are no longer File-menu items; they live in the new top-level **QuillVille** menu (and in the tray menu, as before). The File menu now holds just **Minimize to Tray** and **Exit**.

### Also in 2.2.0: standing on its own

The work below was written up on 2026-07-23 as its own release before 2.2.0 was held back. It never shipped separately, so it is part of this release too: the QUILL weather feature set as a self-contained, screen-reader-first Windows app. Quill Weather began inside Quill Radio's Weather menu; 2.2.0 is the moment it stands on its own, with its own process, tray icon, installer, and update feed. It carries the same version number as Quill Radio because the two run the exact same weather code, but they release independently.

- Standalone Quill Weather app: a small home window (monitoring status plus Open Weather Center, Toggle Monitoring, and Add Location buttons), a menu bar, a system tray, and single-instance behavior (IPC slot `weather`) so it runs alongside QUILL, Quill Radio, and QUILL Audio Studio.
- Weather Monitoring (Weather Guardian): watches your location's official National Weather Service watches, warnings, and advisories and speaks each new one the instant it is issued, interrupting speech for the most serious events (tornado, flash flood) and announcing the all-clear. Keeps watching while minimized to the tray, resumes on launch, and drops a tray notification for each new alert; it checks as often as once a minute while a warning is live and eases off when the sky clears.
- Alerts even when nothing is running: closing the window keeps the watch going in the tray; Options > Start Quill Weather with Windows begins the watch at sign-in with no window; and Options > Check for alerts in the background registers a Windows scheduled task that checks on your interval and raises a toast even with no Quill Weather process running.
- The Weather Center (Weather Now, Ctrl+Shift+W): active alerts with full official instructions, a warm current-conditions paragraph, an hour-by-hour forecast, the National Weather Service period forecast, and an extended daily outlook of up to 16 days -- all arrow-navigable, copyable text written for speech. Includes moon phase and illumination (computed locally), and a two-clock time summary that grounds a far-off forecast in local time here and there plus when the reading was taken.
- Quick Weather (Ctrl+Shift+Q): a one-line spoken summary of your primary location without opening a window. Active Alerts (Weather menu) opens the Weather Center with focus already on the alerts list.
- A configurable alert sounder: silence it, choose your own `.wav` (with Play and Use Default), and set how many times it repeats (1 to 10). Test Alert rehearses the whole experience -- words, sound, tray toast, and alert window -- clearly marked as a test, sending nothing over the internet.
- Global show/hide hotkey Ctrl+Alt+Shift+W: a system-wide chord that hides the window to the tray (monitoring keeps running) or restores and focuses it, from any app, speaking "hidden to the tray" or "shown". Unique to Quill Weather within the family (QUILL uses Ctrl+Alt+Shift+Q, Quill Radio uses Ctrl+Alt+Shift+R); Windows-only and best-effort.
- Feature customization (Options > Customize Features...): switch whole areas -- Alert Monitoring, NOAA Weather Radio -- on or off, removing their menus.
- Sibling interoperability: QuillVille > Open Quill Radio and QuillVille > Open QUILL (also in the tray) launch a sibling in its own window; on one machine all apps share a data store, so a location saved in one is there in the others.
- Your local NOAA Weather Radio: finds the transmitter covering your saved location and, with Quill Radio installed for playback, plays it; the full directory (1,035 transmitters) ships inside the app for offline lookup.
- Independent distribution and updates: its own installer, portable build, and update feed. Help > Check for Updates knows whether you run the installer or the portable build and downloads the matching one.
