# Screen-reader sign-off: Quill Weather 3.2.4 (build 3)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build, this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-28

## Notes

## Build 3 (2026-12-28)

The owner's go, in their words, on 2026-12-28: "get the fix written,
rerelease the fixes for quillville and weather and then keep going."
Straight to Stable as for builds 1 and 2; the Beta soak is bypassed.

Build 3 is the signed one built from release commit 6c3246734 plus only
these fixes, on the branch release-fix-2026-12-28 at 74195d212 (version
3.2.4 build 3, feed 3.2.4+3):

- Recent Rain wording (07f2ac608, 3abf36395): every Recent Rain line starts
  with the NOAA estimate it comes from, gauge-informed or radar-only.
- Family backup (#5290, 3006f7b81): a backup records which data folder each
  file came from, so same-named files restore to their own places, and an
  ambiguous older backup is refused with nothing changed.
- Installers (6d58a9d55, 56f3d4327): no Select Components page; the
  documentation choice is an ordinary checkbox on the Additional Tasks page.

Checks on build 3: Setup is Authenticode Valid; every executable and
library in the portable (82 of 82) is Authenticode Valid;
quill-app-version.ini reads 3.2.4+3. The portable has 2,207 files and the
Setup carries 2,367. The launch probe passed, What's New and the changelog
open, a test backup was written and read back, and the portable closed in
0.4 seconds in an isolated data folder.

## Build 2 (2026-12-28)

The owner's go, in their words, on 2026-12-28: "yes, drop the source copy
and get newer quillville and weather apps created with increased build
numbers for this change", then "focus on the live apps first and get them
rebuilt and uploaded." Straight to Stable as for build 1; the Beta soak is
bypassed.

Build 2 is the signed one built from main at commit 6c3246734 (version
3.2.4 build 2, feed 3.2.4+2). It changes only how the app is packaged: no
loose Python source is shipped, the portable's libraries are packed into
one archive, and installing or unzipping over an older copy removes the
files the older version left behind. The installed shared runtime goes from
about 9,180 files to about 2,330, and the portable from about 11,800 to 2,206 files. In a
timed test on the release machine the new Weather portable unpacked in
17 seconds against 87 for the old one.

Checks on build 2: Setup is Authenticode Valid; every executable and
library in the portable (81 of 81) is Authenticode Valid;
quill-app-version.ini reads 3.2.4+2. The build's own checks (runtime
inventory, portable inventory, launch probe) passed.


The owner's go, in their words, on 2026-12-27: "besides quill and quill
lite get the othersapps green but get everything to main, and when I mean
green released and in quillville and on the web site." Weather fixes go
straight to Stable; the Beta soak is bypassed, as for 3.2.0 to 3.2.3.

The build is the signed one built from main at commit f89971bac (version
3.2.4 build 1, feed 3.2.4+1). What it changes since 3.2.3:

- **Where the reading was taken.** Current conditions come from the best of
  up to four nearby National Weather Service stations, weighed by distance
  and height, and the report says the station, its distance and its
  elevation against the selected place.
- **Liquid equivalent.** Recent Rain and volunteer gauges say
  liquid-equivalent precipitation, and each gauge gives new snowfall
  separately.
- **What's New and Changelog** sit side by side in the Help menu and always
  open this version's page, or offer the changelog.
- **Back Up and Restore Family Settings** are in the File menu.

Checks on this build: Setup, the portable QuillWeather.exe and every
executable and library in the portable (81 files) and the runtime (114)
are Authenticode Valid. quill-app-version.ini reads 3.2.4+1. The portable
starts, its File menu has Back Up and Restore Family Settings, its Help
menu has What's New and Changelog, File, Exit closes it with exit code 0,
and the observation line names the station, distance and elevation. What's
New finds this version's page and the changelog from its own folder, and
still does with another app's folder inherited.
