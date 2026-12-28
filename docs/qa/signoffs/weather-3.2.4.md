# Screen-reader sign-off: Quill Weather 3.2.4 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested by the release process for this build, this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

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
