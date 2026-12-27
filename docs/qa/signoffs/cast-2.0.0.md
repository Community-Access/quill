# Screen-reader sign-off: QUILL Cast 2.0.0 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner gave the go in their own words on 2026-12-27: "release quill cast
and quill radio". QUILL Cast 2.0.0 goes straight to Stable. Beta is
bypassed, as it was for Quill Weather and QUILL Scan.

This is the first QUILL Cast release on the family's signed v2 update feed.
The build is the signed one made from main at commit c50713667: version
2.0.0 build 1, tag quill-cast-v2.0.0-build.1, feed version 2.0.0+1. Copies
of the earlier QUILL Cast 1.0.0 looked for updates in a repository that no
longer exists, so those listeners install 2.0.0 by hand.

What it brings is in the QUILL Cast 2.0 release notes
(standalone/cast/docs/release-notes-2.0.md).

Fixed in this build since the last test round:

- Cast no longer crashes as it closes: a timer that picks up episode links
  outlived the main window.
- The command line is quiet: the group boxes' controls belong to their box,
  and focus waits until a window is on screen.

Checks on the built files:

- The Setup, its uninstaller and every program file (.exe and .dll) in the
  installer and in the portable zip are signed by Jeffrey Bishop, verified
  Authenticode Valid and timestamped.
- The portable copy started from a fresh unzip and closed with Podcasts >
  Exit three times, each with exit code 0 and nothing left running.
- quill-app-version.ini reads version 2.0.0, build 2.0.0+1.
