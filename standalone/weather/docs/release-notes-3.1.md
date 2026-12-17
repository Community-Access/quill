# Quill Weather 3.1 — Release Notes

*Version 3.1.1 (build 1), 14 December 2026. Help > About shows the exact build you have.*

## What's fixed in 3.1.1

**Ctrl+Comma opens Settings again.** Ctrl+Comma is the key that opens the settings in every QUILL app. In 3.1.0 it did nothing in Quill Weather. Now it opens **Weather > Settings...**, and the menu shows the key beside it.

**Every setting says its own name.** In 3.1.0, moving through Settings with a screen reader could give you the name of the box before the one you were on: **Forecast periods to show** was read as "Report style", and the hourly forecast, daily outlook, refresh and alert sound boxes were off by one in the same way. Each box now reads its own label. In **Alert choices**, the alert category and alert type lists each read only their own label.

**The Weather menu opens with Alt+A.** In 3.1.0 the Weather and Window menus both used W, so Alt+W moved between them rather than opening one. Window keeps W, and Weather is now Alt+A. Inside the Weather menu, **Find your Local NOAA Weather Radio Station** is now L, because it shared R with **Weather Around Me**, which keeps R.

Nothing else changed, and everything you saved carries over. The rest of these notes describe 3.1.0, published the same day.

Quill Weather 3.1 gives the forecast its own front door. Tab from **Location** to the new **Show weather** chooser and pick current conditions, the hourly or daily forecast, or the next hour. Active alerts now wait on a button of their own, easy to find, instead of standing between you and the weather.

There is more to hear, too. Press **Ctrl+Shift+B** for a Weather Brief in one window, find your NOAA Weather Radio station by call sign and frequency, and try new local reports such as Recent Rain, Flood Risk and Storms Nearby. Adding a place now takes one Enter.

It is a free update from 3.0.x, and everything you saved carries over.

## What's new in 3.1

### Go straight to the weather you want

**Show weather.** In the main window, press Tab from **Location**, or press **Alt+S** from anywhere in the window, to reach **Show weather**. Use Up and Down Arrow to choose **Current conditions**, **Forecast periods**, **Hourly forecast**, **Daily outlook**, **Next hour**, or one of the local reports below. The report changes, but focus stays in the chooser and nothing is read at you while you choose. Press Tab to reach the **Weather report** (Alt+R) and read it line by line with the arrow keys.

The Tab order now follows the screen: **Location**, **Show weather**, **Active alerts** (only when there are alerts), **Weather report**. Shift+Tab goes back the same way.

**Alerts have their own button.** When alerts apply to your place, **Active alerts** sits between the chooser and the report and says how many there are and which is most urgent. Press Enter to read the issuer's full text, with its instructions. Use Previous and Next when several apply. Escape takes you back to the button. Or simply Tab past it to the forecast you came for. Urgent announcements and Weather Guardian still speak up on their own, as before.

**Adding a place takes one Enter.** In **Add Weather Location** (Ctrl+Alt+Shift+L), type a ZIP code or a city and press Enter. If the search finds exactly one place, it is added at once. If it finds several, arrow to the one you mean and press Enter again. Want a friendly name such as Home? Type it in **Friendly name** (Alt+N) before that Enter.

### Everything you need before you walk out the door

**Weather Brief.** Press **Ctrl+Shift+B**, or choose **Weather > Weather Brief**, for active alerts, current conditions and the next-hour precipitation forecast in one read-only window. It uses the report you already have and says plainly when part of it is unavailable or out of date; close it and press F5 for a fresh check. Escape closes it.

**Next hour.** Choose **Next hour** in Show weather for an estimate of when rain or snow may start, how heavy it may get, and how much may fall, for example "Rain possible in 25 to 40 minutes". It is a model forecast from Open-Meteo, not a countdown or a radar observation, and an unavailable forecast is said to be unavailable, never dry.

**What changed in a warning.** When the National Weather Service updates a linked alert, **Weather > Active Alerts** can lead with what is different, such as a new end time, before the full warning. When a current tornado or severe thunderstorm warning names your selected place and gives a time, that official line is shown too. Quill Weather never calculates an arrival time of its own.

### Local reports

**Recent Rain** looks backward: NOAA's radar estimate of what fell near your place in the past hour and day. Your own rain gauge may differ, and no reading is not the same as no rain.

**Flood Risk** puts any official flood alert for your place first, then the Weather Prediction Center's excessive rainfall outlook, kept separate. An outlook is advance notice for a region, not a prediction that your street will flood.

**Storms Nearby** checks, when you ask, where NOAA recently detected storm cells around a place in the lower 48 states. You might hear "Tracked storm cell about 18 miles southwest", or that a storm area overlaps your location. When three recent NOAA observations agree, a separate line says how the cell recently moved, such as "Recently moved east over about 4 minutes"; when movement is uncertain, that line is left out. The report calls itself experimental, and it means it: it does not predict a path, speed or arrival time, and "None detected nearby" is not an all-clear. Choose it in Show weather or on the **Weather** menu.

**Tropical Systems, Coastal Water Levels and Aurora** appear in Show weather only when they have something to say about the selected place, so the chooser doesn't tell Tucson the tide every morning. To check one yourself, use **Weather > Forecast Sources > Tropical Storms** (Ctrl+Alt+Shift+G), **Weather > Check Coastal Water Levels** or **Weather > Check Aurora**; each explains when a place is outside coverage or the source is unavailable. Coverage varies by source. A distance to a storm center is not a local wind or rain forecast, measured water levels are kept apart from predicted tides, and an aurora estimate still depends on darkness and cloud.

### Find your NOAA Weather Radio station

Choose **Weather > NOAA Weather Radio** to read the transmitters listed for your county, with call sign, frequency and county code. Where GWES lists a matching community stream, **Listen on GWES** opens it in your browser. If no stream is listed, the frequency is still there for your receiver. A listing is not a guarantee that you can receive the signal indoors, and it is not a substitute for official alerts.

### Weather services that wouldn't connect now do

A weather service whose address is written with capital letters now connects, and when a service's first address drops the connection, Quill Weather tries its next address, the way a web browser does.

### Not in this release

Satellite **Lightning Nearby** stays experimental and is turned off, because reading the satellite files still needs testing in the Windows build. Quill Weather also does not estimate when a storm might reach you. Either may come later, and if it does, it will say plainly what it can and cannot tell you.

Quill Weather is not an emergency service. Missing, stale or out-of-coverage data is never an all-clear; keep official alerts turned on.

## Updating to 3.1

Your places, settings, alert choices and AI setup all carry over.

- **An installed copy:** choose **Help > Check for Updates** (Ctrl+Alt+U) and accept the update. Or update by hand: use **File > Exit** first (closing the window may only send it to the tray), then run `Quill-Weather-Setup-Shared-3.1.0.exe` over your installed 3.0.x copy. It installs for your Windows user only, with no administrator prompt.
- **A portable copy:** **Help > Check for Updates** offers the portable ZIP. To update by hand, use **File > Exit**, extract `Quill-Weather-Portable-3.1.0.zip` into a new folder, copy your old `data` folder into the new `QuillWeather` folder, and start the new copy. Check your places before you delete the old folder. Do not run Setup to update a portable copy.

## System requirements

- Windows 10 or Windows 11, 64-bit.
- An internet connection for forecasts and alerts.
- Works with NVDA, JAWS and Narrator, and with a braille display through your screen reader. Everything Quill Weather says is also sent to braille.
- No account, AI or API key is needed for any weather report or alert. The AI menu is optional and does nothing until you use it.

## Download

- `Quill-Weather-Setup-Shared-3.1.0.exe`: the installer, with a Start Menu entry, an uninstaller and the shared QuillVille Runtime.
- `Quill-Weather-Portable-3.1.0.zip`: extract it and run `QuillWeather\QuillWeather.exe` from the extracted folder. Settings and places stay in its own `data` folder.

For setup and everyday use, open **Help > User Guide** (Ctrl+Alt+G). For the complete record, open **Help > What's New**. The notes for every 3.0 release are in the Quill Weather 3.0 release notes, `release-notes-3.0.html`, in the same docs folder.

Thank you to everyone who told us where they got stuck and what they wanted to hear instead. You made this a shorter walk to the forecast for everyone.
