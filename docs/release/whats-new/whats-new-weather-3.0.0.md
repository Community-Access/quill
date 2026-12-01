# What's new in Quill Weather 3.0.0

Quill Weather 3.0.0 is its first public release. It tells "no alerts" apart from "could not reach the service", lets you choose which places and alerts you hear about, and covers Canada, Norway and Europe as well as the United States.

## The forecast, first

- The main window is a readable weather report with a Location chooser (Alt+L). Ctrl+Page Up and Ctrl+Page Down switch places; Ctrl+Comma opens Settings. Settings are named groups, and you choose whether startup shows the report, the Weather Center or the tray.
- Quick Weather now speaks a result or explains why it could not get one, even from the tray. Read-only answers, F1 help, tutorials and update details have room to read line by line.
- One click on the tray icon restores the window with focus, and starting Weather a second time returns to the running copy. The QuillVille cross-app menu, open-app keys and tray links to other apps are removed; the NOAA Weather Radio hand-off remains.
- A bare US ZIP search lists real postcodes first and identifies the country. First-run Ask opens Choose Your AI, signs in once and saves a recommended model before the first question.

## Alerts you have not heard yet

- An alert already in effect when Weather starts is shown if Weather has never told you about it. The Weather Alert window also opens for new alerts while Weather is in the tray, with the issuer's complete text in a large read-only field. Previous, Next, Copy and Close are available; Escape closes it without stopping the watch. Previously told alerts are named in the start summary instead of opening again. Test Alert lets you rehearse the same window.

## Alerts you can trust

- **Alert Feed Status (Ctrl+Alt+8)** reports how the alert feed is doing for each place. If checks keep failing, Quill Weather says so once and never says all clear.
- **Alert Choices (Ctrl+Alt+Shift+C)**: switch places on or off and choose Everything, Essentials, Safety or your own alerts, with quiet hours. Snooze, schedule and group places; **Watch This Place (Ctrl+Alt+Shift+U)** switches one quickly.
- **Canada, Norway and most of Europe** get their own services' alerts, with no setup. In Add Location, type a US zone or county code such as MDZ013 to watch a whole area.

## New reports

- **Next Few Hours (Ctrl+Shift+U)**: the next four hours, rain or snow starting soon, and the daylight change.
- **Weather Around Me (Ctrl+Shift+R)**: a spoken stand-in for radar, 25 and 50 miles out in eight directions.
- **Weather on a Past Date (Ctrl+Alt+D)** and **Weather History (Ctrl+Shift+T)**: any day since 1940, and how a date compares with normal and with records.
- **Report Fields (Ctrl+Shift+E)** adds up to 21 extra details. Pollen in Europe and sea conditions on the coast appear in Weather Now.
- **Forecast Sources** has seven more commands, such as the Forecast Discussion and Severe Storm Outlook.
- **Settings you choose are kept:** Refresh every works, alert filters apply to spoken alerts, and a damaged settings file is kept and reported. The start summary never says all clear.
- **Wind starts in your country's own unit**, until you choose one in Settings.

## Everyday use

- Before your first place, the window says how to add one. Settings keep Save and Cancel in view, Remove Location asks first, and a failed refresh says what is still showing.
- **Help > Tutorials (Ctrl+Alt+F1)**: 25 guided lessons, 9 of them about the alert watch; **Command Palette (Ctrl+Shift+P)**, **Activity (Shift+F9)** and **Repeat Last Result (F9)**; F1 in any window explains it.
- **App Sounds Play On (Ctrl+Shift+S)** sends sounds to any sound card or nowhere; Alt+Shift+M turns them off and on. There is no system-wide show and hide key until you choose one.

## AI, when you ask for it

- **Should I Go Out? (Ctrl+Shift+G)** and **Ask (Ctrl+Shift+8)** answer from the forecast; **Choose Your AI (Ctrl+Shift+F8)** picks the free AI, your ChatGPT subscription or your own key. Any alert comes first, in the Weather Service's own words. Safe Mode turns every AI command off.

## Two complete editions

- The installer runs per user with no administrator prompt; the portable zip keeps its settings in its own data folder. Neither downloads anything on first launch, and Check for Updates offers the matching one.

The full release notes: Help > Release Notes. Stuck? Help > Get Help from Support, or support@community-access.org.
