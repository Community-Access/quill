# QUILL Scan release notes

## QUILL Scan 1.3.0: one place for the whole reading job

QUILL Scan 1.3.0 started with one practical question: why should a person need a
scanner switched on to read a PDF already saved on the computer? The answer is
now straightforward: local documents open without waiting for scanner
discovery, and repeated scanning jobs keep a profile of their own.

Special thanks to **Stephen (Steve) Clower** and the Dotted Page project for the
behavioral and design comparison that helped shape this release. The new QUILL
Scan features are independent implementations, including the Kurzweil reader
over the BSD-licensed `olefile` parser.

- **A profile for every repeated job.** Built-in Scan and Read, Background Scanning,
  Automatic Multipage, Timed Flatbed, Book, Image Only, Batch Scanning, Mail Sorter
  and Archive profiles keep acquisition, duplex, book, OCR, reading and category
  choices, and you can add your own. Running a profile acts on them: a timed
  profile starts the countdown, and a feeder profile can run manual duplex.
- **The scanner can sleep.** Add PDFs, protected PDFs, pictures, multipage
  TIFF, text/Markdown, `.qscan` and Kurzweil documents with no scanner attached.
  Passwords are used for the active PDF import only.
- **Reading recovers with the document.** Windows OCR, RapidOCR/OpenVINO, PP-OCR models and
  Tesseract can be compared locally. Durable jobs recover after restart; image
  identity prevents stale results; originals and edits stay separate.
- **Structure stays close to reading.** Sentence navigation crosses pages, bookmarks retain a
  text offset and context, page-picture/text location works in either valid
  direction, and a conservative table editor can mark headers, edit, merge and
  split cells.
- **A shelf instead of a pile.** Save, search and list `.qscan` sessions recursively by
  page text, notes, metadata, tags, bookmarks and mail fields. Search indexing,
  checks, selected backup, reversible trash and verified whole-library backup
  and restore are included.
- **Mail is reviewed, never acted on.** Local source-aware fields cover kind, sender, signer,
  recipient, document date, due date, amount, minimum payment and category.
  Nothing is sent or sorted externally.
- **The output follows the reader.** Use TXT, Markdown, HTML, DOCX, EPUB, Liblouis BRF, selected page
  images, PDF or the complete page/text archive. Structured formats retain
  reviewed table semantics where supported.
- **Arrivals remain under your control.** Opt in to persistent local staging, retry/pause and
  either separate-document saves or current-session staging. Current-session
  items are acknowledged only after a durable session save.
- **AI offers a second opinion, not a replacement.** Review cited OCR
  ambiguities, ask for a table-structure proposal, explain handwriting, a chart
  or a diagram from an approved picture, verify mail fields against their
  source text, or ask a question across explicitly selected saved sessions.
  Every request names what will be sent. Scan never silently applies the answer.

Read the [user guide](userguide.html) for each workflow, or open
[Help > What's new](CHANGELOG.html) for the detailed change history.

## What is new in 1.2

- **Your ChatGPT plan describes pictures and writes alternative text.** Sign in with **AI > Use My ChatGPT Subscription** (**Alt+F5**), choose the plan and a model that accepts pictures in **Choose Your AI** (**Ctrl+4**), and **Suggest alt text**, **Describe this page** (**Ctrl+D**) and **Ask About This Page** (**Ctrl+F5**) use it. Before anything is sent, Scan names your account, the model, the address and the exact picture, and asks. It counts toward your plan's allowance and needs no API key. Your own AI key still works as before, and sensitive card sides still never leave the computer.
- **More secure sites connect.** A site address with capital letters in its name now connects, and a site whose first address drops the connection is tried at its next address, the way a web browser does.

## What is new in 1.1

QUILL Scan 1.1 is about trust: a page with something on it is read, a page called blank says why, and a file you did not choose is never replaced.

- **Diagnose blank page** (Read menu, **Ctrl+Shift+B**). When Scan says a page looks blank, it now says which check judged it: its own blank check, before your reading model ran. Diagnose blank page shows the facts about that picture: its size, colour mode and resolution, how dark its darkest pixels are, how much of it is darker than the blank limit, where it came from and which reading model never got to run. Then it says what to try. If your scanner handed Scan a completely white picture of a printed page, the report says so, and walks you through testing the scanner's Windows driver and working round it. **Read it anyway** reads the page with the blank check ignored, **Turn off Skip blank pages** makes Scan read every page, and **Save diagnostic files** writes the report for someone helping you, with the page picture only if you check the box for it. Nothing is sent anywhere.
- **TWAIN scanners.** Press **F4** and Scan also lists installed 64-bit TWAIN
  sources after its WIA scanners. A TWAIN source is never chosen for you: pick
  it with **Alt+C** and the arrows. It scans one greyscale page at 300 DPI from
  the glass. Scan installs no scanner drivers; a source appears only when its
  own driver and TWAIN manager are installed.
- **Add files** (Batch menu, **Ctrl+Shift+O**) opens the file picker for pictures and PDFs from anywhere in Scan; choose as many as you like.
- **The status window** (**F9**) now names the reading model you chose and the one that read the selected page, and its **Copy Text** button copies that page's recognized text.
- **Faint and sparse pages are read, not skipped as blank.** Scan now checks the whole original page, every colour and the margins included, before deciding it is blank, and skips only a sheet that is white throughout. A page number, a faint line or a yellow highlight is enough to keep a page for reading. Because Scan now errs on the side of reading, a shadow or dust can keep an empty sheet too; check the page count after a feeder scan. **Page > Arrange > Undo last arrangement** still brings back a skipped page, and **Scan > Scanning options > Skip blank pages** turns skipping off: then every page is read, even one that looks blank.
- **Granite Docling in one step.** On Windows x64, **Read > Reading models and settings** now installs Granite Docling, the experimental model for pages with tables, formulas and code. Select it and choose **Install Granite Docling** (**Alt+S**).
  - Scan checks for 12 GB free before it asks you anything. If the room isn't there, nothing is downloaded and it suggests RapidOCR instead.
  - It installs only CPU-only software from a fixed, checksum-verified list, and it tests your processor before it fetches the model.
  - A Docling you installed yourself still comes first.
  - Pictures inside a page now come back as a short marker rather than a wall of encoded data.
- **Save as searchable PDF never replaces a file you did not agree to replace.** If a file of the same name appears while Scan is still reading the pages, Scan says "PDF not saved" and why, rather than writing over it.
- **Steadier keys and help.** In the status bar (F6), the arrow keys stay in the bar at either end, and the numeric keypad's arrows, Home and End work there too. F1 help no longer heads a control with a toolkit word such as "searchCtrl". And a damaged saved window size no longer stops Scan from starting.

The full list is in the changelog (**Help > What’s new**). Everything else below is the 1.0 tour, and all of it still holds.

## Earlier updates

**1.0.1, 10 December 2026:** a Google Gemini key works again for new accounts. Google stopped offering the model Scan asked for by default, so every AI command failed with a good key; now Scan uses the closest model your account offers whenever a provider retires one. Using a Freedom Scientific PEARL? It needs Freedom Scientific's free Document Camera Driver (FSCamDSBridge), 64-bit, before Scan can see it; the user guide says how. Everything below is unchanged from 1.0.0.

## The 1.0 tour

Paper, meet words. QUILL Scan 1.0 turns the page on your scanner into text you can read, correct and keep, with a screen reader, a braille display or your own eyes. Lay a page on the glass, press **F5**, press **Ctrl+E**, and you are reading. Scanning, recognition, editing and saving all happen on your own Windows x64 computer, and nothing goes online unless you ask it to and say yes.

This is the first release, and it is a big one. Here is the tour. The user guide walks through every task step by step, and the keyboard reference lists every key; both open from the Help menu.

### Read your first page in three keys

- **Get pages from**, at the top of the window: the flatbed scanner, the camera, your phone over Wi-Fi, or pictures and PDFs on your computer. **F5** gets the next page from the one chosen. With no scanner found, F5 uses the camera, and QUILL Scan listens for Windows to report a scanner connected or switched on, then switches back and says so; nothing checks over and over.
- **F5** scans and recognizes a page. No scanner chosen yet? F5 finds one first. Scanned from the feeder last time? F5 runs it again. Book mode on? F5 scans the next book page. **Shift+F5** scans one page the other way: the picture alone, unless you have turned reading off in **Scan > Read pages after scanning**.
- **Ctrl+E** takes you to the text, in an ordinary editor where your usual reading and editing keys just work.
- **Ctrl+S** saves the page's text. Every page keeps its original picture and original reading safely apart from your corrections, so you can never lose either.

Choose a USB or network flatbed that Windows knows about, make it your default, and Scan remembers it next time. With only one scanner, Scan picks it for you. The first time you open Scan, it also picks the best reading model already on your computer and says which.

Nine menus keep it tidy: **File, Edit, View, Scan, Page, Read, Batch, AI and Help**. Almost nothing greys out: outside the Edit menu and the AI rows, a command that cannot run yet says why and what to do, such as "There is no page yet. Press F5 to scan one."

### Correct and find like you would anywhere else

- The **Edit** menu has Undo, Redo, Cut, Copy, Paste, Delete and Select All on the keys your fingers already know.
- **Ctrl+F** finds a word across every page at once. **F3** and **Shift+F3** walk through the matches and say where each one is, for example "Page 3, match 2 of 7."
- **F7** and **Shift+F7** go straight to the lines the model was unsure of, **Ctrl+F7** spells a word letter by letter so you can tell "rn" from "m", and **F11** moves by heading.
- **F9** reports the status, **Shift+F12** repeats the last message, **F6** moves between the scanners, pages, text and status items, and **F1** explains whatever has the focus.
- Letters, bills and receipts start with a short summary (who from, the date, the amount due), and Save suggests a name from it. **Ctrl+Shift+Q** opens every page's text in QUILL.

### Take on the whole stack

- **Books:** press **F8** for each page, or turn on **Book mode** and use F5. Scan tells you when the page is stored and it is safe to turn.
- **Feeders:** capture a stack from a document feeder, one side or both.
- **Pictures you already have:** paste a picture or screenshot, drop files on the window, or add HEIC (iPhone photos), BMP, TIFF, WebP and PDFs from the **Batch** menu, and let Scan read them while you carry on reading.
- **A whole folder:** copy a folder in File Explorer and paste it, or drop it on the window, and its pictures and PDFs come in as one batch, in file-name order. Scan asks whether to include the folders inside it, and can remember your answer.
- **A camera:** **Capture from camera** (Ctrl+Shift+C) talks you into position and takes the picture by itself when the whole page is in view and still. **Face in View** does the same for a selfie. With headphones, the **guiding tone** lets you line up by ear: one smooth tone comes from the side the page or your face is on, rises and falls with up and down, and grows louder as you come closer, until a chime says hold still.
- **Your phone:** point **Scan > From your phone > Phone folder** at your synced camera roll, or use **Scan > From your phone > Receive over Wi-Fi** to send photos from the phone's browser; point the phone's camera at the QR code and there is nothing to type. No app and no account.
- **Scan notices things:** it turns sideways and upside-down pages, skips blank ones (with undo), says when a page repeats the one before it, and says when the paper is cut off or tilted, and which way to move it.
- **Tidy up:** move, insert, replace, rescan and remove pages, with undo for every step.
- **Upside down? Off-center?** Check a page, rotate the working copy and read it again without rescanning. Your corrections stay put.

### Pick the reader that suits the page

Open **Read > Reading models and settings** and choose who reads your pages: Windows OCR, the built-in RapidOCR PP-OCRv6 Small, Tesseract 5 with its huge range of languages, or an optional extra model. Optional models download only after a question that tells you exactly where they come from, how big they are and where they go, and every file is checked before it is used. They all read on your computer. When a page reads poorly, Scan may try a compatible second model; see the user guide for current limits.

Not sure which is best for a tricky page? **Read > Compare reading models on this page** lets two or more read it side by side, shows you where they disagree, and lets you take the reading you like, or one line at a time.

### Keep it, share it, never lose it

- Save the whole document as a `.qscan` session and reopen it any time, scanner or no scanner.
- Export a page's text or picture, the corrected text of every page, a searchable PDF, or one ZIP with every picture and every version of the text.
- **Safe copy to share** covers private details with solid black, strips hidden file details and can carry alternative text you have approved.
- **Alternative text for page image** lets you describe a picture at four lengths, kept with the page.
- **Describe this page** (Ctrl+D) says what a picture shows, in four styles. **Copy picture with description** (Ctrl+Shift+D) asks how to copy the page, such as the picture with its description as alt text for Word or Outlook, and **Save described picture** writes the description into the file. A **Batch report** lists every page as a web page or a CSV.
- If the power goes out mid-stack, the next launch offers to bring your unsaved pages back. For documents you would rather not keep a recovery copy of, switch recovery copies off.
- Tuck Scan into the Windows notification area when you want it out of the way, give it a **Scan key for any program**, and let it start quietly when you sign in. Results that finish while you are elsewhere wait and are said when you come back. **Help > Check this PC** reports what Scan found on your computer in one place.

### Barcodes and QR codes, read for you

A QR code on a bill, the tracking barcode on a parcel: the reading models skip them, because a barcode is not letters. QUILL Scan reads them as well, on your own computer, every time a page is read. You hear how many there are and what each holds, "1 QR code: a web address", and **Page information** (Alt+Enter) gives you the contents to read and copy. A USPS shipping label gives its tracking number and the ZIP code it is going to. Scan never opens an address or sends anything, and it never decodes the barcode on a sensitive card such as a driver's licence.

### Cards, front and back

Scan a driver's licence, a membership card or an insurance card on both sides and pair them as one sensitive card. Rotate and crop each side, check its framing with a local border diagram, cover private details with suggested masks and export the pair as a PDF, all on your computer.

New in 1.0: **Check redacted copy with AI** asks whether the picture came out well (upright, corners in frame, no glare, no blur) after hiding the private parts. Send the side with its solid black masks, or only the card's borders with everything inside painted out. You see the exact picture first and choose Send. The answer is about picture quality only, never about whether a card is genuine.

### Help from outside, only when you ask

Nothing in this group runs by itself. Each command shows what would be sent and who receives it, Cancel or Don't send is always the default, and Safe Mode turns them all off. Once you are sure, check **Don't ask again before sending to AI**; **Scan > Scanning options > Ask before sending to AI** starts asking again.

- **Scribe for Documents** converts a page or saved file to other formats with your Scribe account.
- The **AI** menu matches the rest of QuillVille: **Ask** (Ctrl+6) about the page's text, **Ask About This Page** (Ctrl+F5) about its picture, **Compare OCR Results with AI**, **Which AI Am I Using** (Ctrl+8), **Choose Your AI** (Ctrl+4) and **Accounts and Usage**.
- **Try online OCR** and **Suggest alt text** each send one reviewed page picture to your own billing-enabled API key.
- **AI > Check AI Description** (Alt+Shift+F3) sends one small sample picture that comes with Scan, nothing of yours, and checks that the answer names its shapes and colours, so you know whether your key and model can describe pictures at all.

### Make a picture, change it, check it, share it

**AI > Picture Maker** (Ctrl+Alt+Shift+J) makes a picture from your words, with your own OpenAI or Google Gemini key. Not quite right? Type a change and choose **Revise this copy**, as often as you like. Every version is checked by your picture AI, which describes what it sees and then says **Yes**, **Partly** or **No**: did it do what you asked? Start from words, from any picture on your computer, or from a page with **Revise this copy with AI**.

**Pictures for anyone looking with you.** A sighted friend or colleague sees the page you scanned beside its text, the camera's live view while you line up a page, and the picture the Picture Maker made. Your screen reader skips them all, because the words beside each already say what it shows.

When you have the one you want:

- **Add as a page**, or **Save As**.
- **Picture tag and alt text:** say why the picture is there first (Informative, Decorative, Functional, Image of text or Complex), and where it is used if you like. Then Short, Medium or Long alternative text from your picture AI, written for that purpose, **Try again** until you like it, a width that shrinks to fit phones, and **Copy tag** for your web page.
- **Decorative means decorative.** A border or a flourish gets `alt=""`, so screen readers skip it, rather than no alt at all, which reads out the file name. Nothing is sent to AI for it, and the words you had written wait in case you change your mind.
- **Descriptions that travel:** **Save As** writes what the AI saw into the file, and **Save with description** writes the alternative text you chose. iPhone Photos shows it and VoiceOver reads it wherever the picture goes, and Windows shows it under Details.
- **View in browser** shows the picture and its words to anyone who can see the screen.
- **Make a video with this picture:** add an MP3 greeting or a podcast episode and get a video ready for YouTube.

Each send is approved first, a check is one AI's opinion (check again with another AI when it matters), and the picture you started with is never changed. The same window is in QUILL Studio, QUILLPress and QUILL.

### Try it early: Perspective Connect jobs (beta)

Check **Scan > Scanning options > Show beta features** and **Scan > Perspective Connect jobs (beta)** appears. Sign in to Perspective Connect in your browser, and the pictures and PDFs people or their AI agents send to QUILL Scan arrive as jobs. Claim one and its pages are added and read on your computer; when they are right, **Send text to Perspective Connect (beta)** sends their text back and completes the job. Nothing is sent until you choose to send it, and only that job's pages are included. Beta means it works but may change: tell us how it goes.

### Good to know

- QUILL Scan 1.0 is for Windows x64. [ARM64 is on the way in a later version](https://github.com/Community-Access/quill/issues/3996).
- Flatbed scans are 300 DPI greyscale by default, the sweet spot for reading text. A scanner profile can choose 150 to 600 DPI, colour or black and white.
- Searchable PDF export uses Tesseract, so install it from **Read > Get Tesseract** first.
- With a duplex feeder, pages arrive in the order your scanner's driver sends them.
- The AI commands use your own API key from OpenAI, Google Gemini or Anthropic Claude, chosen in QUILL Scan's own **Choose Your AI**, which offers My own key and Auto and nothing else. Auto uses the key you saved. Making a picture needs OpenAI or Gemini, and changing one needs OpenAI.

## Thank you

Scanning is powered by PageScan, the MIT-licensed acquisition library from Pneuma Solutions. **Help > About QUILL Scan** links to its project, licence and third-party notices, and the installed copy carries the notices for every bundled component.

Happy scanning.
