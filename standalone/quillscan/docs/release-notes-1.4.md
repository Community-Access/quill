# QUILL Scan 1.4.0 release notes

Development review, build 1. Not a released installer.

## Mark just what you want

When Windows is running the validated wxPython 4.4 or newer runtime, you can
check photos to import or pages to read, reread or export. Tab into the list,
move with the arrows, and use Space to check or uncheck any combination.
Check All, Clear Checks and Invert Checks work across the list. Review the
read-only summary and confirm before anything starts. Earlier runtimes keep
their established chooser.

## Read again without losing your work

Batch > Read selected pages now accepts explicitly chosen completed pages.
A retry is held for your review; your original OCR and current edited text
are not overwritten. Read all waiting pages and the background queue keep
their usual waiting-page behavior. Exported selected pages keep original
document order and existing image or corrected-text rules.

Connected-phone photo import retains checks only for exactly matching photo
metadata when refreshed. Newly offered photos are unchecked and need an
explicit import. Phone originals are never changed. The normal copy limit
and local copy retention rules still apply.

## Experimental: Business Cards to Contacts

Off by default. Enable Scan > Experimental Features, then Page > Business
Cards to Contacts (Ctrl+Alt+B). Read up to ten separate cards locally from a
flatbed scan or selected photo/page; Scan independently rectifies and orients
each and offers OCR suggestions and QR contact fields. Review every contact
with the keyboard, rotate, undo or rescan, and approve or skip each. Add Back
explicitly pairs a second image of the same card; orient each side separately
and review the combined suggestions again. Export reviewed contacts to vCard
3.0 or 4.0 without overwriting files, then import manually in your contact
application.

Detection, orientation, contact-field accuracy and actual importer acceptance
are experimental. No AI uploads, direct contact writes, automatic import or
sensitive Card sides decoding. Give feedback through QUILL support only when
you choose, without card images or contact details.

## Updates

The installer runs quietly, and after Install and restart now a small window
tells you what the update is doing, step by step.


## A newer toolkit, and two fixes

- QUILL Scan is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close QUILL Scan from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.

## Compatibility and verification

The new native checked-list interaction is gated to Windows and wxPython
4.4 or newer. Earlier builds retain the existing accessible selection
workflow. The normal bounds on phone import, source retention, local OCR,
cancellation, export formats, blank pages, and overwrite confirmation are
unchanged. F1 and the keyboard reference cover the new controls. Hosted
Windows packaging and real JAWS, NVDA and connected-device acceptance must
be confirmed before release.
