# Screen-reader sign-off: QUILL Player 1.0.0 (build 3)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner's go, in their words: "when Player is ready release it as
well", and on 2026-12-27: "besides quill and quill lite get the othersapps
green but get everything to main, and when I mean green released and in
quillville and on the web site." This is QUILL Player's first release; the
Beta soak is bypassed.

The build is the signed one built from main at commit f89971bac (version
1.0.0 build 3, feed 1.0.0+3).

Checks on this build: Setup, the portable QuillPlayer.exe, python.exe,
pythonw.exe, QuillVilleRuntime.exe and every executable and library in the
portable (82 files) are Authenticode Valid and timestamped.
quill-app-version.ini reads 1.0.0+3. The portable starts and closes with
exit code 0 and empty logs. Its Help menu has What's New and Changelog,
its File menu has Back Up and Restore Family Settings, and no menu offers
Scribe or voice control. Help > Release Channel opens and closes cleanly.
What's New finds this version's page from its own folder, and still does
with Quill Radio's or QuillVille's folder inherited.
