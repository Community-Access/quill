# Quill Weather User Guide

Quill Weather is a small, standalone, screen-reader-first weather app. This guide
covers what is specific to the standalone app; the weather features themselves
are the same ones documented in the Quill Radio User Guide's Weather section
(they share the code).

## Starting the app

Launch **Quill Weather** from the Start Menu, or run `QuillWeather.exe` from the
portable folder. On first run there is no saved location yet, so the window
opens with focus on a line called **Getting started**, which reads "No weather
location yet. Add Location (Ctrl+Alt+Shift+L) finds a place anywhere in the world by ZIP code,
city or address, over the internet." Choose **Weather menu > Add Location...**
(or the **Add Location...** button, Alt+A) and search by ZIP code, city,
county, or address. The line goes away once you have a place, and the window
then opens on **Open Weather Center**.

The main window is small on purpose -- a status line telling you whether
monitoring is on, and buttons for **Open Weather Center**, **Toggle
Monitoring**, and **Add Location**. Everything else is on the menu bar.

## The window, the tray, and starting at login

Quill Weather is built to keep running.

- **Minimize to Tray** (File menu, or Ctrl+W) tucks the window into the system
  tray; monitoring keeps going.
- **A key to show and hide Quill Weather from anywhere.** You can choose one
  key that works from any program, even when Quill Weather does not have focus.
  Press it once to hide the window to the tray (monitoring keeps running); press
  it again to bring the window back and focus it. Quill Weather says "hidden to
  the tray" or "shown" so you know which happened, and you never have to go
  looking for the tray icon.

  There is no key until you choose one. Open **File > Show and Hide Key...**
  (Ctrl+Alt+Shift+H), type the key you want, and press Enter. Leave the box
  empty for no key. If another QuillVille app already uses the key you type,
  Quill Weather tells you whose it is and lets you try another, so the apps
  never fight over a key. If some other program already has it, Quill Weather
  says so and keeps the key you had. It is Windows-only, and the tray icon
  always works too.

  If you used an earlier version, you may remember Ctrl+Alt+Shift+W doing this.
  Other QuillVille apps use that key, so it is off now. Quill Weather tells you
  once, the first time you start it after updating.
- By default, **closing the window** also goes to the tray rather than quitting
  (so a stray Alt+F4 does not end your watch). Only **Exit** (File menu or the
  tray) truly quits. You can change this in **Options > Close button keeps
  monitoring in the tray**.
- **Options > Start Quill Weather with Windows** launches the app at sign-in.
  Pair it with **Options > Start minimized to the tray** and it comes up already
  watching, with no window.
- **Options > Check for alerts in the background (even when Quill Weather is
  closed)** registers a Windows scheduled task that checks for new alerts on
  your monitor interval and shows a toast if it finds one -- so you are covered
  even with no Quill Weather process running at all.

## The system tray menu

Quill Weather's icon is a gold sun behind a white cloud, on a sky-blue tile. If
you have used an earlier build, this is new: Quill Weather used to share Quill
Radio's broadcast-wave icon, so on a desktop with both installed the two looked
identical in the tray and in the taskbar. Every app in the family now has its
own - the same rounded tile shape and the same gold accent throughout, but its
own colour and its own picture each.

Right-click the tray icon (or use the Applications key) for: the current
monitoring status, **Open Weather Center**, **Quick Weather**, **Start/Stop
Monitoring**, **Open Quill Radio**, **Open QUILL**, **Show**, and **Exit**.
Left-double-click the icon to bring the window back.

## Weather Monitoring (Weather Guardian)

**Weather menu > Start Weather Monitoring** (Ctrl+Alt+Shift+M) watches your saved
locations' official alerts and speaks each new one as it is issued, with a system
-tray notification and the alert sounder. **Pause Alert Checks** snoozes it
without turning it off. See **Settings** for the alert sounder controls (on/off,
your own sound file with a Play button, and how many times it repeats), and
**Weather menu > Test Alert** to preview the whole experience.

**Every place you have saved is watched, not just one.** You do not have to
choose or configure anything: if you have added home, work, and your daughter's
town, all three are covered. Each place is checked on the same schedule, and each
new alert names its place when it is spoken and in its tray notification, so you
always know where as well as what. When monitoring starts you hear one combined
summary rather than a line per place -- for example, "3 places: Tucson, Boston,
and Reno. All clear right now." The status line and the main window say either
the one place's name or "for 3 places". (You can switch places off, snooze them
and more in **Alert Choices**, below.)

### How do I know alerts are working?

Silence from a weather watcher can mean two very different things: there are no
alerts, or Quill Weather could not reach the National Weather Service. Quill
Weather tells them apart, and it never says all clear after a check that failed.

- **Weather menu > Alert Feed Status** (Ctrl+Alt+Shift+R) opens a report you can read
  with the arrow keys and copy. For each place you watch it gives the state (working,
  having trouble, cannot be reached, not checked yet), the last successful check, the
  last attempt, what went wrong in plain words, and the last alerts the service
  provided. Alerts from before a failed check are marked **last known**. When a place
  is covered by Environment Canada or MET Norway, the report says which service had
  trouble, and a place no service covers is listed as such.
- If checks keep failing for about ten minutes (sooner while an alert is active), you
  hear once: "Quill Weather cannot reach the National Weather Service. Alerts may be
  missing. The last successful check was at 3:12 PM, and it found no alerts." You are
  reminded only after about half an hour of still failing, and told once when it
  recovers. The background check says the same with a notification, and the tray
  tooltip shows the state.
- When monitoring starts, a place that could not be checked is named as unchecked
  instead of being counted as clear.
- In Safe Mode the report says network checks are off. That is a choice you made,
  not a service problem.

### Choosing which alerts and places

**Weather menu > Alert Choices** (Ctrl+Alt+Shift+C) decides which places Weather
Guardian watches, which alerts it tells you about, and how. If you never open it,
nothing changes: every saved place is watched and you are told about every alert,
as before. The window has four pages, and a Preview and a Test Alert button below
them.

- **Which alerts.** Pick **Everything**, **Essentials** (tornado, severe
  thunderstorm and flash flood warnings, and anything Extreme), **Safety** (all
  warnings, and Extreme or Severe watches), or **Custom**. Custom lets you pick
  categories (Tornado, Severe thunderstorm, Flash flood and flood, Winter weather,
  Heat and cold, Wind, Fire weather, Hurricane and tropical, Coastal and marine,
  Air quality, Other), include or skip single alert types, and narrow by kind
  (warnings, watches, advisories, statements) and by the National Weather Service
  severity, with a "this severity and above" shortcut.
- **Extreme alerts are always told** unless you turn that off, and turning it off
  asks you first. Nothing you choose hides an Extreme alert by accident.
- **Places.** Each row says its own state, like "Home, watched" or "Cabin, not
  watched, switched off". Space switches the focused place; Watch All, Watch None
  and Invert change them together. A place can be **snoozed** for 1, 4 or 12 hours
  or until tomorrow morning (you are told when the snooze ends), **watched until**
  a date and time while otherwise off, such as a trip (it stops by itself and says
  so once), given a **schedule** like Mon-Fri 08:00-18:00, and put in **groups**
  such as Family or Travel that you can watch or stop watching together. A
  snoozed place, or one outside its schedule, is still checked, but stays quiet
  like quiet hours. **Weather > Watch This Place** (Ctrl+Alt+Shift+U) and the tray's
  **Watched Places** submenu switch places without opening the window.
- **How you are told.** For the alerts you chose: as before (interrupt for urgent
  alerts, speak the rest), speak and interrupt, speak quietly, sound only, or show
  in the list only. Each severity can have its own sound file.
- **Quiet hours.** Between the times you set, nothing below Extreme is spoken or
  sounded. Extreme alerts still break through, and you can turn that off after a
  plain warning that nothing at all would then be spoken, tornado warnings
  included. The same rule applies to snoozed places and places outside their
  schedule.

**Nothing is lost.** An alert your choices keep quiet still appears in Active
Alerts and in Alert Feed Status, which says how many were hidden by your settings.
The start-watching summary says which places are not watched and why. Every save
says one sentence, such as "Watching 3 of 5 places. Cabin is snoozed until 6 PM.
Telling you about tornado, severe thunderstorm and flash flood warnings, and
anything Extreme."

## Customizing features

**Options > Customize Features...** lists the app's switchable areas -- **Alert
Monitoring** and **NOAA Weather Radio** (from the National Oceanic and Atmospheric
Administration, NOAA) -- each with a short description.
Unchecking one removes its menu items the next time you open Quill Weather, so
you can trim the app to just what you use. (This is the same customization Quill
Radio offers.)

## Quillins

**Quillins** -- QUILL's small, sandboxed, permission-gated add-ons -- are not
loaded by Quill Weather yet, and this release has no Quillins menu. The groundwork
is there: a Quillin can declare that it targets Quill Weather, and the bundled
`weather-extra-alerts` sample shows the idea, an additional alert source whose
alerts would be merged into the ones Weather Monitoring already watches. Until
Quill Weather loads them, that sample does nothing here, and every alert you hear
comes from the National Weather Service.

## How Quill Weather talks to you

Everything Quill Weather tells you -- a new warning, the all-clear, "monitoring
on for 3 places", a setting you just saved -- goes out on more than one channel
at the same time, so you receive it the way you actually read.

- **Speech.** Your screen reader speaks it. Urgent messages interrupt whatever
  is being read; routine confirmations wait their turn.
- **Braille.** The same message is written to a connected braille display. If
  you keep speech turned down and read by touch, you no longer miss Quill
  Weather's messages -- earlier versions spoke only. Two things keep the display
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

## Where Quill Weather's own sounds play

Quill Weather makes short sounds of its own, such as the one that marks a new weather alert. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns Quill Weather's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Options > App Sounds** has a check mark that shows whether they are on.
- **Options > App Sounds Play On... (Ctrl+Shift+S)** lets you pick where they play:
  - **System default**. This is where it starts. The sounds go where Windows sends sound.
  - **None (no sounds)**. Quill Weather makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and Quill Weather tells you once. When the device comes back, the sounds go back to it by themselves.

This changes Quill Weather only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved. A weather alert is still spoken when its sound is off.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and Quill Weather plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## Reaching the other apps

Quill Weather and the other QuillVille apps are separate apps that can open each
other. The top-level **QuillVille** menu (Alt+Q) lists the others, and each opens
in its own window; if it is already running, it simply comes to the front. Every
row has its own letter, so Alt+Q and then one letter opens an app with nothing
held down:

- **Open QUILL**: Alt+Q, then Q (or Ctrl+Alt+Shift+F7)
- **Open Quill Radio**: Alt+Q, then R (or Ctrl+Alt+Shift+F8)
- **Open Quill Converter**: Alt+Q, then V (or Ctrl+Alt+Shift+F9)
- **Open Quill Inkwell**: Alt+Q, then I (or Ctrl+Alt+Shift+F10)
- **Open QUILL Transcribe**: Alt+Q, then T (or Ctrl+Alt+Shift+F11). QUILL
  Transcribe, new in November 2026, types what you say into any
  program.

For example, to dictate a note about tomorrow's forecast into your email, press
Ctrl+Alt+Shift+F11 to open QUILL Transcribe, then go to your email and press its
start and stop key (Alt+Shift+Backslash unless you changed it). Every
QuillVille app carries the same menu in the same place, so getting from one to
another is the same keystrokes everywhere.

The tray menu offers a shorter list: **Open QUILL**, **Open Quill Radio** and
**Open QUILL Transcribe**.

If the app you pick is not installed yet, Quill Weather does not just tell you
so. It asks whether you would like to download and install it, and if you say
yes it fetches and verifies it in the background and opens it when it is ready.
If the download cannot be reached, it offers the web release page instead.
Nothing is downloaded without your yes.

On the same machine all three apps share one data store, so a location you saved
in one is there in the others.

## Editions and the QuillVille Runtime

Quill Weather shares one Python runtime -- the **QuillVille Runtime** -- with
every other QuillVille app (QUILL, Quill Radio, and QUILL Audio Studio). It is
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
  entry and an uninstaller.

Both downloads include the runtime they need and work without a first-launch
runtime download. The portable launcher also stays offline if its bundled
runtime is damaged: extract a fresh copy to repair it.

The installed copy can start with Windows in the tray and register a scheduled
background alert check through the Options menu. A portable copy does neither:
those choices would leave startup entries or scheduled tasks on the host PC, so
Weather explains that installation is required and leaves its menu checks off.

**Help > Activity...** (Shift+F9) shows recent results and any available
retry. **Help > Repeat Last Result** (F9) speaks the latest important result
again. These commands use the same result history as the other Quill apps.

**A note on antivirus:** the app's launcher is now a genuine, tiny native
program, and the bundled Python is the official unmodified build. Earlier
versions used a renamed and modified copy of Python's `pythonw.exe` as the
launcher, which some antivirus tools flagged as a false positive. That pattern
is gone, so the Quill apps are far less likely to be flagged.

## Help

**Help > User Guide** opens this document, and **Help > Release Notes** opens the
notes for the version you are running. Both ship inside Quill Weather, so they
work with no internet connection. They open in your browser, which means you can
read them with the screen-reader navigation you already know -- headings, links,
and find-in-page.

**Help > Product Requirements... (Alt+Shift+F1)** opens the Product Requirements
document the same way. It is the roadmap: what Quill Weather is for, what it does
today, and what later releases add, such as spoken weather with its own voices
and choosing exactly which saved places the alert watch covers. Alt+Shift+F1 is
the same key Quill Radio and Quill Converter use for their own.

**Help > Command Palette... (Ctrl+Shift+P)** finds any Quill Weather command by
name. Type a few letters and the list narrows; each row shows the command's key,
so it also teaches you the key for next time. For example, press Ctrl+Shift+P,
type `quick`, and the list narrows to **Weather: Quick Weather**; press Enter and
you hear the one-line summary, exactly as if you had pressed Ctrl+Shift+Q.
Escape closes the palette without running anything. It lists only Quill
Weather's own commands, not those of the other QuillVille apps.

**Help > What's New (Ctrl+Shift+F1)** opens Quill Weather's changelog in your
browser: what changed in the version you have, grouped by subject. Every
QuillVille app has the same door on the same key.

## Tutorials

**Help > Tutorials... (Ctrl+Alt+F1)** opens 11 guided tutorials -- 60 steps,
about 47 minutes of material -- covering every feature Quill Weather has, in the order somebody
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

**The contents.** Three tracks, in teaching order. Each row says how many
steps it has, roughly how long it takes, and whether you have finished it. The
filter box narrows the list -- every word you type has to appear somewhere in a
tutorial -- and typing **here** narrows it to the tutorials about the window you
came from.

**Your place is kept.** Close a lesson half way through and it opens there
again. Finishing one is remembered separately from where you are in it. **Forget
my progress** clears the lot and changes nothing else. Nothing about your
progress leaves this computer.

**Reading rather than doing.** **Read it all** shows a whole tutorial as one
page of text, and **The whole book as a document** opens all 11 of them as
one page -- generated from the same lessons the window teaches from, so the two
cannot disagree. It ships as `docs/tutorials.md` beside this guide. The document states the
keys the app ships with; only the window can know the ones you rebound.

## Updating

Help > About shows your version with a build number, such as 3.0.0 (build 1). The
build number tells you which build of a version you have: when a fix comes out
without a new version number, it is a newer build, and Check for Updates offers it.

**Help > Check for Updates** knows whether you run the installer or the portable
build and downloads the matching one. Each QuillVille product has its own signed
release feed, and Weather looks only at Weather's download, so a Radio release
can never be offered as a Weather update. Weather updates on its own schedule,
separate from Radio. Because the QuillVille Runtime is shared, an app update is
usually just the small app itself; the large runtime is downloaded only when a
new one is required, and again with a fully accessible progress bar.

**Help > Release Channel...** chooses Stable, Beta or Dev for Weather. Opening
it changes nothing. A move to Beta or Dev explains the risk and saves a copy
of Weather's settings before anything changes. Weather is in the first release
wave: different products can follow different channels together, and this one
Weather installation has one active channel at a time.

## Asking the AI about the weather

Quill Weather can ask an AI (artificial intelligence) about your forecast, if you want it to. Nothing
is sent anywhere until you press one of these keys, and nothing runs on a timer.
The menu is called AI, and Alt+I opens it (Alt+A is still the Add Location
button).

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
AI, your ChatGPT plan, GitHub Copilot, Codex, or your own OpenAI or Gemini key.
Quill Weather signs in on its own, as "QUILL Weather". Signing in here does not
sign in QUILL or any other app, and signing in somewhere else does not sign in
Quill Weather. If you already use your own key in QUILL, its provider and model
are copied over once, so you do not have to set them again. The key itself
stays in the Windows credential store.

**The AI line.** The main window has a read-only line under the buttons that
says which AI is in use, like "AI: ChatGPT plan". Tab to it and press Enter to
open Choose Your AI.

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

## Weather features -- full reference

This is the full reference for the weather features, shared by the standalone
**Quill Weather** app and Quill Radio's **Weather** menu (they run the same
code). It brings official weather to you as clear, screen-reader-first
text: current conditions, the forecast, an extended daily outlook, and -- most
importantly -- active watches, warnings, and advisories for the places you care
about. **Forecasts and current conditions work worldwide.** Alerts come from the
service that covers your place, with nothing to set up: the **National Weather
Service** for the United States, **Environment Canada** for Canada, **MET
Norway** for Norway, and **MeteoAlarm** for most of the rest of Europe. The hourly forecast is for the United States only. For a place
that none of these covers, Quill Weather says so plainly. It does not say "no
alerts", because it cannot know.

Everything comes from free, no-account, no-key sources: the **National Weather
Service** (api.weather.gov) for observations, the forecast, and US alerts;
**Environment Canada** (api.weather.gc.ca) for Canadian alerts; **MET Norway**
(api.met.no) for Norwegian alerts; the **Storm Prediction Center** and the
**National Hurricane Center** for severe storm outlooks and tropical storms;
**Open-Meteo** for the extended daily outlook, the air-quality index, UV and
usual temperatures; and **OpenStreetMap** for searching locations. A service is
asked only about places it covers. Nothing is sent anywhere except your request
for weather at a place you choose.

### A safety note first

Quill Weather is an **additional** accessible weather tool. Delivery can be
delayed or interrupted by network, device, or provider problems. Do not rely on
it as your only source of emergency information. Keep a NOAA Weather Radio,
Wireless Emergency Alerts, and local emergency instructions as your primary
safety channels.

### Adding a location

1. Open the **Weather** menu and choose **Add Location...** (or open **Weather
   Now...** and press the **Add Location** button).
2. Type a **ZIP code**, a **city and state** (`Tucson, AZ`), a **county name**,
   or an **address**, then press **Search**. (You can also type exact
   **coordinates** like `32.2, -110.9`.)
3. A **Results** list appears. Because a search can match more than one place --
   there are Springfields in Illinois, Missouri, and more -- you **arrow to the
   right one and press Add Selected**. Optionally give it a friendly **name**
   like `Home` or `Mom's` first.
4. The first location you add becomes your primary location. Add as many as you
   like and switch between them with the **Location** chooser in Weather Now.

**Watching a whole zone or county.** Instead of a place, you can type a National
Weather Service **zone code** (a forecast zone such as `MDZ013`) or a **county
code** (such as `MDC031`) in the same box. The code is two letters for the
state, then Z for a zone or C for a county, then three digits. Search shows the
one area it names, for example "Montgomery, MD (county MDC031)". Add it like
any place. Its alerts are then the ones issued for the whole zone or county,
rather than for a point, which matters near a boundary. The forecast and
observations use the middle of the area. If the Weather Service does not know the
code, Quill Weather says so and saves nothing. Zones and counties are in the United
States only.

The friendly name is what Weather uses in Current conditions, Quick Weather,
local time, the Location chooser, and spoken monitoring messages. For example,
save two places as **Home** and **Summer Home** and each report names the place
you chose. Leave the name blank to use the search result's place name.

**Removing a location:** in Weather Now, select it in the Location chooser and
press **Remove Location** (or the **Delete** key).

### Weather Now

**Weather menu > Weather Now...** (or **Ctrl+Shift+W**) opens the Weather
Center. It reads top to bottom in priority order:

1. **Active Alerts** -- a list of any watches, warnings, and advisories, most
   severe first. Arrow through them; the full official text, including the
   **instructions**, appears in the read-only box just below (so you can read
   and copy it). When there are no alerts, that box is hidden, so you don't stop
   on an empty field.
2. **Current conditions** -- a complete, warm paragraph from the nearest
   station: temperature, feels-like, sky, humidity, dew point, wind and gusts,
   cloud cover, barometric pressure, visibility, chance of precipitation,
   sunrise, sunset, the ultraviolet index, and air quality. Every value is
   written out for speech, and the observation time is shown in the location's
   own time zone. You choose which of these details appear in Settings. After it,
   Weather Now adds what has something to say: today's UV, when today is
   warmer or colder than usual, a severe storm outlook when one covers you, and
   a tropical storm when one is near. See "More from the forecasters", below.
3. **Forecast** -- the National Weather Service period forecast ("This
   Afternoon", "Tonight", ...). Arrow the list; each period's full detailed
   text appears below, led by its day and temperature so it stands alone.
4. **Daily outlook (extended)** -- an at-a-glance list reaching about 10 days
   out (up to 16), each day a friendly line: "Monday, July 20: Clear. High 98,
   low 75 degrees. Sunrise 5:42 AM, sunset 7:38 PM." Arrow the list to read each
   day in the detail box below.
5. A **status line** naming the National Weather Service office and the
   observation station, so you always know where the data came from.

Press **Refresh** at any time to pull the latest. **Close** leaves any radio
you are playing untouched.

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

You choose what that line includes in Settings.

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

All three come from one Open-Meteo request. The same lines are added to the end
of the current conditions in Weather Now, and you can turn each one off in
Settings.

### Weather Around Me

**Weather menu > Weather Around Me...** (or **Ctrl+Shift+R**, R for radar) is a
spoken stand-in for radar. Quill Weather checks the current weather at the eight
compass points about 25 and 50 miles from your primary location, all in one
request, and opens a short report you can read with the arrow keys:

> Dry here now.
> Rain 25 miles west, moving toward you.
> Snow 50 miles east, moving away.
> Dry in every other direction.

The direction it is heading comes from the wind at each of those places, so the
report ends by saying it is a rough guide. **Copy** puts the whole report and the
data credit on the clipboard.

### Report Fields

**Weather menu > Report Fields...** (or **Ctrl+Shift+E**) adds extra details from
Open-Meteo to the end of the current conditions in Weather Now, such as wind
gusts, snow on the ground, the freezing level, thunderstorm energy (CAPE), soil
moisture or sunlight strength. Choose a field in **Field to add** and press
**Add**. The fields you have added are listed in the order they are read. Use
**Move Up**, **Move Down** and **Remove** on the selected one. **Meaning**,
after those buttons, says what the chosen field means. Each value is said in your units, for
example "Wind gusts: 22 miles per hour."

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
day's weather for any saved place, read like the current report. Type a date in
the **Date** field and press Enter. The field is plain text, not a calendar, and
it understands:

- `2011-03-14`, `14 March 2011`, `March 14, 2011`
- `3/14/2011`, in the order your system writes dates (month first or day first).
  Quill Weather says which order it read, and a date only one order allows, such
  as `14/3/2011`, is read that way.
- `yesterday`, `3 days ago`, `last week`, `last month`, `a year ago today`
- a year alone, such as `2011`, or a month and year, such as `March 2011`, which
  lists every day in it under **Days in this span**. Press Enter on a day to open
  it.

If a date cannot be used, Quill Weather says why and keeps what you typed: it is
in the future, it is before 1940 (where the history starts), or it was not
understood. A date in the last 5 days works, and Quill Weather says it uses
Open-Meteo's recent data, because the archive runs about 5 days behind.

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

**Place** chooses another saved place for the same date. **Recent dates** lists
the last 10 dates you looked at, with their places; press Enter on one to open
it again. **Copy Day** puts the day, every hour and the data credits on the
clipboard. **Save Range...** saves every day between two dates as a spreadsheet
file (CSV) or as plain text, in your units, with the credits at the end.

### Weather History

**Weather menu > Weather History...** (or **Ctrl+Shift+T**) looks up the weather
of the past for any saved place. In **Look up**, choose one of three kinds:

- **On this day, over the years**: today's date in each of the last 20 years (set
  **Years to look back**, from 1 to 85).
- **Another date, over the years**: choose the **Month** and **Day**.
- **A date range**: type the **From** and **To** dates as year-month-day, for
  example 2024-06-01. A range can be up to a year.

Only the fields the chosen kind uses are shown. Press **Look Up** (or Enter).

**Go to Date...** (or **Ctrl+G**) opens Weather on a Past Date for the day chosen
in Day by day, or for today, and pressing Enter on a day does the same.

The **Summary** says what the numbers mean, in plain words. For example:

> November 27 in Tucson. Today's forecast high of 77 degrees is 7 degrees above
> the 1991 to 2020 normal of 70 at Tucson International Airport, where the normal
> low is 44. Records at Tucson International Airport since 1946: warmest high 92
> in 2017, coldest low 26 in 1984. Rain or snow fell on this date in 3 of 19
> years.

**Day by day** lists every day found, newest first, with its conditions, high,
low and precipitation. **Copy** puts the summary, every day as a sentence and the
data credits on the clipboard.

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
  are never part of the default summary. United States only.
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
well under that: it saves what it fetches for good, asks for one day per year rather than
whole decades, and if Open-Meteo asks it to slow down, it waits before asking again and says so.
The same credits are in Help > About Quill Weather.

### Active Alerts

**Weather menu > Active Alerts...** opens Weather Now with focus already on the
alerts list, so you can review warnings with the fewest keystrokes.

### Settings

**Weather menu > Settings...** controls:

- **Units** -- temperature in Fahrenheit or Celsius; wind in miles per hour,
  kilometers per hour, knots, or meters per second. Until you choose a wind unit,
  it follows the country of the first place you save, the unit that country's own
  forecasters use: meters per second in Norway, Sweden, Finland, Denmark, Iceland,
  Estonia, Latvia, Lithuania, Russia, Ukraine, Belarus, China, Japan, South Korea
  and the Netherlands; miles per hour in the United States and the United Kingdom;
  kilometers per hour everywhere else. Quill Weather says which when it sets it.
  Once you choose a unit here, a new place never changes it, and settings saved by
  an earlier version count as your choice. Every wind speed, from every source, is
  said with its unit in words ("12 meters per second"). Temperature stays
  Fahrenheit until you change it.
- **Forecast periods to show** and **Extended daily outlook (days)** -- how much
  of the forecast and outlook Weather Now lists (0 days turns the outlook off).
- **Hourly forecast (hours)** -- how many hours of the hour-by-hour forecast the
  Weather Center lists (0 turns it off).
- **Current-conditions details to include** -- a checkbox for each of feels-like,
  humidity, dew point, wind and gusts, cloud cover, pressure, visibility, chance
  of precipitation, sunrise and sunset, **moon phase, moonrise and moonset**, the
  ultraviolet index, air quality, and the **current local time at the location**.
  Temperature and the sky condition always show. Five more checkboxes cover the
  next-hours lines and the rest: rain or snow starting soon, the next four hours
  at a glance, daylight today against yesterday, pollen (Europe only), and sea
  conditions (coastal places only).
- **Alert severity to show** -- everything, or only Moderate and above, Severe
  and above, and so on -- plus a list of specific **event names to hide** (one
  per line).
- **Alert sound** -- turn the sound on or off, **Choose** your own `.wav` (with a
  **Play** button to hear it and **Use Default** to go back), and set how many
  times it plays for each alert (1 to 10). Play uses the sound and the count
  as they are in the window, before you save. Press Play again, or Escape, to
  stop it, repeats and all; Escape then leaves the window open. Closing Weather
  Settings stops it too.
- **Refresh interval** -- how often Weather Now refreshes (never faster than the
  minimum the National Weather Service, NWS, recommends).
- **Quick Weather line** -- turn feels-like temperature, wind, humidity, the
  active-alert count, and data age on or off.

### The hourly forecast, the moon, and local time

Weather Now (and the Weather Center) show three more things:

- **Hourly forecast** -- an **Hourly forecast** list you arrow through, giving the
  temperature, sky, and chance of precipitation for each coming hour (from the NWS
  hourly product). Set its length, or turn it off, in Settings.
- **The moon** -- current conditions and every day of the outlook include the
  moon's phase, how full it is (percent illuminated), and that day's moonrise and
  moonset -- all computed on your own machine, no extra internet lookup.
- **Two clocks and a check time** -- the report leads with a plain-spoken time
  summary: the current local day and time in the place you searched, the current
  local time **where you are**, and **when the reading was taken** ("checked just
  now", or the exact minute in your own time for an older reading). For example:
  "Right now it is Thursday, April 27, 9:51 AM in Tucson, Arizona, and 6:51 AM
  where you are. This reading was checked just now." When you and the place you
  searched are in the same time zone, it says so once instead of repeating the
  clock. Turn the local-time line off in Settings if you prefer.

### Weather monitoring (Weather Guardian)

**Weather menu > Start Weather Monitoring** (or **Ctrl+Alt+Shift+M**) watches your
saved locations' official watches, warnings, and advisories and **speaks each new
one the moment it is issued** -- with interrupting speech for the most serious
events (tornado, flash flood) -- and tells you when they all clear. It also drops
a notification in the system tray for each new alert, so you can see it there.

- **Every saved location is watched at once**, with no setup: home, work, and
  family are all covered. Each alert names its place when it is spoken and in its
  tray notification. Starting the watch speaks a single combined summary across
  the places ("3 places: Tucson, Boston, and Reno. All clear right now."), and
  turning it off or reading the status line says either the one place's name or
  "for 3 places". Choosing a subset of your saved places is in **Alert Choices**.
- It keeps working while the app is **minimized to the tray**, and it starts
  again automatically the next time you launch (choose **Stop Weather Monitoring**
  to turn it off for good).
- While a warning is active it checks much more often (as fast as once a minute)
  so you hear about changes quickly, then eases back when the weather clears.
- **Weather menu > Pause Alert Checks** snoozes it temporarily without turning it
  off; the same item then reads **Resume Alert Checks**.

### Test Alert

**Weather menu > Test Alert** shows you exactly what a real alert is like -- the
spoken words, the sound (using your sound settings), a system-tray notification,
and the alert window -- all clearly marked as a **test** and dismissable with OK.
It sends nothing over the internet and does not touch your real monitoring.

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

- **Weather menu > Listen to your Local NOAA Weather Radio** -- one keypress
  plays the transmitter covering your saved Weather location: your county's
  transmitter first, or the nearest one whose coverage includes you. If you
  have not set a Weather location yet, it tells you how instead of failing
  silently. Once playing, it is a normal station -- favorite it, record it,
  schedule it.
- **Weather menu > Update NOAA Weather Radio Directory** -- pull the newest
  directory on demand. It fetches off the UI (user interface) thread, announces the result,
  and on failure leaves your existing data untouched. The complete directory
  ships inside the app (1,035 transmitters across every state and territory),
  so browsing and the local lookup work even fully offline; an update simply
  layers fresher data on top, and the bundled copy always remains as the
  floor. Off in Safe Mode.
- **In Quill Radio, Browse Stations > Weather / NOAA** -- the same directory as
  a browsable state-by-state tree; see the Station menu chapter of the Quill
  Radio User Guide. Quill Weather itself has no Browse Stations window.

The audio stream is a companion to the text weather above, not a replacement
for a dedicated NOAA Weather Radio receiver with alert tones.

### What's coming later

This release shows weather as **text**, watches your saved places for alerts in
the background, and streams NOAA Weather Radio audio. Later phases add spoken
weather with its own voices and interruption rules per feed and per alert,
continuously generated weather channels, and choosing exactly which of your saved
places the alert watch covers. See the Product Requirements document
(Help > Product Requirements) for the full roadmap.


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
