# QUILL Scan user guide

## Contents

- [Acknowledgment](#acknowledgment)
- [Open the workspace](#open-the-workspace)
- [Connect a scanner](#connect-a-scanner)
- [Get pages from: scanner, camera, phone or files](#get-pages-from-scanner-camera-phone-or-files)
- [Scan a page, read it and keep a copy](#scan-a-page-read-it-and-keep-a-copy)
- [What Scan notices about a page](#what-scan-notices-about-a-page)
- [Suggested names, and Open in QUILL](#suggested-names-and-open-in-quill)
- [Describe a page, not only read it](#describe-a-page-not-only-read-it)
- [Barcodes and QR codes](#barcodes-and-qr-codes)
- [Page information and page labels](#page-information-and-page-labels)
- [When a command cannot run yet](#when-a-command-cannot-run-yet)
- [Convert a document online with Scribe](#convert-a-document-online-with-scribe)
- [Beta features](#beta-features)
- [Perspective Connect jobs (beta)](#perspective-connect-jobs-beta)
- [Find commands and help](#find-commands-and-help)
- [Hear the last message again](#hear-the-last-message-again)
- [Recover an interrupted session](#recover-an-interrupted-session)
- [Stop, retry or leave](#stop-retry-or-leave)
- [Start a new session](#start-a-new-session)
- [Move to a new computer](#move-to-a-new-computer)
- [Troubleshoot a Windows setup](#troubleshoot-a-windows-setup)
- [Offline use and credits](#offline-use-and-credits)
- [Choose a local OCR model](#choose-a-local-ocr-model)
- [A second reading when a page reads poorly](#a-second-reading-when-a-page-reads-poorly)
- [PP-OCRv5 language models](#pp-ocrv5-language-models)
- [Compare OCR models on one page](#compare-ocr-models-on-one-page)
- [Save all pages and text in one archive](#save-all-pages-and-text-in-one-archive)
- [Use Tesseract for local CPU recognition](#use-tesseract-for-local-cpu-recognition)
- [Check and correct a page](#check-and-correct-a-page)
- [Change the page's picture: the Image menu](#change-the-pages-picture-the-image-menu)
- [Review tables, sentences and saved places](#review-tables-sentences-and-saved-places)
- [Edit recognized text](#edit-recognized-text)
- [Check spelling](#check-spelling)
- [Use context menus](#use-context-menus)
- [Write alternative text for a page image](#write-alternative-text-for-a-page-image)
- [Make a safe copy to share](#make-a-safe-copy-to-share)
- [Use the AI menu](#use-the-ai-menu)
- [Picture Maker: make, change and check pictures](#picture-maker-make-change-and-check-pictures)
- [Bring pages in without a scanner](#bring-pages-in-without-a-scanner)
- [Capture a page with a camera](#capture-a-page-with-a-camera)
- [Take a selfie with Face in View](#take-a-selfie-with-face-in-view)
- [Use your phone with QUILL Scan](#use-your-phone-with-quill-scan)
- [Batch Inbox: read a stack of local images](#batch-inbox-read-a-stack-of-local-images)
- [Scan a book without leaving your place](#scan-a-book-without-leaving-your-place)
- [Find text across pages](#find-text-across-pages)
- [Capture a feeder stack](#capture-a-feeder-stack)
- [Put pages in order](#put-pages-in-order)
- [Export as PDF](#export-as-pdf)
- [Save all text](#save-all-text)
- [Adjust a photographed side locally](#adjust-a-photographed-side-locally)
- [Pair two sensitive sides locally](#pair-two-sensitive-sides-locally)
- [Review a card crop or mask locally](#review-a-card-crop-or-mask-locally)
- [Check a redacted card with AI](#check-a-redacted-card-with-ai)
- [Keep Scan in the Windows notification area](#keep-scan-in-the-windows-notification-area)
- [Try online OCR](#try-online-ocr)
- [Business Cards to Contacts (Experimental)](#business-cards-to-contacts-experimental)

## Acknowledgment

Special thanks to Stephen (Steve) Clower and the Dotted Page project for
independent behavioral comparison and design inspiration that informed
QUILL Scan. New parity features are independent implementations. The existing
Kurzweil reader is independently implemented over the BSD-licensed `olefile`
compound-file parser.

## Open the workspace

Somewhere near you is a pile of paper: a letter from the bank, a recipe in a grandparent's handwriting, a manual for something that beeps. QUILL Scan turns that paper into words you can read, correct and keep. Lay a page on the scanner, press **F5**, and a moment later the text is waiting in an ordinary editor, ready for your screen reader, your braille display or your eyes. Each scan adds a page to the same window, so a whole stack becomes one document.

This guide covers QUILL Scan 1.4.0, for Windows 10 or later, 64-bit. Run the installer and open **QUILL Scan** from the Start menu, or unpack the portable ZIP into a folder of your own and run `QuillScan.exe` there. Setup offers **Create a desktop icon**; it starts unchecked, and an update keeps whatever you chose last time. The last page has **Launch QUILL Scan now**, already checked, so QUILL Scan opens when you choose **Finish**.

The portable copy keeps everything it writes in the `data` folder beside `QuillScan.exe`: settings, logs, the recovery copy, downloaded reading models, the face model, saved keys and temporary files. It never writes to the computer's AppData folder and never adds itself to Windows sign-in, so it can run from a USB stick and leave the computer as it found it. Keep `data` with `QuillScan.exe`; delete it to start afresh.

Pictures and text you save go wherever you choose, and selfies go to your Pictures folder. Each section stands on its own, so jump to the task in front of you. The keyboard reference on the Help menu lists every key in one place.

**Pictures for anyone who can see the screen.** Beside the recognized text, the main window shows the current page as it was scanned, turned the way you turned it. The camera window shows what the camera sees as it sees it, and the Picture Maker shows the chosen version. The pictures are for a sighted friend, family member or colleague looking with you: they are never a stop for Tab or F6, and your screen reader says nothing about them, because the words beside each one (the text, the guidance, the description) already say what it shows.

## Connect a scanner

1. Turn on the scanner. Connect its USB cable, or connect your computer and the scanner to the same local network.
2. In Windows Settings, open Bluetooth & devices, then Printers & scanners. Confirm Windows recognizes the scanner. Try a flatbed scan in Windows Scan if the device appears there.
3. Open QUILL Scan. Scan looks for scanners as it opens and says how many it found. When there is exactly one, it is selected for you, saved as your default scanner, and Scan says its name, so F5 is ready. A default you already saved is never replaced this way. With more than one, Tab to **Flatbed scanner** (Alt+C) and use the arrow keys to choose a device. F4 looks again after connecting or waking a scanner, and says the count again.
4. If no scanner is found, Scan says so, moves **Get pages from** to the camera and keeps watching for one (see the next section). **Scan > Scanners > Windows Printers and scanners** shows whether Windows can see it.

QUILL Scan uses the scanner and flatbed sources that PageScan, the scanning library Scan uses, receives from Windows Image Acquisition (WIA), Windows' own scanning service. A network scanner needs an OS-recognized scanning driver. An IP address or a printer-only queue is insufficient.

If a previously selected source disappears, choose another explicitly. To remember a USB or network flatbed, select it and choose **Scan > Scanners > Set as default scanner**. The same action appears in the command palette. The status confirms the scanner name. The app stores the device and source identifiers in your own settings and reselects them when you refresh or restart.

If the default disappears, selection stays empty and the status asks you to refresh or choose another flatbed. Selecting another for one scan does not replace the saved default. To change the default, invoke Set as default scanner again. **Scan > Scanners > Clear default scanner** forgets the saved default, and Scan says "Default scanner cleared."

### TWAIN scanners

F4 also asks the installed 64-bit TWAIN Data Source Manager (TWAIN is the older scanner-driver standard many makers still supply), in the background, for its sources, so a scanner whose maker supplies only a TWAIN driver can appear in the same **Flatbed scanner** list. WIA scanners are listed and usable straight away; TWAIN rows are added after them when the check finishes, without moving your selection or focus.

A TWAIN source is never chosen for you: choose it with Alt+C and the arrows, or select it and choose **Set as default scanner** to have it chosen after each F4. A TWAIN scan is one grayscale page at 300 dots per inch (DPI) from the glass, with no driver window; a driver that insists on its own window or on the feeder refuses it.

Scan installs no scanner software: a 32-bit-only TWAIN driver, or a computer without the TWAIN manager, simply lists no TWAIN rows. We have not yet tried TWAIN with a real scanner, so choose a Windows scanning row when your scanner has one. The TWAIN check gives up after six seconds, and a TWAIN scan after 90 seconds or when you press Escape.

To use Windows scanning only, turn off **Scan > Scanners > Also list TWAIN drivers**: the TWAIN rows leave the list at once, and Scan never starts a TWAIN driver until you turn it back on and press F4.

### My scanner is listed twice

One scanner can appear twice in the **Flatbed scanner** list, for example "EPSON Perfection V600" and "EPSON Perfection V600#3". That is one scanner, not two. Most scanners come with two kinds of driver, and Scan can use either: **Windows scanning (WIA)**, the way Windows itself talks to scanners, and the maker's **TWAIN driver**. Scan lists the scanner once for each. The "#3" is a number Windows adds when it has set the same scanner up more than once, for instance after it was plugged into a different USB port or its software was installed again; it counts installations, not scanners.

So that you can tell them apart, when the list has anything to tell apart each row now says which way it reaches the scanner, and the one to use says "recommended":

- "EPSON Perfection V600 (Windows scanning, WIA, recommended)"
- "EPSON Perfection V600 (TWAIN driver)"

**Which to choose:** the one marked recommended, Windows scanning. It is listed first, it is the way Scan is built to scan, and it is the one Scan chooses for you when it is the only scanner. Choose it, then **Scan > Scanners > Set as default scanner** so it is chosen every time. Try the TWAIN row only if pages from the recommended one come out blank or the scan fails. If you never want the TWAIN rows, turn off **Scan > Scanners > Also list TWAIN drivers**, and the scanner is listed once. **Scan > Scanners > Scanner details** also says which interface the selected row uses.

Scan never merges two rows just because they have the same name, because two scanners of the same model on one desk are really two. It does leave out a row that is listed twice over, and it leaves Windows' "#3" off a name when it is the only scanner of that name.

Flatbed scans are grayscale at 300 DPI unless a scanner profile chooses otherwise.

## Get pages from: scanner, camera, phone or files

At the top of the main window is **Get pages from**, four choices that are always there: **Flatbed scanner**, **Camera**, **Phone over Wi-Fi** and **Pictures or PDFs on this computer**. **F5 gets the next page from the one chosen**: it scans on the flatbed, or opens the camera, Receive over Wi-Fi, or the file chooser. Tab or F6 arrives on the chosen one, and the arrow keys choose another. Scan remembers your choice. The **Flatbed scanner** list, for choosing which scanner, comes next only while Flatbed scanner is chosen; with the camera, the phone or files chosen it is not there, so Tab skips straight to the pages.

**When no scanner is found**, the flatbed choice stays in the group and says so: "Flatbed scanner: none found, Scan is watching". If it was your choice, Scan moves to **Camera** for now and tells you once. You can still choose the flatbed; F5 then looks for a scanner again, and if it finds none it reminds you that PDFs, pictures and documents open without one: **Batch > Add files** (Ctrl+Shift+O).

**Scan keeps watching for one, without checking over and over.** Windows tells Scan the moment a scanner is connected, switched on or removed, and only then does Scan look, once, a couple of seconds later, when Windows has finished setting it up. The scanner watch uses no polling timer, so it costs nothing at all while nothing changes, and Scan says nothing. If it happens while you are in another window or program, Scan looks when you come back. Coming back to Scan with no scanner found also looks once, for the rare network scanner Windows does not report, and F4 looks at any time.

**When a scanner is removed or switched off** and Windows reports it, Scan says no scanner is found and, if the flatbed was your choice, moves F5 to the camera for now.

**When a scanner appears**, the flatbed choice takes its name ("Flatbed scanner: Canon LiDE 300"). If Scan had moved you to the camera, it moves you back and says "Scanner found, and F5 scans with it again." If you chose another source yourself, Scan leaves it alone and only says the scanner is ready.

**If the scanner never appears:** check that it is switched on and its cable is connected, or that it has joined the same Wi-Fi network as this computer. **Scan > Scanners > Windows Printers and scanners** opens the Windows page that shows whether Windows itself can see it; if it is not listed there, Scan can reach it only through a TWAIN driver from its maker (see [TWAIN scanners](#twain-scanners) above). F4 looks again at once.

## Scan a page, read it and keep a copy

1. Put one sheet on the glass in the orientation marked on the scanner.
2. Press **F5**. Acquisition captures the image. Recognition (optical character recognition, or OCR: turning a picture of a page into text) then runs with the reading model you chose; the first time Scan opens, it picks the best one already on this computer (see [Choose a local OCR model](#choose-a-local-ocr-model)). F9 opens the status window: the current stage, the reading model chosen, and which model read the selected page (or that none did, because it was judged blank first). Its **Copy Text** button puts the selected page's recognized text on the clipboard.
3. When the page is ready, press **Ctrl+E**. The recognized text is in a standard multiline editor in the main window. Read using arrow keys or your screen reader's text-reading commands. Use Shift+arrows to select, Ctrl+C to copy and normal typing to correct a word. Check names, numbers and punctuation against the source where accuracy matters.
4. Press **Ctrl+S** to save the selected page's current text as a UTF-8 text file. Choose a folder and filename. Use **File > Export > Save original page image** to keep a PNG of the original. Saving text and saving the image are separate operations.
5. Put the next sheet on the glass and press **F5** again. You can continue reading the first page. Completion appends a new page without switching away from your reading position. Tab to **Scanned pages**, select a page with the arrows, then press Ctrl+E. Edits and the selection are kept separately for each page while the window is open.

### What F5 does

F5 scans by whatever route is in front of you, so you rarely need another key:

- **Camera, Phone over Wi-Fi or Pictures or PDFs chosen in Get pages from:** F5 opens that, ahead of everything below.
- **No scanner chosen yet:** Scan looks for one and scans as soon as it is found. A lone scanner is chosen for you; with several, Scan asks you to choose one in **Flatbed scanner** (Alt+C) and press F5 again.
- **After Scan from feeder:** F5 runs the same feeder again, every sheet, without asking which one. Choosing a flatbed in **Flatbed scanner** makes F5 the flatbed again, and Scan says so.
- **With Book mode on** (**Scan > Book mode: F5 scans the next book page**): F5 scans the next book page and says when it is safe to turn it.
- **Otherwise:** F5 scans one page on the chosen flatbed.

The scanner driver does not tell Scan whether paper is waiting in a feeder, so Scan follows the way you last scanned rather than guessing.

To keep a page as a picture only, press **Shift+F5**, which scans one page without reading it. If you scan many pages that way, turn off **Scan > Read pages after scanning**: then F5 keeps pictures only, and Shift+F5 scans and reads one page. Use the image export command even if recognition fails or finds no text. An empty editor can indicate a blank sheet, an upside-down original or an unavailable recognition language. F9 distinguishes these outcomes where the engine supplies enough information.

### Scan several pages on the flatbed

Select a flatbed and choose **Scan > Timed flatbed sequence**. Enter a delay from 2 to 300 seconds; the initial value is 10 seconds. The first countdown starts immediately. Scan announces the last three seconds, then acquires one page. It waits for the image to be saved and, if **Read pages after scanning** is on, for reading to finish before starting the next countdown. Use that time to change the page on the glass. This is not a feeder or automatic page turner.

Press **Escape** or choose **Scan > Stop** to stop the sequence; if a scan or reading is underway, Scan also requests that operation to stop. Pages already saved are kept. Choosing any other command, changing a scanning option, opening a dialog or changing the selected scanner stops the sequence. It also stops on a capture, save or reading error, a skipped blank page, or the document page limit. If a page was skipped as blank, **Page > Arrange > Undo last arrangement** can bring it back. A disconnected scanner may not be detected until the next capture is attempted. We have tried the sequence with simulated scanners only, so check the first few pages from yours before a long job.

## What Scan notices about a page

Before reading a page, Scan looks at the picture, and afterwards it says anything worth knowing in the same sentence as "ready to read". It never changes the original image: anything it does is to the working copy, and the page's notes keep a record.

- **Upside-down and sideways pages are turned.** When a page reads poorly or not at all, Scan tries it upside down and turned a quarter each way, and keeps a turn only when the text then reads clearly. It says "The page was upside down, so Scan turned it." **Image > Undo image change** (Alt+Shift+Z) turns it back.
- **Blank pages are skipped.** Scan checks the full page, including the margins, before reading. It skips only sheets that look white throughout. A page number, a faint line or a mark at the edge can be enough to keep the page for recognition. Shadows and dust may also keep an empty sheet. Check the page count after a feeder scan. Scan says "Page 4 looks blank, so Scan skipped it." and **Page > Arrange > Undo last arrangement** brings it back. To read every page, turn off **Scan > Scanning options > Skip blank pages**. Then a page that looks blank stays in the document and is read by your chosen recognition model like any other; its page information (Alt+Enter) notes that it looked blank to Scan's check and was read anyway. If the reading finds no text, Scan says that the page looked blank and was read anyway. When Scan does skip a page, it says which check judged it: its own blank check, before your reading model ran. Page information keeps the same note.
- **The same sheet twice is noticed.** If a page looks the same as the one before it, Scan says so, and you can remove it with **Page > Arrange > Remove this page**.
- **Badly placed paper is mentioned.** When text runs off an edge, Scan says which, and which way to move the paper: "The right edge looks cut off. Move the paper left and scan again." A crooked page gets "The page is tilted about 5 degrees clockwise."

Scan also notices what kind of page it read:

- **Letters, bills and receipts get a short summary first.** Using plain patterns on this computer, with no AI, Scan looks for who it is from, the date, an amount due and a due date, and says them before anything else: "Page 1 ready to read. Bill from Consumers Energy, December 1, 2026. Amount due $84.12 by December 20, 2026." When it is unsure, it says nothing rather than guess. **Say a short summary first for letters and bills** turns this off.
- **Two-column pages are read in order.** When a model reports where each line sits (RapidOCR and Windows OCR do), and the page has two clear columns, Scan puts the left column before the right, with a title across both kept at the top. Tesseract keeps columns apart by itself.
- **Barcodes and QR codes are read.** No reading model reads a barcode, so Scan looks for them separately, on this computer, and says how many it found and what each holds in the same sentence: "1 QR code: a web address. Alt+Enter shows it." **Page > Page information** (Alt+Enter) lists each one as a note with its full contents, such as the address, and you can copy it from there. Scan never opens an address a code holds, and nothing is sent anywhere. See [Barcodes and QR codes](#barcodes-and-qr-codes).
- **Handwriting is mentioned.** When most lines are unsure and come back as fragments, Scan says the page may be handwriting, which the built-in readers do poorly, and suggests **AI > Ask About This Page**, which asks before sending anything.

**Scan > Scanning options** also has two switches about hearing a scan. **Read each page aloud when it is read** (off by default) speaks the whole page after the sentence about it, so a stack of pages never goes quiet; starting the next scan cuts it short. **Play sound cues** (on by default) adds a short sound when a scan starts, when a page is read, a different one when it has lines to check, and one when reading fails. The sentences are spoken either way, because no sound can carry a count.

Two more switches in Scanning options, both off by default, are for long batches:

- **Read waiting pages in the background.** While Scan has nothing else to do, pages that have never been read are read quietly, one at a time, and one sentence says how many when they are done. Escape stops it, as it stops any reading. A page that fails is tried up to three times; after the third failure it waits for you, listed in **Batch > Failed recognition jobs**. This only reads: describing a page sends its picture to an AI, and Scan never does that without asking.
- **Say a page's summary and description when I pause on it.** As you arrow through the page list your screen reader reads each row; rest on one for a moment and Scan adds what the row does not say: the summary made when the page was read, and its description if it has one. Nothing is made again; both were kept with the page when they were first made.

What Scan notices about a page can be turned off in **Scan > Scanning options** too: **Turn pages that are sideways or upside down**, **Say when the paper looks badly placed** and **Skip blank pages**. All three are on by default, and Scan remembers your choices.

### When a page with words on it is called blank

Choose **Read > Diagnose blank page** (Ctrl+Shift+B) after Scan says a page looks blank. It works on the page Scan just skipped, or on the selected page if it was judged blank and not read; with Skip blank pages off, it also works on a page that looked blank and was read anyway but had no text found on it.

A report opens in a read-only box: the picture's size, colour mode and resolution, the darkest, brightest and average value of each colour channel, how much of the picture is darker than the blank limit (251 of 255) and how much is dark enough to be ink, the check that judged it, where the page came from (the scanner's name, flatbed or feeder, and the 300 dots per inch greyscale picture Scan asked for, or the file's name), the reading model you chose and whether it ran, and your Scan and Windows versions.

After the facts comes **What to try next**, worked out from them.

When a scanner delivers a completely white picture of a printed page, the words were lost between the scanner and Scan, usually in the scanner's Windows (WIA) driver. The report says so and suggests testing the same page in Windows Scan or Windows Fax and Scan at greyscale 300 dots per inch, trying the scanner's TWAIN entry in the F4 list if it has one (see [TWAIN scanners](#twain-scanners), above), closing the scanner maker's own program, checking the cable and driver, and, until it is fixed, scanning with the maker's software and bringing the file in with **Batch > Add files** (Ctrl+Shift+O) or a paste.

The buttons beside the report:

- **Copy** puts the report on the clipboard, and **Save report** saves it as a text file.
- **Read it anyway** brings a skipped page back and reads it with your chosen model, ignoring the blank check. On a truly white picture it finds no text, which is itself an answer.
- **Turn off Skip blank pages** makes Scan read every page from now on, even ones that look blank, instead of skipping them. Turn it on again in **Scan > Scanning options**.
- **Save diagnostic files** writes a new folder, inside a folder you choose, with the report and a file of its measurements, for someone helping you. Names of folders under your user folder are replaced with [PATH]. The page picture goes in only if you check **Include the page picture**; it is off each time, because the picture shows whatever was on the glass. Nothing is sent anywhere.

## Suggested names, and Open in QUILL

When you save text, a PDF or a session, the Save dialog suggests a name from the first page's summary, such as "2026-12-07 Consumers Energy bill.pdf", in the folder you last used for that kind of document (bills with bills, letters with letters). A page with no summary is suggested as "2026-12-07 Scanned page". Change either freely; it is only a suggestion.

**File > Open in QUILL** (Ctrl+Shift+Q) puts the text of every page into the QUILL editor, pages separated by a blank line. Scan checks what is installed first: if QUILL is not but QUILL Lite is, the menu says **Open in QUILL Lite** and uses it. If neither is installed, the command still works: the text opens in your default text editor, and Scan says where QUILL can be had. The text is also kept in the Opened folder beside Scan's settings.

## Describe a page, not only read it

Reading gives you a page's words. **Page > Describe > Describe this page** (Ctrl+D) says what the picture shows: a photo, a chart, a form's layout, a logo, a signature. It opens the same window as Alternative text, with **Nearby context or intended use** already filled in from the description type and the start of the page's read text; change it if you like. Choose **Suggest** to ask your chosen AI. The AI's answer arrives as plain words: Scan takes out Markdown markup, such as the stars around a bold word, and invisible characters, so your screen reader reads only the words. As always, Scan shows you the exact picture and asks before anything is sent, and sensitive card sides are never sent. When you close the window, Scan keeps the description with the page and reads it out: "Page 2 described. A description can be wrong; the read text is more reliable." followed by the description.

- **Description type** chooses how pages are described: **Accessible** (the default, written for people who are blind or have low vision), **Detailed**, **Brief**, or **Diagram** (for charts, diagrams, maps and forms).
- **Description wording** shows the words each type sends, so you can change them; **Reset This Type** puts Scan's own back.
- **The first description takes longest**, up to half a minute; Scan says so the first time. Pages that are mostly text are better read than described.
- **Describing again** keeps the earlier description in the page's notes, so Page information shows both and you can compare them.

### Share a picture with its description

**Page > Describe > Copy picture with description** (Ctrl+Shift+D) copies the page so that its description arrives as alt text when you paste it, with the read text after it.

1. Press **Ctrl+Shift+D**. A list asks how to copy the picture. It opens on the choice you made last, until you close Scan.
2. Choose one and press Enter:
   - **Picture with its description as alt text**, the first choice. Pasted into Word or Outlook, the picture arrives with the description as its Alt Text and the read text after it.
   - **Picture only, as a bitmap**, for Paint and older programs.
   - **Picture only, as PNG**, which keeps transparency.
   - **Description only, as text**: the description, then the page's read text.
   - **Picture as a file**, for File Explorer or an email attachment: a PNG with the description and read text inside it.
   - **All of these at once**: each program takes what it understands.
3. You hear once what was copied, such as "Copied the picture with its description as alt text."

Scan writes the alt text in the form Word and Outlook read. Other programs, such as a web editor, may keep the alt text or drop it.

- **A page with no description yet** copies with the opening of its read text as alt text (its first sentences, up to about a line), and the whole text after the picture; you hear that it has no description yet. With no read text either, the alt text is empty. **Description only, as text** then copies the read text alone; with no read text either, Scan says there is no description to copy yet.
- **A page marked Decorative** copies with empty alt text, so screen readers skip it, and you hear that it is marked decorative. **Description only, as text** copies the read text alone, or says there is no description to copy. **Picture as a file**, alone or in All of these at once, carries no words inside it.

Nothing is sent, and the page's own picture is never changed.

**Page > Describe > Save described picture** saves a new PNG or JPEG with the description and read text inside the file. The alt text is the description, or the whole sentences of it that fit in 250 characters; a page with no description yet uses its read text instead. The full description and the read text go in the extended description.

Photo apps find the words in the standard IPTC accessibility fields, in either kind of file. In a JPEG, File Explorer also shows the page's name as Title and the words as Comments; a PNG carries the words in XMP and text chunks, which photo apps read.

A page marked Decorative is saved with no words inside at all: no alt text, no description and no read text. The words are written by the same code QUILL Studio uses, and nothing is ever cut: if they are too long for a JPEG, Scan says so and you can save a PNG instead.

The suggested name says what and when, such as "Page 3, Consumers Energy bill 2026-12-07 14.05.png".

**Your own pictures are never changed.** Pictures you scan, add, drop or paste are read and left as they are; Scan only ever writes new files, and refuses to save over a page's own picture.

### A report of the whole batch

**Batch > Batch report** saves every page in one table: its status, the model that read it, confidence, lines to check, summary, description and first line. Save it as a web page, which reads as a table in any browser, or as a CSV spreadsheet.

## Barcodes and QR codes

Every page Scan reads is also checked for barcodes and QR codes, with nothing to turn on. They are decoded by zxing-cpp on your computer, so this works offline and nothing about the page leaves it.

**What you hear.** After "Page 1 ready to read", Scan adds one sentence: how many codes, what kind, and what each holds, in a few words:

- "1 QR code: a web address. Alt+Enter shows it."
- "2 codes: PDF417 code, data that is not words; Data Matrix code, a USPS tracking number. Alt+Enter shows them."

The contents themselves are not read aloud, because a long address or number spoken in the middle of a page is noise. They are in **Page > Page information** (Alt+Enter), one note per code, where you can read them a character at a time and copy them:

- `QR code: https://example.org/pay`
- `Data Matrix code: USPS tracking number 9200000000000000000000, to ZIP code 12345`

**What each kind usually is:**

| What Scan says | Where you find it | What it holds |
|---|---|---|
| QR code | Bills, letters, posters, packaging, menus | Usually a web address; sometimes Wi-Fi details, contact details, an event, a phone number, an email address or text |
| Barcode | Shipping labels, receipts, library books | A number, such as a tracking or order number |
| Product barcode | Groceries and anything sold in a shop | The product's number (UPC or EAN), not its name |
| Data Matrix code | Shipping labels, medicines, parts | Often the same tracking number as the label's barcode |
| PDF417 code | Shipping labels, boarding passes, the back of a driver's licence | Usually data that is not words |

**Pages read together** (Batch > Read all waiting pages, pictures you add or drop on the window, pages from your phone, and reading in the background) are checked the same way. The sentence at the end says how many had codes, such as "2 pages have barcodes or QR codes; Page information shows them.", and each page's notes hold its own.

**USPS labels** are recognized: Scan gives the tracking number and the ZIP code it is going to, rather than the raw code. A label usually prints the same tracking number twice, as a Data Matrix code and as a barcode; Scan reports it once.

**Data that is not words** is not read out. Some codes, such as most PDF417 codes on shipping labels, hold computer data rather than text; Scan says so instead of reading out meaningless characters.

**What Scan never does with a code:**

- It never opens a web address, joins a Wi-Fi network or calls a number from a code. Copy the address from Page information and paste it into your browser if you want to visit it, and only if you trust where the paper came from: a QR code can point anywhere.
- It never looks a product number up online, so a product barcode gives you the number, not the product's name.
- It never decodes a **sensitive card** side (Page > Card sides), such as the back of a driver's licence, whose barcode holds the same private details as the card.

**Tips.** A code reads best when it is flat, in focus and at least the size of a postage stamp in the picture; the flatbed at 300 DPI reads even small ones. A code torn, creased across or cut off at the page edge may not be found. Reading the page again (Read > Read this page again) looks for codes again.

## Page information and page labels

**Page > Page information** (Alt+Enter) shows everything Scan knows about the selected page, one fact to a line: the picture's size and resolution, how far it was turned, which model read it, its confidence and lines to check, how long reading took, the word count, the summary, any description, and the notes Scan made. **Copy All** puts it on the clipboard.

**View > Page labels** chooses what each row of the page list says after its number, and in what order, because that is the order a screen reader reads them. The items are Status (read, not read, no text or failed), Confidence, Lines to check, Summary and First line. Arrow through **Items, in order**; **Move Up**, **Move Down** and **Remove** change the list, and **Add an item** with **Add** puts one back. By default a row says its number and status: "Page 3, read".

## When a command cannot run yet

Scan's menus never grey out a command to tell you it cannot run. Every command
stays in its menu and answers its key, and when it cannot run yet it says why
and what to do instead, in one sentence. For example:

- "There is no page yet. Press F5 to scan one, or choose Batch, Add files (Ctrl+Shift+O)."
- "Choose a scanner in the scanner list first." or, when none was found, "No
  scanner was found. Check that it is on and connected, then press F4. PDFs,
  pictures and documents open without a scanner: choose Batch, Add files
  (Ctrl+Shift+O)."
- "This page's picture has not changed, so there is nothing to undo."
- "Scan is still working. Press Escape to stop it, or wait until it finishes."
- "No AI is set up yet. In the AI menu, Choose Your AI sets one up."

The shortcut keys work the same way. F5 needs no scanner chosen first: it
gets a page from your **Get pages from** choice, and with the flatbed it looks
for a scanner; when none is found it says so and that PDFs, pictures and
documents open with Batch, Add files (Ctrl+Shift+O). Press Shift+F12 to hear the last sentence again. Two
places still follow the usual Windows habit: the Edit menu, whose Cut, Copy and
Undo dim when the focused text has nothing to act on, and the AI menu's own
rows, which dim together while no AI is set up.

## Convert a document online with Scribe

F5 still recognizes a page on your computer. To request an online conversion, select the page and choose **File > Export > Convert page image with Scribe for Documents**. Save a PNG in a folder you control. Scribe receives that original image, including visible handwriting or signatures. Your corrected editor text is separate. To send corrected text instead, export it with Ctrl+S and choose **File > Export > Convert saved file with Scribe for Documents**.

The confirmation names the selected file or page and Pneuma Solutions. Choose No to stop before contacting the service. If you continue, use the shared QUILL account sign-in when prompted. In the conversion dialog, read **What will be sent**, choose the output formats you need, and choose **Send and Convert**. Cancelling the dialog leaves the document local. Account information and available conversion settings may be retrieved after you choose to continue. Conversion may use Scribe account pages. Check the displayed privacy and retention information before sending a sensitive document.

After submission, **Conversions on This Computer** shows progress, results and available cancellation actions. Reopen it through **File > Export > Scribe conversions on this computer** during this session. Keep the saved source available while a job is pending. A cancellation after sending cannot recall a copy already received by the service. If sign-in or conversion fails, your local scan and edits remain available. In Safe Mode (`--safe-mode`), online conversion is unavailable. No online request starts from scanning, OCR, opening a local session or application startup.

## Beta features

A beta feature works, but is new: its wording, its keys or what it does may change in a later version, and it has been tried by fewer people than the rest of Scan. Beta features are off until you turn them on, and turning them off again removes them from the menus without changing anything else.

To turn them on or off, choose **Scan > Scanning options > Show beta features** (Alt+S, then O, then E). Scan says "Beta features are on. Perspective Connect jobs is in the Scan menu." or "Beta features are off.", and remembers the choice the next time it opens. Each beta command says "(beta)" in its name.

Feedback on a beta feature is especially welcome: what worked, what was confusing, and what you expected to hear. Use the usual QUILL feedback channel and say which beta feature you mean.

## Perspective Connect jobs (beta)

Perspective Connect is an online service where a person, or an AI agent working for them, sends a *job* to an app you have signed in to. For QUILL Scan a job is one or more pictures or PDFs with a title and, often, a few words of instructions: "Chapter 3, please read these pages". Scan takes the job, reads the pages on your computer like any other pictures, and, when you choose, sends the text back to whoever sent the job.

This is a beta feature: turn on **Show beta features** first (see above). In Safe Mode it is off, and both commands say "Perspective Connect is off in Safe Mode."

### What is sent, what is kept

- **Nothing is sent until you choose.** Opening the jobs window, signing in and refreshing only *ask* Perspective Connect for your jobs. Your scans, your other pages and your files are never sent.
- **Only the job's own files come in.** Claim and read downloads the files that came with the job into Scan's own temporary working folder, never beside your files, and adds them as pages.
- **Only the text you send goes out.** Send text uploads one text file: the corrected text of that job's pages, in order, each page under a "Page 1", "Page 2" line. Pages from your own scans are never included, and neither are the pictures.
- **Your sign-in** is kept in Windows protected storage (Credential Manager), never in a settings file. Sign out forgets it.
- **What the sender sees about your computer** is a device name such as "QUILL Scan on HOME-PC" and a random device number Scan makes once, so the same job is not taken twice. Neither contains your name or anything else about you.
- Scan remembers the workspace you chose and the titles of the jobs you have claimed and not finished, in `connect.json` beside its other settings, so you can finish a job after closing Scan. A saved session also remembers which pages belong to a job.

### Sign in

You need a Perspective Connect account first. To create one, or to check that yours works, sign in on the [Perspective Connect sign-in page](https://perspectiveconnect.com/login). Scan does not need you to stay signed in there: it opens Perspective Connect's own sign-in page in your browser when you choose Sign in.

1. Choose **Scan > Perspective Connect jobs (beta)** (Alt+S, then N). The **Perspective Connect jobs** window opens. If you are not signed in, Scan says "You are not signed in to Perspective Connect. Choose Sign in to begin." and focus is on **Sign in**.
2. Press **Sign in** (Alt+S). Your web browser opens at Perspective Connect. Scan says "Sign in to Perspective Connect in your web browser, then come back here. Press Escape to cancel."
3. Sign in in the browser and allow QUILL Scan. The browser page then says you can close the tab.
4. Return to Scan. It says, for example, "Signed in to Perspective Connect. 2 jobs are waiting.", and focus moves to the jobs list.

Press Escape while Scan is waiting for the browser to cancel the sign-in; Scan says "Sign-in cancelled." and the window stays open. If nothing happens for five minutes the sign-in stops by itself: "Sign-in took too long and was stopped. Choose Sign in to try again." Once signed in, the same button is **Sign out** (Alt+O), which says "Signed out of Perspective Connect."

### The jobs window

In Tab order:

- **Sign in** or **Sign out** (Alt+S or Alt+O).
- **Workspace** (Alt+W), only when your account has more than one workspace. Choose one with the arrow keys; Scan lists that workspace's jobs and remembers the choice.
- **Jobs** (Alt+J): one row per job, for example "Chapter 3, from Taylor, 3 files, sent 9 December at 2:15 PM". Jobs you have claimed and not finished come first and start with "Claimed by you". The rest are waiting, oldest first.
- **Instructions** (Alt+I): what the sender asked for with the selected job, read-only. It is shown to you; Scan never acts on it by itself.
- **Refresh** (Alt+R) checks again. Scan says how many jobs are waiting: "No jobs are waiting.", "1 job is waiting." or "2 jobs are waiting.", and how many claimed jobs you still have to finish.
- **Claim and read** (Alt+L).
- **Send text** (Alt+X).
- **Fail job** (Alt+F).
- **Close**, or Escape. Jobs you have claimed stay yours.

F1 on any of these says what it does.

### Claim a job and read it

1. Select the job in the list and press **Claim and read** (Alt+L). Scan says "Claiming Chapter 3 and getting its files."
2. When the files have arrived, the window closes and the pages are added and read in the main window, as any pictures are: "Added 3 pages from Perspective Connect.", then the reading sentences you know. Files that are not pictures or PDFs are counted and skipped.
3. Check and correct the pages as usual (Ctrl+Alt+. moves to the next line worth checking, and F7 checks the spelling).

The first device to claim a job gets it. If another computer took it first, Scan says "That job was claimed on another device." and refreshes the list. If a file could not be downloaded, Scan says so and keeps the job yours: choose the job, now marked "Claimed by you", and **Claim and read** again.

### Send the text back

When the pages are read and corrected, choose **Scan > Send text to Perspective Connect (beta)** (Alt+S, then D), or select the claimed job in the jobs window and press **Send text** (Alt+X).

- When pages from more than one job are in Scan, choose which job to send.
- If some of the job's pages are not read yet, or still have lines to check, Scan asks once, for example "1 page of this job is not read yet. Send the text anyway?" **No** is the default and sends nothing: "Nothing sent. The job is still yours."
- Scan says "Sending the text to Perspective Connect.", uploads one text file named after the job ("Chapter 3.txt"), marks the job complete, and says "Sent the text of 3 pages to Taylor. The job is complete."

### When a job cannot be done

Select the job and press **Fail job** (Alt+F). Type one line saying why, for example "The pictures are blank", and press Enter. The sender reads that line. Scan says, for example, "Told Taylor that Chapter 3 cannot be done." Cancel sends nothing: "Nothing sent. The job is unchanged."

### When something goes wrong

Every problem is one plain sentence, and nothing is lost: your pages stay in Scan and a claimed job stays yours.

- "Couldn't reach Perspective Connect. Check your connection and try again." Check the internet connection and press Refresh.
- "Your workspace needs a Perspective Connect plan before it can receive jobs. Someone who manages the workspace can subscribe on the Perspective Connect website."
- "Your Perspective Connect sign-in has ended. Sign in again to continue." Press Sign in.
- "Perspective Connect is busy. Wait a minute and try again."
- "Perspective Connect is not set up in this build yet." This copy of Scan cannot use the service; a later version will.
- "Perspective Connect is still working. Wait a moment." A button was pressed while the last request was still running.

## Find commands and help

Use Alt to reach the menu bar. **File** starts a new session, saves text, exports a PDF, an image or the session, and exits. **Edit** holds Undo, Redo, Cut, Copy, Paste, Delete, Select All, the Find commands and the Spelling submenu. **View** focuses the editor, reports status and repeats the last message. **Scan** gets pages in: it scans, opens the camera or your phone, refreshes scanners and stops a scan. **Page** acts on the page in front of you, with Describe, Arrange and Card sides submenus; Arrange keeps page order only. **Image** (Alt+M) changes the current page's picture: crop, straighten, rotate, flip, clean up, split, replace, undo and revert. **Read** reads a page again, moves to lines to check and headings, compares reading models and holds the reading models and settings. **Batch** adds pictures or PDFs, reads many pages at once and saves the batch report. **AI** holds Ask and the other AI commands.

**Help** offers:

- contextual help (F1) and the user guide (Ctrl+F1);
- the **Key card** (Alt+Shift+/) and the keyboard reference;
- **What's new** (Ctrl+Shift+F1), the notes for the version you have;
- **Changelog** (Alt+Shift+F12), every version's changes;
- Check this PC and the face model;
- **Check for updates** (Ctrl+Alt+U) and **Release Channel** (Alt+H, then R);
- **Family news** (Ctrl+Alt+PageDown);
- **Report an issue** (Ctrl+Alt+F2) and **Email support**;
- command search (Ctrl+Shift+P) and About.

**Help > Check for updates** reads the QUILL family's signed list of QUILL Scan releases to find out whether a newer version exists. If one does, it shows what changed and offers to download it; the download is checked against the size and SHA-256 the list gives before Scan offers to install it and restart. An installed copy is offered the installer, a portable copy the portable ZIP. Nothing is downloaded until you say so. **Help > Release Channel...** (Alt+H, then R) is the same window as in every QUILL app: it says whether you are offered Stable releases only, or Beta or Dev builds too, and lets you change that. QuillVille, the QUILL family's app store, can also install QUILL Scan and keep it up to date. **Help > Report an issue** opens the QUILL support form: choose what kind of problem it is, describe it, and Scan writes the whole message, with your Scan and Windows versions, into your own mail program, addressed to support@community-access.org; nothing is sent until you press Send there. **Help > Email support** opens a blank message to the same address, for anything you would rather say in your own words. The address and the subject are put on the clipboard first, so if no mail program opens you can paste them into any email.

When you choose **Install and restart now**, QUILL Scan closes and a small window
opens in its place, titled "Updating QUILL Scan". It says what the update is doing,
for example "Waiting for QUILL Scan to close", "Installing the shared runtime: 40
percent" or "Finishing", with a progress bar beside it, and you hear each new
step, at most every thirty seconds. The installer runs quietly, with no pages
to answer. The version you already have starts this window, and versions before
1.4.0 do not have it, so you first meet it when you update from 1.4.0.

- **Cancel** stops the update before anything is changed, and Scan opens
  again as it was. It is there only while stopping is safe. Once the update is
  replacing files it is turned off, and you hear why: stopping part-way could
  leave Scan broken.
- **Close**, or Escape, closes only that window. The update keeps going.

When it is done, Scan opens again by itself and says "Updated to" and the new
version number. If the new version cannot be installed or does not start,
Scan goes back to the version you had and tells you what happened; nothing
of yours is changed. An update that brings a new QuillVille Runtime makes
Windows close the small window part-way. The update carries on, and Scan
still opens again when it is done.

If you would rather answer the installer's own pages, turn on **Show Each
Installer's Full Setup Window** in QuillVille's Options menu. A portable copy
updates without this window: Scan closes, its folder is swapped for the new
one, and it opens again.

Press **Ctrl+Shift+P** to search menu commands. Type part of a name, move into the matching list and press Enter to execute. Escape closes the palette. A command that cannot run right now says so in the list. **F1** opens help for the focused control, and **Ctrl+F1** opens this guide. **F9** gives a readable status summary including scanner, settings, acquisition or recognition state, current page and page count.

The HTML guide opens locally in your browser. Use heading navigation or Ctrl+F to find a topic. The packaged docs folder also contains EPUB editions for offline reading.

## Hear the last message again

QUILL Scan announces what it is doing: a page stored, recognition finished, a session saved. If you missed one, press **Shift+F12** or choose **View > Repeat last message**. Scan speaks and brailles the same words again. Repeating changes nothing: the Activity status item and **F9** still show the same message. **F9** remains the full status report.

## Recover an interrupted session

If QUILL Scan stops unexpectedly, for example in a power cut or a crash, unsaved pages are not necessarily lost. While you have unsaved work, Scan keeps one private recovery copy of the pages, their order, the original OCR and your edits in your own Windows profile, under `%LOCALAPPDATA%\QuillVille\Scan\recovery`. It refreshes the copy within about twenty seconds of a change and removes it when you save the session, discard the work or close Scan normally. One exception: when you start a new session and choose **Don't Save**, the copy is set aside, and **File > Recover interrupted session** can bring those pages back until you close Scan. Other Windows accounts on the computer do not share that folder. Nothing in it is sent anywhere.

The next time you open Scan after an interruption, a question says that Scan did not close normally and gives the date and time of the recovery copy.

- **Yes** restores the pages, their order and your edits as unsaved work, and says how many pages came back. Press **Ctrl+Shift+S** to save them as a session.
- **No** asks once more, then deletes the recovery copy. This cannot be undone.
- **Cancel**, the default button, keeps the copy for later; Enter and Escape both choose it. Choose **File > Recover interrupted session** when you are ready; that command is available whenever a recovery copy is waiting. If Scan started in the notification area, the question waits for that command instead of appearing over a hidden window.

If you already have unsaved pages open, restoring asks before replacing them. A recovery copy that is damaged is never opened in part: Scan says it could not be restored, changes nothing and offers to delete it. Scan keeps at most three interrupted sessions and deletes any that are more than two weeks old.

Recovery is a safety net, not a save. A change made in the last few seconds before an interruption may be missing, a session with more than about 512 MB of page images is not copied (Scan says so once, and you should save it), and if the copy cannot be written, for example because the disk is full, Scan says so once and your open work is unaffected.

For documents you do not want copied to your profile at all, such as identity cards, choose **File > Export > Recovery checkpoints** before you scan and turn them off. The existing copy is deleted at once and the choice is remembered until you turn them back on.

## Stop, retry or leave

**Scan > Stop** or **Escape** asks the active acquisition to stop. The driver may take time to acknowledge. A page already delivered may still be available: check the page list and F9 before retrying. If discovery or acquisition fails, wake the scanner, check its connection, refresh and try again.

To keep the entire document, choose **File > Save session** (Ctrl+Shift+S). A .qscan file stores the ordered images, original OCR, corrected text, selected page and text selections. Choose a location you control. Reopen it after restarting with **File > Open session** (Ctrl+O), even when no scanner is connected. To share just one page, export its text or PNG. To start again with no pages, without closing Scan, choose **File > New session** (Ctrl+N); see [Start a new session](#start-a-new-session).

Your working copy is temporary. Closing prompts before discarding unsaved work. Save again after editing or adding pages. If a save fails, the previous session file stays intact. Following an interruption, Scan offers to restore unsaved work at the next launch; see [Recover an interrupted session](#recover-an-interrupted-session). You can also open your last explicitly saved session.

### Keep a searchable session library

Open **Scan > Scanning options > Library and processing settings** and choose
the folder that should hold saved `.qscan` documents. The folder is remembered
locally. When pages are ready, choose **File > Save to session library**. Scan
uses a collision-safe name and never replaces an existing session.

Choose **File > Search session library** to work with the library:

- **Choose folder** selects or changes the location for this visit; the
  confirmed location is saved in Scan's settings.
- **List all sessions** shows page counts, favorites, categories, tags and
  waiting/failed recognition counts without requiring a search phrase.
- **Search** looks through corrected page text, user notes, metadata, tags,
  bookmarks and locally reviewed mail fields. Select **Include subfolders**
  before listing or searching nested folders.
- **Rebuild search index** writes a local search index, `library.sqlite3`, in
  the library folder and reports whether it agrees with the session files.
  Search and List all use the index when it agrees with every file they look
  at. When there is no index, or a file is new or has changed since the last
  rebuild, or the index cannot be read, they read the session files
  themselves instead. The results are the same either way; the index only
  makes them faster.
- **Open selected session** validates the complete `.qscan` file before
  replacing the current document. Unsaved work is confirmed first, and Scan
  opens at the saved page.

The library is reversible. **Back up selected** keeps a copy in the library's
`.quill-backups` folder, adding a number if the name is taken. **Move selected
to trash** changes no source or export and keeps the saved session restorable.
**Restore from trash** lists the trashed sessions by file name and restores the
one you choose to the library's top folder. **Empty trash** permanently removes
`.qscan` files only after an explicit confirmation.

**Back up library** writes one verified ZIP backup. If the file you choose
already exists, the Save dialog asks before replacing it. Yes replaces the old
backup only once the new one is complete and verified, so a failure part-way
through leaves the old backup as it was; No leaves it untouched.
**Restore library backup**
first checks the whole backup for unsafe paths and sizes, then restores each
valid session and skips any that are invalid or already present. Existing files
are never overwritten; the result reports restored and skipped sessions. Search
and restore remain local. Search and List all stop at 250 files, 10,000
entries, a 256-character search, 512 MB per file and 2 GB in all, so a damaged
or unusually large folder fails plainly.

### Library and processing settings

Choose **Scan > Scanning options > Library and processing settings**. The window
opens on the library folder; Tab moves through the rest.

- **Session library folder**: where **File > Save to session library** keeps
  documents. It is blank until you choose one. **Choose library folder** opens a
  folder picker.
- **Storage reserve in MB**: the free disk space Scan insists on before it scans.
  It starts at 200.
- **OCR runtime threads**: how much of your processor reading may use. It starts
  at 0, which decides for you. Try 1 or 2 if the computer is slow while Scan
  reads. The most is 64.
- **Braille translation table**: the table for braille-ready files. It starts at
  `en-ueb-g2.ctb`, contracted Unified English Braille.
- **BRF cells per line**: 40 to begin with, from 10 to 100.
- **BRF lines per page**: 25 to begin with, from 5 to 100.

**Restore processing defaults** puts everything back except the library folder.
Choose OK to keep your changes.

## Start a new session

When you have finished one document and want to scan the next, press **Ctrl+N** or choose **File > New session**, the first command on the File menu. You do not need to close Scan.

If the pages have unsaved work (pages scanned or added, or text edited, since you last saved the session), Scan asks "Save this session before starting a new one?"

- **Save** opens Save session. Once the session file is written, Scan starts the new session. If you cancel the Save dialog, or the save fails, nothing is cleared.
- **Don't Save** starts the new session at once. The pages are not lost straight away: until you close Scan, **File > Recover interrupted session** can bring them back. If you turned recovery checkpoints off, nothing is kept and the question says so.
- **Cancel**, the default button, keeps everything as it was. Enter and Escape both choose it.

With no unsaved work, Scan starts the new session without asking. With no pages at all, it says "Already a new session" and does nothing else.

A new session clears every page, its text, the page list and the page arrangement undo history, and Scan's own temporary copies of the page pictures. Pictures, PDFs and documents you added from your own folders are never touched: Scan copied them in when you added them, and the files stay where they are. Your scanner, your settings, your AI sign-in and the window stay as they are. Scan puts you back where it starts, on the Get pages from choice, and says "New session. No pages."

## Move to a new computer

QUILL Scan can take your settings, and those of every other QUILL app on this
computer, to a new computer in one file.

1. On the old computer, choose **File > Back Up Family Settings...**
   (Ctrl+Shift+F10) and save the zip file. Copy it to the new computer by
   memory stick, email or a cloud folder.
2. On the new computer, install QUILL Scan and choose **File > Restore Family
   Settings...** (Ctrl+Shift+F11). Pick the file. QUILL Scan says which apps'
   settings it will change. If another QUILL app is open, it asks you to close
   that app first and stops. Then it asks Yes or No, and writes nothing until
   you choose Yes.
3. Close QUILL Scan. Because it was open, the restore is made ready rather than
   written straight away: your settings are put back the next time a QUILL app
   starts while no other QUILL app is open, and a message says which apps were
   restored.

It is the same file QuillVille's **Tools > Back Up Family Settings...** makes,
and the same file the other QUILL apps make, so a backup made in any of them
restores in any of them, and you never need QuillVille for it. For QUILL Scan it
carries your options, reading and describing choices, your scanner profiles and book presets, the Scan key you chose, the folders it uses, page labels and system tray choices. The scanner and camera you set up and a paired phone belong to the old computer, so you set them up again. When the restore finishes, its message names each account to sign in to again. Your session library is in the folder you chose for it: copy that folder yourself. Caches, logs, recordings and downloads stay behind, and so
do passwords, keys and sign-ins: Windows protects them for the old computer
only, so you sign in again on the new one.

**Scan > Scanning options > Data folder...** points the family's shared data
folder at a folder that OneDrive or Dropbox keeps in sync, so two computers
share it. QUILL Scan's own settings come along too: while the family uses a
folder you chose, they live in a QUILL Scan folder inside it. The scanner,
camera and paired phone, and Scan's logs, stay on each computer.

The whole story, with where each app keeps its data, is on the website:
[Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## Troubleshoot a Windows setup

Start with **Help > Check this PC**. It lists, in one readable window, every reading model and whether it is ready, where Tesseract was found, the scanners found at the last refresh, whether Windows lets desktop apps use the camera, each camera by name and how it last opened, whether Face in View's face model is downloaded, which editor Open in QUILL will use, your Scan key, your phone folder, and whether Scan starts at sign-in. **Copy All** puts the report on the clipboard, for an email to support.

- **USB scanner missing.** Check the cable and power, then confirm the scanner works in Windows Scan. The manufacturer's WIA driver may be needed. Refresh the scanner list after driver setup.
- **Network scanner missing.** Confirm the computer can reach the scanner on the local network and that Windows lists its scanning function. Guest-network isolation, a firewall or a sleeping multifunction device can prevent discovery. Ask your administrator about local policy. QUILL Scan does not change system settings.
- **A Freedom Scientific PEARL is not in the camera list.** Install Freedom Scientific's free Document Camera Driver (FSCamDSBridge), 64-bit, with the camera unplugged; see [A Freedom Scientific PEARL camera](#a-freedom-scientific-pearl-camera) under [Capture a page with a camera](#capture-a-page-with-a-camera).
- **Busy scanner.** Close other acquisition apps using the device and wait for the current job to settle. Visually or physically check the scanner if safe, then retry.
- **Could not look for scanners.** The search itself failed, and the reason is written to `quill.log` in the `QUILL Scan\logs` folder under your Windows roaming application data folder (`%APPDATA%`). Check that the Windows Image Acquisition service is running (Services, Windows Image Acquisition). If Scan still finds nothing, install QUILL Scan again to restore any missing component.
- **OCR unavailable.** Check Windows language and OCR components. The original page image can still be saved. On a computer without Windows OCR, image capture and text recognition have separate outcomes.
- **Save failed.** Keep the window open. Choose a writable folder with free space and save again. A failed export leaves an existing destination intact.

## Offline use and credits

Recognition runs on your computer with the OCR model you chose. A network scanner communicates on your local network. Project links in About open the browser on your request. Use local, access-controlled destinations for sensitive documents. Temporary-file cleanup does not guarantee secure erasure.

Pneuma Solutions created PageScan, the MIT-licensed acquisition library. Barcodes and QR codes are read by zxing-cpp (Apache 2.0), on this computer. Help > About credits PageScan and links to its project, license and third-party notices. The installed copy includes the notices for every bundled component.

## Choose a local OCR model

The first time QUILL Scan opens, it chooses the best reading model already on this computer and says so with the scanner count, for example "Reading with RapidOCR v6 Small." It tries RapidOCR first, then Tesseract, then Windows OCR. Once you choose a model yourself, Scan never changes it.

Open **Read > Reading models and settings**. The **OCR models** list names every engine QUILL Scan can use on this computer. Each row starts with what the model is best at, in plain words, such as "Best for many languages: Tesseract 5", and ends with whether it is ready. Arrow through it; **Model details** below the list gives what the selected model is good at, where it runs, its licence, its size and any caveat, and ends by saying where the model was found on this computer, such as "Found: C:\...\tesseract.exe", or what is missing. The optional path boxes for Tesseract and Docling can stay empty: empty means Scan looks for the program itself. Selecting a row downloads nothing.

- **Windows OCR** needs no setup. It uses the OCR languages installed in Windows.
- **RapidOCR PP-OCRv6 Small** is included with QUILL Scan and is the recommended choice for fast recognition on the CPU. It needs no download and no graphics card.
- **Tesseract 5** is an optional install with very broad language coverage; see the next section.
- **PP-OCRv5 Mobile** offers optional small models for English and other language groups. They use the same detector and recognizers as Dotted Page, but Scan's own processing, so results can differ. Each group is a separate download of about 12 MB; see [PP-OCRv5 language models](#pp-ocrv5-language-models) below.
- **PP-OCRv5 Enhanced English** is an optional download of about 165 MB. It uses Dotted Page's larger detector and recognizer through Scan's own processing; it can take more time and memory, and is not necessarily more accurate.
- **PP-OCRv5 ONNX** is a larger optional model for comparison, a download of about 91 MB.
- **PP-OCRv5 OpenVINO** is an experimental speed path for Intel computers, a download of about 51 MB.
- **Granite Docling 258M** is experimental and produces structured Markdown for pages with tables, formulas and code. On Windows x64, select it and choose **Install Granite Docling** (Alt+S).
  - **Before it asks you anything**, Scan checks that the drive has 12 GB free. If it hasn't, or Scan can't tell, it says so and suggests RapidOCR, and nothing is downloaded. With less than 8 GB of memory, Scan warns that Granite may be slow or run out of memory; you can still go ahead.
  - **When you confirm**, setup downloads a private Python runtime, Docling, CPU-only PyTorch and the model, several gigabytes in all. Every package comes from a fixed list and is checked against its SHA-256 before it is installed, and so is each model file. Nothing that needs a graphics card is downloaded.
  - **Before the model files are fetched**, setup checks that PyTorch can calculate on this computer's processor. If it can't, setup stops, says why, and suggests RapidOCR, so you don't wait for a model that couldn't run.
  - **Last**, setup reads a generated test image offline to prove recognition works. Then choose **Use Selected Model**.
  - **If you already installed Docling yourself**, enter its executable in the Docling box. Scan always uses the program you name there first. If you name none, Scan uses its own installation, or a Docling it finds already installed. Setup never clears what you entered.
  - A picture inside a page comes back as a short marker, its description in square brackets or "[Image]", instead of a long run of image data in your text.
  - **Remove Model** removes only the private installation.
  - Check math and code against the original page.

Every one of these reads the page on your computer. No page image or recognized text is uploaded by any of them.

To add a PP-OCRv5 model, select it and choose **Download Model** (Alt+D). Scan asks before anything is fetched. The question names the source address, the download size, the size on disk, the folder it is saved in and the licence. If Windows reports a metered connection, Scan asks about that first. Only the model files are downloaded, and each downloaded file is checked against a pinned SHA-256 before installation. Model downloads are turned off in Safe Mode.

During a download, focus moves to **Cancel Download** (Alt+W). **Progress** (Alt+P) holds the current percentage, and Scan speaks the progress at each quarter. Cancelling keeps what has arrived, so choosing Download Model again carries on. A failed download says why and leaves your pages and settings unchanged. **Remove Model** (Alt+R) deletes a downloaded model after a confirmation that gives the space it frees.

When the model you want is ready, choose **Use Selected Model** (Alt+U) or press Enter. If the selected model is not ready, Scan says so and keeps the dialog open. **Close** or Escape leaves your current model unchanged. While a model is downloading, wait or cancel the download before choosing a model. The new model is used for the next page you scan, and **Read > Read this page again** applies it to a page you already have. To try a model on one page without changing your choice, use **Read this page again with** in the page's context menu (see [Use context menus](#use-context-menus)).

## A second reading when a page reads poorly

When a page's reading is unsure (its lines have low confidence) or the model
fails, Scan may try a ready, language-compatible model and keep the result with
the higher reported confidence. It says when it switches. Confidence is not a
guarantee of accuracy; compare the words with the page.

This setting is on by default; **Read > Try a second model when a page reads
poorly** turns it off. Automatic fallback is currently limited to the explicit
English PP-OCRv5 models or Tesseract configured for `eng`, using a ready
English-capable Tesseract, RapidOCR v6 or PP-OCRv5 ONNX as applicable.
Tesseract is chosen only when its configured language is exactly `eng`.
Scan does not assume the intended language for a Windows OCR or RapidOCR v6
first reading, or for non-English or mixed-language settings. It says when
no compatible automatic second reading is available; use **Read > Compare
reading models on this page** to choose alternatives yourself. **Read > Read
this page again** always uses only your chosen model.

## PP-OCRv5 language models

These are optional, local reading models for printed text. They add choices rather than replacing Windows OCR, Tesseract, RapidOCR v6 or your selected model. Open **Read > Reading models and settings**, select the group for your page, choose **Download Model**, confirm the source, size, folder and licence, and then choose **Use Selected Model**. Selecting a row alone downloads nothing. Each group keeps its own copy of the detector, so removing one group does not remove another. Downloads can be resumed or removed in the same dialog.

- **English** uses the small English recognizer.
- **Latin** covers French, German, Spanish, Italian, Portuguese, Dutch, Catalan, Danish, Norwegian, Swedish, Finnish, Polish, Czech, Slovak, Slovenian, Croatian, Hungarian, Romanian, Turkish, Latin, Icelandic, Irish, Estonian, Latvian, Lithuanian, Malay, Indonesian, Vietnamese, Afrikaans and Swahili.
- **Cyrillic** covers Russian, Ukrainian, Belarusian, Bulgarian, Serbian, Macedonian, Kazakh and Mongolian.
- **Greek** covers Greek.
- **Arabic script** covers Arabic, Persian and Urdu. Scan applies right-to-left text handling and orders positioned line fragments from right to left for this model.
- **Devanagari** covers Hindi, Marathi, Nepali and Sanskrit.

Each mobile group downloads the detector and its own recognizer, around 12 MB together. **Enhanced English** downloads the larger detector and recognizer, about 165 MB. The Tesseract language box applies only to Tesseract; it does not select a PP-OCRv5 group. Pick the appropriate row instead.

These are the model files used by Dotted Page, not Dotted Page's complete reading pipeline. Scan arranges and prepares pages differently, and the same model can give different results. Small print and non-English text may be misread. Model confidence is not a guarantee of accuracy, especially across languages. Review the text and use **Compare reading models on this page** when the result matters. Mixed-script pages, right-to-left layout and complex documents may require corrections. The bundled RapidOCR v6 remains the recommendation for general use; no new model is selected automatically.

## Compare OCR models on one page

When one model misreads a page, let two or more read it and choose between them. Select the page and choose **Read > Compare reading models on this page**. A list offers every model that is ready on this computer, all selected; press Space to clear the ones you do not want, then Enter. At least two must stay selected. If only one model is ready, Scan says so and names **Read > Reading models and settings** as the place to set up another.

Each model reads the page's working image, with its rotation, on this computer. Nothing is uploaded and your text is not changed while they run. Scan speaks each model's name as it starts, and Escape stops the comparison. A model that fails does not stop the others; its row gives the reason.

The results open in a dialog. **OCR results** (Alt+O) has one row per model with its time, average confidence where the engine reports one, and the number of lines to review. **Details and recognized text** (Alt+T) holds the selected model's text, followed by its line differences from the first model that produced a result: lines starting with a minus sign are the first model's, lines starting with a plus sign are this one's. The sentence at the top of the dialog says whether the models agree.

- **Copy Result** (Alt+C) copies the selected model's text.
- **Use This Result** (Alt+U) replaces the page's OCR and text with the selected result. If you have corrected the page, Scan asks first, and No is the default answer.
- **Ask AI About These Results** (Alt+A) closes the dialog and runs **Compare OCR Results with AI**, described under Use the AI menu. It asks before any text is sent.
- **Close** or Escape changes nothing.

You can also take one line at a time. **Lines that differ from your page** (Alt+L) lists each line where the selected model read the page differently from your text: "Line 4. Yours: Thc quick fox. Tesseract: The quick fox." Press Enter, or choose **Use This Line** (Alt+N), to put that model's line into your page; the line leaves the list and the rest of your text is untouched. Arrow to another model in OCR results and its lines are listed instead, so you can take each line from whichever model read it best. When you close the dialog, the lines you chose are in your page.

The comparison stays with the page and is saved in the scan session, so it is still there after you reopen the session. Running a new comparison on the page replaces it.

## Save all pages and text in one archive

**File > Export > Save all pages and text** writes one ZIP file holding, for every page in order: the original image, the replacement working image if the page has one, the original OCR, your corrected text, and the text from each model in the page's saved comparison. `all-pages-corrected.txt` joins the corrected text of every page, and `manifest.json` lists which file is which. File names inside the archive come from page numbers and model names only, never from your own file names.

The archive is created on this computer and replaces an existing file only after it is complete, so a failed export leaves the earlier file as it was. If a page image is missing or the document is too large, Scan says which and writes nothing. Working rotation is not applied to the images; export a PDF or a working image copy for the rotated picture.

## Use Tesseract for local CPU recognition

To use Tesseract on Windows x64, choose **Read > Get Tesseract** or use an existing installation. QUILL Scan uses the CPU and the local page image. Saving Tesseract settings checks the engine and selected languages locally. If either is missing, choose Yes in the Get Tesseract prompt to download setup, or No to keep working. Cancelling the settings dialog skips the check. Recognition stays local.

1. Open **Read > Reading models and settings**.
2. Choose **Tesseract**.
3. Tab to **Tesseract executable** and enter the full path to tesseract.exe, or leave it blank for QUILL to find an installed copy.
4. Enter the language code, such as **eng** for English.
5. If the language files are outside the standard installation, enter the folder holding **eng.traineddata** in **Tesseract data folder (optional)**.
6. Choose **Use Selected Model** to remember your settings.
7. Press F5 to scan and recognize the next page. Escape stops active Tesseract recognition. Press F9 to hear the status or Ctrl+E to focus recognized text.

If recognition fails, your page image and text edits remain available. Check the executable, language code and data folder before the next scan. To switch back, choose **Windows OCR** in the same dialog. Each settings control has contextual F1 help.

After correcting settings, choose **Read > Read this page again** to retry the selected page, even if it already has recognized text. The command also works on pages scanned without OCR. Existing edits stay in the editor. F9 includes the selected engine in the status report.

### Obtain the optional engine or missing languages

You can also choose **Read > Get Tesseract** later. Scan checks the local executable and the selected language first. If something is missing, confirm the approximately 50 MB download to open the UB Mannheim Windows x64 installer. QUILL verifies the installer against a pinned SHA-256. Press Escape during download to cancel. Windows setup lets you review the destination and languages, or cancel. English is included. Additional languages selected in setup may need internet access.

QUILL Scan never elevates its own process. On a computer without administrator
rights, use a trusted per-user or portable Tesseract installation and put the
full `tesseract.exe` path and, when needed, its `tessdata` folder in **Read >
Reading models and settings**. QUILL also discovers common
`%LOCALAPPDATA%\Tesseract-OCR`, `%LOCALAPPDATA%\Programs\Tesseract-OCR` and
per-user Scoop locations without a PATH change. If the official setup requests
administrator approval that is not available, cancel it; a local OCR choice
such as RapidOCR or Windows OCR remains usable.

After setup, choose **Get Tesseract** again to check the engine and language. For a custom install, first enter its executable and language data folder in **Read > Reading models and settings**. Choose **Read this page again** to retry. Safe Mode disables downloads. Windows OCR remains available without obtaining this component.

- [Tesseract Windows distributions](https://tesseract-ocr.github.io/tessdoc/Downloads.html)
- [UB Mannheim installer release](https://github.com/UB-Mannheim/tesseract/releases/tag/v5.4.0.20240606)
- [Tesseract engine license](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE)

## Check and correct a page

Focus the page list and press **F1** for its controls, or select a page and choose **Page > Check this page** for working dimensions, rotation relative to the original, and the last OCR result. Sparse text or uniform brightness can warrant review even when a page is valid. These checks cannot establish that all content was captured.

To turn, crop or clean up the picture, use the **Image** menu (see [Change the page's picture: the Image menu](#change-the-pages-picture-the-image-menu)). Choose **Read this page again** to retry on the working image. Switch pages or continue editing while it runs. Escape discards the pending result. If you have not edited the page, the new reading simply becomes its text, and Scan says so. If you have, your edits stay and the new reading waits: **Use the second reading** lets you read it and choose Yes to replace your text, or No, and Scan says "Kept your text." Save the session to keep the orientation, undo history, original text, editor text and retry result.

### Go straight to the lines worth checking

To find a recognized line in its original picture, place the cursor inside it
or select text within that line, then choose **Read > Locate text on page
picture**. This works only while the page text is exactly as recognized: any
edit on the page makes positions unavailable. Scan reports the approximate area as percentages from the left
and top of the original stored picture, before its orientation is applied.
Your text selection stays where it was. Scan says when a position is unavailable:
for example, if the OCR engine supplied no location, the line occurs more than
once, the page text was edited, or the image identity cannot be verified. This is a
spoken description, not a visual highlight.

The reverse route is also available where OCR supplied line positions. Choose
**Read > Find text in picture by region** and type the left, top, width and
height of an area of the working picture, as percentages from 0 to 100. If
exactly one unchanged recognized line has its centre in that area, Scan
selects it; otherwise it says so. Nothing guesses through an edited page or a
replaced image.

A model that reads a page says how sure it is of each line. **Read > Next line to check** (Ctrl+Alt+.) selects the next line it was unsure of and says it with its place: "Line to check, 2 of 5: Thc quick fox." **Previous line to check** (Ctrl+Alt+,) goes back. At the end, Ctrl+Alt+. wraps to the first and says so. These are the keys QUILL and QUILL Lite use for Next and Previous Problem, the next place a checker flagged. A line you have already corrected beyond recognition is no longer offered.

**Next heading** (F11) and **Previous heading** (Shift+F11), in the Read menu, select the next or previous line that looks like a heading and say it with its place, such as "Heading, 2 of 4: Account summary". They wrap at the ends and say so.

**Spell the word at the cursor** (Ctrl+Alt+;) spells the word, or the selected text, letter by letter, naming capitals, spaces and punctuation, so you can tell "rn" from "m" without a braille display.

To describe a page picture, see [Write alternative text for a page image](#write-alternative-text-for-a-page-image).

## Change the page's picture: the Image menu

The **Image** menu (Alt+M, because the AI menu has Alt+I) sits after Page and holds everything that changes the current page's picture. Every row has a key. Each change is made to a working copy on this computer: the picture as scanned is always kept, which is what lets **Revert to original image** get back to it. After a change, the page's earlier text stays and is marked as belonging to the previous picture; choose **Read > Read this page again** for text from the changed one.

| Command | Key | What it does |
| --- | --- | --- |
| Crop... | Ctrl+Shift+X | Asks how: **Crop to content automatically** trims plain borders; **Estimate the margins, then decide** says how much border each edge has and asks before cropping; **Enter percentages to remove from each edge** takes four whole numbers, left, top, right and bottom, and an optional fifth for padding. |
| Straighten | Ctrl+Shift+T | Corrects a slight tilt in one step, with no dialog. |
| Rotate left, Rotate right | Ctrl+Shift+L, Ctrl+Shift+R | Turns the picture a quarter turn. |
| Rotate 180 degrees | Ctrl+Shift+U | Turns an upside-down page. |
| Flip horizontal | Ctrl+Shift+H | Mirrors the picture left to right, for a page a phone or a mirrored scanner captured backwards. |
| Flip vertical | Ctrl+Shift+J | Mirrors the picture top to bottom. |
| Clean up image... | Ctrl+Shift+I | Grayscale, contrast, brightness, noise, tilt, crop, inversion and black and white, chosen together and applied at once (see below). |
| Split book spread... | Ctrl+Shift+K | Splits a photographed open book into two pages. |
| Replace image from file... | Ctrl+Shift+F | Puts a picture file in place of this page's working picture. |
| Undo image change | Alt+Shift+Z | Takes back the last picture change on this page, one step at a time. |
| Revert to original image... | Ctrl+Shift+F12 | Asks first, then goes back to the page as scanned and reads it again. |

**Undo image change** works on the page in front of you, newest change first, for as many steps as the page keeps (32). A change that made a new working copy, such as a crop, a flip or a clean-up, is also on **Page > Arrange > Undo last arrangement** (Ctrl+Z in the page list), as it always was: whichever you use first takes it off both. After you reopen a saved session, Undo image change can still take back the last working picture.

**Revert to original image** asks "Revert this page to the image as scanned? Your corrections to this picture are discarded." No is the default, so Enter keeps the picture. Yes puts back the picture as scanned, with no turns, and reads the page again. If you had edited the text, your edits stay and the new reading waits for **Read > Use the second reading**. Revert can itself be undone with Undo image change. A page that already shows the picture as scanned says so instead of asking.

When a command cannot run, for example Undo image change on a page whose picture has not changed, it stays in the menu and says why when you choose it.

### Clean up image

Select a page and choose **Image > Clean up image** (Ctrl+Shift+I). Every correction is off initially, and Brightness is 0. Choose only what the page needs:

- **Convert to grayscale** removes colour; **Stretch contrast** spreads the useful dark and light tones.
- **Remove noise with median filter** reduces isolated speckles. It can also remove fine detail.
- **Brightness, in percent** lightens a dark photo with a positive number, up to 100, or darkens a pale one with a negative number, down to minus 100. Zero leaves it as it is.
- **Correct tilt automatically** estimates a slight tilt across the page, in whole degrees up to 8 degrees either way.
- **Crop to content automatically** tries to trim plain borders. Inspect the result: shadows, marks and faint edge content can affect the decision.
- **Image inversion** can remain off, automatically invert a dark page, or always invert it.
- **Black and white** can remain off, use an automatic global Otsu threshold, use a manual level from 0 to 255, or use **Automatic local threshold** for uneven illumination. The local option compares pixels with a 31-by-31-pixel neighbourhood using a fixed offset; low-contrast detail can disappear. Invert light-on-dark pages first. The manual level starts at 128; pixels at or above it become white. Black-and-white conversion removes transparency; grayscale alone keeps it.

The optional **Clean-up preset**, the first choice in the window, picks light cleanup, uneven-lighting
thresholding, straightening, or a dark photo (lighten by 30 percent and stretch contrast). Choosing a preset resets all the controls below it,
including the manual threshold level, which is available only while Black and white is set to Manual threshold. You can adjust any control afterward;
the image does not change until you choose **Apply**.

Choose **Apply** to process a local working copy; **Cancel** leaves the page unchanged. Applying with every correction off also leaves it unchanged. Scan announces each selected operation as it begins. While processing, press **Escape** to request a stop. A single image operation may need to finish before Scan can stop; wait for its status message. A stopped correction keeps the previous image, text and undo history. Corrections are limited to images of 40 million pixels or fewer, and an expanded straightened image must also fit that limit. Large images can need substantial memory. The original picture remains unchanged. Automatic inversion, tilt and cropping are estimates, not guarantees; check the working image before relying on it.

Scan keeps your earlier text and edits but marks them as belonging to the previous image. Old OCR positions and comparisons are cleared because cropping and straightening change coordinates. The page's summary, notes, reviewed mail fields and reviewed table are cleared too, until you read the page again or undo. Choose **Read > Read this page again** to obtain a reading of the corrected image. If you edited the earlier text, the new reading waits for your choice instead of replacing your edits. To restore the preceding image and recognition, choose **Image > Undo image change** (Alt+Shift+Z), or **Page > Arrange > Undo last arrangement**; whichever you use takes the change off both, so it is never undone twice. Later text edits are kept and may still need review against the restored picture.

Scan records image identity with new coordinate information. If the image changes
while reading or correction is running, Scan reports the change instead of
applying that result. Image locations from older sessions without identity
information are unavailable rather than guessed.

A saved session retains one previous working-image snapshot per page for undo after reopening. Scan also records internal coordinate provenance for supported EXIF orientation, quarter turns, crop and deskew; clipped or unsupported positions are unavailable rather than guessed. Sessions containing provenance use session format 3, or 4 when pages carry reviews, tags, metadata or bookmarks, and need Scan 1.3.0 or later; older versions cannot open them. Longer arrangement history does not survive reopening.

**File > Export > Save original page image** exports the acquired PNG. **Save working image copy** exports the orientation you chose. To inspect it in another local application, open the saved copy there.

## Review tables, sentences and saved places

Choose **Read > Review table** on a page with a simple row-and-column OCR layout.
Scan first shows a conservative grid assembled from located OCR lines. It never
claims that a complex table, a borderless merge or an edited grid is certain.

- Move with the arrow keys between cells. Read the current column, row and cell.
- Edit the cell text, and mark or unmark the first row as headers.
- Merge a cell right or downward when the source has a spanning cell. Split
  merged cells to reconstruct a more faithful grid.
- Inspect the source-region description and the stale-review warning before
  accepting cells whose image or OCR changed.

Reviewed table structure is stored in the session and is used by Markdown,
HTML, DOCX and EPUB exports where those formats support headers and merges.
Saving the review also changes the page text where an edited cell's original
wording appears exactly once. BRF cannot set cells side by side in a braille
line, so it gives a reviewed table as a linear table before the page text: a
line with its size, then one line for each row, naming every cell by its column
heading ("Amount: $84.12", or "Column 2" when no header row was confirmed),
then "End of table". A merged cell is given once and an empty cell is called
blank.

For continuous reading, **Read > Next sentence** and **Read > Jump to previous
sentence** move across page boundaries and say the page location. To return to
an important place, choose **Read > Add bookmark at cursor** and name it.
Bookmarks keep the page, the text position and nearby text. **Read > Next
bookmark** (F2) and **Read > Previous bookmark** (Shift+F2), the bookmark keys
QUILL and QUILL Lite use, move to each bookmark in turn and
say when its original location has changed. Add a title, author, description,
language, category, tags, a note, the first bookmark's name and favorite state
through **Page > Edit page metadata and bookmark**; these fields are included in
library search.

Choose **Page > Review mail fields** for a local, editable review of bills and
letters. It suggests kind, sender, signer, recipient, document date, due date,
amount, minimum payment and category with the OCR phrase and confidence that
led to each suggestion. **Show source in page text** selects the phrase behind
the field you were last in, in the page text behind the review, and says so. The
review stays open with your changes, focus returns to that field, and the phrase
stays selected when you close the review.
Changing or clearing a field never changes the OCR, and QUILL Scan never sends,
pays, categorizes externally or deletes mail automatically.

Page checks, rotation, local OCR and saving or opening a working copy require no API key and upload nothing. None of them sends a picture anywhere. The optional AI commands that can send a picture, such as Ask About This Page and Revise this copy with AI, each show you the exact picture and ask first; they are described under Use the AI menu and Picture Maker. Declining leaves the picture on your computer.

## Edit recognized text

Select a page and press **Ctrl+E** to move to its recognized text. The **Edit** menu lists the editing commands with their keys:

- **Undo** (Ctrl+Z) takes back the last change to the text. **Redo** (Ctrl+Y) puts it back, and is available only straight after Undo: once you type again there is nothing to redo.
- **Cut** (Ctrl+X), **Copy** (Ctrl+C) and **Paste** (Ctrl+V) use the Windows clipboard.
- **Delete** (Del) removes the selection, or the next character when nothing is selected.
- **Select All** (Ctrl+A) selects the whole page text.

These commands act on the text field that has the focus. In the page list, Delete removes the selected page, after asking (see [Put pages in order](#put-pages-in-order)), and Paste adds a copied picture as a page; in the scanner list and the status items they do nothing. A command that cannot run is unavailable in the menu: Undo before any change, Cut and Copy with nothing selected, and every change while Scan is opening or saving a session. **Page > Copy page text** (Ctrl+F8, QUILL's Copy All key) still copies the whole page without selecting it. Edits belong to the selected page and are kept when you switch pages. Undo history starts again when you move to another page.

## Check spelling

Scan checks the page text with the same spell checker as QUILL and QUILL Lite: the same dictionaries and languages, and **the same personal dictionary**, so a word you add in QUILL is known in Scan and one you add in Scan is known in QUILL. The commands are in **Edit > Spelling**, on the family's keys:

- **Spelling...** (F7) opens the spelling review for the page, starting at the cursor: each word the dictionary does not know, with suggestions, and Change, Change All, Ignore Once, Ignore All, Add to Dictionary and Undo Last. It is the same review window QUILL uses, with its own F1 help.
- **Next misspelling** (Ctrl+F7, or Alt+F7) and **Previous misspelling** (Ctrl+Shift+F7) select the next or previous unknown word and say it. Press again to move on.
- **Spelling for this word...** (Alt+Shift+F7) lists suggestions for the misspelled word at the cursor; choose one and press Enter to replace it, or Escape to leave it.
- **Misspelling list...** (Alt+Shift+L) lists every misspelling on the page, in reading order with its line; choose one and press Enter to go to it.
- **Add word to dictionary** (Ctrl+Alt+F9) teaches the word at the cursor.
- **Check spelling as I type** (Ctrl+Alt+F7) is off at first, because a freshly read page would be full of alerts. Turn it on to hear a tone, or the word, shortly after you finish typing a misspelled word.
- **Spelling and document language...** chooses the spelling language. Until you choose one, Scan uses the language the page was read in.

In the page text, the context menu (Shift+F10 or the Applications key) on a misspelled word starts with its suggestions, then a submenu named for the word: **Ignore Once**; **Ignore on All Pages**, until Scan closes; **Add to My Dictionary**; **More Suggestions**; **Check Page**, the spelling review; and **Next Misspelling** and **Previous Misspelling**. A Scan page has no file of its own, so there is no "this document only" dictionary.

A correction changes only the page's text; the picture is never touched. Edit > Undo (Ctrl+Z in the text) takes back the last correction, or a whole spelling review at once, until you type again: the page text keeps one level of undo. **Ignore All** lasts until Scan closes.

## Use context menus

Focus the flatbed scanner, scanned pages, or recognized text. Press **Shift+F10** or the **Applications key**, or right-click the control. Page and scanner commands use the current selection. Opening the menu leaves your page, text selection and scanner default in place. Press Escape to dismiss it.

- On the scanner, choose **Scan > Scanners > Scanner details** for its device and source identifiers and availability at the last refresh. Refresh after reconnecting a device. Select a listed flatbed to scan, set a default or start image-only acquisition. **Stop** acts during acquisition, recognition or a timed sequence; at other times it says there is nothing to stop.
- On a page, check its image, rotate or flip the working copy, undo an image change or revert to the original image, retry OCR, focus recognized text, export, or convert the page image with Scribe for Documents. A retry replaces the text only of a page you have not edited. Select a page first; while an operation is in progress, a page command says that Scan is still working.
- **Read a page again with another model, from the context menu.** On a page, or in its recognized text, open the context menu and choose **Read this page again with**. Its submenu lists only the reading models that are ready on this computer, in plain words, and the one you use now ends in "in use". Choose one, and Scan reads the page once with it: "Reading page 2 with Tesseract. Escape cancels." Nothing is scanned again, and your chosen model for every other page stays as it is. As with **Read this page again**, the new reading becomes the text of a page you have not edited; on an edited page it waits, and **Read > Use the second reading** shows it and asks before replacing your text. The context menu also has **Rescan this page**, for when the paper itself needs scanning again.
- In recognized text, Copy uses the selected range. **Copy page text** copies the complete editor contents. Editing commands follow the native control’s selection, clipboard and undo state.
- Press **F6** to move between the window's areas: scanners, pages, text and the status items, and round again; **Shift+F6** goes the other way. In the status items, arrow across Scanner, Acquisition, OCR, Activity, Page, Document and AI. On AI, Enter opens Choose Your AI; F1 explains the cell. Open a cell’s menu for its available actions, **Copy** and **Help for This Cell**. Escape returns to your previous control. **F9** reports the complete status.

## Write alternative text for a page image

Select a page and choose **Page > Alternative text for page image**, press **Shift+F10** on the page list and choose it there, or find it in the command palette. Scan prepares the visible working page, with its current rotation, as a metadata-free picture and opens the review dialog. No account is needed to write, edit or copy text.

1. Choose the **Purpose of the picture** (Alt+P): Informative, Decorative, Functional, Image of text or Complex (see [Choose the purpose first](#choose-the-purpose-first), below). Decorative sets everything else aside and needs nothing more. Otherwise add nearby words in **Nearby context or intended use** if they help: the AI writes for that place.
2. Choose a **Description length**: Concise, Short, Medium or Long / extended description. Each length keeps its own text, and switching between them loses nothing.
3. Write in the **Alternative text** box (Alt+T), or choose **Suggest alt text** (see below) and the suggestion arrives in that same box, ready to read and change. There is one box: nothing to copy from one place to another.
4. **Save alternative text as**, just after the box, writes it to a new text file. **Copy picture with description** (Alt+W), after that, copies the picture with these words as its alt text, in the format you choose, the same way as Ctrl+Shift+D.
5. Press **Escape** or choose **Close**. Scan says "Page N alternative text kept with the page" when something changed, or "Alternative text unchanged". The four lengths stay with the page and are stored in the session when you save it with Ctrl+Shift+S.

The window is laid out in that order, top to bottom, and Tab follows it: Purpose, Nearby context, Description length, Suggest alt text, Alternative text, Save alternative text as, Copy picture with description, Close. The window can be resized, and the text boxes grow with it.

**Suggest alt text** is optional. It asks an online service for drafts of all four lengths in one request. It works with either of two choices in **AI > Choose Your AI** (Ctrl+4): your **ChatGPT plan**, signed in with **AI > Accounts and Usage > Use My ChatGPT Subscription** (Alt+F5), which counts toward your plan's allowance and needs no API key; or a billing-enabled API key for an image-capable provider under **My own key**, whose charges are separate from a chat subscription. Either way, choose a model that accepts pictures.

Before anything is sent, a question names the service (on the plan, your account too) and the exact picture. Choose **Don't send**, or press Escape, and nothing leaves the computer. Check **Don't ask again before sending to AI** to stop being asked; **Scanning options > Ask before sending to AI** turns the question back on.

The suggestion goes straight into the **Alternative text** box and focus moves there. Lengths that had no words get theirs too. If the box already held words of your own, Scan asks first whether to replace them; choose **No** and your words stay, while the other empty lengths still get the suggestion. Without either, Suggest alt text says so in a dialog, and **Describe this page** (Ctrl+D) shows that dialog instead of opening the window; QUILL's free AI does not describe pictures.

Suggestions are unavailable in Safe Mode and when AI is turned off, and the button is disabled for the sides of a two-sided sensitive card, whose text stays on this computer.

### Choose the purpose first

Why a picture is there decides what good alternative text is, far more than how long it is. The same holly sprig is "Holly" beside a recipe, "Home" when it is the link to a site's front page, and nothing at all when it only decorates a card. Scan, the Picture Maker, QUILL Studio, QUILLPress and QUILL share these five purposes, in the order the W3C images tutorial teaches them:

| Purpose | Use it when | What the alternative text says |
|---|---|---|
| **Informative** | The picture shows something the reader needs: a photo, a page, a product. | What it shows that matters here. Never "image of" or "picture of": the screen reader already says it is a picture. |
| **Decorative** | It adds nothing a reader would miss: a border, a flourish, a photo beside words that already say the same thing. | Nothing, on purpose. The tag says `alt=""`, so screen readers skip the picture. |
| **Functional** | The picture is a link or a button: a logo that goes home, a printer icon that prints. | What it does or where it goes, not what it looks like: "Print this page", not "Printer icon". |
| **Image of text** | It is mostly words: a sign, a scanned heading, a quote on a card. | The words, exactly as written. The AI is told to give only the words it can read and never to fill in one it cannot. |
| **Complex** | A chart, a diagram, a map, a form. | A short name and its main point, with the data or detail in the long description. Choosing Complex picks the long length for you. |

**Decorative is a real answer, not a blank one.** A picture with *no* alternative text is read out by its file name ("IMG underscore 4471 dot jpg"); a decorative picture's text is empty on purpose, and that is what tells a screen reader to skip it. So:

- **Nothing is sent to AI** for a decorative picture. There is nothing to draft, and Suggest alt text and Try again are unavailable while Decorative is chosen.
- **Your words are kept.** Whatever you had written is set aside, not deleted: the boxes become read only, so you can still Tab to them and read them, and Length still steps through each one. Choose another purpose and you can edit them again.
- **The tag is `alt=""` and never a figure**, even when a long description was written: a caption would be read aloud, which is exactly what decorative means not to be.
- **Nothing is written into a copy.** For a page marked Decorative, **Save described picture** and **Picture as a file** (Ctrl+Shift+D) put no words in the file. In the Picture Maker's **Picture tag and alt text** window, **Copy alternative text** copies nothing and says why, and **Save with description** saves nothing and says why, because a described copy is there to carry words to a phone's screen reader, and a decorative picture has none.
- **Describe this page** keeps no description for a page marked Decorative.
- The purpose is **kept with the page** and saved in the session, so a decorative page stays decorative next time.

Arrowing through the purposes is safe: nothing is cleared or said until you rest on one for half a second.

Not sure? Ask whether a listener would miss anything if the picture were not there. If not, it is decorative. If they would miss what it *does*, it is functional.

### When the page changes

The text belongs to the picture it was written for. If the page's working image has changed since, for example after a rotation, Scan keeps the text and tells you at the top of the dialog that it was written for a different version and needs review. Nothing is published, embedded or overwritten automatically. To embed approved text in an exported picture, use **Safe copy to share**.

**A picture that already has alternative text.** When you add a picture whose file already carries alternative text, such as a photo described by QUILL Studio or a photo library, Scan offers that text as the page's alternative text, ready for you to review here. You hear how many pictures brought their own text when they are added, and the page's notes say where it came from. A page that already has alternative text keeps its own; Scan never writes over it, and replacing a page's picture never brings in new text.

## Make a safe copy to share

Select a page and choose **File > Export > Safe copy to share** or find the same command in the palette. Choose a new PNG or JPEG filename. To cover private details, enter one rectangle per line as four percentages of the rotated page: left, top, width, height. For example, `0,0,100,10` covers the top tenth. Leave the field blank to keep all visible pixels. If a line is not four numbers from 0 to 100, Scan says so in a sentence and asks again, keeping what you typed. Check the displayed preview, dimensions and rectangle list. Scan paints the regions black and removes source metadata and previews. You decide which visible details to cover.

In **Review safe copy**, Tab through the page's alternative text and long description, shown read only: they are the words you wrote or kept in **Page > Alternative text for page image**, which is where you change them. To include them in the exported image, check the approval box before pressing OK. A page with no words yet says so, and has nothing to approve.

The approved short text goes in the IPTC Alt Text (Accessibility) field, the extended description in Extended Description (Accessibility), and both in the description photo apps show, with a note that you approved it in QUILL Scan and when; nothing else about the page goes in. The box starts unchecked on every export. For a page whose purpose is Decorative, no words are shown, the approval box is unavailable and a sentence says why: nothing is embedded, and the words you kept for the page are left exactly as they were.

Scan compares the copy with the version previously approved for this page and flags changed pictures for review. Cancel discards the export.

A safe copy never replaces a file: if the name you chose exists, Scan asks for a new one. Windows publishes the verified copy by renaming a temporary file in the same folder. If the drive or share denies the rename, choose another writable folder.

This local workflow requires no account. Embedded IPTC accessibility text is image metadata. When publishing, check the destination’s Alt Text field and edit it for the context. Keep details hidden by redactions out of both descriptions. For formats other than PNG and JPEG, copy the description as plain text.

## Use the AI menu

The **AI** menu (Alt+I) sits before Help and has the same shape as in the
other QuillVille apps: **Ask**, Scan's page, OCR, table, mail and library
reviews, Picture Maker and Check AI Description, **Which AI Am I Using** and
**Choose Your AI**, then **Accounts and Usage**. Nothing runs by itself:
scanning, OCR, saving and opening never contact an AI service. QUILL Scan keeps
its AI choice in its own settings and signs in as QUILL Scan. In Safe Mode every
command says "AI is off in Safe Mode." and sends nothing.

Rows that send something are unavailable while no AI can receive it: in Safe
Mode, when AI is turned off, or when the selected plan or key has been signed
out or removed. That covers Ask, every Scan review, Picture Maker and Check AI
Description. **Revise this copy with AI** and **Try online OCR**, in the Read
menu, remain discoverable and explain why they cannot run. **Which AI Am I
Using**, **Choose Your AI** and **Accounts and Usage** remain available.

- **Ask** (Ctrl+6) opens a conversation about the selected page. Each question carries the page number, the OCR model and the page's text as the editor has it, shortened when it is long. It never carries the page picture or a file path, and for a sensitive card side it carries no text at all.
- **Which AI Am I Using** (Ctrl+8) says which connection is in use. **Choose Your AI** (Ctrl+4) changes it.
- **Accounts and Usage** holds **Use My Own AI Key** (Alt+F2), **Use My ChatGPT Subscription** (Alt+F5), **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Ctrl+Alt+Shift+K).

**Choose Your AI** in QUILL Scan offers **My ChatGPT plan**, **My own key**, and **Auto**. From **AI > Accounts and Usage > Use My ChatGPT Subscription**, sign in to an eligible plan, grant plan usage, and choose a model that accepts pictures. Ask About This Page and Suggest alt text can then use your plan without an API key. Each request uses your plan allowance. For the same commands you can instead use a picture-capable **OpenAI**, **Google Gemini**, or **Anthropic Claude** API key. Picture Maker and the existing own-key online reading options are not unlocked by the ChatGPT plan. Local OCR is unchanged.

**When a key cannot be saved, Scan says so.** Choosing OK in Use My Own AI Key says "Your key was not saved" and why, rather than seeming to work and then finding no key.

The installed copy keeps your keys in Windows Credential Manager. The portable copy keeps them in a file in its `data` folder: if that file is in use by another program, nothing is changed, so close the other program and try again. If the file is damaged, Scan keeps it as `keys.enc.damaged-` followed by the date and time and says so; choose OK again to start a fresh file. The other keys you had are never silently overwritten.

If an environment variable already sets that company's key, Scan names the variable: it takes precedence over a saved key.

**A very large picture is refused in words.** A picture of more than 89 million pixels is not sent; Scan says it is too large and asks for a smaller copy. Large JPEGs are shrunk as they are opened, so they no longer need their full size in memory first.

What each choice can do: all three can ask, review OCR ambiguities, propose
table structure, verify mail fields and answer from selected saved sessions.
Picture-capable choices also describe, write alternative text, and check and
ask about pictures. **Make the picture** needs OpenAI or Google Gemini, and
**Revise this copy** needs OpenAI; with Claude, those two say so and send
nothing.

**Ask before sending.** Before anything goes to an AI, Scan says what will be sent and to whom, with **Send** and **Don't send** (Enter and Escape both mean Don't send). Check **Don't ask again before sending to AI** and choose Send, and Scan stops asking. To be asked again, turn on **Scan > Scanning options > Ask before sending to AI**. Two questions are always asked: online reading's review, where you confirm a page is not sensitive, and Scribe, which is not an AI. A sensitive card side is never sent, asked or not.

### Ask About This Page

**AI > Ask About This Page** (Ctrl+F5) asks one typed question about the picture of the selected page, for example what a stamp says or how a form is laid out.

1. Select the page and press Ctrl+F5. Scan prepares a new, metadata-free PNG of the working image at its current rotation.
2. Type the question in **Question about this page** (Alt+Q) and choose **Ask** (Alt+A).
3. A confirmation names the provider, the model, the endpoint, the picture's SHA-256 fingerprint and the exact words that go with it. No is the default answer. Choose No and nothing leaves the computer.
4. After Yes, one request is sent and the reply appears in **Answer** (Alt+N), where focus moves. If the request fails, Scan says why and returns you to the question. Press Escape or choose **Close** when you are done. If you close while a request is out, Scan says that it was already sent and its answer is discarded.

Like alt text suggestions, this works with a picture-capable model under **My ChatGPT plan** or **My own key**. Scan always asks before sending a reviewed picture to the ChatGPT plan and names the account. If that request fails or reaches a plan limit, Scan does not send it through a paid API key instead. The answer is not saved, and the page, its OCR and its text are not changed. The command refuses before you type anything, and says why, for either side of a sensitive card, in Safe Mode, when AI is turned off and when no picture-capable connection is set up. If the page or its rotation changes while the picture is prepared, Scan asks you to choose the command again.

### Compare OCR Results with AI

After **Read > Compare reading models on this page**, choose **AI > Compare OCR Results with AI** (Alt+I, then R), or **Ask AI About These Results** in the results dialog. Scan asks first. The question says what is sent, which is your corrected text and each compared model's recognized lines, with the model's name and each line's confidence, and names who receives it, which is the AI connection you chose. The page image is never sent. **Don't send** is the default answer, and Scan then says "Nothing was sent." (Scan does not ask if you turned off **Ask before sending to AI**.)

After Yes, the answer is spoken and opens in a window you can read and copy
from. It cites the page, model and line for each meaningful disagreement and
says where the supplied evidence is not enough to choose. It does not change
your text: use **Use This Result** in the comparison dialog for that. A very
long comparison is bounded at 12,000 characters, and the question says so. If
the page has no comparison with at least two results, Scan says so and names the
command that makes one. Text from sensitive card sides is never sent.

### Explain handwriting, a chart or a diagram

Choose **AI > Explain Handwriting, Chart or Diagram**. Scan prepares the
current working picture as a new metadata-free PNG and opens the same review as
**Ask About This Page** with a focused question already written. The question
asks the model to transcribe readable handwriting or labels first, then explain
the content and relationships and say what is unclear. You can change the
question before approving the exact picture and prompt. The answer is not
stored with the page and does not change OCR or corrected text.

### Suggest table structure

Choose **AI > Suggest Table Structure with AI** on a page with a detected or
saved table. Only the table's text, row and column numbers, header state and
approximate source rectangles go into the request; the page picture is not
sent. The answer distinguishes clear header or merged-cell proposals from
uncertain suggestions and cites each proposal by page, row, column and source
region. Nothing is applied automatically. Use **Read > Review table** to make
the reviewed change.

### Verify mail fields

Choose **AI > Verify Mail Fields with AI**. The request contains corrected page
text plus the locally proposed kind, sender, signer, recipient, dates, amount,
minimum payment and category, each with its source phrase and confidence. The
answer says keep, change or uncertain and cites that exact source. The command
never sends, pays, files, replies to, moves or deletes mail, and saved fields do
not change when the answer returns. Use **Page > Review mail fields** to keep
the values you decide are right.

### Ask across selected saved sessions

Choose **AI > Ask Across Saved Sessions**. Scan lists the readable `.qscan`
sessions in your session library folder and its subfolders, and asks for a
library folder if none is set. Select at most ten (256 MB at most in all), then
type one question. Scan reads the selected sessions locally and sends only
corrected page text and basic title, category and tag metadata. Each session is
named by its path within the library folder, including any subfolder names;
images and full file paths are never sent. Sensitive card-side pages are
omitted. The AI is asked to cite the session name and page number for each
factual sentence. The answer opens no file and changes, moves or deletes nothing.

### Check AI Description

**AI > Check AI Description** (Alt+Shift+F3) tells you whether the AI you chose can describe pictures at all, so when descriptions come back empty or wrong you know whether the picture, the account or the model is at fault. It sends one small sample picture that comes with QUILL -- a red circle, a blue square and a green triangle on white, nothing of yours -- to the AI in use, and checks that the answer names each shape and each colour. Words that mean the same count: a crimson disc is a red circle.

Before anything is sent it may ask two questions: the first time pictures go to that AI connection, whether pictures you ask about may go there, and then Scan's Send and Don't send question for this check.

You hear the result once: passed, partly passed (and what it missed), failed, or why it could not finish. Scan keeps the last result on this computer: which AI and model answered, what it named and the answer itself. When the AI in use cannot see, the menu row says "(needs a connection that sees)" and pressing it offers to switch instead of sending.

Check AI Description follows Kelly Ford's MyPhotoLibraryDescribed, which has the same check. Thank you, Kelly.

### Keep AI review bounded

Every Scan AI review remains additive. No answer replaces corrected text,
changes a table or mail field, opens or deletes a session, moves money or sends
mail. There is no hidden provider fallback. Scan sends nothing for training;
what a provider keeps or trains on is set by that provider's terms. Safe Mode refuses every request. The ordinary local OCR, table, mail
and library workflow remains complete with AI off.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Scan can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QUILL Scan is in the background. When QUILL Scan is in front, it tells you the usual way instead.
- QUILL Scan never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Picture Maker: make, change and check pictures

**AI > Picture Maker** (Ctrl+Alt+Shift+J) makes a picture from your words, changes it as often as you like, and has each version checked by an AI that did not make it. You keep the version you want: as a page, as a file, as a web tag with alternative text, or as a video with your own sound. The same window is in QUILL Studio, QUILLPress and QUILL.

Nothing is sent until you approve it. Safe Mode and AI turned off refuse every part of it. The picture you start from is never changed: every result is a new file in **Pictures\QUILL Scan Pictures**.

### Make a picture from words

1. Press **Ctrl+Alt+Shift+J**. Focus is in **Describe the picture, or the change you want** (Alt+D).
2. Type what you want, for example `A warm watercolour of a lighthouse on a rocky shore at sunset, with two people walking a dog on the beach`. Choose the **Shape** (Alt+H): wide, square or tall.
3. Choose **Make the picture** (Alt+M). A question names the company, the model and the address it is sent to, and says that a billing-enabled API key is needed. No is the default answer.
4. After Yes, the picture arrives as **Version 1** in the **Versions** list (Alt+V), and is checked at once (see [Check with AI](#check-with-ai) below).

Making a picture needs your own **OpenAI** or **Google Gemini** key, chosen in **AI > Choose Your AI** (Ctrl+4). The window opens without one: you can still open a picture of your own, check it, get its tag and alternative text, save it with its description and make a video, with whichever AI you use.

### Start from a picture you already have

- **Open a picture** (Alt+T) in the Picture Maker adds any picture file on your computer as a new version.
- **Revise this copy with AI**, on the page's context menu (Shift+F10) or in the Read menu, opens the Picture Maker with the selected page as Version 1. It is offered for ordinary pages only, never for a sensitive card side.

Either way, the picture is described straight away: you hear what is in it.

### Change it, and change it again

1. Choose a version in the **Versions** list.
2. Type the change in the first box, for example `Remove the coffee stain in the lower right corner. Keep all the text.`
3. Choose **Revise this copy** (Alt+R). A question shows the change and where it is sent. After Yes, the result arrives as a new version and is checked against what you asked.
4. Not right yet? Choose a version, the newest or an earlier one, and change that. Every version stays in the list.

Changing a picture needs your own **OpenAI** key: OpenAI is the one company with a picture editor. A changed picture may differ in more than you asked, including text, which is why each one is checked.

### Check with AI

Every new version is checked by itself. The check is sent to your picture AI, the one **Ask About This Page** uses, which you approve once per window. The AI first describes what the picture shows, then gives a verdict: **Yes**, **Partly** or **No**, does it now do what you asked? You hear "Version 2 checked: Partly. The coffee stain is gone, but some of the text is blurred.", and the answer is added to the version's description, which you can read in **Description of the chosen version**.

**Check with AI** (Alt+C) checks the chosen version again. A check is one AI's opinion, and AIs make mistakes about small details, such as seeing something that is no longer in the picture. When it matters, check again after choosing another AI in **Choose Your AI**, or use **View in browser** so someone who can see the picture can look.

### Keep the version you want

The chosen version is shown under its description, for anyone who can see the screen; arrow through the versions list and it follows.

- **Add as a page** (Alt+G) adds it at the end of the page list, where it is read like any other page.
- **Save As** (Alt+A) saves a copy wherever you like, as JPEG (best for phones) or PNG. When the version has been checked, the copy carries what the AI saw **inside the file**: the first sentence as its alternative text and the whole description beside it, in the same fields Save with description uses (below). The verdict stays out, because it is about your request, not the picture. A version not checked yet is saved plain, and Scan says so.
- **Picture tag and alt text** (Alt+X) makes the web tag, and the copy with its words inside (below).
- **View in browser** (Alt+B) opens a simple page on this computer with the picture, its description and its tag, for anyone who can see the screen. Nothing is sent.
- **Make a video with this picture** (Alt+W) puts the picture and a sound file into a video (below).
- **Open folder** (Alt+F) opens Pictures\QUILL Scan Pictures.

### Picture tag and alternative text

**Picture tag and alt text** opens a window for the chosen version. Your picture AI drafts alternative text at three lengths as soon as it opens, as Informative.

1. **Purpose of the picture** (Alt+P): Informative, Decorative, Functional, Image of text or Complex, as described in **Choose the purpose first**. Decorative makes the tag `alt=""` at once and sets the words aside; Complex picks Long; Functional and Image of text pick Short. When the drafts were written for another purpose, Scan tells you to press Try again.
2. **Where it is used** (Alt+U, optional): a few words about the page or post, such as "the December newsletter, beside the opening hours". They go to your picture AI with the picture the next time you press Try again.
3. **Length of the alternative text** (Alt+L): **Short** (one sentence), **Medium** (with context) or **Long**. Each draft is in **Alternative text** (Alt+A), where you can change it.
4. Do not like the drafts? **Try again** (Alt+T) asks for three new ones, as often as you like.
5. **Width** (Alt+W): actual size, or 1200, 800, 600 or 400 pixels wide. The height keeps its proportion. **Shrink to fit small screens** (Alt+S, on by default) keeps the picture from running off a phone screen.
6. **Picture tag** (Alt+G) shows the HTML, read-only, updated as you change the choices. Read it line by line. With **Long**, the tag is a figure: a short alt on the picture and the long description as a caption under it, which is how the web expects long descriptions. With **Decorative**, it is always a plain `<img>` with `alt=""`.
7. **Copy tag** (Alt+C) puts the tag on the clipboard; **Copy alternative text** (Alt+X) copies only the words.
8. **Save with description** (Alt+D) saves a copy of the picture with its alternative text written inside it: the IPTC accessibility alt text, and the description iPhone Photos shows and VoiceOver reads, Windows shows as Comments and photo libraries keep. Send the copy to an iPhone and the words go with it. JPEG is what every phone reads; PNG is offered too.
9. **View in browser** (Alt+B) opens the picture, the words and the tag in your web browser. For a decorative picture the page says the alternative text is empty on purpose.

The file name in the tag is the picture's own name: put the picture beside the web page, or change the name to where you put it.

### Make a video for YouTube

**Make a video with this picture** turns the chosen version and a sound file, such as an MP3 greeting or a podcast episode, into an MP4 video ready for YouTube. Choose the sound file, the shape (YouTube, Shorts or square), and optionally a slow zoom, a sound wave along the bottom, a title and a description. The sound goes in exactly as it is. The video is made on your computer and nothing is sent.

FFmpeg, which makes the video, comes with QUILL Scan in the **tools\ffmpeg** folder beside QuillScan.exe, with its licence. If it has been removed, Scan says so and how to put it back.

### Descriptions that travel with the picture

A picture saved from the Picture Maker keeps its words wherever it goes: email it, AirDrop it to an iPhone, put it in a photo library or open it in Windows Explorer.

- **What is written:** IPTC **Alt Text (Accessibility)** and, for a long description, **Extended Description (Accessibility)**; XMP **dc:description**; EXIF **ImageDescription**; and the **Comments** field Windows shows. All of it goes in one XMP packet, so photo apps agree on what it says.
- **Who reads it:** iPhone and iPad Photos show the description as the caption, and VoiceOver reads it. Windows Explorer shows it under Details. Photo libraries and web publishing tools that honour IPTC accessibility fields pick up the alt text.
- **Which buttons write it:** **Save As**, with the AI check's description, and **Save with description**, with the alternative text you chose and edited in Picture tag and alt text. Use Save with description when the words matter: you have read them and chosen them.
- **What is never touched:** the picture you started from, the versions in Pictures\QUILL Scan Pictures and your pages. Every described file is a new copy, and an existing file is replaced only when you say so in the Save dialog.

The same fields come from Kelly Ford's Image Description Toolkit, which QUILL Studio's Save Described Copies also follows.

### What is sent, and to whom

| Step | Sent to | Asked |
| --- | --- | --- |
| Make the picture | Your own OpenAI or Google Gemini key | Every time, until you check Don't ask again |
| Revise this copy | Your own OpenAI key | Every time, with the change, until you check Don't ask again |
| Check, describe, alternative text | Your picture AI (Choose Your AI) | Once per window |
| Tag, Save As, Save with description, View in browser, video | Nothing: on your computer | Never needed |

## Bring pages in without a scanner

Scan reads any picture as a page, wherever it comes from (a camera too: see [Capture a page with a camera](#capture-a-page-with-a-camera)), and reads it straight away when **Read pages after scanning** is on.

- **From a file.** **Batch > Add files** (Ctrl+Shift+O) accepts PNG, JPEG, HEIC and HEIF (iPhone photos), BMP, TIFF and WebP pictures, PDFs, Kurzweil 1000 documents, UTF-8 text and Markdown files, and QUILL Scan `.qscan` sessions. Each PDF page becomes a page; a page that already has text of its own keeps that text instead of being read again, and its notes say so.

  Pages are drawn one at a time, so Escape stops a long PDF and keeps the pages already drawn. A PDF longer than 500 pages is refused before anything is drawn (split it, or add it in parts), and a very large page, such as a poster or an engineering drawing, is drawn smaller so it fits Scan's 40-million-pixel limit.
  Adding pictures or PDFs does not require a scanner to be installed, powered on or connected. Scanner discovery is separate from local file import.
  - **Kurzweil 1000 documents (.kes).** Add files also opens the books and papers you scanned in Kurzweil 1000. Each page comes in, in Kurzweil's reading order, with the picture Kurzweil kept and the text Kurzweil read, so nothing is read again; the page's notes say "Text taken from the Kurzweil 1000 document, not read again." Pages you deleted in Kurzweil stay out. A page Kurzweil kept no picture of, such as one you typed in Kurzweil, still comes in with its text, on a blank page, and its notes say why, so Scan's page numbers match Kurzweil's. To have Scan read a Kurzweil page itself, use Read this page again. A document longer than 500 pages is refused before anything is added, as a long PDF is.
- **By dropping.** Drag pictures, PDFs or Kurzweil documents from File Explorer onto the Scan window.
- **By pasting.** Copy a picture, a screenshot (Windows+Shift+S) or picture files, then press **Ctrl+V** anywhere outside the text box, or **Batch > Paste a picture as a page** (Ctrl+Shift+V) from anywhere.
- **A whole folder.** Copy a folder in File Explorer and paste it into Scan, or drag it onto the window, and every picture, PDF and Kurzweil document in it is added as one batch, in the order you would read the file names: page 2 comes before page 10. Other files, such as a Word document in the same folder, are left out, and the sentence at the end says how many: "Added 12 pages from the folder Letters. 2 files were not pictures, PDFs or Kurzweil documents and were skipped." The same sentence counts anything skipped when you paste or drop a mix of files.
  - **Folders inside it.** When the folder has folders of its own with files Scan can read in them, Scan asks whether to add those too. **Yes** adds every picture in the folder and in the folders inside it, each folder's pictures together; **No** (the default) adds only the pictures directly in the folder you chose; **Cancel** adds nothing. Check **Do not ask again** to keep your answer, and Scan says where to change it. Two switches in **Scan > Scanning options** hold it: **Ask about subfolders when adding a folder** (on until you check the box), and **Add a folder's subfolders too, when not asked**, which is your kept answer. A folder with no folders inside it, or only empty ones, is added without a question.
  - **One document per file.** Choose **Batch > Save folder as separate documents**, select the source folder, choose whether to include subfolders, and choose an existing output folder. Scan saves a separate `.qscan` for each supported picture, PDF, Kurzweil, UTF-8 text, Markdown or `.qscan` file; pages of a multi-page document stay together. Available embedded text is retained, and other pages wait to be read.

    Source files are not changed. Outputs use source names; an existing name is never overwritten, so a collision is reported instead. Files and subfolders whose names start with a dot, linked files and folders, and unsupported files are skipped. The output filesystem must support hard links. At most 2,000 files are inspected; a larger folder is refused before saving anything.

    Escape requests a stop between files; discovery or the current file must finish first. The results window lists saved, failed and skipped files and their paths. Check the report before retrying; already saved documents remain in place.
- **From your phone.** Send photos over Wi-Fi with **Scan > From your phone > Receive over Wi-Fi**, or let Scan pick up new photos from a synced folder with **Scan > From your phone > Phone folder**. Both are explained step by step in [Use your phone with QUILL Scan](#use-your-phone-with-quill-scan), below.

Your own files are never changed: Scan keeps its own copy of each page.

## Capture a page with a camera

**Scan > Capture from camera** (Ctrl+Shift+C) opens the Camera window, with focus on the camera list. Each camera is listed by the name Windows gives it, such as Integrated Webcam; a document camera, or a phone used as a webcam, has its own name. Scan remembers the last one you used. It asks every camera for its best picture, up to 1920 by 1080, so a page has enough detail to read well. Windows has two ways for a program to open a camera, and some cameras open only one way: Scan tries both and remembers which works, so there is nothing to choose. Check this PC (Help menu) lists your cameras and how each last opened.

Put the page under the camera. Scan says what it sees, only when that changes and never more than once every second and a half: "No page found." "Page found, top edge cut off." "Move the page left." "Tilted about 10 degrees." "Glare at the bottom right." "Too dark." "Hold still." "Page fully in view." The same words are in the **Guidance** box, to review at any time. Only a solid, straight-edged shape counts as a page, so a bright wall or window behind you is not mistaken for one, and the guiding tone stays quiet until a page is really there. If nothing that looks like a page turns up for four seconds, Scan says how to start: "Nothing that looks like a page yet. Hold the page flat in front of the camera, about a forearm's length away, in good light. A dark surface behind it helps." It says it again every 15 seconds while there is still nothing. For a selfie it says how to hold the camera instead.

When the page has been fully in view and still for about a second, Scan takes the picture by itself, plays the sound of a real camera shutter and adds the page. The shutter, like every Scan sound, follows **Scan > Scanning options > Play sound cues**. **Space** takes it at any time. Turn off **Take the picture by itself when the view is good** if you would rather always press Space. **Position sound** chooses a sound that helps you line up the picture without waiting for words (see [Line up by ear: the guiding tone](#line-up-by-ear-the-guiding-tone), below).

### Line up by ear: the guiding tone

**Position sound** in the Camera window has three choices:

- **Guiding tone (best with headphones)**, the first choice Scan makes for you. One smooth, steady tone tells you where the page or your face is, all at once:
  - **Where it comes from** is which side it is on. It slides to the middle as you centre it. For a page, that is the side of the picture, the same as "Move the page left". For a selfie, it is your own side, the same as "Move the camera to your right".
  - **How high it is** is up and down: higher when it is too high, lower when too low, and a middle note when it is level.
  - **How loud it is** is distance: quiet when you are too far away, a comfortable middle loudness when the distance is right, and loud when you are too close. It is never louder than the sound volume you chose for QUILL's sounds.
  - When everything is right, a **two-note chime** means hold still, and the shutter follows when the picture is taken.
  - The tone steps back to a third of its loudness while Scan speaks, so the words stay clear, and falls silent when nothing is in view.
- **Rising beeps**: a short beep every 0.6 seconds that rises in ten steps from low (nothing in view) to high (fully in view). Choose this with one ear or one speaker, since the guiding tone's left and right need two.
- **Off**: the spoken guidance only.

The guiding tone needs a sound device; if it cannot start, Scan says so and uses the rising beeps. Like the shutter and every Scan sound, the position sound follows **Scan > Scanning options > Play sound cues**.

Each page is straightened from its four corners and cropped, then read like a scanned page. If Scan is not certain of a corner it leaves the page whole and says so. Keep the window open to capture page after page; **Escape** closes it.

### A Freedom Scientific PEARL camera

A PEARL is not a camera other programs can use on their own: out of the box it works with OpenBook and Freedom Scientific's own software. Without the driver below, QUILL Scan's camera list either leaves it out or shows a row that says what to install: "PEARL (install Freedom Scientific's Document Camera Driver, 64-bit, to use it)". Freedom Scientific makes a free driver for this, the **Document Camera Driver (FSCamDSBridge)**, which runs in the background and makes its document cameras and video magnifiers available to other Windows programs. It is in the [Document Camera Driver downloads](https://support.freedomscientific.com/Downloads/HardwareDrivers/DirectShowBridge) on Freedom Scientific's support site.

1. Choose the **64-bit** download. QUILL Scan is a 64-bit program, so the 32-bit driver does not reach it.
2. Unplug the camera, then run the installer.
3. When the installer finishes, plug the PEARL back in.
4. In QUILL Scan, open **Scan > Capture from camera** (Ctrl+Shift+C) and choose **PEARL Proxy** in the camera list. That is the PEARL as the driver presents it; Freedom Scientific's own PEARL device, which only OpenBook and JAWS may use, is left out of the list once PEARL Proxy is there.

If the PEARL is listed but no picture comes, close OpenBook and any other program that may be using the camera, then open the Camera window again. **Help > Check this PC** lists every camera Scan can see and how each last opened; **Copy All** puts that on the clipboard for an email to support.

If Windows is not letting desktop apps use the camera, Scan says so and where to turn it on: Windows Settings, Privacy and security, Camera. If the camera is in use by another program, close that program or choose another camera.

The camera's pictures are looked at and dropped; only the pictures you take are kept.

## Take a selfie with Face in View

**Scan > Take a selfie with Face in View** opens the same Camera window ready for a selfie, or press **F** in the Camera window to switch between a page and Face in View. The window opens on the camera list, where F chooses a camera instead, so Tab off the list first; F does the same on **Position sound**. It helps you frame yourself without sight, for a selfie or before a video call.

Scan says where your face is, only when that changes: "No face in view." "Face near the left of the picture. Move the camera to your right." "Face is small; move closer." "Too close; move back." "Face is cut off at the top." "Two faces in view." "Too dark." "Face centered." When your face has been centred and still for about a second, Scan takes the picture (or press Space), plays the shutter sound, says "Selfie taken" and saves it in your **Pictures** folder, in **Selfies**, named with the date and time. It is also added as a page, not read, so **Describe this page** (Ctrl+D) can tell you what is in the picture and **Copy picture with description** (Ctrl+Shift+D) can share it.

The first time, Face in View needs a small face-finding model: 227 KB from OpenCV, MIT licence. Choosing Face in View says so; press Space to be asked, and nothing downloads until you say yes. (Moving through the choices with the arrow keys never brings up the question.) After that it works without the internet. To get it ahead of time, say before you go somewhere without Wi-Fi, choose **Help > Get the face model for Face in View**; it asks the same question first, and if the model is already there it says where.

This is face **detection**, not recognition. Scan finds where a face is in the picture; it never works out whose face it is, keeps nothing about it, and sends nothing anywhere unless you choose an AI command afterwards.

## Use your phone with QUILL Scan

Your phone's camera is a good scanner in your pocket. QUILL Scan gives you two ways to get its pictures onto your computer as pages, and neither needs an app, an account or a cable:

- **Receive over Wi-Fi** sends photos straight from the phone's web browser to Scan while a window is open. Use it when you are sitting at the computer with a few pages to read now.
- **Phone folder** picks up new photos that your phone already copies to the computer, through iCloud Photos or OneDrive. Use it when you take pictures away from the computer and want them waiting when you sit down.

Both end the same way: each picture becomes a page, and Scan reads it like a scanned page when **Scan > Read pages after scanning** is on.

### Take a good picture of a page

Whichever way you send it, the reading is only as good as the picture.

- **Use your phone's document scanner if it has one.** On an iPhone, the Notes app (attachment button, then Scan Documents) and the Files app (More, then Scan Documents) find the page's edges, speak framing hints with VoiceOver, take the picture when the page is steady and straighten it. Many Android phones do the same in Google Drive (Add, then Scan). Save the result as a photo or a PDF and send that.
- **Otherwise, use the camera.** Lay the page flat on a dark surface in good, even light. Hold the phone level, about a forearm's length above the page, so the whole sheet fits with a little space around it. Turn the flash off if it makes a bright patch.
- **One page per picture.** Two pages in one photo are read as one page.

### Send pages from your phone over Wi-Fi

**Scan > From your phone > Receive over Wi-Fi** opens a window that listens for your phone. While it is open, the phone opens a small web page that Scan serves on your own network, and sends pictures and PDFs through it.

#### Before you start

- The phone and the computer must be on the **same Wi-Fi network**. A phone on mobile data, a guest network or a different Wi-Fi network cannot reach Scan.
- The first time, Windows Firewall may ask whether QUILL Scan may communicate on networks. Allow **private networks** only. If you chose Cancel by mistake, see [If the phone cannot open the address](#if-the-phone-cannot-open-the-address) below.

#### Step by step

1. In Scan, choose **Scan > From your phone > Receive over Wi-Fi**. Focus goes to the **Address** box and your screen reader reads the address, something like `http://192.168.1.20:52814/482913`. The six digits at the end are a code that changes each time the window opens, so only the person who can see this window can send.
2. Open the address on the phone, either way:
   - **With the QR code (nothing to type).** Under the address is a QR code holding the same address. Open the phone's camera and point it at the computer screen, about a hand's width to an arm's length away. On an iPhone, the Camera app shows a link button when it sees the code, and VoiceOver reads it; double-tap it to open the page in Safari. On Android, the Camera app or Google Lens does the same; with TalkBack, double-tap the link it offers. If nothing is found, move the phone slowly closer or farther, and make sure the Scan window is in front.
   - **By typing it.** Open Safari or Chrome on the phone and type the address exactly, including `http://`, the colon and the number after it, and the six-digit code. **Copy address** (Alt+C in the window) puts it on the clipboard, if it is easier to send it to your phone another way, such as an email or a message to yourself.
3. The page on the phone is called **Send to QUILL Scan**. It has a heading, one sentence saying the pictures go only to this computer, a **Take photo or choose files** button and a **Send** button. Its text is large and it follows the phone's light or dark setting.
4. Double-tap **Take photo or choose files**. The phone offers to take a photo or to choose from your photos or files. Take one photo, or choose several pictures or PDFs at once.
5. Double-tap **Send**. When the pictures arrive, the phone's page reloads and its first words, which VoiceOver and TalkBack read, are "3 pages sent to QUILL Scan. You can send more." In Scan, the window says "3 pages received." and the pages are added and read. If Scan is busy reading, the pages wait their turn; none is dropped.
6. Send as many times as you like, without opening anything again.
7. When you are done, close the window (Escape, or **Close**). Scan stops listening at once, and the address no longer works.

#### What can be sent

You can send photos and other pictures Scan reads (JPEG, PNG, HEIC from an iPhone, BMP, TIFF and WebP) and PDFs. Up to 20 files and 120 MB in one send, and up to 30 MB a file. Scan checks what each file really is, not just its name. Each PDF page becomes its own page.

#### If the phone says "Not sent"

- "Not sent: Choose a photo, a picture or a PDF, then Send." Nothing readable was chosen, or the file is not a picture or a PDF. Choose again.
- "Not sent: That is too much to send at once." Send fewer files, or smaller ones, in more than one go.
- "Not sent: Choose a single picture: PNG, JPEG, HEIC, BMP, TIFF or WebP." Scan checks each picture before it answers the phone, and this one cannot become a page (an animation, or a format Scan does not read). Save or share it as a JPEG and send again.

When only some of a send can become pages, the phone says both, for example "2 pages sent to QUILL Scan. 1 picture was not sent:" followed by the reason. The pages that were sent are added as usual.

#### If the phone cannot open the address

- Check that the phone is on the same Wi-Fi as the computer, and that mobile data is not being used instead (on some phones, turn mobile data off for a moment).
- Guest networks and some office or hotel networks keep devices from seeing each other. Use your home network, or the Phone folder instead.
- A VPN on the phone or the computer can hide one from the other. Pause it while you send.
- If you answered the Windows Firewall question with Cancel, open Windows Security, then Firewall and network protection, then Allow an app through firewall, and allow QUILL Scan on **Private** networks. Also check that Windows treats your home Wi-Fi as a private network: Settings, Network and internet, Wi-Fi, your network's properties, Private network.
- Each time the window opens, the address is new. An address saved from an earlier time will not work; open the window and use its current address or QR code.

#### When the window closes by itself

After ten minutes with nothing sent, Scan stops listening and says "Receive from phone closed after ten minutes with nothing sent." Open it again to carry on. If something keeps trying wrong addresses, Scan stops after twenty and says so.

#### What keeps it safe

- Scan listens only while this window is open, and only on your own network. The address is your computer's own address on your home network; nothing on the internet can reach it.
- Every request must carry the six-digit code, which is new each time. After twenty wrong guesses Scan stops listening.
- Only the files you choose on the phone cross your Wi-Fi, and only to this computer. Scan sends nothing out; it only receives. Pictures are not stored anywhere else.
- The page uses plain `http`, which is how a file can be sent from a browser on your own network without a certificate. On your home Wi-Fi only you and your household are on that network; avoid using it on public Wi-Fi.
- Receive from phone is off in Safe Mode.

### Use a phone folder

If your phone already copies its photos to the computer, Scan can watch that folder and turn each new picture into a page.

1. Set up the copying once, on the phone and the computer:
   - **iPhone:** install iCloud for Windows from the Microsoft Store, sign in with your Apple Account and turn on **Photos**. New photos appear in the iCloud Photos folder in File Explorer.
   - **iPhone or Android with OneDrive:** in the OneDrive app on the phone, turn on **Camera upload**. New photos appear in OneDrive's Pictures, Camera Roll folder on the computer.
2. In Scan, choose **Scan > From your phone > Phone folder** and choose that folder.
3. Take pictures on the phone as usual. Scan checks the folder about every 15 seconds and imports one picture at a time after seeing an unchanged, nonempty file on two checks. Pictures already in the folder when you chose it are left alone. Scan imports pictures, PDFs and Kurzweil documents placed directly in that folder; its subfolders, such as a camera roll sorted by year, are not watched.
4. To watch another folder, or to stop, choose **Scan > From your phone > Phone folder** again. Scan asks whether to choose a different folder; No stops watching.

How quickly a photo reaches the computer depends on iCloud or OneDrive, not on Scan; it is usually slower on mobile data or in a low-power mode. Scan keeps its own copy of each page and never changes or deletes the photos in the folder.

An unchanged size and timestamps do not prove a sync transfer is finished.
Changes under an already imported name can be picked up as another picture. On
upgrading from older settings, existing names are baselined as they are at the
first successful check; a replacement made before then may not be detected.
Scan records a picture as handled after all its pages are added, not after the
session is saved. Save the session and keep the originals: a crash or a failed
settings write can still require manual reconciliation. If import fails or is
cancelled, Scan stops automatically retrying that filename, even if it changes,
to avoid duplicate partial pages. Review any retained pages, then use **Batch >
Add files** to retry. To watch that filename again, choose the phone folder
again; pictures already present are baselined rather than imported. Scan reports
an unavailable folder or settings-write failure.

### Check the pages you want

**Read selected pages**, **Save all text**, **Export selected page images** and
**Connected phone photos** all use a list of check boxes.

- Up and Down Arrow move through the list. **Space** checks or unchecks the row
  you are on. The rows you check do not have to be next to each other.
- **Check all** (Alt+K) checks every row, **Clear checks** (Alt+H) unchecks every
  row, and **Invert checks** (Alt+V) swaps the two.
- **Checked items summary**, the next stop after the buttons, gives the count,
  such as "3 of 12 checked.", then names each checked row in order.
- In the page lists, **Continue with checked pages** goes ahead, and Escape closes
  the list and changes nothing. For phone photos the button is **Import
  selected**.

Checking a row never starts anything by itself. Exports keep the pages in
document order.

If Scan says "The pages changed. Select pages again.", a page was added, moved or
removed while the list was open. Open the command again.

### Connected phone photos

**Scan > From your phone > Connected phone photos** copies pictures from a phone
plugged in to this computer. The phone must be unlocked and must trust the
computer. It brings in pictures only, up to 20 photos and 200 MB at a time.

We have tried this with simulated phones only, so it may not work with yours. If
it does not, use [Receive over Wi-Fi](#send-pages-from-your-phone-over-wi-fi), and
please tell us with **Help > Report an issue**.

1. Connect the phone with a cable, unlock it, and allow access if it asks.
2. Choose **Scan > From your phone > Connected phone photos**, then choose a
   folder on this computer for the copies.
3. Check **Allow Windows connected-device access** (Alt+A).
4. Choose **Find devices**, then choose your phone in **Device** (Alt+D).
5. Choose **List photos**.
6. In **Photos to import** (Alt+P), press Space on each photo you want. The
   [check buttons and summary](#check-the-pages-you-want) work here too.
7. Choose **Import selected**. Each photo becomes a page.
8. Close the window and press **Ctrl+Shift+S** to save the session.

Scan never changes or deletes the photos on the phone. The copies stay in the
folder you chose. If the copying worked but adding the pages did not, the button
becomes **Import retained copies**; choose it to try again from the copies.

**You took more pictures.** Choose **List photos** again. Photos you had checked
stay checked, and new ones arrive unchecked.

**You are taking pictures now.** Choose **Monitor new**. Scan looks for new photos
ten times, two seconds apart, and adds them to the list unchecked. Choose
**Stop** before you import them. Nothing is copied by itself.

**It cannot see the phone or its photos.** **Status** says what happened, and
**Local fallback** lists other ways. You can copy the pictures to a folder with
Windows Photos or File Explorer, then choose **Batch > Add files**.

This window is off in Safe Mode.

### Watch local or synced folders

**Batch > Watch folders (preview)** can stage pictures, PDFs and Kurzweil
documents from multiple ordinary folders while Scan is open. It is separate
from the older **Phone folder** above. Use it with local folders or folders
that a sync application makes available as local files; it does not browse a
connected phone's portable-device view; use the separate connected-phone flow
for explicitly selected photos.

1. Choose **Add folder**, browse for the folder, and choose new or changed
   files only or existing and new files. Select **Include subfolders** if
   needed, and choose **Current session** or **Separate document**. Scan
   keeps source files in place. Overlapping watch folders are not supported.
   **Automatically deliver while Scan is open** has two explicit behaviors:
   with Current session, ready pages are added without being read, but the
   session must be saved before the queue item is acknowledged; with Separate
   document, choose an output folder outside all watched folders and Scan's
   watch data, and each ready item is saved without reading. Without this
   choice, delivery remains manual.
2. Scan checks for a stable file before making a private staged copy. This
   reduces incomplete transfers but cannot prove a sync application is
   finished. The queue retains staged copies, including completed ones, until
   you remove them. Consider available storage and the sensitivity of the files.
3. Use **Refresh** to inspect folders and queue items. With automatic delivery,
   Scan either stages a ready input into the current session or saves it as a
   separate `.qscan`, according to the opt-in choice. Automatic delivery never
   runs OCR. Current-session items remain visible and unacknowledged until the
   session is saved.
   Otherwise, select a ready item and choose **Request delivery**. For the
   current session, save when prompted so the item can be
   marked complete. For a separate document, choose an existing output folder;
   Scan saves a new `.qscan` without overwriting an existing file. The output
   filesystem must support hard links. Open the saved document to read its
   waiting pages.
4. If delivery fails or is cancelled, review any pages already added before
   trying again. A crash after saving but before queue confirmation can leave
   an item ready again. For current-session delivery, reopen the saved session,
   select the item and request delivery again. If its complete set of pages is
   still present, Scan offers to save and confirm it without adding duplicates.
   If pages or recovery details are missing, Scan asks you to review them and
   leaves the item queued. Older sessions may not have those recovery details.
   For separate-document delivery, request delivery again and choose the same
   output folder. Scan checks a private delivery receipt, the staged input and
   the saved document; if they still match, it confirms the saved document
   without creating another one. If the receipt is missing or damaged, the
   destination differs, or either file changed, Scan leaves the item queued
   for review. Documents saved before receipts were introduced may need manual
   review. **Retry failed staging** retries a failed copy. An automatic-save
   failure stays visible on its ready item and is not retried until you choose
   **Retry automatic delivery**. Requesting manual delivery of an automatic
   item also pauses automatic delivery for that item, even if you cancel;
   choose **Retry automatic delivery** to resume it after reviewing the item.
5. To free space after an item is marked complete, select it and choose
   **Remove saved staged copy**. Confirm the permanent removal of that private
   copy. The source, saved document and queue record are kept; ready and failed
   items cannot be removed this way. An unavailable or locked copy is reported.
6. **Pause watching** keeps the pause across launches; choose **Resume
   watching** to start again. Pause waits for a save already in progress and
   does not start another afterwards. Closing Scan can interrupt that save;
   use the receipt recovery steps above after restarting. Scan never watches
   while it is closed. An
   unavailable folder or other startup problem is reported; correct it and
   choose Resume watching. If saving the pause fails, Scan reports this and
   stops the current watcher, but cannot promise the pause will survive a
   restart. **Remove selected folder** stops monitoring that profile without
   deleting source files or its queued and staged copies.

The watched-folder route is separate from the older Phone folder workflow.

### Use the phone as a webcam

Some phones can act as the computer's webcam (for example, Phone Link on Windows 11 with an Android phone). When yours does, **Scan > Capture from camera** (Ctrl+Shift+C) works with it like any camera, with spoken guidance as you place the page: choose it in the camera list by its name. See [Capture a page with a camera](#capture-a-page-with-a-camera).

## Batch Inbox: read a stack of local images

1. Press **Ctrl+Shift+O**, or open **Batch > Add files**. Select pictures,
   PDFs, UTF-8 text or Markdown, QUILL Scan `.qscan` sessions, or Kurzweil 1000
   documents. Multipage TIFF and PDF inputs stay in page order, and imported
   `.qscan` pages keep images, corrected text, OCR attempts and metadata.
   Password-protected PDFs prompt for a password used only for that import.
   Scan appends them after captured pages without changing source files.
2. Choose **Batch > Read all waiting pages** to read every page that is not read yet. To choose the pages yourself, choose **Batch > Read selected pages**, check the ones you want and choose **Continue with checked pages**. See [Check the pages you want](#check-the-pages-you-want). Both use the local reading model you chose.
3. You can stay in recognized text and read or correct it while the worker processes one page at a time. With JAWS or another screen reader, use **F9** to request current status. Scan announces the batch start and end. Escape stops pending OCR. A running engine call may take time to return. Finished pages and your corrections are retained.
4. Choose **Review batch pages**. Each row identifies a page and the available evidence: waiting, ready, empty or sparse OCR, uniform pixels, an applied source orientation tag, or an error. Press Enter on a row to move to that page and focus its editor. Use **Check this page**, working rotation and OCR retry to investigate. A rotated tag records how the image was displayed; it cannot prove the text is upright. A uniformly lit or sparsely recognized page can be intentional. Review never deletes it.
5. After the batch ends, use **Ctrl+Shift+S** to save a scan session. Reopen with **Ctrl+O** and run the batch command to resume waiting or failed pages. Save before closing. An interrupted process can lose changes made after the last explicit save.

### Read finished pages again

**Read all waiting pages** leaves finished pages alone. **Read selected pages**
reads any page you check, even one you have corrected. Use it after you choose a
different reading model, or after you clean up several pictures.

1. Choose the model in **Read > Reading models and settings**.
2. Choose **Batch > Read selected pages**. No page is checked to begin with.
   Check the pages to read again.
3. Choose **Continue with checked pages**. Scan reads them one at a time and says
   when the batch ends. Escape stops it; pages already finished are kept.
4. Select one of those pages and choose **Read > Use the second reading**. Scan
   shows the new reading and asks whether it should replace your text. **Yes**
   replaces it. **No** keeps what you have.

Until you answer Yes, the page keeps its first reading and your corrections. The
first reading is kept even then.

### Failed recognition jobs

With **Read waiting pages in the background** on, a page that still cannot be
read after three tries is kept as a failed job. Choose **Batch > Failed
recognition jobs** to see them. The list (Alt+J) gives each job's page, or "Not
in this session" for a page from an earlier session, when it failed and why. An
empty list says "No failed jobs". **Retry** (Alt+R) queues the selected page
again with three fresh tries and clears its problem, so it is waiting again; it
is read while Scan is idle, or at once with **Batch > Read all waiting pages**.
A page that is not in this session cannot be read again here. **Remove**
(Alt+M) forgets the job and keeps the page. On a row, Enter retries it and
Delete removes it. Scan says the outcome of each, and focus stays on the list.
**Close** or Escape leaves the window.

If an image cannot be imported, Scan identifies it and keeps the preceding pages. Select the remaining files again, leaving out the file that failed. A document holds up to 500 pages, each up to 40 million pixels and 128 MiB, within the session size limit. If OCR fails, check the configured engine and language, then retry. Ready means OCR returned text; review the output for missing words, clipping and reading order.

## Scan a book without leaving your place

1. Refresh scanners with **F4**. Choose the flatbed, set the local OCR engine and, for Tesseract, the installed language. Windows OCR uses the system recognition languages.
2. Choose **Scan > Scanners > Save this scanner as a preset** and select **Book**. This saves the exact device and source, 300 DPI grayscale, and the current OCR configuration on this computer. Saving again replaces that named preset. **Read** also recognizes each scan. **Archive** captures an image without OCR.
3. Place the first page and press **Ctrl+Shift+F5** (**Scan > Scan next book page**). Wait for **“Page stored. Safe to turn the book page.”** This cue follows successful acquisition and image storage. On cancellation or capture failure, check the status before moving the page. When recognition finishes, press Ctrl+Shift+F5 for the next page. You can keep reading or correcting an earlier page. Use F9 to request status.
4. To scan a book with F5 instead, turn on **Scan > Book mode: F5 scans the next book page**. F5 then scans the chosen flatbed with your current settings and gives the same safe-to-turn cue; Ctrl+Shift+F5 still uses the saved Book preset. The choice is kept between sessions.
5. To use Read or Archive, choose **Scan > Scan with saved preset**. If the scanner is missing, reconnect and refresh or explicitly save a replacement. If the OCR configuration has changed, restore it or save the new settings to the preset. Save the resulting pages with **Ctrl+Shift+S**.

### Named acquisition profiles

For a repeatable job, choose **Scan > Manage scanner profiles**. Nine starting
profiles cover Scan and Read, Background Scanning, Automatic Multipage, Timed
Flatbed, Book, Image Only, Batch Scanning, Mail Sorter and Archive. Edit, copy, rename,
delete or restore the built-ins without changing a scanner.

A profile can keep the scanner and source, 150/200/300/400/600 DPI, gray,
colour or black-and-white capture, native duplex or a two-pass manual front and
back, a timeout for feeder scans, countdown, book split and side order,
language/model, denoise, skipping blank pages, deferred OCR, reading behavior,
a document category, a recognition task, table detection and omitting blank
pages. The recognition task says what the pages are: **receipt** and
**financial** keep each line in order, so an amount stays beside its item, and
say a short summary first; **book** and **newspaper** put a two-column page into
reading order and say no summary; **photograph** does neither; **general** does
what Scanning options say. **Detect and review tables** says when a page just
read looks like a table, and notes it on the page, so **Read > Review table** can
check its cells. **Flag and omit blank pages** matters when **Skip pages that
look blank** is off: a page that looked blank is read anyway, in case of faint
writing, and if no text is found Scan removes it and says so; **Page > Arrange >
Undo last arrangement** brings it back. These three apply to a page read as it
is scanned on the flatbed; a feeder profile's pages are read as a batch with
the profile's model and languages. Choose
**Use selected profile** to close the window and scan with it now. Manual duplex
scans the fronts, asks you to turn the stack, scans the backs, verifies equal
counts and then interleaves them. If the counts differ, every retained page
stays in capture order for review; nothing is silently discarded.

Book profiles can split each spread at the middle or a detected gutter, keep
the left side, the right side or both, and keep the original spread while
adding ordered working pages. Image Only captures without OCR; Batch Scanning
keeps OCR waiting. A feeder or manual-duplex profile with **Offer a searchable
PDF when complete** offers one after acquisition. On the flatbed, the offer
comes once the page is stored and read, and only if a page was kept: the
built-in Archive profile scans the flatbed in colour, reads the page and then
offers the PDF.

## Find text across pages

Press **Ctrl+F**. If Scan is busy or there are no pages yet, it says so. Type a literal word or phrase (up to 256 characters) and press Enter. Search uses each page’s editor text, including corrections and intentional deletions. Arrow through the numbered results and excerpts. Press Enter to select the exact match in the editor. With JAWS or another screen reader, use the usual read-selection command to hear it. **Edit > Return from document match** restores the previous page and selection. Escape from the search or results dialog leaves your reading position alone.

Press **F3** to find the next match of the same text and **Shift+F3** to find the previous one. Both search every page from the cursor, move to the page that holds the match, select it in the editor and say where you are, for example “Page 3, match 2 of 7.” After the last match F3 returns to the first, and Shift+F3 before the first goes to the last; Scan says that the search wrapped. If nothing matches, Scan says “No matches” with the text you searched for and leaves your place alone. Before any search, F3 opens Find. The Find commands are in the **Edit** menu.

Search ignores letter case and checks up to eight million characters, returning up to 100 matches. If you reach a limit, narrow the phrase. Pages without editor text need local OCR or manual text before they can match.

## Capture a feeder stack

Load sheets as instructed by the scanner. Choose **Scan > Scan from feeder** or find that command in the palette. The chooser lists the reported device and feeder source. Choose **one side** or, when offered, **both sides**. Press Enter to start, or Escape in the chooser to leave the scanner idle. The flatbed default is independent of this choice.

Each completed image is stored on disk in the order the scanner delivers it. With native duplex, Scan uses the driver’s order and cannot label fronts and backs or confirm which physical surface produced a page; manual two-pass duplex (a scanner profile) labels each page Front or Back. Use a small marked sample stack to learn your device’s loading direction. Acquisition keeps the editor available and leaves OCR for the Batch Inbox. Press **F9** for status or **Escape** to stop. After completion, review the last retained page and use **Ctrl+Shift+S** to save the session.

If the feeder jams or empties, clear the paper path using the scanner’s instructions. After disconnect or timeout, reconnect and invoke **Scan from feeder** again to refresh sources. Check the last retained image before loading only the remaining sheets. After the first run, F5 scans from the same feeder again without asking; choose **Scan from feeder** to pick another source or side, or choose a flatbed in **Flatbed scanner** to make F5 the flatbed again. If a device disappears or loses duplex support, it stops before acquisition. When the local spool cannot keep up, the configured storage reserve would be crossed, or page/order limits are reached, Scan stops and keeps the images already stored. Do not assume every sheet pulled by the mechanism reached the document.

## Put pages in order

Choose **Page > Arrange > Move to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Page > Arrange > Insert image before this page**. To correct a bad capture, choose **Image > Replace image from file** (Ctrl+Shift+F) or select your scanner and choose **Page > Arrange > Rescan this page**. The page keeps its acquired image, original OCR and edited text. Choose **Read this page again** to review fresh OCR separately.

Press **Delete** in the page list, or choose **Page > Arrange > Remove this page**, to take a page and its text out of the document. Scan asks first.

When the page came from a picture file on this computer (a selfie, a phone photo, a picture you added or dropped), it also asks whether to send that file to the Recycle Bin: **Yes** removes the page and the picture, **No** removes only the page, and **Cancel** (the default) keeps both. A scanned page has no file of its own, so it is only asked about the page.

Two switches in **Scan > Scanning options** change this: turn off **Ask before removing a page** and Delete removes the page at once; then **Also delete a removed page's picture file, when not asked** decides whether its picture goes to the Recycle Bin too (off by default, so the file is kept). A file is never erased outright, only sent to the Recycle Bin, where you can restore it.

**Ctrl+Z** in the page list, or **Page > Arrange > Undo last arrangement**, reverses a move, insertion or removal, and the picture changes that made a new working copy; Scan tells you so when it removes a page. **Page > Arrange** holds only page order: Move, Insert, Remove, Rescan and Undo last arrangement. The picture tools are in the **Image** menu. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.

To split a photograph or scan of an open book, select it and choose
**Image > Split book spread** (Ctrl+Shift+K). Choose whether the left or right page
comes first. Scan splits at the exact middle and creates two lossless PNG pages
in reading order at the spread's position. The original spread remains
available in Undo until you use **Page > Arrange > Undo last arrangement**.
Inspect the two new page boundaries. Gutter detection and keeping only one side
are settings of a Book scanner profile.

For a uniform document margin, choose **Image > Crop** (Ctrl+Shift+X), then
**Estimate the margins, then decide**. Review the four percentages before applying the crop. The proposal is local
geometry, not content recognition, and is reversible with arrangement Undo.

## Export as PDF

Choose **File > Export as PDF** (Alt+F, then P). The **Export as PDF** window names the PDF kind and tells you how many pages will go into it. If Tesseract is available, it opens on the kind you chose last time; if Tesseract is not installed, it opens on **Images-only PDF**.

Choose **Searchable PDF** or **Images-only PDF** with the arrow keys, then press Enter or choose **Save**. A Windows Save dialog opens immediately. Choose a folder and enter a file name including `.pdf`, then press Enter. No Yes/No confirmation or other fallback window appears.

Escape cancels the kind window or the Save dialog before export starts, and Escape stops a background export after it starts.

Arrange the pages and turn any sideways page before exporting: both kinds use each page's working picture, turned the way you turned it.

A normal export includes all pages in the current session. **Save all text** selects pages separately and uses edited text. **Page > Card sides > Export pair as PDF** includes only the assigned front and back pair.

- **Searchable PDF**: the page pictures with an invisible layer of text, so the PDF can be searched, copied from and read aloud. Tesseract reads each page again to make that text, so the corrections you typed in Scan are not in it. Use **Save all text**, or **Save page text** (Ctrl+S) for one page, when you need the corrected wording.
- **Images-only PDF**: just the page pictures, one per page, exactly as scanned, with no text at all. Use it to send a signed form, a receipt or a photo as it is. A screen reader finds nothing to read in this kind of PDF; that is what it is for.

When the PDF is saved, Scan says so once, with the page count, the kind and the file name, for example "Saved 12 pages as an images-only PDF, report.pdf." The PDF's title is its file name, which a PDF reader shows in its title bar. Choosing a file that already exists asks before replacing it. If you chose a new name and a file with that name appears in the folder while Scan is still working, Scan does not replace it: it says "PDF not saved" and why, and you can save again under another name. Your own picture files are only read, never changed or removed.

**Page size and quality in an images-only PDF.** Each page is the size of the paper it came from: a letter scanned at 300 dots per inch is a letter-sized page. A picture from a phone or camera, which does not know the size of the paper, is fitted to a letter page. A greyscale scan stays greyscale and a colour photo stays colour. A page of text or a form is stored without any loss; a greyscale scan or photo is stored as a good-quality JPEG, as scanners themselves do, and a picture that was already a JPEG goes in as it is, so it is never compressed twice.

**A searchable PDF needs Tesseract.** It needs an installed local Tesseract engine and language data, whichever model you read with. Without it, the window says "(Tesseract is not installed)" beside Searchable PDF and opens on Images-only PDF; choose **Read > Get Tesseract** to install it. OCR may omit words. After export, search for a distinctive word on each page and check the page order. If a page has no recognized text, export stops and reports its number. Check that page's orientation, language and contrast before retrying. Searchable PDFs from Scan have no accessibility tags or verified reading order, and Scan does not make a text-only or tagged PDF: for the words alone, use **Save all text**.

## Save all text

1. Choose **File > Save all text**. Every page starts checked.
2. Press Space on a page to uncheck it. To keep only a few pages, choose **Clear
   checks** (Alt+H), then check those. See
   [Check the pages you want](#check-the-pages-you-want).
3. Choose **Continue with checked pages**.
4. Type a file name and choose the kind: text (`.txt`), Markdown (`.md`), HTML
   (`.html`), Word (`.docx`), EPUB (`.epub`) or braille-ready (`.brf`). The
   braille table and page size come from
   [Library and processing settings](#library-and-processing-settings).

If a checked page has no text, Scan names it and asks whether to keep its empty
place. To fix it first, answer No, then read or type that page. Scan asks before
it replaces a file.

The file holds your corrected text and any tables you have reviewed. Plain text
(`.txt`) is the exception: it has the page text only.

Text uses form-feed separators; the structured formats label the original page
numbers. Exports use corrected text in page order and omit original OCR.
Reviewed table headers and merges are retained in semantic HTML, DOCX and EPUB;
Markdown keeps the cells, and BRF gives each reviewed table as a linear table,
one row a line with each cell named by its column heading. HTML is local and
self-contained.
EPUB and DOCX do not infer missing headings or language beyond the metadata you
provided. Ctrl+S exports only the current editor. A searchable PDF uses fresh
OCR and therefore omits manual corrections.

### Save page pictures

1. Choose **File > Export > Export selected page images**. Every page starts
   checked; uncheck the ones you do not want.
2. Choose **Continue with checked pages**.
3. Choose PNG or JPEG, then a folder.

Each picture is the page as it looks now, with your turns, crops and clean-up,
at its full size. To keep everything in one ZIP, with the original pictures and
every reading, choose **File > Save all pages and text** instead.

## Adjust a photographed side locally

Select the sideways page and use **Image > Rotate right** (Ctrl+Shift+R) or **Rotate left** (Ctrl+Shift+L). For an upside-down sheet, choose **Rotate 180 degrees** (Ctrl+Shift+U). Choose **Image > Crop** (Ctrl+Shift+X), then **Enter percentages to remove from each edge**. Enter four whole numbers in left, top, right, bottom order. For example, **5 0 0 0** removes five percent from the left after rotation. Press Enter to apply or Escape to keep every edge. If the picture is off-center or a corner is missing, keep the full frame and retake the picture. Cropping cannot restore a missing corner.

Choose **Image > Undo image change** (Alt+Shift+Z) to recover the previous working picture. Original pixels and editor corrections are retained. OCR runs only when you request it. This manual command does not identify a front or back, detect glare, or assess an identity document.

## Pair two sensitive sides locally

Scan the front (Shift+F5 scans it without reading when reading is on) or import it. In Scanned pages, select that sheet with the arrows. Choose **Page > Card sides > Start a card pair with this page as the front**. Flip the card, capture or import the back, return to the front, and choose **Page > Card sides > Choose the back for this front**. Select the correct page and press Enter. Escape leaves it unassigned. Scan announces the assigned side. Labels and the pair's identity survive Save session and Open session.

Select either side to **Page > Card sides > Swap front and back**, **Image > Replace image from file**, or **Page > Arrange > Rescan this page**. For an upside-down side choose **Image > Rotate 180 degrees**. For an off-center sheet use **Image > Crop**, then **Enter percentages to remove from each edge**. Enter left, top, right and bottom amounts, followed optionally by padding. For example, **10 5 0 5 3** retains three percentage points of extra border on each cropped edge. If a corner is clipped, keep the entire image and recapture it. Undo the last assembly change to restore a cropped or replaced image.

Choose **Page > Card sides > Export pair as PDF** to export just its front followed by its back. A single assigned side requires confirmation. It asks the same question as **File > Export as PDF**: a searchable PDF runs fresh local OCR, and an images-only PDF keeps just the two pictures, which is usually what a card is wanted for. Store the session and any exports privately. Assigned sensitive sides disable current-page Scribe conversion; the separate saved-file command still requires choosing a file and confirming external transfer.

### Review a local border diagram

Select an assigned side and choose **Page > Card sides > Review local border diagram**. Read the four approximate margins in percent. The drawing uses only a coarse outline on a plain opaque background. An unclear or clipped edge can prevent a diagram. Press Enter to return to the document. The diagram shows approximate framing and contains no surface detail for judging blur, glare or legibility. This command runs locally and sends nothing.

## Review a card crop or mask locally

For an off-center front that you know is upside down, select **Image > Rotate 180 degrees** (Ctrl+Shift+U), then **Page > Card sides > Suggest padded side crop**. Scan cannot infer upright text from a rectangular border. If all edges are detected, the crop dialog reports left, top, right and bottom insets and a fifth value for padding. Keep the five-percent cushion, increase it, or cancel. If a corner is missing, Scan keeps the full frame. Retake the side rather than cutting closer to the missing corner.

For the back, choose **Page > Card sides > Suggest mask region**. A possible striped code is only a visual suggestion. Scan announces the side, possible region type, approximate location and uncertainty without reading a value. When the pattern is unclear it offers a manual region. Tab through Left, Top, Width and Height; type percentages or adjust with the arrow keys. Accept to stage the mask or Escape to dismiss it. **Page > Arrange > Undo last arrangement** restores the previous mask. Staged masks apply to the open session.

Choose **File > Export > Safe copy to share**. Review the rectangle values and the flattened picture before saving a new file. Rotation, cropping or replacement invalidates the earlier mask geometry. Recheck for visible details outside the mask. Original pixels and corrected text remain available. The separate border diagram contains only geometry on an opaque canvas.

## Check a redacted card with AI

Did the picture of the card come out well? Is a corner cut off, is there glare across the middle, is it blurry? **Check redacted copy with AI** gets a second opinion on exactly those questions, without the private details ever leaving your computer. It is optional and never runs by itself. The local tools (rotation, crop, the border diagram and masks) do the same job without sending anything.

1. Select one side of a sensitive pair. If you want to send the side itself, first cover its private details with **Suggest mask region** and accept the mask.
2. Choose **Page > Card sides > Check redacted copy with AI**, or find it with Shift+F10 on the page list or in the command palette.
3. Choose what to send:
   - **This side with its accepted solid masks**: the side as it looks now, with the mask painted solid black. If no mask is accepted for this side, Scan says so and sends nothing.
   - **Only the card's borders, with everything inside hidden**: Scan finds the card's four edges and paints its whole interior black, so only the border and corners remain. This is the cautious choice, and is good for checking framing and cut-off corners. If Scan cannot find four clear edges it sends nothing and suggests retaking the picture.
4. Scan prepares a new PNG on your computer, with no file details, and opens **Review AI quality check**. Look over the preview, or ask someone you trust to look for you, because a mask can miss something. The dialog names the service, address and model, and says that a billing-enabled API key is required. Check **I approve sending this redacted copy. It shows nothing private that I know of.**, then choose **Send this side**. Cancel is the default and sends nothing.
5. One request goes out. A few seconds later the answer opens in a message: upright or not, cut-off corners, glare, blur and framing.

The answer is about the picture only. It never says whether a card is genuine, valid or whose it is, and if a service tries to, Scan throws that answer away and tells you. Each side is checked on its own, so the front and back are two separate requests, each with its own review. If the side, its mask or your AI connection changes before you send, Scan asks you to review again.

The command uses the own-key picture connection chosen in QUILL's **Choose Your AI**, like **Try online OCR**. It is off in Safe Mode and when AI is turned off, and it never sends a side without a mask or hidden interior.

## Keep Scan in the Windows notification area

Open **View > System tray preferences**. All three options start off. Use the arrow keys and Space to select each option independently, then confirm. **Minimize to system tray** changes what happens when you minimize the window. **Start QUILL Scan in the system tray** applies when you launch Scan yourself. **Start QUILL Scan quietly when I sign in to Windows** starts it hidden in the notification area each time you sign in; a portable copy never adds itself to sign-in. For a one-time move, use **View > Minimize to tray**.

Press **Windows+B** to reach the notification area. Use the arrows to find **QUILL Scan**; open the hidden-icons area if necessary. Open the icon’s context menu with the Applications key or Shift+F10 and choose **Open QUILL Scan**. A single or double left activation also restores the existing window. The icon reports only Ready or Busy. Scanning or OCR already in progress can finish while the window is hidden.

In the tray menu you can refresh scanners, start an available scan, stop an active operation, read status, change tray preferences, open help or exit. Opening the icon restores your workspace without starting acquisition. Exit uses the same unsaved-work confirmation as the main window. If the notification area cannot accept the icon, Scan shows its window and reports the problem. With a screen reader, use F9 there to review status.

### Scan from any program

**View > Scan key for any program** chooses one key that scans and reads a page in QUILL Scan from whatever program you are in, with Scan in the notification area or not. There is none until you choose one; Ctrl+Alt+Shift+S is a good choice. The window that asks warns you if another program already uses the key, and refuses keys every program needs. Leave the box empty to remove the key. The result is said where you are: "Page 1 ready to read."

### Results wait until you come back

If you switch to another program while a page is being read, Scan does not talk over it. The result waits, and when you come back to Scan it says "While you were away:" followed by the result. A scan started with the Scan key is said at once, because you asked for it from there.

## Try online OCR

**Read > Try online OCR** is an optional second opinion for one difficult, non-sensitive page. It is never a fallback: Windows OCR, local Tesseract, editing and every export work without it, and nothing is sent unless you start the command, review the picture and choose **Send this page**. It is separate from Scribe, which converts whole documents with a Scribe account. Which to use:

- Local OCR first, always.
- Online OCR when one ordinary page reads badly locally and you accept sending its picture to your own AI provider.
- Scribe when you want a document converted to another format.

It uses the own-key provider and model you chose in QUILL's **Choose Your AI**, which must be able to read pictures and have a billing-enabled API key saved. Charges are billed by that provider and are separate from any chat subscription. QUILL Scan stores no key of its own. Without such a connection the command says that a supported provider and billing-enabled API key are required, and sends nothing. Safe Mode and AI turned off block it, and so does an assigned sensitive card side, from every menu.

1. Choose **Current working page** or **Select a PDF page**. For a PDF, choose the file and type one page number. Scan renders only that page on your computer; the PDF itself, its hidden text, other pages, filenames and metadata are not sent.
2. In **Review online OCR request**, read the existing local text, inspect the picture, and read the sentence naming the service, endpoint and model. If you cannot verify what is pictured, choose **Cancel**. Check **I approve sending this page. It holds nothing private that I know of.**; only then is **Send this page** available. Cancel is the default.
3. Scan sends that exact picture once. It does not retry. If the page, its rotation or the provider changed while you were reviewing, Scan stops and asks you to review again.
4. **Compare online OCR** shows your current text and the online transcription in separate read-only fields. Tab to either to select and copy. Choose **Keep current text** to discard the suggestion, or **Replace editor text** to put the transcription in the editor for that page. A page or editor text that changed in the meantime is never replaced. For a PDF page, choose **Add as a page** to keep the transcription as a new page, or **Copy text and close** to put it on the clipboard.

Words the service could not read appear as `[unclear]`. If it recognized nothing, Scan says so and changes nothing. The transcription is a model's reading and can be wrong or incomplete; compare it with the page. Your original image, the original local OCR and the session are unchanged unless you choose to replace the editor text.


## Business Cards to Contacts (Experimental)

Scan can read up to ten business cards from one scan or photo, suggest a contact
for each, and save the ones you approve as vCard files. Most contact programs can
import those. Everything happens on this computer: nothing is sent to an AI, and
nothing is added to your address book.

This is an experiment. Scan can miss a card, or misread a name or number. Check
every field against the card.

Use it for business cards only, never for identity or payment cards. Those belong
in [Pair two sensitive sides locally](#pair-two-sensitive-sides-locally), and a
page marked as a card side cannot be used here.

### Turn on business cards

1. Choose **Scan > Experimental Features** (Alt+S, then X).
2. Check **Enable Business Cards to Contacts (Experimental)** (Alt+B) and choose
   OK. You should hear "Experimental features saved."

You also need a reading model that is ready to use. Any of them will do except
Granite Docling. To choose one, see
[Choose a local OCR model](#choose-a-local-ocr-model).

### Read your cards

1. Lay the cards face down on the glass. Leave clear space around each one, and
   keep them away from the edges. Scan needs the background to look different from
   the cards, so put dark paper behind white ones. For a photo, do the same on a
   table.
2. Press **Ctrl+Alt+B**, or choose **Page > Business Cards to Contacts
   (Experimental)**.
3. In **Card source**, choose **Scan the flatbed now**, or **Selected page** to
   use the page you are on.
4. Leave **Expected card count** at **I am not sure**, or choose a number from 1 to
   10. With a number, Scan warns you when it finds more or fewer.
5. Choose OK. Scan says how many cards it found, then opens the review.

If a photo shows one card and nothing else, check **Use entire image as one card**.
Leave the count at **I am not sure**, or choose 1.

Escape stops the reading. Nothing is saved.

### Review each contact

The review opens on the first card, in **First name**. Tab through the fields and
correct them. In the phone, fax and email fields, put each number or address on
its own line.

1. Press **Alt+R** to hear everything Scan read on the card, where each suggestion
   came from, such as "Work phones: OCR text: check card", and what it was unsure
   of.
2. Correct the fields. When several names are possible, Scan leaves the name blank
   for you.
3. Check **I have verified these contact details** (Alt+V). Changing a field
   clears it, so check it last. To leave the card out, check **Skip this card**
   (Alt+S) instead.
4. Press **Page Down** for the next card. **Page Up** goes back.

A contact QR code on the card is used ahead of the printed words. It can be out of
date, so check it too. If two codes disagree, Scan uses neither.

### Fix a card that read badly

- **Turn card right** (Ctrl+Shift+R) or **Turn card left** (Ctrl+Shift+L) turns the
  picture a quarter turn and reads it again. Scan asks first, because the new
  reading replaces this card's fields.
- **Rescan this card** (Alt+Y) replaces only this card's picture, from the flatbed
  or from a file.
- **Undo last reading** (Alt+U) goes back one step, to the reading and corrections
  you had before.

None of these change the page in Scan.

### Add the back of a card

1. Choose **Add back** (Alt+K), and say Yes.
2. Scan the other side, or choose a picture of it.
3. Scan combines both sides into new suggestions. Review the contact again.

**Select other side** (Alt+Z) chooses the side that the turn and rescan buttons
work on.

### Save the contacts

1. Press **Ctrl+S** in the review. Every card must be verified or skipped.
2. Choose **One vCard file for all contacts** (version 3.0), **One vCard 3.0 file
   per contact** or **One vCard 4.0 file for all contacts**. If you are not sure,
   choose the first.
3. Choose where to save. Scan never replaces a file, so choose a new name.
4. Import the file in your own contact program.

You can save to a USB stick. If Scan says it could not write the file, choose
another folder. If your contact program refuses the file, try the other vCard
version.

Escape closes the review, after asking. Contacts you have not saved are lost.

### If it finds too few cards, or too many

- Move the cards apart and away from the edges, and scan again.
- Use a plain background that contrasts with the cards.
- Scan the card it missed by itself.

To tell us about a problem, choose **Report a problem** (Alt+B) in the review.
Scan does not add the card's picture or details, and please leave them out of
your message.
