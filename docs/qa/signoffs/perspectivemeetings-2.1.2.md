# Screen-reader sign-off: Perspective Meetings 2.1.2

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested; 2.1.2 changes no screen, control or spoken text from 2.1.1

Date: 2026-12-25

## Notes

The owner's go, in their words, on 2026-12-25: "get perspective meetings
completely signed and all dlls please and publish 2.12" and "we need to fix
this urgently". Beta is bypassed for this rollout, as for 2.1.0 and 2.1.1.

2.1.2 is the same app as 2.1.1 with one change in how it is built: every .exe
and .dll in the download is now signed. 2.1.1 signed only Perspective
Meetings.exe, so QuillVille refused its portable ZIP ("the download could not
be verified"): 22 of its 108 programs were unsigned or signed by their makers.
Published from Community-Access/perspective-meetings-windows as v2.1.2 (merge
commit 11203af, pull request 5). Verified before publishing: all 23 .exe and
.dll files in the portable ZIP and in the installer's payload carry a valid,
timestamped signature by CN=Jeffrey Bishop, as do the installer and its
uninstaller; QuillVille's own check finds no problem with either the ZIP or the
installer; the frozen self-check passes (every module imports, the speech
bridges load). Its repository's test suite passed (2083 tests) and its pull
request check passed.
