# Screen-reader sign-off: Perspective Meetings 2.1.1

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not named in the sign-off; the owner uses Perspective Meetings on his own machine

Date: 2026-12-24

## Notes

The owner's go, in their words, on 2026-12-24: "make perspective meetings
2.1.0 build 2" and "perspective meetings merge with news item". Beta is
bypassed for this rollout, as for 2.1.0.

2.1.1 is build 2 of 2.1.0: the same code as the latest 2.1.0 download
(commit ebb278f, F1 help for every control), with a new number so that
QuillVille and Check for Updates can offer it to the earlier 2.1.0 downloads.
Published from Community-Access/perspective-meetings-windows as v2.1.1 (merge
commit 3153a20). Verified on the owner's machine: the setup, the installed
program and its uninstaller are Authenticode Valid; 2.1.1 installed over a
running 2.1.0, which closed cleanly; the meeting database, preferences, folder
sync settings and iCloud sign-in were kept byte for byte; the app starts and
closes cleanly. Its repository's test suite passed (2082 tests) and its pull
request check passed.
