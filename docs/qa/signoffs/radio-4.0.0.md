# Screen-reader sign-off: Quill Radio 4.0.0 (build 3)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner gave the go in their own words on 2026-12-27: "release quill cast
and quill radio". Quill Radio 4.0.0 goes straight to Stable. Beta is
bypassed, as it was for Quill Weather and QUILL Scan.

The build is the signed one made from main at commit e88ea7fe9: version
4.0.0 build 3, tag quill-radio-v4.0.0-build.3, feed version 4.0.0+3. It
replaces Quill Radio 3.0.4 on Stable.

What it brings is in the Quill Radio 4.0 release notes
(standalone/radio/docs/release-notes-4.0.md).

Checks on the built files:

- The Setup, its uninstaller and every program file (.exe and .dll) in the
  installer and in the portable zip are signed by Jeffrey Bishop, verified
  Authenticode Valid and timestamped.
- The portable copy started from a fresh unzip and closed with exit code 0
  and nothing left running.
- quill-app-version.ini reads version 4.0.0, build 4.0.0+3.
