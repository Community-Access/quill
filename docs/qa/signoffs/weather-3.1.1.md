# Screen-reader sign-off: Quill Weather 3.1.1 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not named in the sign-off; the owner tested every Weather option on the signed demo build himself

Date: 2026-12-15

## Notes

The owner's sign-off, in their words, on 2026-12-15: "all weather options
were tested, we can ship and get this up to the site. publish the release and
get us golden."

Jeff tested every option on the signed 3.1.1 build himself before approving
it. The build is the signed one published on Beta (built from commit
b99ce20bb), and it fixes four problems found in 3.1.0 on the day it came out:

- **Ctrl+Comma did nothing.** It opens Weather > Settings again, and the
  menu shows the key.
- **Settings boxes read the name of the box before them.** Each box now reads
  its own label, and the Alert choices lists read only their own.
- **Alt+W was shared by the Weather and Window menus.** Weather is now Alt+A;
  Window keeps W.
- **R was shared in the Weather menu.** Find your Local NOAA Weather Radio
  Station is now L; Weather Around Me keeps R.

Automated checks on this build's source: Weather's tests, including new ones
for the Settings fixes (tests/unit/ui/weather/test_settings_311_fixes.py);
GATE-14 (access keys) and the menu access-letter check; the Weather F1 help
audit; the dialog and accessible-name inventories.
