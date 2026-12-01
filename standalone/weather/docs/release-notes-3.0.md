# Quill Weather 3.0 — Release Notes

*Version 3.0.0 (build 1), Quill Weather's first public release. Earlier 2.x and 3.0.0 Dev downloads were development previews. Help > About shows the exact build you have.*

## Updating a development preview

The November 28, 29 and 30 previews use the same signed feed format and can select the matching 3.0.0 installer or portable ZIP with **Help > Check for Updates** (Ctrl+Alt+U). The first signed listing is on Beta: previews on Dev or Beta can receive it; copies set to Stable can use the direct downloads while Stable feed promotion awaits its screen-reader sign-off. **Help > Release Channel** shows your current channel.

The actual updater code shipped in all three previews was checked, and its portable data preservation, failed-start rollback and installer helper were exercised in disposable folders. This is verification of the update mechanism, not a screen-reader sign-off of the Weather application.

**For the November 28 and 29 previews, update manually if your Windows user name or Weather folder contains accented or other non-English characters.** Their helper predates the UTF-8 folder-name fix, which is present in the November 30 preview and 3.0.0. Keep a backup and run one update at a time.

For a manual installed update, close Weather and run the new installer over the same installation. For a manual portable update, back up the whole old folder, extract the new ZIP into a new folder, and copy your existing `data` folder into the new `QuillWeather` folder before starting it. Check your places, settings and alert choices before discarding the old copy. [Downloads, release notes and checksums](https://github.com/Community-Access/quill/releases/tag/quill-weather-v3.0.0-build.1).

Quill Weather watches the sky for you and speaks up when it matters. It is built for screen-reader use: every report is plain text you can read with the arrow keys, every command has a key and a name in the Command Palette, and everything it says also reaches a braille display.

The most important change in this release is trust. Quill Weather now tells "there are no alerts" apart from "I could not reach the service", lets you choose which places and which alerts you hear about, and gets alerts for Canada, Norway and most of Europe as well as the United States.

## The weather is the first thing you see

- **The main window is a readable forecast**, with active alerts first, then current conditions and forecasts. Its Location box (Alt+L) switches places without changing your primary place. Ctrl+Page Up and Ctrl+Page Down move between places; F5 refreshes. Places and watch commands live on the menu bar, and Ctrl+Comma opens Settings.
- **Settings are grouped by task**, including the report, Quick Weather, alerts and sounds. Each group has a spoken name. You can choose to start on the report, in the Weather Center, or in the tray. Quick Weather now gives a result or a plain-language failure, including when Weather is in the tray. App Sounds On is a switch, while App Sounds Play On chooses the sound device.
- **An alert you have never been told about opens a Weather Alert window**, even if it was issued while Weather was closed or the app is in the tray. The sound plays; the window comes forward with focus in a large read-only field containing the issuer's full text. Previous and Next move between several alerts, Copy takes the whole alert, and Close or Escape dismisses the window without stopping the watch. An alert already told in an earlier session is named in the start summary instead of interrupting you again. Alert Choices, filters, quiet hours and snoozes still apply. Test Alert opens the same window with a clearly marked sample.
- **Shared reading windows are larger and word-wrapped.** The answer to Ask, F1 help, tutorials, About and update details show more text as you arrow down, and their fields have spoken names.
- **First-run Ask takes one choice and one sign-in.** Choose Your AI opens when no AI is set up; the recommended model is saved before the first question. Weather's alert watch itself never uses AI.
- **Starting and returning are reliable.** A second launch brings the running copy forward; one click on the tray icon restores it with focus. A bare US ZIP search lists real postcodes first and names each country. The QuillVille cross-app menu, its open-app shortcuts and the tray's other-app links are gone; feature hand-offs such as NOAA Weather Radio to Quill Radio remain.

## Alerts you can trust

- **"No alerts" is never confused with "could not reach the service".** If checks keep failing for about ten minutes, Quill Weather says so once, with the time of the last good check, and says once when it recovers. **Weather > Alert Feed Status** (Ctrl+Alt+8) is a report, with Copy, of how the feed is doing for each place you watch.
- **Alert Choices** (Ctrl+Alt+Shift+C) lets you switch places on or off and pick Everything, Essentials, Safety or your own alerts by category, kind and severity, with a way to hear each one (speak and interrupt, speak quietly, sound only, or list only) and quiet hours. If you never open it, nothing changes, and Extreme alerts always get through unless you turn that off.
- **Snooze, schedule and group places.** Snooze a place for 1, 4 or 12 hours or until tomorrow morning, watch it until a date and time, give it a schedule such as weekdays 8 to 6, or group places such as Family and Travel. **Watch This Place** (Ctrl+Alt+Shift+U) and the tray's Watched Places submenu switch places quickly.
- **Weather Guardian watches every saved place**, names the place in each alert, and gives one summary when monitoring starts.
- **Canada, Norway and Europe.** Places in Canada (Environment Canada), Norway (MET Norway) and most of Europe (MeteoAlarm) get their own services' alerts, with no setup or account. A place no service covers is told so, never shown as all clear.
- **Watch a whole US zone or county.** In Add Location, type a code such as MDZ013 or MDC031 to get the alerts issued for the whole area.

## Weather reports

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

## History

- **Weather on a Past Date** (Ctrl+Alt+D) shows any day since 1940 for a saved place, hour by hour, and how it compared with normal. Type the date in plain words, such as March 14, 2011 or 3 days ago, and move by day, week, month or year with the keys it describes.
- **Weather History** (Ctrl+Shift+T) says how today's date, or any date or range up to 85 years back, compares with normal and what the records are, from NOAA station records and Copernicus ERA5.

## Everyday use

- **Before your first place**, the window says how to add one, with the key.
- **Settings keep Save and Cancel in view** on a small or high-magnification screen, **Remove Location asks first** (default No), and a failed refresh says what the window is still showing and when it was checked.
- **Help > Tutorials** (Ctrl+Alt+F1) holds guided lessons; **Command Palette** (Ctrl+Shift+P) finds any command by name; **Activity** (Shift+F9) lists recent results and **Repeat Last Result** (F9) says the latest again; F1 in any window explains it.
- **Your own sounds, where you want them.** **Options > App Sounds Play On** (Ctrl+Shift+S) sends Weather's sounds to the system default, any sound card or headset by name, or nowhere; Alt+Shift+M turns them off and on.
- **No system-wide show and hide key** until you choose one, under File > Show and Hide Key.

## AI, when you ask for it

The AI menu (Alt+I) does nothing until you use it.

- **Should I Go Out?** (Ctrl+Shift+G) answers in plain words from the forecast for your primary place. Any active alert comes first, in the Weather Service's own words; the AI never rewords one.
- **Ask** (Ctrl+Shift+8) lets you ask about the forecast. Your place's name goes with the question, never its coordinates.
- **Choose Your AI** (Ctrl+Shift+F8) picks the free AI, your ChatGPT subscription (Alt+F5) or your own key (Alt+F2).
- Text only: no radar or maps. The alert watch never uses AI, and Safe Mode turns every AI command off.

## Two complete editions

- **The installer** runs per user with no administrator prompt and includes the runtime it needs. **The portable ZIP** keeps settings and places in its own `data` folder. Both include the program and runtime; weather reports and alerts need an internet connection.
- **Check for Updates** offers a portable copy the portable ZIP and an installed copy the installer.
- A portable copy never adds a Windows startup entry or a background task; install Weather to use those two Windows features.
- Text stays sharp at 125, 150 and 200 percent display scaling, and Weather has its own sun-and-cloud icon.

## Download and install

- `Quill-Weather-Portable-3.0.0.zip`: extract it and run `QuillWeather\QuillWeather.exe` from the extracted folder.
- `Quill-Weather-Setup-Shared-3.0.0.exe`: run the installer for a Start Menu entry, uninstaller and shared QuillVille Runtime.

Quill Weather and Quill Radio share weather code but update independently. For setup and everyday use, open **Help > User Guide**. For the complete record, open **Help > What's New**.

## Known limits

- Weather Around Me is a rough guide, not radar. History before 1940 is not available, and station records and normals are US only.
- Pollen is Europe only; the zone and county codes are US only.
- Quill Weather does not host Quillins yet, so it loads no Quillin alert sources.
