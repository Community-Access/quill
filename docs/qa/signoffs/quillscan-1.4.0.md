# Screen-reader sign-off: QUILL Scan 1.4.0 (build 1)

Result: pending; development review only

No release approval or native device/screen-reader pass is recorded on this sheet.
The owner will perform the manual JAWS/NVDA review; automated Windows-native
checks and packaged testing remain required independently.

## Review checklist

- [ ] Integrated exact 1.4.0 source, including all approved work and the
  separately tracked experimental business-card feature.
- [ ] Signed Windows package and portable payload identities, installer
  version/build marker, focused tests and all required hosted checks.
- [ ] Owner manual review: with JAWS and NVDA on the final Windows wxPython
  4.4 runtime, Tab into and out of the native photo/page checked lists;
  arrow navigation, Space
  checked/unchecked announcements, non-contiguous selection, Check All,
  Clear Checks, Invert Checks, summary, focus and F1 help.
- [ ] Earlier-runtime chooser retains its accessible behavior; the gate
  does not expose an unvalidated native control.
- [ ] Real connected-phone import, refresh, cancellation, local copy limits
  and original photo retention.
- [ ] First local OCR preserves handwritten corrections while initializing
  original OCR; deliberate completed-page retry is only a candidate.
- [ ] Selected text/image export retains document order and existing blank
  page, working-image and overwrite behavior.
- [ ] Experimental Business Cards to Contacts remains off by default; verify
  intentional activation and capture of 1–10 separate cards with flatbed or
  selected photos/pages, count mismatch and uncertain detection, keyboard
  orientation/rescan/undo and per-contact approve/skip.
- [ ] Explicitly paired second sides orient independently, combined contact
  suggestions require reapproval, and existing sensitive Card sides cannot
  enter this route.
- [ ] vCard 3.0/4.0 export never overwrites a file and cannot silently write
  contacts into accounts. Verify manual imports and native importer
  compatibility separately; no claim of direct imports or AI cleanup.
- [ ] Feedback is opt-in through QUILL support and never includes card data
  or images automatically.
- [ ] Versioned What's New, guide, release notes, changelog and review
  announcement match the actual integrated feature set.
- [ ] Owner review and explicit release authorization.

This development sheet is not a substitute for a performed native acceptance
test, a signed build, or release authorization.
