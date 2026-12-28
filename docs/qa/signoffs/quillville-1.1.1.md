# Screen-reader sign-off: QuillVille 1.1.1 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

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
