# QUILL Scan development release notes

## Editable flatbed scanning workspace

This development slice connects a native scanner selector, page list and text editor to PageScan and QUILL's offline Windows OCR adapter. Scan one sheet, read or correct it in place, then scan the next without losing the previous page's selection. Save the current text or original PNG, or save and reopen all pages in a .qscan session. The shared command palette, status report and contextual help are available from the main workspace.

## Verification evidence

The Linux wxGTK launcher smoke test exercised two synthetic acquisitions with synthetic OCR, keyboard editor focus, native copy/paste and switching between edited pages. Nine focused tests covered partial acquisition errors, duplicate completion, discovery filtering, a missing or reconnected default scanner , a late OCR result, session round-trip and invalid input. The native x64 and ARM64 Windows dependency jobs verified PageScan's wheel architecture, notices and isolated import. The ARM64 job compiled pinned vendor source.

## Availability and outstanding gates

These notes describe changes under review. No public release has been published. Follow the [application packaging issue](https://github.com/Community-Access/quill/issues/3995) for current installed-launch evidence. Native dependency import covers a different step from installed application qualification. Real USB and LAN scans, offline Windows OCR on physical scans, feeder/duplex and cancellation hardware, manual assistive technology and clean Windows release qualification remain open. The current exports are page PNG and edited text. Searchable PDF, batch exports, automatic crash recovery are outside this slice.
