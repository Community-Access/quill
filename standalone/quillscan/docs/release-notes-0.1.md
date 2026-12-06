# QUILL Scan development release notes

## Editable flatbed scanning workspace

This development slice connects a native scanner selector, page list and text editor to PageScan and QUILL's offline Windows OCR adapter. Scan one sheet, read or correct it in place, then scan the next without losing the previous page's selection. Save the current text or original PNG, or save and reopen all pages in a .qscan session. The shared command palette, status report and contextual help are available from the main workspace.

## Check and correct a page

Select a page to check its working dimensions, rotation and OCR result. Rotate the working copy, undo or reset its orientation, then retry OCR without rescanning. You can keep typing while recognition runs. Review the retry result and choose whether to replace the editor text. Both PNG export commands are local, and saving the session retains the acquired image, original OCR, edits and working state.

The Windows x64 development package recognized a generated sideways page after rotation and passed installation, two launches and uninstall. Physical scans and live screen-reader checks for this workflow remain outstanding. Per-image alt text is tracked separately in [#4032](https://github.com/Community-Access/quill/issues/4032). [Windows verification](https://github.com/Community-Access/quill/actions/runs/47402592635)

## Edit menu, Find next and Repeat last message

The menu bar has an **Edit** menu between File and Scan with Undo, Redo, Cut, Copy, Paste, Delete and Select All on their usual Windows keys. They act on the text field that has the focus, so Del in the page list still does nothing. Find in all pages (Ctrl+F) now lives in Edit, with **Find next** (F3) and **Find previous** (Shift+F3): they repeat the last search across every page, wrap around, select the match and say the page and position, for example “Page 3, match 2 of 7.” A search that finds nothing always says so. **View > Repeat last message** (Shift+F12) speaks and brailles the last announcement again; F9 stays the status report. These commands were tested with stand-in windows, real text fields and recorded speech. Checks with a live screen reader remain outstanding.

## AI menu, Ask About This Page and Compare OCR Results with AI

QUILL Scan now has the family's **AI** menu before Help: **Ask** (Ctrl+6), **Which AI Am I Using** (Ctrl+8), **Choose Your AI** (Ctrl+4) and the **Accounts and Usage** submenu. Ask is about the selected page's text; it never sends the page picture or a file path, and sends no text from a sensitive card side. **Ask About This Page** (Ctrl+F5) sends one typed question with the reviewed page picture to your own billing-enabled key, after the same confirmation alternative text suggestions use. **Compare OCR Results with AI**, in the menu and in the comparison dialog, sends only the comparison text to the AI you chose, after a question that says what is sent and who receives it; the page image is never sent. Neither command changes the page or its text. Sensitive card sides are refused, and Safe Mode turns the whole menu off. Signing in to GitHub Copilot from inside Scan is not available yet. These commands were tested with synthetic pages and a stand-in service. A real request and checks with a live screen reader remain outstanding.

## Optional Scribe for Documents conversion

The File menu offers conversion of a selected page image or a saved document using the same Scribe sign-in and conversion dialog as QUILL and QUILL Lite. A separate confirmation identifies the material and online destination. Safe Mode blocks the command. Local OCR remains the default. A native-window test used an in-process service to check consent, cancellation, a simulated Word result, and preservation of the local page on error. Live account and service behavior still require authorized user testing.

## Verification evidence

The Linux wxGTK launcher smoke test exercised two synthetic acquisitions with synthetic OCR, keyboard editor focus, native copy/paste and switching between edited pages. Nine focused tests covered partial acquisition errors, duplicate completion, discovery filtering, a missing or reconnected default scanner , a late OCR result, session round-trip and invalid input. The Windows x64 job verified PageScan's wheel architecture, notices and isolated import. The initial x64 development installer at commit 3aebfdf passed install, launch, close, relaunch and uninstall on a clean runner. Each updated build is tested separately.

## Availability and outstanding gates

These notes describe development work. No public release has been published. Follow the [application packaging issue](https://github.com/Community-Access/quill/issues/3995) for current installed-launch evidence. Native dependency import covers a different step from installed application qualification. Real USB and LAN scans, offline Windows OCR on physical scans, feeder/duplex and cancellation hardware, manual assistive technology and clean Windows release qualification remain open. Exports include original and working PNGs, edited text, and reviewed PNG or JPEG share copies. General batch exports and automatic crash recovery remain outside this slice.

- Added local Safe copy to share for PNG and JPEG. Users can flatten chosen redactions, review the rendered picture and explicitly embed short or extended accessibility text in a new file. Physical scanner and live screen-reader verification remain pending.

- Added recovery of an interrupted session. While work is unsaved, Scan keeps one private, atomically replaced copy in your Windows profile and removes it on save, discard or normal close. After a crash or power cut the next launch asks whether to restore it, delete it or decide later; File > Recover interrupted session asks again. Damaged copies are refused whole, at most three are kept for two weeks, and File > Recovery checkpoints turns the copy off for sensitive work. Tested with fictional pages, including ending the process during a scan and during a checkpoint; live screen-reader checks remain pending.

- Added **Revise this copy with AI** for one selected ordinary page. It sends only the reviewed, metadata-free PNG of the working page and your instructions after an explicit confirmation naming the service, model, endpoint and billable own key, and returns a separate candidate you can compare, save as a new PNG or discard. The page, its OCR, text and descriptions are unchanged. Sensitive card sides, Safe Mode, AI turned off and a missing key refuse without sending. Tested with synthetic pictures and a mock service; live screen-reader and real-service checks remain pending.

- Added local OCR model choice in Scan > OCR settings: Windows OCR, the included RapidOCR PP-OCRv6 Small, Tesseract 5, optional PP-OCRv5 ONNX and OpenVINO downloads, and an external Granite Docling route. Optional models download only after a question that names the source, size, folder and licence, are checked against a pinned SHA-256, can be cancelled and resumed, and can be removed. Every engine runs on this computer.
- Added Scan > Compare OCR models on this page: two or more ready local models read the same working image, a dialog gives each result with its time, confidence and line differences, and the text changes only when you choose Use This Result. The comparison is saved with the session. Added File > Save all pages and text, one ZIP of every image and every text version with a manifest.
- Added optional tray minimize and start-hidden preferences, a native Scan command menu, focus restoration and a visible-window fallback. The two options are off by default.
- Added **Try online OCR** for one explicitly selected, non-sensitive working page or PDF page. After you review the exact picture and confirm it, Scan sends it once to the own-key picture provider chosen in QUILL, shows the transcription beside your text and replaces the editor text only if you choose to. Safe Mode, AI turned off, a missing key and sensitive card sides send nothing. Tested with fictional pages and a mock service; a real request and live screen-reader checks remain pending.
- Added native context menus for the scanner selector, scanned pages and recognized text. F6 reaches six status items with individual actions, copy and help.
- Added **Alternative text for page image** for the selected page: manual Concise, Short, Medium and Long / extended descriptions that are kept per page, stored in the saved session and marked for review when the working image changes. Optional suggestions for all four lengths use one explicitly confirmed request to your own billing-enabled key and never replace reviewed text. Sensitive card sides and Safe Mode never send. Tested with synthetic pictures and a mock service; live screen-reader and real-service checks remain pending.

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

## Pair two sensitive sides locally

Scan without OCR or import the front. In Scanned pages, select that sheet with the arrows. Use the Scan menu or command palette to choose **Start sensitive pair with current page as front**. Flip the card, capture or import the back, return to the front, and choose **Choose back for current front**. Select the correct page and press Enter. Escape leaves it unassigned. Scan announces the assigned side. Labels and the pair's identity survive Save session and Open session.

Select either side to **Swap front and back**, **Replace working image from file**, or **Rescan current working image**. For an upside-down side choose 180-degree rotation. For an off-center sheet use **Crop working side by percentages**. Enter left, top, right and bottom amounts, followed optionally by padding. For example, **10 5 0 5 3** retains three percentage points of extra border on each cropped edge. If a corner is clipped, keep the entire image and recapture it. Undo the last assembly change to restore a cropped or replaced image.

Choose **Export current pair as PDF** to export just its front followed by its back. A single assigned side requires confirmation. This searchable export runs fresh local OCR. For an image-only copy of one side choose Save working image copy and a distinct filename. Store the session and any exports privately. Assigned sensitive sides disable current-page Scribe conversion; the separate saved-file command still requires choosing a file and confirming external transfer.

## Review a card crop or mask locally

For an off-center front that you know is upside down, select **Rotate working copy 180 degrees**, then **Suggest padded side crop**. Scan cannot infer upright text from a rectangular border. If all edges are detected, the crop dialog reports left, top, right and bottom insets and a fifth value for padding. Keep the five-percent cushion, increase it, or cancel. If a corner is missing, Scan keeps the full frame. Retake the side rather than cutting closer to the missing corner.

For the back, choose **Suggest mask region**. A possible striped code is only a visual suggestion. Scan announces the side, possible region type, approximate location and uncertainty without reading a value. When the pattern is unclear it offers a manual region. Tab through Left, Top, Width and Height; type percentages or adjust with the arrow keys. Accept to stage the mask or Escape to dismiss it. **Undo last page assembly change** restores the previous mask. Staged masks apply to the open session.

Choose **File > Safe copy to share**. Review the rectangle values and the flattened picture before saving a new file. Rotation, cropping or replacement invalidates the earlier mask geometry. Recheck for visible details outside the mask. Original pixels and corrected text remain available. The separate border diagram contains only geometry on an opaque canvas.
