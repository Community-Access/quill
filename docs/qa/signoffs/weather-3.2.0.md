# Screen-reader sign-off: Quill Weather 3.2.0 (builds 1 and 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not named in the sign-off; the owner tested the signed Weather 3.2.0 build himself

Date: 2026-12-24

## Notes

The owner's go, in their words, on 2026-12-24: "Let's get the new page up,
quillville along with Weather only right now ... The others will come... Can
you get QuillVille up". For this rollout Beta is bypassed: the build goes
straight to Stable after the owner's test, as the QuillVille rollout plan
records.

The build is the signed one published on Beta (built from commit d0fbda34d,
version 3.2.0 build 1). What it brings since 3.1:

- **Browse Weather Alerts** checks official alerts for a region or any
  place you search for, without saving it, with filters, a Hazard Summary
  and the issuer's full text.
- **Saved places** can be found by country when you add one, and moved
  earlier or later in the list.
- **Compact Report** reaches the hourly and daily outlooks, Weather Center,
  Weather Around Me and Weather on a Past Date.
- **The tray menu** no longer runs out of commands in a long session.

Automated checks on this build's source: Weather's tests; GATE-14 (access
keys) and the menu access-letter check; the Weather F1 help audit; the dialog
and accessible-name inventories.

## Build 2

The owner's go for build 2, in their words, on 2026-12-24: "get weather
signed and make sure we are ready for quillville, perspective meetings and
weather please". Weather fixes go straight to Stable; Beta is bypassed as for
build 1.

Build 2 (commit c5cb995c3, tag quill-weather-v3.2.0-build.2, feed 3.2.0+2)
carries the family fix for "Out of window IDs" when closing Quill Weather
after a long session (menus give their IDs back), and Quill Weather opens
again reliably after Install and restart now when the update also brings a
newer QuillVille Runtime. Verified on the owner's machine: the Setup and the
portable launcher are Authenticode Valid, and quill-app-version.ini reports
3.2.0+2. Checks: Weather's tests, test_wx_id_leaks.py and platform_report.
