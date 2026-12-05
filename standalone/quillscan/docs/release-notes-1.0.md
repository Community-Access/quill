# QUILL Scan 1.0 — the great page adventure

## The paper stays paper. The words get to wander.

QUILL Scan 1.0 turns a flatbed page into an original image and readable,
editable text in a screen-reader-first Windows workspace. Then it keeps adding
useful magic without turning the page into an opaque AI box.

The first spell is short:

1. Put a sheet on the glass.
2. Press **F5**.
3. Press **Ctrl+E** and read.

The image remains beside the text. Correct a name, move a comma, copy a line and
keep going.

## One more page? One key.

Press **Ctrl+F5** for the next page. The previous text, selection and reading
position stay in place.

When a phone number is “somewhere in the pile,” press **Ctrl+F**. It searches
every corrected scanned page, selects the match and says its page and line.
**F3** and **Shift+F3** carry on in either direction and wrap at the edges.

## Six readers, one honest shelf

**Ctrl+,** opens an accessible model list:

1. **Windows OCR** — no extra setup.
2. **Tesseract 5** — the broad-language local workhorse.
3. **RapidOCR PP-OCRv6 Small** — bundled, CPU-fast, fully local and recommended.
4. **PP-OCRv5 ONNX** — an optional, verified English comparison pack.
5. **PP-OCRv5 OpenVINO** — an explicitly experimental Intel CPU/NPU path.
6. **Granite Docling 258M** — a separate local Docling model for structure,
   tables and formulas.

Details explain strengths, cautions, language coverage, privacy, licence, model
size, source and status. Optional PP-OCR files are never downloaded merely by
selecting a row; the user confirms every transfer and every file is
SHA-256-checked. Granite is never auto-downloaded and recognition forces
Docling's model environment offline.

## A friendly argument between OCR models

Press **Ctrl+Alt+M** to let two or more ready engines read the same saved image.
QUILL displays elapsed time, average confidence, low-confidence line counts,
all text and a plain-text diff. A model error appears as an error, not as an
empty success.

**Use This Result** is the only way the selected model enters the page. If there
are corrections, QUILL asks before replacing them.

## Ask, without a magic disappearing act

The new **AI** menu is:

- **Ctrl+6 — Ask**
- **Ctrl+Alt+F5 — Ask About This Page**
- **Ctrl+Alt+C — Compare OCR Results with AI**
- **Ctrl+8 — Which AI Am I Using**
- **Ctrl+4 — Choose Your AI**
- **Accounts and Usage**
  - Use My Own AI Key — Alt+F2
  - Use My ChatGPT Subscription — Alt+F5
  - Connect or Sign Out — Ctrl+Alt+Shift+F4
  - AI Usage — Ctrl+Alt+Shift+F2
  - Web Searches Left — Ctrl+9
  - Privacy Agreement — Ctrl+Alt+Shift+K

Page questions use a connection that sees pictures, fit the image to that
connection, name the receiver and ask for picture consent. OCR comparison sends
only the local model texts after a separate No-by-default question.

No answer replaces recognized text automatically. No failed local OCR silently
falls back to AI. No image goes to a provider that was merely assumed. Safe
Mode turns AI and optional model downloads off.

## It feels like QUILL because it is QUILL

- File, Edit, View, Scan, Tools, AI and Help arrive in familiar order.
- Edit really edits: Undo, Redo, Cut, Copy, Paste, Delete and Select All.
- **Ctrl+Shift+P** opens the real Command Palette.
- **Shift+F10** and Applications open scanner, page or text actions.
- **F6** enters six focusable status cells.
- **F9** opens a complete status summary.
- **Shift+F9** repeats the last spoken or braille outcome.
- **Ctrl+Alt+Shift+Space** opens QUILL's searchable, conflict-aware Keyboard
  Manager. Menu labels rebuild immediately.

Alt+F remains File. The scanner owns Alt+B, not the same key.

## Save the page—or the whole paper adventure

- **Ctrl+S** exports the current page's corrected text.
- **File > Save page image** exports the original PNG.
- **Ctrl+Shift+S** saves the complete `.qscan` workspace, including ordered
  images, original/corrected text, edits, selections, model attempts and
  comparison results.
- **Ctrl+Shift+E** saves every image, original OCR, correction and model result,
  plus joined corrected text and a safe manifest, in one local ZIP.

## Scribe and help have seats at the table

**File > Scribe for Documents** includes current-page or file conversion, links,
account documents, local conversions, status, options and account controls.
Scribe remains an explicit service choice.

F1 explains the focused control. Ctrl+F1 opens the local guide. Ctrl+Alt+K
opens the keyboard reference. Ctrl+Alt+F2 prepares a support mail message.
Ctrl+Alt+D saves a redacted diagnostic bundle. Ctrl+Alt+U checks for updates.
None sends itself.

## Two signed packages, one unposted candidate

The Windows x64 release builds are:

- `QuillScan-Setup-1.0.0.exe`
- `QuillScan-Portable-1.0.0.zip`

Both contain the verified PageScan 0.1.0 backend and the bundled RapidOCR stack.
The release pipeline signs the payload, Setup and uninstaller with Authenticode
and writes SHA-256 checksums beside the files.

Release 1.0.0 build 1 is not public yet. Live scanner, hardware OCR, keyboard,
NVDA/JAWS/Narrator, braille, high-DPI and clean signed-package checks are the
final gate. The user gets to test the installer and portable candidate first.

Paper, page, portable. The drawer is a little less mysterious now—and Santa can
read every “bicycle” without a single elf asking for an extra cookie.
