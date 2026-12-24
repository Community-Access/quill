# Screen-reader sign-off: QuillVille 1.0.0 (builds 1 and 2)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not named in the sign-off; the owner tested the signed QuillVille 1.0.0 build himself

Date: 2026-12-24

## Notes

The owner's go, in their words, on 2026-12-24: "Let's get the new page up,
quillville along with Weather only right now ... The others will come... Can
you get QuillVille up". For this rollout Beta is bypassed: the build goes
straight to Stable after the owner's test, as the QuillVille rollout plan
records.

The build is the signed one published on Beta (built from commit 771e39e74,
version 1.0.0 build 1). It is QuillVille's first release: one window that
lists the QUILL family, says which apps you have and which have something
new, and installs, opens and updates them. At launch it offers Quill Weather
alone; the other apps follow one at a time, each added to the offer without a
new QuillVille.

Automated checks on this build's source: QuillVille's tests; GATE-14 (access
keys) and the menu access-letter check; the QuillVille F1 help audit; the
dialog and accessible-name inventories; the signed-catalogue checks.

## Build 2

The owner's go for build 2, in their words, on 2026-12-24: "you may publish
and sign build 2 of quillville". Beta is bypassed as for build 1.

Build 2 (commit 86b92a27f, tag quill-quillville-v1.0.0-build.2, feed
1.0.0+2) fixes installing an app from QuillVille: the installer now runs
outside QuillVille, finishes, and reopens QuillVille when the runtime had to
be replaced; Install works after a restart without F5; menu IDs are no longer
leaked ("Out of window IDs" at exit); and Alt+R belongs to Release Notes
alone. Verified on the owner's machine: the Setup and every executable in the
portable zip are Authenticode Valid; Quill Weather 3.2.0 installed from
QuillVille both with QuillVille staying open and with the runtime replaced
(QuillVille reopened); Perspective Meetings 2.1.0 installed through the same
path. Checks: QuillVille's tests, test_wx_id_leaks.py, the menu access-letter
check, and platform_report (71 of 71 gates).
