# Screen-reader sign-off: QUILL Scan 1.3.3 (build 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build by the release process; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Build 2 (2026-12-28)

The owner's go, in their words, on 2026-12-28: "get the fix written,
rerelease the fixes for quillville and weather and then keep going." QUILL
Scan offers the same family Back Up and Restore, so it carries the same
fix. Straight to Stable as for build 1; the Beta soak is bypassed.

Build 2 is the signed one built from release commit 6c3246734 plus only
the release fixes, on the branch release-fix-2026-12-28 at 74195d212
(version 1.3.3 build 2, feed 1.3.3+2). For QUILL Scan the change is the
family backup fix (#5290, 3006f7b81): a backup records which data folder
each file came from, so same-named files restore to their own places, and
an ambiguous older backup is refused with nothing changed. QUILL Scan's
installer never had a Select Components page, so the installer change does
not alter it.

Checks on build 2: Setup is Authenticode Valid; every executable and
library in the portable (68 of 68) is Authenticode Valid;
quill-app-version.ini reads 1.3.3+2. The portable has 1,634 files and the
Setup 1,636, the same as build 1. The portable closed in 0.4 seconds with
exit code 0 in an isolated data folder.

## Notes

The owner's go, in their words, on 2026-12-27: "besides quill and quill
lite get the othersapps green but get everything to main, and when I mean
green released and in quillville and on the web site." The Beta soak is
bypassed, as for 1.3.1 and 1.3.2.

The build is the signed one built from main at commit f625c6c1e (version
1.3.3 build 1, feed 1.3.3+1). What it changes since 1.3.2:

- **Back up and restore family settings** in the File menu, for moving to
  a new computer.
- **Data folder** in Scanning options, so the shared folder can live in a
  synced folder.
- **What's New and Changelog** sit side by side in the Help menu. Each
  opens this copy's own page, even when QUILL Scan is started with another
  app's folder passed down to it.

Checks on this build: Setup, QuillScan.exe, ffmpeg.exe, ffprobe.exe and
every executable and library in the payload (68 files) are Authenticode
Valid and timestamped. quill-app-version.ini reads 1.3.3+1. The portable
starts, its menus have Back up and Restore family settings, What's new and
Changelog, and it closes with exit code 0. A 22-page newsletter PDF whose
cut-down name ends in a space opens with every page. What's New finds
this version's page and the changelog from its own folder, and still does
with Quill Weather's folder inherited.
