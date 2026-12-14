# QUILL Weather 3.1: product requirements

*Implementation preview. This document proposes no public release or date.*

## Goal

Let a sighted, speech, or braille user get straight to the type of weather they want for a saved location. Keep urgent alerts easy to reach without putting the full warning before the forecast. Add local detail only where it helps.

## Main window

1. Normal Tab order is **Location**, **Show weather**, **Active alerts** when it applies, and **Weather report**. With no saved place, preserve the existing add-place flow.
2. Choose **Current conditions**, **Forecast periods**, **Hourly forecast**, **Daily outlook**, or **Next hour** in the native picker. Change the report without moving focus or reading the entire report unsolicited.
3. The native alert button exposes the matching count and most urgent event. Enter opens the issuer's text. Previous and Next navigate multiple alerts. Escape returns focus to the opener, or to a sensible fallback if that control is no longer available. Tab can bypass the alert.
4. **Weather > Active Alerts** remains available. Keep urgent announcements, existing alert controls and shortcuts, and F1 help. A failed, unsupported, or stale alert check does not report zero alerts.
5. Place changes cancel or discard late results from the old location and view. Keep the reading surface and selection stable when practical; never replace the user's text with another city's result.

6. **Weather Brief** (Ctrl+Shift+B) opens on demand for the current saved location, using the loaded report only. Summarize official alerts, current conditions, and next-hour precipitation. Mark stale or unchecked data explicitly and preserve focus and warning behavior on automatic refresh.
7. The Active Alerts dialog summarizes material changes only for a newer, explicitly linked National Weather Service alert for the same event. Keep the full issuer text, distinguish hazard end from message expiry, and never infer cancellation from a missing item.

8. **Weather > NOAA Weather Radio** reads the saved location's official county listings. Preserve frequency and county code without a stream. Only allow documented, call-sign-matched GWES audio links in the browser; keep coverage, source failure, and no verified stream distinct.

## Data and relevance

| View | Meaning and source | When to show |
|---|---|---|
| Next hour | Open-Meteo model estimates for timing, peak rate, and accumulated precipitation. | Where the forecast covers the selected place; otherwise say unavailable. |
| Recent Rain | NOAA MRMS estimated precipitation in prior periods; label time and units. | Where the observation layers cover the saved point and have fresh data. |
| Flood Risk | Location-filtered official flood alerts, then NOAA WPC outlook by place and validity period. | Separate warnings, regional outlooks, and unavailable data. |
| Tropical Systems | NHC tracked-system center distance, alongside independently location-filtered official alerts. | Show for relevant centers or applicable alerts, including inland impacts. Don't use center proximity or the cone as a forecast of local impacts. |
| Coastal Water Levels | NOAA CO-OPS station and observation versus tide prediction. | Applicable coastal stations only; no irrelevant inland stop. |
| Aurora | NOAA SWPC geographic estimate, with twilight/weather caveats. | Contextual when appreciable for the selected place; an explicit check can explain relevance or unavailability. |
| Lightning Nearby | Experimental GOES GLM satellite flashes. | No ordinary public claim before packaged data verification; a flash need not reach the ground. |
| Storms Nearby | On-demand fresh NOAA ProbSevere storm shapes for supported lower-48 locations. | Picker and menu use the same report. Show approximate present bearing/distance or overlap; differentiate unavailable and fresh no detections. Show a separate recent observed direction only when three fresh, coherently matched NOAA observations pass quality checks; suppress uncertain direction without hiding current position. No predicted heading toward the user, speed, ETA, warning, or all-clear. |

No newly required accounts, AI, or user API keys. Use the existing weather transport where possible, with timeouts, cache-age checks, safe-mode behavior, and source attribution. Forecast, observation, outlook, and warning must be separately identified. If a source cannot distinguish no match from no coverage, report unavailable rather than a false negative.

Active Alerts may highlight the issuer's timed line for an exact saved U.S. locality in a current NWS tornado or severe thunderstorm warning. Omit ambiguous, expired, zone-only, and unnamed matches. Preserve the full official text and existing announcements.

## Acceptance tests

- In Windows, use Tab, Shift+Tab, arrow keys, Enter, and Escape with no mouse. Test zero, one, and multiple alerts; verify labels and alert text with JAWS and NVDA, including a physical braille display where available.
- Verify arrowing the picker updates only the report and leaves focus on the picker. Confirm F1 on each control, keyboard shortcuts, status notifications, and predictable restoration from alert details.
- Change from Tucson to a coastal saved place during slow loading, then back. Results from the old place must not appear. Missing/no-match branches must be distinguishable, and background refresh must not steal focus.
- Test normal, Safe Mode, offline, timeout, corrupt response, stale response, unsupported coverage, and genuinely empty responses on each provider. No stale or missing data should become zero or an all-clear.
- Verify the Windows package can open Help > What's New, the guide, and release notes; HTML and EPUB render from Markdown and matching site copies are up to date. Stable pages and banners must not identify 3.1 as released prematurely.
- Keep live active storm/hurricane, real Windows screen reader and braille, and packaged lightning decoding evidence separate from synthetic fixture passes. Any unverified experimental feature stays behind its gate.

## Outside this release guarantee

No emergency instructions generated by QUILL, custom public storm warning or all-clear, invented storm arrival, automatically enabled watches, street-level flood prediction, or claims of Windows assistive-technology verification without running the tests.
