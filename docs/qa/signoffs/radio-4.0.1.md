# Screen-reader sign-off: Quill Radio 4.0.1 (build 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-28

## Build 2 (2026-12-29)

The owner's go, in their words, on 2026-12-28: "yes, you can publish all
of them", after deciding to rebuild the six released apps with new build
numbers and the same versions. Straight to Stable as for build 1; the Beta
soak is bypassed.

Build 2 is the signed one built from the branch release-fix-2026-12-28 at
74195d212 (version 4.0.1 build 2, feed 4.0.1+2). It carries the smaller
install (2,409 files in the portable, with the old files removed on
update), the family backup fix (#5290: each file restores to the folder it
came from, and an ambiguous older backup is refused with nothing changed),
and the installer without a Select Components page.

Checks on build 2: Setup is Authenticode Valid; every executable and
library in the portable (98 of 98) is Authenticode Valid;
quill-app-version.ini reads 4.0.1+2. On a fresh profile the portable
opened over its startup question (Download Audiobook List); closing that
and then the Quill Radio window exited in 0.7 seconds with exit code 0 and
nothing left running.

## Notes

The owner's go, in their words, on 2026-12-27: "besides quill and quill
lite get the othersapps green but get everything to main, and when I mean
green released and in quillville and on the web site." The Beta soak is bypassed.

The build is the signed one built from main at commit f89971bac (feed 4.0.1+1).
What it changes since the last release:

- **Back Up and Restore Family Settings**, for moving to a new computer.
- **What's New and Changelog** sit side by side in the Help menu. Each
  opens this version's own page, even when the app is started by another
  QUILL app whose folder it inherits.

Checks on this build: Setup and every executable and library in the
portable (97 files) are Authenticode Valid and timestamped.
quill-app-version.ini reads 4.0.1+1. The portable starts, its Station
menu has Back Up and Restore Family Settings, its Help menu has What's
New and Changelog, and it closes with exit code 0 and no errors. What's
New finds this version's page from its own folder, and ignores a QUILL
Cast folder passed down to it.
