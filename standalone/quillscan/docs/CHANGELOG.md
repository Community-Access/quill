# QUILL Scan changelog

## Unreleased development work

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

- Added local Safe copy to share for PNG and JPEG. Users can flatten chosen redactions, review the rendered picture and explicitly embed short or extended accessibility text in a new file. Physical scanner and live screen-reader verification remain pending.

The Batch Inbox development workflow adds local PNG/JPEG pages and recognizes selected or all waiting and failed pages. Readers can keep editing while recognition runs and inspect page-specific evidence afterward. Issue [#4040](https://github.com/Community-Access/quill/issues/4040) tracks subsequent book, feeder, assembly and searchable PDF work. Manual scanner and assistive-technology verification remains pending.

The Book workflow adds named Read, Archive and Book flatbed presets, F8 next-page capture and a spoken cue after the image is stored. Ctrl+F searches corrected text across pages. Physical scanner and live screen-reader checks remain pending.

Feeder development support uses explicit reported sources and optional duplex, streams ordered pages to bounded local storage, and retains completed images on interruption. Physical USB and network simplex/duplex, cancellation and assistive-technology checks remain open.

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Insert image before current page**. To correct a bad capture, choose **Replace working image from file** or select your scanner and choose **Rescan current working image**. The page keeps its acquired image, original OCR and edited text. Choose **Recognize current page** to review fresh OCR separately.

Choose **Remove current page** and confirm to take a sheet out of the document. **Undo last page assembly change** reverses a move, insertion, removal or working-image replacement. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.

## Export a searchable PDF

Open the File menu with Alt+F and choose **Export searchable PDF**. Confirm fresh local recognition, enter a new PDF filename and press Enter. Escape stops an export in progress. Arrange pages and correct their working rotations before exporting. For example, rotate a sideways second sheet and move it after the first sheet before opening File.

This command requires an installed local Tesseract engine and language data, even when Windows OCR is your default. Use Scan’s OCR settings or Get Tesseract to configure it. The PDF combines the working pictures with selectable, searchable text recognized from those exact pictures. Your corrections stay in the editor. Use Save text when you need the corrected wording.

OCR may omit words. After export, search for a distinctive word on each page and check the page order. If a page has no recognized text, export stops and reports its number. Check that page’s orientation, language and contrast before retrying. Choose a fresh filename if the destination already exists. Image-only documents lack the search layer. Searchable PDFs from Scan have no accessibility tags or verified semantic reading order.

## Export corrected document text

Choose **File > Export corrected document text**. All pages start selected. Move with the arrow keys and press Space to toggle individual pages. Press Enter and choose a new text filename. If a selected page is empty, Scan identifies its page number. Continue to keep its position or cancel and recognize or edit that page first.

The UTF-8 file keeps the editor text in document order with a form-feed separator between pages. Original images, OCR and the session stay on your computer. Ctrl+S still exports only the current editor. Searchable PDF uses fresh OCR from the working images and omits manual corrections.
