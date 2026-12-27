# Screen-reader sign-off: Quill Weather 3.2.3 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build, this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner's go, in their words, on 2026-12-27: "get the recommendations
added and increase version numbers if code changed, like weather 3.23".
Weather fixes go straight to Stable; the Beta soak is bypassed, as for
3.2.0, 3.2.1 and 3.2.2.

The build is the signed one built from main at commit a13e6aaa4 (version
3.2.3 build 1, tag quill-weather-v3.2.3-build.1, feed 3.2.3+1). What it
changes since 3.2.2, from a tester's report:

- **Next hour speaks in clock times.** "The first partial forecast period",
  "the period already in progress" and "the final period" are gone. Next
  hour names the window, the 15 minutes under way now, the first wet period
  and the last one by clock time in the place's own time zone, with the
  minutes from now beside them. The sums and the logic do not change.
- **Volunteer gauges name their source.** The nearby CoCoRaHS gauge list in
  Recent Rain ends with a source line in the same style as NOAA's.

Automated checks on this build's source: Weather's core, UI and app tests
with the Weather F1 help audit, release build numbers, tests/unit/release,
the What's New tests and site links (1,204 passed; the one failure, a
missing QuillVille 1.1.0+1 row in the shipped-update-readers table, was
already on main and was fixed there before this build was pushed),
GATE-SIBVER, GATE-VC, the docs-artifact check and platform_report (72 of 73
before that row landed). The Setup and every executable and library in its
payload and in the portable zip (81 files) were verified Authenticode
Valid, and the Setup is timestamped. quill-app-version.ini reads 3.2.3+1.
The portable starts, and File, Exit closes it with exit code 0 and nothing
left running.
