# QUILL Scan changelog

## Unreleased development work

- Added explicitly invoked Scribe for Documents conversion for a selected page image or saved file, with transfer confirmation, shared account handling and a Safe Mode guard.

- Added **Revise this copy with AI** for one selected ordinary page. It sends only the reviewed, metadata-free PNG of the working page and your instructions after an explicit confirmation naming the service, model, endpoint and billable own key, and returns a separate candidate you can compare, save as a new PNG or discard. The page, its OCR, text and descriptions are unchanged. Sensitive card sides, Safe Mode, AI turned off and a missing key refuse without sending. Tested with synthetic pictures and a mock service; live screen-reader and real-service checks remain pending.

- Added a standalone native workspace with flatbed selection, explicit refresh, cancellable acquisition and separate local OCR feedback.
- Added Set as default scanner for the selected USB or LAN flatbed. Refresh and restart restore its device and source identifiers. If unavailable, selection stays empty until you choose another scanner or reconnect.
- Added an editable main-window text field. Each page keeps the original image, original OCR and current edits. Switching pages preserves the selection.
- Added atomic save/open for .qscan sessions, including the original and corrected text, images, page order and selection.
- Added selected-page PNG and UTF-8 text exports, accessible command search, contextual help and a keyboard-queryable status report.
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

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. **Undo page move** reverses the most recent move; up to 64 moves can be undone in the open document. The acquired image, OCR, edits and selection travel with their page. Save the session to keep the order. Reopening starts a new undo history.
