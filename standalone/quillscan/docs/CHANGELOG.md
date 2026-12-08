# QUILL Scan changelog

## 1.0.0

The first release of QUILL Scan, for Windows x64: paper in, words out, on your own computer.

### Scan and read

- **Nine menus instead of one long Scan menu.** File, Edit, View, Scan, Page, Read, Batch, AI and Help. Scan gets paper into the computer (with a Scanners submenu); Page acts on the page in front of you (Rotate, Arrange and Card sides submenus); Read turns the picture into text and holds the reading models and settings; Batch works on many pages at once. Saving lives in File, with the rarer exports in File > Export. Every row has its own underlined letter.
- **Receive from phone over Wi-Fi** (Batch menu): open an address on your phone, take a photo or choose files, and Send. No app or account; listens only while the window is open, guarded by a code that changes each time.
- **Capture from camera (Ctrl+Shift+C)**: spoken guidance as you place the page, a picture taken by itself when the page is fully in view and still, straightened from its corners. **Face in View** guides you to centre your face and takes a selfie; it finds where a face is, never whose.
- **Read waiting pages in the background** and **say a page's summary and description when you pause on it**, two switches in Scan > Scanning options, both off by default.
- **A Scan key for any program** (none until you choose one), **start quietly at sign-in**, and **results that wait** while you are in another program, said when you come back.
- **Help > Check this PC**: reading models, Tesseract, scanners, camera access, editor, keys and folders in one report.
- **Describe this page (Ctrl+D)** in four types (Accessible, Detailed, Brief, Diagram) with wording you can change; describing again keeps the earlier one to compare.
- **Copy picture and description (Ctrl+Shift+D)** for Word, text boxes and File Explorer at once, and **Save described picture**, with Title, Comments and IPTC alt-text fields inside the file. Your own pictures are never changed.
- **Batch report** of every page, as an accessible web page or a CSV.
- **Pages from anywhere.** Paste a picture or screenshot (Ctrl+V outside the text, or Ctrl+Shift+V), drop files on the window, add HEIC, BMP, TIFF, WebP and PDFs (a PDF page with its own text keeps it), or point Batch > Phone folder at your phone's synced camera roll and new pictures become pages.
- **Page information (Alt+Enter)** and **View > Page labels**, which choose what each page row says and in what order.
- **F6 and Shift+F6 move between areas**: scanners, pages, text and status items.
- **A short summary first.** Letters, bills and receipts are summarized locally (who from, date, amount due, due date) before the rest of the sentence; Save dialogs suggest a name from it, in the folder last used for that kind of document.
- **Two-column pages in reading order**, and a hint when a page may be handwriting.
- **Open in QUILL (Ctrl+Shift+Q).** Every page's text, in QUILL, or QUILL Lite when that is what is installed, or your text editor when neither is.
- **Proofread by the doubtful lines.** F7 and Shift+F7 move to the next and previous line the model was unsure of and say it; Ctrl+F7 spells the word at the cursor.
- **Take one line at a time in Compare.** Lines that differ from your page lists each disagreement; Enter or Use This Line takes that model's line and leaves the rest of your text alone.
- **Hear a scan.** Read each page aloud when it is read (off by default) and Play sound cues (on), both in Scan > Scanning options.
- **Scan notices things about a page.** It turns a sideways or upside-down page that reads better another way up, skips blank pages (with undo), says when a page looks the same as the one before it, and says when text runs off an edge (and which way to move the paper) or the page is tilted. Each has a switch in **Scan > Scanning options**; the original image is never changed.
- **A second reading when a page reads poorly, on by default.** When the chosen model reads a page unsurely or fails, Scan reads it again with the next ready model, keeps the better reading and says which it used and how many lines are worth checking. **Read > Try a second model when a page reads poorly** turns it off.
- **The first launch picks a model for you.** With no saved choice, Scan uses the best model already on the computer (RapidOCR, then Tesseract, then Windows OCR) and says so with the scanner count.
- **Models in plain words.** The model list and the comparison picker lead with what each model is best at, such as "Best for many languages (Tesseract)", and the details end with where the model was found on this computer.
- **Reading is a toggle.** **Scan** (F5) scans a page, and **Scan > Read pages after scanning**, on by default, decides whether Scan then reads it. Turn it off to keep pictures only; Shift+F5 always scans one page the other way, and its menu label says which. The choice is kept between sessions.
- **Commands say why they cannot run, instead of greying out.** Every Scan command stays in its menu and answers its key; when it cannot run yet it says why and what to do next, such as "There is no page yet. Press F5 to scan one." The Edit menu and the AI menu's own rows still dim, as Windows and the family AI menu do.
- **A Tesseract installed "just for me" is found.** Scan now looks in `AppData\Local\Programs\Tesseract-OCR`, where a per-user install goes, and OCR settings says where it found Tesseract, so the optional path boxes being empty no longer reads as "not installed".

- A native workspace with flatbed selection, explicit refresh, cancellable acquisition and separate local OCR feedback.
- **Scan says how many scanners it found**, at startup and each time you press F4: "1 flatbed scanner found and set as your default: (its name). Press F5 to scan.", "3 flatbed scanners found. Choose one in Flatbed scanner, then press F5.", or that none was found and what to check.
- **A lone scanner is selected for you and becomes your default.** With one flatbed there is nothing to choose between, so F5 works as soon as the search ends, and Scan says "1 flatbed scanner found and set as your default". It stays the one selected if a second scanner appears later. A default you already saved is never replaced this way. With several, your default scanner is selected and named after the count; if it is missing, Scan says so.
- **A search that fails says so and is logged.** Scan says it could not look for scanners and what to check, and writes the reason to `quill.log` in the `QUILL Scan\logs` folder under `%APPDATA%`. A scan that will not start is logged the same way.
- **Alt+C** reaches the Flatbed scanner list and **Alt+G** the Pages list. Their letters had been F, then B and P, each of which a menu now needs (Alt+F File, Alt+B Batch, Alt+P Page).
- **Alt always reaches the menu bar.** The scanner list was switched off during a search or a scan; when it held the focus, the keyboard was left on nothing and Alt did nothing until you moved. The list now stays on (a search or a scan already in progress still cannot be started twice), and focus returns to the page list after a session is opened or saved from there.
- **Set as default scanner** for the selected USB or network flatbed. Refreshing and restarting restore it; if it is unavailable, Scan says so and lets you choose another.
- An editable main-window text field. Each page keeps its original image, original OCR and current edits, and switching pages keeps your selection.
- Accessible command search, contextual F1 help and a keyboard-readable status report on F9.
- **View > Repeat last message** (Shift+F12) speaks and brailles the last announcement again.
- Native context menus for the scanner selector, scanned pages and recognized text. F6 reaches six status items, each with its own actions, Copy and help.

### Edit and find

- The menus read **File, Edit, View, Scan, AI, Help**: View follows Edit, as in QUILL, Word and Notepad.
- An **Edit** menu after File: Undo (Ctrl+Z), Redo (Ctrl+Y), Cut (Ctrl+X), Copy (Ctrl+C), Paste (Ctrl+V), Delete (Del) and Select All (Ctrl+A), acting on the focused text field. Redo runs only straight after Undo, so it can never take back fresh typing.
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
- **Choose Your AI lists only what Scan can use:** QUILL's free AI, your ChatGPT plan, your own key and Auto. GitHub Copilot and Codex are for writing and code, so they have no row here, are never picked by Auto and have no line in AI Usage.
- **AI commands are unavailable while no AI can receive anything:** in Safe Mode, with AI turned off, or when the plan or key you chose was signed out or removed. Ask, Ask About This Page, Compare OCR Results with AI, Revise this copy with AI and Try online OCR dim together and come back when you sign in or choose another AI. Which AI Am I Using, Choose Your AI and Accounts and Usage never dim, and Which AI Am I Using says "No AI is in use. Choose one."
- **Try online OCR** for one reviewed, non-sensitive page or PDF page, shown beside your text and applied only if you choose.
- **Suggest alt text** drafts all four lengths in one confirmed request and never replaces reviewed text.
- **Revise this copy with AI** returns a separate candidate picture you can compare, save as a new PNG or discard; the page itself never changes.

### Packaging

- A Windows x64 installer, `QuillScan-Setup-1.0.0-x64os.exe`, and a portable ZIP, with PageScan credits and licence notices for every bundled component.
- **The portable ZIP unpacks into one `QuillScan` folder**, like every other QuillVille portable, instead of spilling its files into the folder you chose. Its name carries the version: `QuillScan-Portable-1.0.0-amd64.zip`.
- **Speech and braille are checked into every build.** A test build left out Prism, the library that talks to your screen reader, so F4, Which AI Am I Using and every other announcement were silent while the window looked normal. The build now collects Prism by the name it is imported under, and stops with an error naming what is missing if speech, braille, the scanner library or the window library is absent from the finished folder.
