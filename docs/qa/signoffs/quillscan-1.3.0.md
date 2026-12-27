# Screen-reader sign-off: QUILL Scan 1.3.0 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-26

## Notes

The owner gave the go in their own words on 2026-12-26: "get scan and weather
published". QUILL Scan 1.3.0 goes straight to Stable. Beta is bypassed, as it
was for Quill Weather.

This is the first QUILL Scan release on the family's signed v2 update feed
and in QuillVille. The build is the signed one made from main at commit
719a026be: version 1.3.0 build 1, tag quill-quillscan-v1.3.0-build.1, feed
version 1.3.0+1.

What it brings since 1.2.0 is in the
QUILL Scan 1.3.0 release notes (standalone/quillscan/docs/release-notes-1.3.md):

- **Scanner profiles**: a whole way of scanning kept under one name.
- **Files with no scanner**: PDFs, multipage TIFFs, text files and Kurzweil
  1000 documents open from Batch > Add files, or from a watched folder.
- **Mail**: Review mail fields gives the sender, date and amount, each with
  the words on the page it came from.
- **A session library** you can search, back up and restore.
- **Spelling, Image menu and table review**: the same spell checker and keys
  as QUILL, a new Image menu for every picture change, and table review.
- **Keys and F1**: keys that match QUILL, and F1 help for every control.
- **Updates**: Help > Release Channel, and Check for updates reads the signed
  feed.
- **Fixed**: an update from 1.2.0 no longer waits two minutes, or puts back
  QUILL's previous version.

Automated checks on this build's source:

- Scan's tests, including the update path from 1.2.0.
- Scan's F1 help audit and the documented-chord checks.
- The release catalogue audit.
- The What's New size check.
- platform_report: every gate passed except GATE-FEED, which waits for the
  first signed quillscan feed.

Checks on the built files:

- The Setup, its uninstaller and every program file (.exe and .dll) in the
  installer and in the portable zip are signed by Jeffrey Bishop, verified
  Authenticode Valid and timestamped.
- QuillVille's own download check passed on both files.
