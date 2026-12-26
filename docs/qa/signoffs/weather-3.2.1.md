# Screen-reader sign-off: Quill Weather 3.2.1 (build 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-25

## Notes

The owner's go, in their words, on 2026-12-25: "Get the new Weather build
published once the new work that is in pr committed and admin merged and get
it golden ... we need to fix this urgently." Asked whether 3.2.1 should also
carry the nearby CoCoRaHS gauges (#5197), the owner answered "Rebuild as
3.2.1 build 2". Weather fixes go straight to Stable; Beta is bypassed, as
for 3.2.0. Build 1 was never listed in a feed, and build 2 replaces it.

The build is the signed one built from main at commit a05242029 (version
3.2.1 build 2, tag quill-weather-v3.2.1-build.2, feed 3.2.1+2). What it
brings since 3.2.0:

- **Recent Rain** leads with the place, the amount, the 24-hour window and
  the local time it ended. It prefers NOAA's gauge-informed 24-hour estimate
  and labels the radar-only fallback, time mismatches, missing values and
  unavailable older data (#5181).
- **Rain Details** and **Copy Rain Details**, below the Recent Rain report,
  name the source, product, times, coordinates and units, and offer a
  24-hour window ending at 7 a.m.
- **Nearby volunteer rain gauges**: for a place in the United States,
  Recent Rain lists up to three CoCoRaHS gauges within about 25 miles,
  labelled separately from NOAA's estimate (#5197). Only the state and
  dates are sent; it is off in Safe Mode.

Automated checks on this build's source: Weather's tests (Recent Rain,
CoCoRaHS and the Weather dialog suites), the network egress audit, the
Weather F1 help audit, the documented-menus check for Weather, the upgrade
path tests and the What's New size check. The Setup and every program file
(.exe and .dll) in the portable zip were verified Authenticode Valid and
timestamped, and QuillVille's own download check passed on both.
