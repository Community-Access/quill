# QUILL Scan changelog

## 1.0.0

The first release of QUILL Scan, for Windows x64: paper in, words out, on your own computer.

### Scan and read

- A native workspace with flatbed selection, explicit refresh, cancellable acquisition and separate local OCR feedback.
- **Set as default scanner** for the selected USB or network flatbed. Refreshing and restarting restore it; if it is unavailable, Scan says so and lets you choose another.
- An editable main-window text field. Each page keeps its original image, original OCR and current edits, and switching pages keeps your selection.
- Accessible command search, contextual F1 help and a keyboard-readable status report on F9.
- **View > Repeat last message** (Shift+F12) speaks and brailles the last announcement again.
- Native context menus for the scanner selector, scanned pages and recognized text. F6 reaches six status items, each with its own actions, Copy and help.

### Edit and find

- An **Edit** menu between File and Scan: Undo (Ctrl+Z), Redo (Ctrl+Y), Cut (Ctrl+X), Copy (Ctrl+C), Paste (Ctrl+V), Delete (Del) and Select All (Ctrl+A), acting on the focused text field. Redo runs only straight after Undo, so it can never take back fresh typing.
- **Find in all pages** (Ctrl+F) across the corrected text of every page, with Return from document match.
- **Find next** (F3) and **Find previous** (Shift+F3) repeat the last search across all pages, wrap around and say the page and position, for example "Page 3, match 2 of 7." With no earlier search, F3 opens Find.
- F3, Shift+F3, Ctrl+F and Ctrl+F5 always answer: when they cannot run, Scan says why.

### Many pages

- **Book scanning:** Read, Archive and Book presets, **F8** for the next page, and a spoken cue when the page is stored and safe to turn.
- **Scan from feeder** for the feeder sources a scanner reports, one side or both. Completed pages are kept if a run is interrupted.
- **Batch Inbox:** add PNG or JPEG pictures, recognize the selected ones or every waiting one while you keep reading, and review each page's result.
- **Page assembly:** move, insert, replace, rescan and remove pages, with up to 64 steps of undo.

### Recognition

- **OCR models** in Scan > OCR settings: Windows OCR, the included RapidOCR PP-OCRv6 Small, Tesseract 5, optional PP-OCRv5 ONNX and OpenVINO downloads, and an external Granite Docling route. Optional models download only after a question naming the source, size, folder and licence, are checked against a pinned SHA-256, can be cancelled and resumed, and can be removed. Every engine runs on your computer.
- **Get Tesseract** verifies the installer and opens Windows setup after confirmation, with language settings and retry without rescanning.
- **Compare OCR models on this page:** two or more models read the same page, with time, confidence and line differences, and the text changes only when you choose Use This Result. The comparison is saved with the session.
- **Check this page** for dimensions, working rotation and OCR status, plus working-copy rotation, undo and reset. Retrying OCR keeps the acquired image and original OCR; the editor changes only when you choose.

### Save, export and share

- Atomic save and open for `.qscan` sessions, with original and corrected text, images, page order and selection.
- Page PNG and UTF-8 text exports, original and working image exports, **Export corrected document text**, **Export searchable PDF** and **Save all pages and text** (one ZIP with a manifest).
- **Safe copy to share** for PNG and JPEG: flatten solid redactions, review the rendered picture and embed approved accessibility text in a new file.
- **Alternative text for page image** at Concise, Short, Medium and Long lengths, kept per page, saved in the session and flagged for review when the picture changes.
- **Recovery of an interrupted session:** one private, atomically replaced copy while work is unsaved, offered back at the next launch, with File > Recovery checkpoints to turn it off for sensitive work.
- Optional **notification area** preferences, a tray command menu and focus restoration. Both options are off by default.

### Two-sided cards

- Pair a front and back as a sensitive card, crop by percentages, review a local border diagram, get suggested crops and mask regions, and export the pair as a PDF.
- **Check redacted copy with AI:** an optional picture-quality check of one card side, sent only as a new PNG with its accepted solid masks or with the whole card interior hidden. You review the exact picture and approve each side. The answer covers upright, cut-off corners, glare, blur and framing only; an answer that strays into whether a card is genuine is discarded. Safe Mode, a missing mask, a missing outline, a changed side or Cancel sends nothing.

### Optional online commands

- **Scribe for Documents** conversion of a selected page image or saved file, with transfer confirmation, shared account handling and a Safe Mode guard.
- The family **AI** menu before Help: Ask (Ctrl+6) about the selected page's text, Which AI Am I Using (Ctrl+8), Choose Your AI (Ctrl+4) and Accounts and Usage. Ask never sends the page picture or a file path, and sends no text from a sensitive card side.
- **AI > Ask About This Page** (Ctrl+F5): one typed question about the page picture, sent once to your own billing-enabled key after a confirmation naming the provider, model, endpoint and picture.
- **AI > Compare OCR Results with AI**, also a button in the comparison dialog: only the comparison text is sent, never the page image, and your text is not changed.
- **Try online OCR** for one reviewed, non-sensitive page or PDF page, shown beside your text and applied only if you choose.
- **Suggest alt text** drafts all four lengths in one confirmed request and never replaces reviewed text.
- **Revise this copy with AI** returns a separate candidate picture you can compare, save as a new PNG or discard; the page itself never changes.

### Packaging

- A Windows x64 installer, `QuillScan-Setup-1.0.0-x64os.exe`, and a portable ZIP, with PageScan credits and licence notices for every bundled component.
