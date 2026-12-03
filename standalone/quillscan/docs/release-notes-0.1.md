# QUILL Scan development release notes

## Editable flatbed scanning workspace

This development slice connects a native scanner selector, page list and text editor to PageScan and QUILL's offline Windows OCR adapter. Scan one sheet, read or correct it in place, then scan the next without losing the previous page's selection. Save the current text or original PNG, or save and reopen all pages in a .qscan session. The shared command palette, status report and contextual help are available from the main workspace.

## Optional Scribe for Documents conversion

The File menu offers conversion of a selected page image or a saved document using the same Scribe sign-in and conversion dialog as QUILL and QUILL Lite. A separate confirmation identifies the material and online destination. Safe Mode blocks the command. Local OCR remains the default. A native-window test used an in-process service to check consent, cancellation, a simulated Word result, and preservation of the local page on error. Live account and service behavior still require authorized user testing.

## Verification evidence

The Linux wxGTK launcher smoke test exercised two synthetic acquisitions with synthetic OCR, keyboard editor focus, native copy/paste and switching between edited pages. Nine focused tests covered partial acquisition errors, duplicate completion, discovery filtering, a missing or reconnected default scanner , a late OCR result, session round-trip and invalid input. The Windows x64 job verified PageScan's wheel architecture, notices and isolated import. The initial x64 development installer at commit 3aebfdf passed install, launch, close, relaunch and uninstall on a clean runner. Each updated build is tested separately.

## Availability and outstanding gates

These notes describe changes under review. No public release has been published. Follow the [application packaging issue](https://github.com/Community-Access/quill/issues/3995) for current installed-launch evidence. Native dependency import covers a different step from installed application qualification. Real USB and LAN scans, offline Windows OCR on physical scans, feeder/duplex and cancellation hardware, manual assistive technology and clean Windows release qualification remain open. The current exports are page PNG and edited text. Searchable PDF, batch exports, automatic crash recovery are outside this slice.
