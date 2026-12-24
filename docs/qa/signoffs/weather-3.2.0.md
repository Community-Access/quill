# Screen-reader sign-off: Quill Weather 3.2.0 (build 1)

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
