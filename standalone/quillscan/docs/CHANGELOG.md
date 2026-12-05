# QUILL Scan changelog

## 1.0.0 build 1

### Scanning and reading

- Added a remembered, full-size, screen-reader-first flatbed workspace with a
  scanner selector, ordered pages, editable recognized text and a focusable AI
  route line.
- Added native PageScan 0.1.0 discovery, one-click 300-DPI grayscale scanning,
  image-only capture, cancellation, default-device memory and retained
  duplicate-safe callbacks.
- Added Ctrl+F5 **Scan another page**. Continue while the previous page, text
  selection and corrections remain in the workspace.
- Added Ctrl+F **Find in All Scanned Pages**, with normal, extended and regular
  expression modes; F3 and Shift+F3 move and wrap with page-and-line feedback.

### OCR

- Added a six-model OCR catalogue with rich accessible descriptions:
  Windows OCR, Tesseract 5, RapidOCR PP-OCRv6 Small, PP-OCRv5 ONNX,
  PP-OCRv5 OpenVINO and Granite Docling 258M.
- Bundled RapidOCR PP-OCRv6 Small, ONNX Runtime and OpenCV. RapidOCR v6 is the
  recommended fully local CPU model.
- Added optional PP-OCRv5 ONNX and OpenVINO model downloads. Transfers are
  explicit, resumable, Safe-Mode gated, size-bounded and SHA-256 verified.
- Added fixed-shape OpenVINO preprocessing and a visible experimental
  CPU-versus-NPU device label.
- Added Granite Docling through a separately installed local CLI. Recognition
  forces Hugging Face and Transformers offline mode and cannot download a model.
- Added **Compare OCR Models** with elapsed time, confidence, low-confidence
  counts, plain-text differences and explicit Use This Result protection.
- Preserved manual corrections across re-recognition and saved every OCR
  attempt, comparison and last model in `.qscan`.

### AI

- Added the QUILL-family **AI** menu with Ask, Ask About This Page, Compare OCR
  Results with AI, Which AI, Choose Your AI and Accounts and Usage.
- Added per-page image questions through the shared capability gate, picture
  preparation, session cache and per-provider/connection picture consent.
- Added text-only AI explanation of local OCR disagreements after a separate
  No-by-default confirmation.
- Added app-owned `scan-ai.json` settings and route-aware AI status without
  bypassing Choose Your AI, own-key handling, ChatGPT plans, privacy or Safe
  Mode.
- AI answers open read-only. No result is applied, inserted or used to replace
  corrected text automatically.

### Menus, access and shortcuts

- Added familiar File, Edit, View, Scan, Tools, AI and Help menus, a real
  Ctrl+Shift+P Command Palette and rich context menus for the three main
  controls.
- Added the complete Edit menu: Undo, Redo, Cut, Copy, Paste, Delete, Select
  All, cross-page Find and next/previous match.
- Added the six-cell F6 status bar, Enter repeat, Escape return, F9 summary,
  Shift+F9 repeat and native Windows status mirroring.
- Added QUILL's shared conflict-aware Keyboard Manager at
  Ctrl+Alt+Shift+Space. All Scan menu items resolve their labels through the
  live keymap and rebuild immediately after a change.
- Preserved Alt+F for File and gave the scanner field Alt+B.

### Saving and family services

- Added **Save All Pages and Text** (`Ctrl+Shift+E`): every image, original and
  corrected text, each saved model result, a combined corrected TXT and a safe
  manifest in one atomic ZIP.
- Added atomic `.qscan` version 2 with legacy version 1 read support and all
  comparison/OCR provenance.
- Added the complete File > Scribe for Documents experience.
- Added F1 help, local user guide, keyboard reference, release notes, support
  mail, diagnostics, update checks and open-source license links.

### Package and qualification

- Added pinned RapidOCR, ONNX Runtime, OpenCV and OpenVINO Python runtimes to
  the Windows build environment and full PyInstaller collection.
- Added OCR runtime and model licenses to the staged offline notices.
- Added x64 installer and portable build support, SHA-256 sums and
  Authenticode signing for payload, Setup and uninstaller.
- Expanded automated tests for model integrity, OCR conversion and dispatch,
  comparison errors, all-pages export, session provenance, AI facts and
  consent, exact menu shape, unique shortcuts, context menus and native wx.

Live scanner hardware, physical OCR samples, NVDA/JAWS/Narrator, braille,
high-DPI and signed clean-machine qualification remain release acceptance
evidence. The release is not posted until those checks are complete.
