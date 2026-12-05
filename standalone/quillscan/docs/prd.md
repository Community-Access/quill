# QUILL Scan 1.0 product requirements

The master release acceptance issue is
[#3990](https://github.com/Community-Access/quill/issues/3990). This document
is the concise user and engineering contract. Qualification evidence lives with
the issue and the repository's test, package and signing outputs.

## Product promise

QUILL Scan is a Windows x64, screen-reader-first flatbed workspace. One page
becomes an original PNG and editable text. A session preserves page order,
original OCR, corrected text, selection, edit state, OCR attempts, confidence,
model provenance and every comparison result.

The application has one default principle: **local OCR first, explicit AI
second.** A failed local engine never silently changes route or sends a page to
AI.

## 1. Acquisition

- Discover only verified WIA/PageScan flatbed sources exposed by Windows.
- Acquire one 300-DPI grayscale page through the locked PageScan 0.1.0 backend.
- Retain a partial or terminal page once, even when the driver reports a later
  done or cancellation event.
- F5 scans one page; Shift+F5 scans image-only; Ctrl+F5 continues with the next
  sheet.
- Preserve the current page and text selection while a continuation scan runs.
- Cancel the scanner or OCR event explicitly, surface the outcome and never
  discard the retained image after cancellation.

## 2. OCR model contract

Every engine returns QUILL's shared `OcrResult`: text, model id/name, language,
optional executable, line confidence and image bounds. Six choices are visible:

| Choice | Distribution | 1.0 posture |
| --- | --- | --- |
| Windows OCR | Windows component | Zero-install local baseline |
| Tesseract 5 | External executable | Auto-discovered; explicit installer prompt |
| RapidOCR PP-OCRv6 Small | Bundled | Recommended CPU model |
| PP-OCRv5 ONNX | Optional verified download | English comparison and compatibility |
| PP-OCRv5 OpenVINO | Optional verified model, bundled runtime | Experimental Intel CPU/NPU path |
| Granite Docling 258M | Separate local Docling CLI/model | External structured-document choice |

Requirements:

- The model list states strengths, caveats, languages, privacy, licence, source,
  availability, download and disk size.
- RapidOCR PP-OCRv6 files are bundled in release builds.
- PP-OCR files use immutable URLs and pinned SHA-256. Downloads are explicit,
  resumable, Safe-Mode gated, metered-connection aware and atomic.
- Granite never downloads during recognition. The subprocess runs with
  `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
- Recognition is cancellable and reports errors as sentences without deleting
  the page.
- A re-recognition pass replaces only the original model snapshot. It preserves
  current manual corrections.

## 3. OCR comparison

Ctrl+Alt+M compares two or more currently ready local models on the retained
image. Each outcome is persisted, including a failed engine's explicit error.
The results UI reports:

- elapsed time
- model/engine
- average line confidence
- count below the confidence-review threshold
- full text
- a text diff from the first successful model

Comparison never applies an outcome. **Use This Result** is explicit, and a page
with manual corrections gets a second No-by-default question.

## 4. AI

QUILL Scan reuses `AppAiMixin`, Choose Your AI, route capability records,
picture preparation, picture consent, the own-key store, ChatGPT sign-in and
the shared result window.

The top-level AI menu is:

1. Ask — Ctrl+6
2. Ask About This Page — Ctrl+Alt+F5
3. Compare OCR Results with AI — Ctrl+Alt+C
4. Which AI Am I Using — Ctrl+8
5. Choose Your AI — Ctrl+4
6. Accounts and Usage submenu

The submenu contains Own AI Key, ChatGPT Subscription, Connect or Sign Out, AI
Usage, Web Searches Left and Privacy Agreement in that order.

Page questions:

- require text and picture capabilities;
- identify the receiver before sending;
- use the picture consent store and No by default;
- prepare/resize/re-encode the image for the route;
- include local OCR only as explicitly identified, fallible context;
- cache by prepared image digest, question and route for the session;
- clean temporary files on success, failure and cancellation;
- display a read-only result with Copy.

OCR AI comparison:

- requires at least two successful local results;
- sends model text, not the page image;
- separately names the route and result count;
- asks with No by default;
- can explain agreement and recommend a likely reading;
- cannot claim certainty or apply/replace text.

App Ask uses whole-text consent for current-page OCR text and never adds file
paths. Safe Mode disables AI, and no AI provider is an automatic fallback.

## 5. Editable hotkeys

QUILL Scan uses the QUILL Keymap Editor:

- searchable by command or recorded chord
- conflict naming and explicit reassign
- reserved/screen-reader/system hotkey warnings
- duplicate, orphan, invalid and inert diagnostics
- immediate menu rebuild
- persisted through the shared keymap

Ctrl+Alt+Shift+Space opens Keyboard Shortcuts. Ctrl+F5 remains continuation;
Ask About This Page uses Ctrl+Alt+F5. Alt+F is File; Alt+B is the Flatbed
scanner field.

## 6. Navigation and accessibility

- File, Edit, View, Scan, Tools, AI, Help order
- Stock writing and list controls; no custom-drawn editor
- Complete Edit menu
- True Command Registry and Command Palette
- Rich keyboard and pointer context menus
- Six focusable F6 status cells and native status mirror
- F1 context help, predictable focus, Escape return and visible outcomes
- Resizable, high-DPI layout with system colors
- Braille parity through the announcement engine
- Unique access keys and keyboard routes on menu items

Dialog inventory, button contract, access-key, menu accelerator, over-announce
and braille gates are release requirements.

## 7. Persistence and export

### `.qscan`

Version 2 stores:

- ordered PNG pages
- current page
- original and corrected text
- selection and edit state
- saved OCR attempts, confidence and model ids
- comparison outcomes
- last OCR model

Version 1 sessions remain readable. The atomic temp-plus-replace writer and
bounded ZIP validation are mandatory.

### All pages and text

Ctrl+Shift+E writes an atomic, local ZIP with:

- one safely named PNG per page
- original and corrected TXT per page
- every saved model's TXT
- a joined corrected-text file
- a JSON manifest

No source path enters an archive member name.

## 8. Family services and support

Scribe for Documents is available from File with its established explicit
consent. F1, user guide, keyboard reference, release notes, What's New, Support,
redacted diagnostics, About and update checks are shipped.

## 9. Package

- Windows x64 installer and portable onedir package
- PageScan 0.1.0 verified wheel
- RapidOCR 3.10.0, ONNX Runtime 1.32.0, OpenCV 5.1.0.95 and OpenVINO 2026.3.0
- all dependency/model license notices staged offline
- signed payload EXE/DLLs, Setup and uninstaller
- SHA-256 sums beside the candidate artifacts
- signed candidates remain unposted until the user completes testing

The public landing page is `https://quillforall.org/scan/`.

## 10. Release qualification

Completion requires:

- focused unit and native wx tests
- strict mypy on changed `quill/io`
- ruff format/check
- dialog inventory and hardening contracts
- access-key, menu accelerator, over-announce and braille gates
- real RapidOCR v6, PP-OCRv5 ONNX and OpenVINO sample recognition
- physical WIA/eSCL scanner acquisition
- Windows OCR/Tesseract/Docling sample checks
- NVDA, JAWS and Narrator keyboard and reading-order pass
- braille and high-contrast pass
- installer install/start/uninstall and portable clean-start pass
- valid Authenticode checks and SHA-256 verification

ARM64 remains deferred. QUILL Scan 1.0 targets Windows x64.
