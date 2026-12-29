# Screen-reader sign-off: QUILL Cast 2.0.1 (build 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-28

## Build 2 (2026-12-28)

The owner's go, in their words, on 2026-12-28: "yes, you can publish all
of them", after deciding to rebuild the six released apps with new build
numbers and the same versions. Straight to Stable as for build 1; the Beta
soak is bypassed.

Build 2 is the signed one built from the branch release-fix-2026-12-28 at
74195d212 (version 2.0.1 build 2, feed 2.0.1+2). It carries the smaller
install (2,679 files in the portable, with the old files removed on
update), the family backup fix (#5290: each file restores to the folder it
came from, and an ambiguous older backup is refused with nothing changed),
and the installer without a Select Components page.

Checks on build 2: Setup is Authenticode Valid; every executable and
library in the portable (154 of 154) is Authenticode Valid;
quill-app-version.ini reads 2.0.1+2. On a fresh profile the portable
opened its Welcome dialog over the QUILL Cast window; closing the dialog
and then the window exited in 1.3 seconds with exit code 0 and no errors
in the log. The first payload signing attempt failed at the signing
service and the build was redone; the files released are from the second,
fully signed build.

## Notes

The owner's go, in their words, on 2026-12-27: "besides quill and quill
lite get the othersapps green but get everything to main, and when I mean
green released and in quillville and on the web site." The Beta soak is bypassed.

The build is the signed one built from main at commit 10f1083a0 (feed 2.0.1+1).
What it changes since the last release:

- **Back Up and Restore Family Settings**, for moving to a new computer.
- **What's New and Changelog** sit side by side in the Help menu. Each
  opens this version's own page, even when the app is started by another
  QUILL app whose folder it inherits.

Checks on this build: Setup and every executable and library in the
portable (154 files) are Authenticode Valid and timestamped.
quill-app-version.ini reads 2.0.1+1. This version's What's New page is in
the portable and the installer (an earlier build of 2.0.1 that lacked it
was discarded and the build script fixed). The portable starts, its
Podcasts menu has Back Up and Restore Family Settings, its Help menu has
What's New and Changelog, and it closes with exit code 0 and no errors.
What's New finds this version's page from its own folder, and ignores a
Quill Radio folder passed down to it.
