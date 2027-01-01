# Quill Weather

Quill Weather is a free weather app for Windows, made for screen reader and
keyboard users. It reads you the weather for your places and can tell you about
new weather alerts as they are issued, even with its window closed.

It is part of the QUILL family. This folder holds version 3.2.5.

## Get Quill Weather

Download it from the
[Quill Weather download page](https://www.quillforall.org/weather/#downloads).
There are two editions, both for 64-bit Windows:

- **Installer.** Adds Quill Weather to the Start menu. It shares your places and
  settings with QUILL and Quill Radio.
- **Portable copy.** Extract the zip anywhere, such as a USB drive, and run
  `QuillWeather.exe` in its `QuillWeather` folder. Your places and settings stay
  in the `data` folder beside it.

To update, open Help > Check for Updates (Ctrl+Alt+U). Quill Weather downloads
the right edition for the copy you have.

## What it does

- **A weather report you can read with the arrow keys.** Current conditions, the
  forecast, hour by hour and day by day, with the source of the figures named.
- **Official alerts for your places.** They come from the National Weather
  Service, Environment Canada, MET Norway and MeteoAlarm. You choose which
  alerts you hear about, where, and how.
- **Monitoring from the system tray**, or a scheduled check that runs even when
  Quill Weather is closed.
- **Browse Weather Alerts.** Look up alerts for a region or any place, without
  saving it.
- **The next hour, and the last day.** Next hour gives clock times for rain and
  snow. Recent Rain says how much fell.
- **Flood risk, nearby storms, tropical systems, coastal water levels and
  aurora**, where they apply.
- **Weather history.** Look up a past date, or compare days and years.
- **Weather Around Me.** Hear how the weather differs in each direction.
- **Your NOAA Weather Radio station.** Quill Weather finds it, and Quill Radio
  can play it.
- **An optional AI menu** that answers questions about the forecast, only when
  you ask.

Everything spoken can also reach a braille display through your screen reader.

## Learn to use it

- In the app, open Help > Tutorials (Ctrl+Alt+F1).
- [User guide](docs/userguide.md)
- [Key card](docs/key-card.md)
- [Release notes for 3.2](docs/release-notes-3.2.md)
- [Changelog](docs/CHANGELOG.md)

## Get help

Open Help > Get Help from Support (Ctrl+Alt+F2), or write to
support@community-access.org.

## Run from source

Quill Weather's code lives in the `quill` package, in `quill.apps.weather`. This
folder holds its installer, entry point and documentation. From the top of the
repository, with the `quill` package's requirements installed:

```powershell
python -m quill.apps.weather
```

Add `--tray` to start hidden in the system tray.
