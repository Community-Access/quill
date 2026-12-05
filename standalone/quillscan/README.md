# QUILL Scan 1.0

Turn paper pages into accessible images, editable text and honest local OCR
comparisons in a screen-reader-first Windows workspace.

## What ships

- Verified PageScan 0.1.0 WIA/eSCL flatbed discovery and 300-DPI grayscale
  acquisition
- Multi-page Ctrl+F5 continuation and Ctrl+F search across every page
- Windows OCR, Tesseract and bundled RapidOCR PP-OCRv6 Small
- Optional SHA-256-verified PP-OCRv5 ONNX and OpenVINO model packs
- An external, forced-offline Granite Docling 258M path for tables and
  structured Markdown
- Local OCR comparison with confidence, differences and explicit result use
- Ask, per-page image questions and AI OCR comparison through the family's
  Choose Your AI and consent system
- Ctrl+Shift+E all-pages ZIP export and versioned `.qscan` workspaces
- QUILL Keyboard Manager, Command Palette, Edit menu, F6 status, rich context
  menus, Scribe, support, diagnostics and updates
- Signed Windows x64 installer and portable release candidates

Nothing sends a scan without a deliberate AI or Scribe action. AI is never a
silent fallback when local OCR fails.

## The six OCR choices

1. **Windows OCR** — built in
2. **Tesseract 5** — broad local language coverage
3. **RapidOCR PP-OCRv6 Small** — recommended, bundled CPU model
4. **PP-OCRv5 ONNX** — optional English comparison pack, about 96 MB
5. **PP-OCRv5 OpenVINO** — optional experimental Intel CPU/NPU path, about 54 MB
6. **Granite Docling 258M** — separate Docling CLI/cache for structure-heavy pages

Open `Ctrl+,` for rich descriptions, licences, privacy, downloads and setup.

## Run from source

With QUILL's Windows wxPython environment:

```powershell
python -m pip install pneuma-pagescan==0.1.0
python -m standalone.quillscan.launcher
```

An installer or portable package already includes PageScan and the bundled
RapidOCR runtime.

## First run

1. Confirm Windows sees the scanning device.
2. Press F4, choose a flatbed and press F5.
3. Press Ctrl+E for the text, Ctrl+F5 for another sheet and F6 for status.
4. Use Ctrl+Alt+M to compare ready local OCR models.
5. Use Ctrl+Alt+F5 to ask about the current page, after the picture consent.

## Keyboard routes

Open [the keyboard reference](docs/keyboard-reference.md). To customize any
default, use **Tools > Keyboard Shortcuts** (`Ctrl+Alt+Shift+Space`).

Important routes:

```text
Ctrl+F5                  Scan another page
Ctrl+Alt+M               Compare OCR models
Ctrl+Shift+E             Save all pages and text
Ctrl+6                   Ask
Ctrl+Alt+F5              Ask About This Page
Ctrl+Alt+C               Compare OCR results with AI
Ctrl+4                   Choose Your AI
Ctrl+Alt+Shift+Space     Keyboard Shortcuts
```

## Documentation

- [User guide](docs/userguide.md)
- [Keyboard reference](docs/keyboard-reference.md)
- [Release notes](docs/release-notes-1.0.md)
- [Changelog](docs/CHANGELOG.md)
- [The Twelve Days of QUILLScanmas](docs/announcement.md)
- [Product requirements](docs/prd.md)

The public landing page is **https://quillforall.org/scan/**.

## Verify

```powershell
pytest tests\unit\test_quillscan_acquisition.py tests\unit\test_quillscan_tesseract.py -q
pytest tests\unit\io\test_scan_ocr_models.py tests\unit\io\test_scan_comparison_export.py -q
pytest tests\unit\apps\test_scan_ai.py tests\unit\apps\test_scan_hotkeys.py -q
pytest tests\unit\apps\test_scan_context_menus.py tests\unit\apps\test_scan_find.py -q
python -m standalone.quillscan.tests.editor_smoke
ruff check quill\apps\scan*.py quill\io\scanning
ruff format --check quill\apps\scan*.py quill\io\scanning
mypy quill\io\scanning
```

Physical scanner, Windows OCR, AI account endpoints, NVDA/JAWS/Narrator,
braille, high-DPI and clean signed-package qualification remain explicit
release gates.
