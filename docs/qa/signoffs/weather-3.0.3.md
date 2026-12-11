# Screen-reader sign-off: Quill Weather 3.0.3 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: JAWS and NVDA (on 3.0.1 build 2; no new screen-reader pass on 3.0.3)

Date: 2026-12-10

## Notes

The owner approved the Suggest My Location design (2026-12-10) and asked for it
to ship as 3.0.3, without a new hands-on screen-reader pass. Unlike 3.0.2, this
release changes Weather's own interface: a **Suggest My Location** button
(Alt+M) in Add Weather Location, a native ask-first question, and one Settings
checkbox (General, no access key: every letter in that window is taken).

What stands in for a hands-on pass:

- A desktop accessibility review of the change before merge. It found two
  buttons that could be left disabled, focus that could jump when the focused
  button was disabled, the place spoken twice, "(approximate)" saved into the
  place's name, and a Safe Mode button that disappeared from the Tab order.
  All were fixed: the Suggest button is never disabled; focus moves to the
  selected result, which the reader reads, and the app then says only where
  it came from (GATE-13); the saved name drops "(approximate)".
- tests/unit/ui/weather/test_suggest_my_location.py (21 tests): both
  services' replies, fallback, offline, busy, unusable replies, Safe Mode,
  declining, Don't ask me again, a nearby saved place, the saved name, both
  buttons staying usable, and the internet address never kept.
- GATE-14 (access keys), the Weather F1 help audit, the dialog inventory and
  the accessible-name inventory pass.

Hands-on check, 2026-12-10: the owner ran Suggest My Location on the signed
3.0.3 portable build (the question, the suggestion and adding it) and
reported that it worked. Which screen readers were used was not recorded.
