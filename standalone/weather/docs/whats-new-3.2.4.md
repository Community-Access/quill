# What's new in Quill Weather 3.2.4

You live up a mountain, and the temperature Quill Weather gave you came from an airport in the valley. In Quill Weather 3.2.4 current conditions come from a station that suits your place, and you hear where it is and how high. Your places, alert choices and settings carry over when you update.

## Where the reading was taken

Quill Weather now looks at up to four nearby National Weather Service stations, weighs how far away each one is and how much higher or lower it sits than your place, and uses the best one with a reading from the last hour. It never mixes readings from two stations. The weather report, Current conditions and the home brief then say, for example:

"Observed at Asheville Regional Airport (KAVL), December 27 at 2:08 PM (National Weather Service). About 27.4 miles from the selected location. Station elevation 2,165 feet. About 4,232 feet lower than the selected location's estimated terrain elevation (Open-Meteo)."

Distances and heights follow your units. An old reading says "This is an older observation, not a fresh reading.", and a figure from the forecast model is always called an estimate, never a measurement.

## Rain, snow and liquid equivalent

NOAA's estimate in **Recent Rain**, and a volunteer gauge's daily total, are the liquid equivalent: rain plus melted snow and ice. So Recent Rain now says "Gauge-informed NOAA MRMS estimate: about 0.42 inches of liquid-equivalent precipitation in the 24 hours ending 7:00 AM Eastern time on December 27, 2026." instead of calling it rain.

In build 3, every Recent Rain line starts with the NOAA estimate it comes from, "Gauge-informed NOAA MRMS estimate" or "Radar-only NOAA MRMS estimate", so a line heard on its own still says which it is. The numbers have not changed.

Each nearby CoCoRaHS volunteer gauge gives its new snowfall separately, for example "Total liquid-equivalent precipitation: 0.42 inches. New snowfall depth: 3.5 inches. New snow water equivalent: 0.38 inches." When the observer did not measure snow you hear "New snowfall depth: not reported.", which never means no snow fell.

## Faster to install (build 2)

Quill Weather now puts about 2,400 files on your computer instead of about 9,200, and the portable copy holds about 2,200 instead of about 11,800, so it installs and unpacks several times faster. Installing it over an older version, or unzipping a new portable copy over an old one, also removes the files the older version left behind. Your places and settings are not touched.

## Also in this update

- **Help > What's New (Ctrl+Shift+F1) always opens.** The installer always puts the changelog in place now, and if your copy has none, it opens the Quill Weather changelog on quillforall.org and says so.
- **Back Up Family Settings and Restore Family Settings** are in the File menu now (Ctrl+Shift+F10 and Ctrl+Shift+F11), as in Quill Radio, QUILL Cast, QUILL Player and QUILL Scan. One file holds the settings of every QUILL app on this computer, Quill Weather's places, alert choices and watched places among them, for moving to a new computer; the user guide's Moving to a new computer section says how.

For every change, open Help > Release Notes (Ctrl+Alt+R). To learn the app, open Help > User Guide (Ctrl+Alt+G) or read the [Quill Weather user guide](https://www.quillforall.org/docs/weather-userguide.html). If you get stuck, Help > Get Help from Support (Ctrl+Alt+F2) reaches a person, or write to support@community-access.org.
