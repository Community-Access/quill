# Screen-reader sign-off: QUILL Scan 1.3.2 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build by the release process; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner gave the go in their own words on 2026-12-27, when asked whether
to build and publish QUILL Scan 1.3.2 to Stable: "Yes, publish 1.3.2".
QUILL Scan 1.3.2 goes straight to Stable. Beta is bypassed, as it was for
1.3.0 and 1.3.1.

This is a fix release. The build is the signed one made from main at commit
f1599630d: version 1.3.2 build 1, tag quill-quillscan-v1.3.2-build.1, feed
version 1.3.2+1. The fix is commit c6ebad28b.

What it fixes since 1.3.1:

- **A PDF whose cut-down name ends in a space.** Scan names each PDF's
  working folder after the first 20 characters of its file name. For a
  user's PDF, "The Weekly Avocet - #733.pdf", those ended in a space;
  Windows made the folder without it, the first page written there failed
  with "No such file or directory", and the PDF could not be opened. The
  folder name now drops trailing spaces and dots. Kurzweil 1000 and text
  files had the same problem and are fixed with it.

Automated checks on this build's source:

- Scan's tests, the inbox folder-name tests and the PDF raster limits.
- Scan's F1 help audit and the release build numbers.
- The release tests, GATE-SIBVER and the version consistency check.
- The What's New size check, the site links and the site docs sync.
- The docs-artifact check.
- platform_report: every gate passed but release-feeds, which fails on main
  for a reason outside Scan: QUILL Player has no signed v2 feed yet.

Checks on the built files:

- The Setup and every program file (.exe and .dll) in the installer payload
  and in the portable zip, 68 in each, are verified Authenticode Valid. The
  Setup is signed by Jeffrey Bishop and timestamped, its uninstaller was
  signed during the compile, and 65 programs are signed by Jeffrey Bishop;
  the three Visual C++ runtime DLLs keep Microsoft's valid signature.
- quill-app-version.ini reads 1.3.2 and 1.3.2+1.
- The portable copy's own frozen inbox code, run on a two-page PDF named
  "The Weekly Avocet - #733.pdf", made the folder "pdf-0-The Weekly Avocet -"
  and wrote both pages into it.
- The portable copy, unzipped to a fresh folder, opened and closed with exit
  code 0 and left nothing running.
- QuillVille's own download check passed on both files.
