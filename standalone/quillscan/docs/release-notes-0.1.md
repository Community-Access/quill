# QUILL Scan development release notes

## Editable flatbed scanning workspace

This development slice connects a native scanner selector, page list and text editor to PageScan and QUILL's offline Windows OCR adapter. Scan one sheet, read or correct it in place, then scan the next without losing the previous page's selection. Save the current text or original PNG, or save and reopen all pages in a .qscan session. The shared command palette, status report and contextual help are available from the main workspace.

## Check and correct a page

Select a page to check its working dimensions, rotation and OCR result. Rotate the working copy, undo or reset its orientation, then retry OCR without rescanning. You can keep typing while recognition runs. Review the retry result and choose whether to replace the editor text. Both PNG export commands are local, and saving the session retains the acquired image, original OCR, edits and working state.

The Windows x64 development package recognized a generated sideways page after rotation and passed installation, two launches and uninstall. Physical scans and live screen-reader checks for this workflow remain outstanding. Per-image alt text is tracked separately in [#4032](https://github.com/Community-Access/quill/issues/4032). [Windows verification](https://github.com/Community-Access/quill/actions/runs/47402592635)

## Optional Scribe for Documents conversion

The File menu offers conversion of a selected page image or a saved document using the same Scribe sign-in and conversion dialog as QUILL and QUILL Lite. A separate confirmation identifies the material and online destination. Safe Mode blocks the command. Local OCR remains the default. A native-window test used an in-process service to check consent, cancellation, a simulated Word result, and preservation of the local page on error. Live account and service behavior still require authorized user testing.

## Verification evidence

The Linux wxGTK launcher smoke test exercised two synthetic acquisitions with synthetic OCR, keyboard editor focus, native copy/paste and switching between edited pages. Nine focused tests covered partial acquisition errors, duplicate completion, discovery filtering, a missing or reconnected default scanner , a late OCR result, session round-trip and invalid input. The Windows x64 job verified PageScan's wheel architecture, notices and isolated import. The initial x64 development installer at commit 3aebfdf passed install, launch, close, relaunch and uninstall on a clean runner. Each updated build is tested separately.

## Availability and outstanding gates

These notes describe development work. No public release has been published. Follow the [application packaging issue](https://github.com/Community-Access/quill/issues/3995) for current installed-launch evidence. Native dependency import covers a different step from installed application qualification. Real USB and LAN scans, offline Windows OCR on physical scans, feeder/duplex and cancellation hardware, manual assistive technology and clean Windows release qualification remain open. Exports include original and working PNGs, edited text, and reviewed PNG or JPEG share copies. Searchable PDF, batch exports, automatic crash recovery are outside this slice.

- Added local Safe copy to share for PNG and JPEG. Users can flatten chosen redactions, review the rendered picture and explicitly embed short or extended accessibility text in a new file. Physical scanner and live screen-reader verification remain pending.

- Added optional tray minimize and start-hidden preferences, a native Scan command menu, focus restoration and a visible-window fallback. The two options are off by default.
- Added native context menus for the scanner selector, scanned pages and recognized text. F6 reaches six status items with individual actions, copy and help.
- Added **Alternative text for page image** for the selected page: manual Concise, Short, Medium and Long / extended descriptions that are kept per page, stored in the saved session and marked for review when the working image changes. Optional suggestions for all four lengths use one explicitly confirmed request to your own billing-enabled key and never replace reviewed text. Sensitive card sides and Safe Mode never send. Tested with synthetic pictures and a mock service; live screen-reader and real-service checks remain pending.

The Batch Inbox development workflow adds local PNG/JPEG pages and recognizes selected or all waiting and failed pages. Readers can keep editing while recognition runs and inspect page-specific evidence afterward. Issue [#4040](https://github.com/Community-Access/quill/issues/4040) tracks subsequent book, feeder, assembly and searchable PDF work. Manual scanner and assistive-technology verification remains pending.

The Book workflow adds named Read, Archive and Book flatbed presets, F8 next-page capture and a spoken cue after the image is stored. Ctrl+F searches corrected text across pages. Physical scanner and live screen-reader checks remain pending.

Feeder development support uses explicit reported sources and optional duplex, streams ordered pages to bounded local storage, and retains completed images on interruption. Physical USB and network simplex/duplex, cancellation and assistive-technology checks remain open.

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Insert image before current page**. To correct a bad capture, choose **Replace working image from file** or select your scanner and choose **Rescan current working image**. The page keeps its acquired image, original OCR and edited text. Choose **Recognize current page** to review fresh OCR separately.

Choose **Remove current page** and confirm to take a sheet out of the document. **Undo last page assembly change** reverses a move, insertion, removal or working-image replacement. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.
