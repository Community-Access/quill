# Quill Weather

Accessible, screen-reader-first weather -- with background alert monitoring that watches over you -- as a standalone Windows app, from the QUILL project.

Quill Weather is not a fork. The whole application lives in the [quill](https://github.com/Community-Access/quill) package (`quill.apps.weather`) and runs the exact same weather feature code QUILL and Quill Radio use: the same National Weather Service client, the same Weather Center, the same Weather Guardian alert monitoring. This repository holds only what exists because QUILL is not in the picture: the product wrapper (entry point), the installer, and this app's own documentation. Everything shared stays upstream, so Quill Weather tracks QUILL automatically.

**Quill Weather and Quill Radio share weather code.** They are independently released and updated. Quill Weather **3.1.1** (build 1), 14 December 2026, is the current release. Install one, both, or neither. When both are installed, Quill Weather hands NOAA Weather Radio stations to Quill Radio to play, and each app has its own system-tray icon.

## What it does

- **Weather Center** -- current conditions and forecasts worldwide (the National Weather Service in the United States), an hour-by-hour forecast for the United States, an extended daily outlook (up to 16 days), air quality, sunrise/sunset, and a locally-computed **moon** almanac (phase, illumination, moonrise, moonset), all as arrow-navigable, copyable, fully spoken text.
- **Weather Guardian** -- choose which places and which alerts it tells you about in **Alert Choices**, and turn on monitoring and it watches your places' official watches, warnings, and advisories -- from the National Weather Service in the United States, Environment Canada in Canada, MET Norway in Norway and MeteoAlarm in most of Europe, with nothing to set up -- and **speaks each new one the moment it is issued**, with an attention sounder you can customize (or replace, or silence) and a Test Alert to preview the whole experience. A **severe-weather mode** checks more often while a warning is active.
- **Alerts even when nothing is running** -- Quill Weather lives in the **system tray** and keeps watching after you close the window; turn on **Start Quill Weather with Windows** and it is on guard from login; or let a scheduled background check watch with **no window open at all** and toast you when a new warning appears.
- **Your local NOAA Weather Radio** -- find and (with Quill Radio) play the transmitter covering your saved location.
- **Customize it** -- **Options > Customize Features...** turns whole areas on or off (the same customization Quill Radio has), hiding what you do not use.
- **The local time in another city** -- checking the weather somewhere far away also tells you what time it is there.
- Shares your saved locations and settings with QUILL and Quill Radio (one data store in `%APPDATA%\Quill`).

Deliberately not included: QUILL's editor, transcription and speech-synthesis stacks -- and, unlike Quill Radio, no audio playback or recording engine (so it is a much smaller download). This is the weather, and just the weather. Everything it says still reaches a braille display, and an optional AI menu answers questions about the forecast only when you ask. (NOAA Weather Radio *playback* needs Quill Radio; Quill Weather still finds your local transmitter.)

## Install

Two flavors, both on this repository's Releases page:

- **`Quill-Weather-Setup-Shared-<version>.exe`** -- the system install: its own directory, Start Menu entry, uninstaller. Uses the shared Quill data in your Windows profile, so your weather locations are the same ones QUILL and Quill Radio see.
- **`Quill-Weather-Portable-<version>.zip`** -- extract anywhere (a USB stick included) and run `QuillWeather\QuillWeather.exe`. The bundled `data` folder keeps your locations and settings inside the app folder, so the whole thing travels.

Help > Check for Updates knows which flavor you run and downloads the matching artifact directly. **Quill Weather updates independently of Quill Radio** -- updating one never touches the other.

### A note on the SmartScreen warning (unsigned builds)

These releases are not yet code-signed, so Windows SmartScreen may warn the first time you run the installer or the portable exe. Choose **More info**, then **Run anyway**. Code signing is planned.

## Run from source

```powershell
pip install .
quill-weather
# or, with the quill package already installed:
python -m quill.apps.weather
# start hidden in the tray (as run-at-login does):
python -m quill.apps.weather --tray
# or, for quick dev testing against a local QUILL checkout:
.\run-quill-weather.bat
```

## Versioning and releases

Quill Weather and Quill Radio use the same underlying weather code, but have **separate release cadences and update feeds**. The 3.2.0 source adds international alert browsing, bundled country browsing, saved-place ordering, and wider Compact formatting. See the [3.2.0 release notes](docs/release-notes-3.2.md). Quill Weather 3.1.1 makes Ctrl+Comma open Settings again, has every box in Settings read its own name, and opens the Weather menu with Alt+A, since Window keeps Alt+W. Quill Weather 3.1.0 adds the Show weather chooser, a separate Active alerts button, Weather Brief (Ctrl+Shift+B), Next hour, Recent Rain, Flood Risk, Storms Nearby, place-dependent tropical, coastal and aurora reports, the NOAA Weather Radio finder, and an Add Location that adds a single match on Enter. Quill Weather 3.0.3 adds Suggest My Location, which offers the town your internet connection is in as an approximate place you can add or ignore. 3.0.2 keeps your own AI key working when a provider retires a model, and lists only the AI Weather can use in Choose Your AI. 3.0.1 made the reports readable in braille with JAWS, named the source of every part of the report, kept Weather History in agreement with the station record, added a compact one-figure-to-a-line report (View > Compact Report), and added the billing-page help for the AI Usage window. 3.0.0 brought alert choices and feed health, alerts from Canada, Norway and Europe, weather history, Weather Around Me and more. See `docs/release-notes-3.1.md` for 3.1, `docs/release-notes-3.0.md` for every 3.0 release and `docs/CHANGELOG.md` for the full record.
