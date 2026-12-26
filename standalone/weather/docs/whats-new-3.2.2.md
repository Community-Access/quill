# What's new in Quill Weather 3.2.2

It hasn't rained all day and you want to be sure. In Quill Weather 3.2.2 you choose **Recent Rain** in the Show weather list and hear "No rain in the 24 hours ending 9:00 AM Eastern time." Your places, alert choices and settings carry over when you update.

## Recent Rain answers again

In 3.2.1, Recent Rain said its data was unavailable for every place, even when NOAA had answered. That is fixed. Recent Rain now gives one of three answers:

- If rain fell, how much, for example "About 0.26 inches of rain in the 24 hours ending 6:00 AM Pacific time."
- If none fell, "No rain in the 24 hours ending" and the time.
- If NOAA could not be reached, or has no estimate for your spot, "Recent rain is unavailable" and the reason. Unavailable never means it stayed dry.

Choosing a 24-hour window that ends at 7 a.m. in **Rain Details** works again too.

## Radar amounts you can believe

The radar-only amounts in Recent Rain were read in the wrong unit. On a wet day in Seattle, the 24-hour radar line said 6.80 inches when about a quarter of an inch fell. The radar figures now agree with NOAA's gauge-informed estimate and with nearby volunteer gauges. A gauge that measured nothing now says "No rain".

## Every source, named once

The last line of the weather report, and of Current conditions, used to name only the National Weather Service, even when lines above it came from Open-Meteo or the NOAA Storm Prediction Center. It now lists every source whose figures are shown, each once, for example "Sources: National Weather Service, Open-Meteo and NOAA Storm Prediction Center." It reads as plain sentences instead of fields joined by dashes.

For every change, open Help > Release Notes (Ctrl+Alt+R). To learn the app, open Help > User Guide (Ctrl+Alt+G) or read the [Quill Weather user guide](https://www.quillforall.org/docs/weather-userguide.html). If you get stuck, Help > Get Help from Support (Ctrl+Alt+F2) reaches a person, or write to support@community-access.org.
