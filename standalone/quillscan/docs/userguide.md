# QUILL Scan 1.0 user guide

## Paper, meet possibility

QUILL Scan turns a scanned page into two useful things: the original image and
readable, editable text. Everything lives in one calm, screen-reader-first
Windows workspace. The app opens large enough to breathe, remembers the window
geometry you choose, and gives every action a menu route, shortcut or Command
Palette entry.

Local OCR is the default. Windows OCR, Tesseract, RapidOCR and the optional
PP-OCR engines process the page on this computer. AI only runs when you choose
an AI command, see where the material will go and agree to that action.

## Start the workspace

In an installer or portable build, open **QUILL Scan**. Packaged builds include
the verified PageScan 0.1.0 scanner backend and the recommended RapidOCR
PP-OCRv6 Small runtime and model files.

From a source checkout, install the locked scanner wheel into the same Python
environment that runs QUILL Scan:

```powershell
python -m pip install pneuma-pagescan==0.1.0
python -m standalone.quillscan.launcher
```

Installer and portable users do not install Python packages.

## Connect and choose a scanner

1. Turn on the scanner. Connect USB, or put a network scanner and the computer
   on the same local network.
2. In Windows Settings, open **Bluetooth & devices > Printers & scanners** and
   confirm Windows sees a scanning device. A printer queue alone is not enough.
3. In QUILL Scan, press **F4**. Tab to **Flatbed scanner** and choose with the
   arrow keys.
4. Choose **Set as default scanner** to remember the Windows device and flatbed
   source. A missing default is never silently replaced.

Press **Shift+F10**, the Applications key or right-click on the scanner field
for refresh, default, scan and continuation actions.

## Scan, read and continue

1. Put one sheet on the glass in the scanner's marked orientation.
2. Press **F5**. QUILL Scan captures a 300-DPI grayscale image and recognizes
   it with the model chosen in Preferences.
3. Press **Ctrl+E** to focus **Recognized text**. Use ordinary reading,
   selection and editing keys.
4. Put the next sheet on the glass and press **Ctrl+F5**. The next page joins
   the same workspace; the current page, text selection and corrections stay
   where you left them.

Press **Shift+F5** for an image-only scan. This is useful when OCR is not
wanted yet or when a specialized engine will be chosen after capture.

## Your six OCR choices

Open **Tools > Preferences** or press **Ctrl+,**. The OCR Models list is the
rich, read-only comparison of the six choices. Arrow to a model and read every
detail with normal text-control navigation.

### Windows OCR

The zero-setup local baseline. It uses OCR languages built into Windows. It is
excellent for ordinary print and has no model download.

### Tesseract 5

The broad-language local workhorse. QUILL Scan searches:

- `PATH`
- Windows installer and uninstall registration
- QUILL's managed component folder
- Program Files, local-app data, Scoop and Chocolatey locations
- an installation chosen on another drive by the Tesseract installer

Leave **Tesseract executable** blank for automatic discovery. Use **Tools >
Get Tesseract** or the model setup button if it is missing. The language and
tessdata fields are optional; enter an installed language such as `eng` or
`eng+deu`.

### RapidOCR PP-OCRv6 Small — recommended

The recommended CPU model is bundled with installer and portable releases. It
uses ONNX Runtime, runs fully offline and returns line text, confidence and
boxes. It is the best balance QUILL Scan found for clean letters, receipts and
document scans without a GPU.

### PP-OCRv5 ONNX

Taylor's compatibility and comparison model. Download is optional and explicit:
QUILL fetches three files—detector, English recognizer and dictionary—from
immutable Hugging Face revisions, checks every SHA-256 and keeps interrupted
partials for resume.

The model is about 96 MB and was slower than PP-OCRv6 Small in QUILL's CPU
tests. It is useful when a second reading may settle a difficult English line.

### PP-OCRv5 OpenVINO — experimental

An Intel-oriented path using fixed-shape PP-OCRv5 models. QUILL includes the
OpenVINO runtime, and the separately downloaded model pack is about 54 MB.
On a computer with a supported Intel NPU, OpenVINO selects the NPU; otherwise
it uses the CPU.

Treat it as a speed experiment. The fixed preprocessing reduced English
accuracy on some ordinary scans in QUILL's tests, so compare before relying on
its output.

### Granite Docling 258M — external structured-document choice

Granite is strongest when a page's headings, tables, formulas or Markdown
structure matters more than the fastest line OCR. It is a generative 258M
vision-language model and can hallucinate, so its answer is never considered
verified automatically.

Granite stays outside the QUILL Scan package. Install the Docling CLI and its
model yourself:

```powershell
docling models download granite_docling
```

Put `docling` on `PATH`, or set **Docling executable**. At recognition time
QUILL forces Hugging Face and Transformers offline mode. It will never download
Granite in response to a scan.

## Re-recognize and compare

The original image remains after every scan. Open:

**Scan > Recognize current page**

Choose:

- the configured engine
- Windows OCR
- Tesseract
- RapidOCR PP-OCRv6 Small
- PP-OCRv5 ONNX
- PP-OCRv5 OpenVINO
- Granite Docling 258M
- **Compare OCR Models** (`Ctrl+Alt+M`)

A one-model pass replaces the original OCR snapshot but preserves manual edits.
No second trip to the scanner is needed.

### Compare OCR Models

Choose two or more ready local engines. QUILL reads the same saved image with
each and shows:

- model name
- elapsed time
- average confidence, when the engine provides it
- the number of lines below the review threshold
- recognized text
- a plain-text diff from the first successful result
- each engine's explicit error, when one could not run

Comparison never changes the page while it runs. **Use This Result** is an
explicit action; if the page has corrections, QUILL asks before replacing
them. Every result also remains in the `.qscan` session and all-pages export.

## AI: questions, pictures and honest comparison

Open **AI** or press **Alt+A**. The menu follows the same order everywhere in
the QUILL family.

### Ask

Press **Ctrl+6** for the shared Ask conversation. QUILL can see the current page
number, OCR model and recognized text after a per-turn consent. It never receives
a file path. The privacy gate marks the page text as whole-document material
and withholds it until you say yes.

Useful Scan prompts include:

- What is this scanned page about?
- List the names and dates
- Turn this page into an outline
- What can I do here? (answered locally, with nothing sent)

### Ask About This Page

Press **Ctrl+Alt+F5**. The chosen connection must be able to see pictures.
QUILL:

1. tells you the receiver and model route;
2. asks picture consent the first time for that provider/connection;
3. prepares a resized, encoded copy for that connection;
4. sends the picture, your question and fallible local OCR context;
5. shows an accessible, read-only answer with Copy;
6. caches the prepared page and question for this session so asking the same
   thing again sends nothing.

The page OCR is context, not proof. The prompt says to mark uncertainty, avoid
invented names or numbers and use the picture as the source of truth.

### Compare OCR Results with AI

Press **Ctrl+Alt+C** after a local model comparison. A No-by-default question
names the destination and says exactly how many OCR result texts would go.
The page image is **not** sent by this command.

AI can explain agreement, names, dates, amounts and missing lines. It is told
not to claim certainty and cannot replace the text. QUILL never applies the AI
answer for you.

### Which AI, Choose Your AI and Accounts

- **Ctrl+8 — Which AI Am I Using:** speaks the route, model and usage line;
  press twice to open Choose Your AI.
- **Ctrl+4 — Choose Your AI:** selects the connection and model.
- **Alt+F2 — Use My Own AI Key**
- **Alt+F5 — Use My ChatGPT Subscription**
- **Ctrl+Alt+Shift+F4 — Connect or Sign Out**
- **Ctrl+Alt+Shift+F2 — AI Usage**
- **Ctrl+9 — Web Searches Left**
- **Ctrl+Alt+Shift+K — Privacy Agreement**

AI stays off in Safe Mode. It is never used as a silent fallback for a failed
local OCR engine.

## QUILL-style navigation

### Command Palette

Press **Ctrl+Shift+P** and type “OCR”, “all pages”, “AI”, “shortcuts”, “Scribe”,
“support” or any command title. Enter runs the result; unavailable commands
say what is missing.

### Rich context menus

The Applications key and **Shift+F10** work on the main controls:

- **Flatbed scanner:** refresh, default, quick scan, continuation, image-only
  scan and status
- **Scanned pages:** text focus, Find, continuation, recognition, local
  comparison, page AI, current-page saves, session save and all-pages export
- **Recognized text:** Undo, Redo, Cut, Copy, Paste, Delete, Select All, Find,
  recognition, text save and Ask About This Page

Right-click gives the same menus visually. A page-row menu applies to the page
under the pointer.

### Find across every page

Press **Ctrl+F** and search the corrected text in all pages. Choose normal,
extended or regular-expression matching. Enter or **F3** moves forward;
Shift+Enter or **Shift+F3** moves backward. At either edge the search wraps and
says the page, line and surrounding text.

### Status bar

Press **F6**. Left, Right, Up and Down move among Message, Scanner, Recognition,
Scan profile, Page and Changes. Home and End jump to the first and last cell.
Enter repeats the value; Escape returns to the control you came from.

Press **F9** for the complete status summary and **Shift+F9** to repeat the last
outcome.

## Change every shortcut

Open **Tools > Keyboard Shortcuts**, or press
**Ctrl+Alt+Shift+Space**. This is QUILL's shared, searchable Keyboard Manager:

- search a command name
- type or record a shortcut to see what owns it
- edit a binding with conflict warnings
- reassign a taken shortcut after a No-by-default question
- run diagnostics for duplicate, unknown or inert bindings
- use one persistent keymap across QUILL-family apps where command ids match

Menu labels rebuild immediately, so the advertised key and the command that
fires cannot drift.

## Keep one page or the whole adventure

### Current page

- **Ctrl+S:** the selected page's corrected recognized text as UTF-8 TXT
- **File > Save page image:** the original PNG

### Complete editable workspace

**Ctrl+Shift+S** saves an atomic `.qscan` session with ordered images, original
and corrected OCR, selections, manual-edit state, last model and every saved
comparison result. **Ctrl+O** restores it without a connected scanner.

### All images and all text

Press **Ctrl+Shift+E**, or choose **File > Save all pages and text**. The ZIP
contains:

- every original page PNG in order
- every original OCR TXT
- every corrected TXT
- every saved model's OCR TXT
- `all-pages-corrected.txt`
- `manifest.json` with page order, file names and model metadata

Member names are generated safely. The export is local and atomic; it never
uploads a file.

Close prompts before discarding work that is not saved in a session or export.

## Scribe for Documents

**File > Scribe for Documents** brings over the family workflow:

- convert a file, link or current page
- export a page through Scribe
- view Documents in My Scribe Account
- inspect and manage local conversions
- read status or repeat the last Scribe message
- sign in, sign out, open the account, change options or read About

Scribe remains a deliberate service action. Review the consent and destination
before choosing a document.

## Help, support and diagnostics

- **F1:** contextual help
- **Ctrl+F1:** this local guide
- **Ctrl+Alt+K:** keyboard reference
- **Shift+F1:** release notes
- **Ctrl+Shift+F1:** What's New
- **Ctrl+Alt+F2:** Get Help from Support; an unsent message opens in your mail
  app
- **Ctrl+Alt+D:** save a redacted diagnostics bundle
- **Ctrl+Alt+U:** check for a published update
- **Alt+F1:** About QUILL Scan and offline licenses

QUILL Scan does not send a support message, diagnostics bundle or update prompt
on your behalf.

## Troubleshooting without losing the page

### The scanner is missing

Confirm Windows sees the scanning device rather than only a printer queue.
Wake the scanner, check USB or LAN, then press F4. A TWAIN-only driver or bare
IP address is not enough; PageScan uses WIA/eSCL-capable Windows scanning.

### An OCR model is not ready

Open **Ctrl+,** and read its Status line. Optional PP-OCR packs download only
after the explicit size/licence/source question. Tesseract uses Get Tesseract.
Granite uses the separate Docling CLI and cached model.

### Recognition failed

The image stays. Choose another local engine or Compare OCR Models. A result
with manual edits is protected; a new recognition pass does not replace those
corrections.

### AI cannot see the page

Choose a text-and-picture route in Choose Your AI. QUILL sends nothing and
offers the switch when the current route is text-only.

### A shortcut does not work

Open **Tools > Keyboard Shortcuts**, run its diagnostics and search by either
command or chord. Alt+F is reserved for File; the scanner label uses Alt+B.
Ctrl+F5 is continuation, so Ask About This Page uses Ctrl+Alt+F5.

## Privacy and release qualification

Windows OCR, Tesseract, RapidOCR, PP-OCR ONNX, PP-OCR OpenVINO and Docling
recognition run locally. AI and Scribe are explicit, consented destinations.
Temporary page files live only in the active scan session; export what you
want to keep.

QUILL Scan 1.0 targets Windows x64. Automated tests cover acquisition, OCR
dispatch, optional model integrity, comparisons, export, sessions, AI consent,
menus, hotkeys and native wx workflows. Live scanner, physical OCR quality,
NVDA/JAWS/Narrator, braille, high-DPI and signed-package acceptance remain
release evidence—not assumptions.
