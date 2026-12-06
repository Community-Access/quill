# QUILL Scan changelog

## Unreleased development work

- Added explicitly invoked Scribe for Documents conversion for a selected page image or saved file, with transfer confirmation, shared account handling and a Safe Mode guard.

- Added a standalone native workspace with flatbed selection, explicit refresh, cancellable acquisition and separate local OCR feedback.
- Added Set as default scanner for the selected USB or LAN flatbed. Refresh and restart restore its device and source identifiers. If unavailable, selection stays empty until you choose another scanner or reconnect.
- Added an editable main-window text field. Each page keeps the original image, original OCR and current edits. Switching pages preserves the selection.
- Added atomic save/open for .qscan sessions, including the original and corrected text, images, page order and selection.
- Added selected-page PNG and UTF-8 text exports, accessible command search, contextual help and a keyboard-queryable status report.
- Added **Alternative text for page image** for the selected page: manual Concise, Short, Medium and Long / extended descriptions that are kept per page, stored in the saved session and marked for review when the working image changes. Optional suggestions for all four lengths use one explicitly confirmed request to your own billing-enabled key and never replace reviewed text. Sensitive card sides and Safe Mode never send. Tested with synthetic pictures and a mock service; live screen-reader and real-service checks remain pending.
- Added PageScan project and license credits, Windows x64 dependency qualification and development packaging work.
- Added a keyboard reference, user guide, development release notes and PRD pointer. Physical scanner, manual screen-reader and release qualification remain open.
- Added optional local CPU Tesseract OCR, language settings and Get Tesseract. The command verifies the installer and opens interactive Windows setup after confirmation. Captured pages can be retried without rescanning.
- Added **Check this page** for local image dimensions, working rotation and OCR status. A sparse result or uniformly lit image can prompt review.
- Added working-copy rotation, undo, reset and separate original and working PNG exports. Retrying OCR preserves the acquired image and original OCR. The editor text changes only when you choose to replace it. Sessions retain the working state and older sessions still open.

- Added native context menus for the scanner selector, scanned pages and recognized text. F6 reaches six status items with individual actions, copy and help.

- Added local Safe copy to share for PNG and JPEG. Users can flatten chosen redactions, review the rendered picture and explicitly embed short or extended accessibility text in a new file. Physical scanner and live screen-reader verification remain pending.

- Added optional tray minimize and start-hidden preferences, a native Scan command menu, focus restoration and a visible-window fallback. The two options are off by default.

The Batch Inbox development workflow adds local PNG/JPEG pages and recognizes selected or all waiting and failed pages. Readers can keep editing while recognition runs and inspect page-specific evidence afterward. Issue [#4040](https://github.com/Community-Access/quill/issues/4040) tracks subsequent book, feeder, assembly and searchable PDF work. Manual scanner and assistive-technology verification remains pending.

The Book workflow adds named Read, Archive and Book flatbed presets, F8 next-page capture and a spoken cue after the image is stored. Ctrl+F searches corrected text across pages. Physical scanner and live screen-reader checks remain pending.

Feeder development support uses explicit reported sources and optional duplex, streams ordered pages to bounded local storage, and retains completed images on interruption. Physical USB and network simplex/duplex, cancellation and assistive-technology checks remain open.

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Insert image before current page**. To correct a bad capture, choose **Replace working image from file** or select your scanner and choose **Rescan current working image**. The page keeps its acquired image, original OCR and edited text. Choose **Recognize current page** to review fresh OCR separately.

Choose **Remove current page** and confirm to take a sheet out of the document. **Undo last page assembly change** reverses a move, insertion, removal or working-image replacement. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.
