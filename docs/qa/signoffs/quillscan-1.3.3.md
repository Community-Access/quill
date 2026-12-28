# Screen-reader sign-off: QUILL Scan 1.3.3 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build by the release process; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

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
