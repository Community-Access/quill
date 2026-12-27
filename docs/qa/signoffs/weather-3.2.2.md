# Screen-reader sign-off: Quill Weather 3.2.2 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-26

## Notes

The owner's go, in their words, on 2026-12-26: "ship 3.2.2." followed by
"weather 3.2.2". Weather fixes go straight to Stable; the Beta soak is
bypassed, as for 3.2.0 and 3.2.1.

The build is the signed one built from main at commit a0bd8a89b (version
3.2.2 build 1, tag quill-weather-v3.2.2-build.1, feed 3.2.2+1). What it
fixes since 3.2.1, from a tester's report:

- **Recent Rain answers again.** In 3.2.1 the Recent Rain request failed
  inside the app before it reached NOAA, so every place said the data was
  unavailable. It now says "No rain in the 24 hours ending ..." when NOAA
  reports none, gives the amount when rain fell, and says "unavailable"
  only when NOAA cannot be reached, with the reason.
- **Radar units.** NOAA's radar-only estimates are millimetres and are now
  read as millimetres, not inches.
- **Sources.** The source line names every provider whose figures are on
  the screen, not only the National Weather Service.

Automated checks on this build's source: Weather's tests (1,123 passed,
including the Recent Rain outcomes and a task-manager check over every
Weather task), the Weather F1 help audit, the settings documentation,
GATE-SIBVER, the docs-artifact check and platform_report at 71 of 71. The
Setup and every program file in the portable zip were verified Authenticode
Valid; the Setup is timestamped; the two Codex helpers in the shared runtime
keep OpenAI's valid signature; QuillVille's own download check passed on
both.
