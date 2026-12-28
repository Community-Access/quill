# Screen-reader sign-off: QuillVille 1.1.1 (build 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-28

## Notes

## Build 2 (2026-12-28)

The owner's go, in their words, on 2026-12-28: "yes, drop the source copy
and get newer quillville and weather apps created with increased build
numbers for this change", then "focus on the live apps first and get them
rebuilt and uploaded." Straight to Stable as for build 1; the Beta soak is
bypassed.

Build 2 is the signed one built from main at commit 6c3246734 (version
1.1.1 build 2, feed 1.1.1+2). It changes only how the app is packaged: no
loose Python source is shipped, the portable's libraries are packed into
one archive, and installing or unzipping over an older copy removes the
files the older version left behind. The installed shared runtime goes from
about 9,180 files to about 2,330, and the portable from about 11,400 to 2,184 files. In a
timed test on the release machine the new Weather portable unpacked in
17 seconds against 87 for the old one.

Checks on build 2: Setup is Authenticode Valid; every executable and
library in the portable (81 of 81) is Authenticode Valid;
quill-app-version.ini reads 1.1.1+2. The build's own checks (runtime
inventory, portable inventory, launch probe) passed.


The owner's go, in their words, on 2026-12-27: "besides quill and quill
lite get the othersapps green but get everything to main, and when I mean
green released and in quillville and on the web site." The Beta soak is
bypassed, as for 1.1.0.

The build is the signed one built from main at commit f89971bac (version
1.1.1 build 1, feed 1.1.1+1). What it changes since 1.1.0:

- **Family backups restore in full**, including the fuller backups the
  QUILL apps now write, and older backups still restore.
- **Back Up writes the same fuller backup**, names the accounts to sign in
  to again, and names large folders it leaves out.
- **What's New and Changelog** sit side by side in the Help menu.

Checks on this build: Setup, the portable QuillVille.exe, python.exe,
pythonw.exe and every executable and library in the portable (81 files)
are Authenticode Valid and timestamped. quill-app-version.ini reads
1.1.1+1. The portable starts and File, Exit closes it with exit code 0 and
clean logs. It loads the live catalogue, and QUILL and QUILL Lite are not
offered. It accepts a family backup made on 2026-12-27 for restore. What's
New finds this version's page from its own folder, and still does with
another app's folder inherited.
