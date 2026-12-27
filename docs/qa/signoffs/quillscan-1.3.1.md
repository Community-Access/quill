# Screen-reader sign-off: QUILL Scan 1.3.1 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: not retested for this build; this sheet records the owner's approval, not a new screen-reader pass

Date: 2026-12-27

## Notes

The owner gave the go in their own words on 2026-12-27: "yes, publish
1.3.1". QUILL Scan 1.3.1 goes straight to Stable. Beta is bypassed, as it
was for 1.3.0.

This is a fix release. The build is the signed one made from main at commit
54dad9b62: version 1.3.1 build 1, tag quill-quillscan-v1.3.1-build.1, feed
version 1.3.1+1. The fix is commit 5370c762e.

What it fixes since 1.3.0:

- **F5 with no scanner.** In 1.3.0, F5 said only "That is not available
  right now" whenever no scanner was chosen, even with Get pages from set to
  Pictures or PDFs on this computer, so a user without a scanner could not
  open a PDF with F5. F5 now follows Get pages from: the file chooser, the
  camera or the phone, and with the flatbed it looks for a scanner.
- **A route with no scanner.** When none is found, and wherever Scan says no
  scanner was found, it adds: "PDFs, pictures and documents open without a
  scanner: choose Batch, Add files (Ctrl+Shift+O)."

Automated checks on this build's source:

- Scan's tests, including the F5 and no-scanner cases.
- Scan's F1 help audit and the documented-chord checks.
- The release build numbers, GATE-SIBVER and the version consistency check.
- The What's New size check, the site links and the site docs sync.
- The docs-artifact check.
- platform_report: 73 of 73 gates passed.

Checks on the built files:

- The Setup and every program file (.exe and .dll) in the installer payload
  and in the portable zip, 68 in each, are verified Authenticode Valid. The
  Setup is signed by Jeffrey Bishop and timestamped, its uninstaller was
  signed during the compile, and 65 programs are signed by Jeffrey Bishop;
  the three Visual C++ runtime DLLs keep Microsoft's valid signature.
- quill-app-version.ini reads 1.3.1 and 1.3.1+1.
- The portable copy, unzipped to a fresh folder, opened and closed with exit
  code 0 and left nothing running.
- QuillVille's own download check passed on both files.
