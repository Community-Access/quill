# QUILL Scan release notes

## QUILL Scan 1.3.0: one place for the whole reading job

QUILL Scan 1.3.0 is being prepared now. It began with one practical question:
why should anyone need a scanner switched on to read a PDF that is already
saved on the computer? Answering it properly changed more than the File menu.
Files now open without waiting for a scanner, the jobs you repeat keep a
profile of their own, and what you read has somewhere to live afterwards.

Special thanks to **Stephen (Steve) Clower** and the Dotted Page project,
whose work gave us an important comparison for how QUILL Scan should behave
and feel. The new features are QUILL's own work; Kurzweil documents are read
with the BSD-licensed olefile library.

### Start here

- **Open documents with no scanner attached.** PDFs, pictures, text and
  Kurzweil documents open straight away.
- **Give each repeated job a profile.** Book, Mail Sorter, Timed Flatbed and
  six more come built in, and you can add your own.
- **Read across pages.** Sentences, bookmarks, the page picture and simple
  tables all stay close to where you are reading.
- **Review your mail.** Sender, dates and amounts are gathered for you to
  check, and nothing is ever sent or paid.
- **Keep everything in a library.** Search, tag and back up your saved
  sessions, then export to the format you need.
- **Ask AI for a second opinion.** Several new requests, each one asked about
  before anything is sent.

### Open documents with the scanner asleep

Add a PDF, a password-protected PDF, a picture, a multipage TIFF, a text or
Markdown file, a saved QUILL Scan session or a Kurzweil 1000 document, and
Scan opens it straight away, with no scanner attached and no wait for one to
be found. **Add files** (Batch menu, **Ctrl+Shift+O**) takes as many as you
like. When a PDF has a password, Scan uses it for that one import and does not
keep it.

### Give each repeated job a profile

Open **Scan > Manage scanner profiles...** to see the built-in profiles: Scan
and Read, Background Scanning, Automatic Multipage, Timed Flatbed, Book, Image
Only, Batch Scanning, Mail Sorter and Archive. Each remembers the whole job:
where the pages come from, the resolution and colour, one side or both, the
countdown, how a book spread is split, the reading language, whether to clean
up speckles, whether to read now or later, and the category the pages belong
in. You can add your own profiles beside them.

Running a profile does what it says. A timed profile starts its countdown. A
feeder profile can scan both sides on a feeder that only reads one: Scan tells
you when to turn the stack over, and if the second pass does not match the
first, it says so rather than inventing an order.

### Read across pages, and compare the reading

**Next sentence** and **Jump to previous sentence** in the **Read** menu now
carry on across the end of a page. **Add bookmark at cursor** remembers the words around the
cursor as well as the page, so Next bookmark brings you back to the exact
place. **Locate text on page picture** shows where the words you are reading
sit on the page, and **Find text in picture by region** works the other way
round.

**Read > Review table...** opens a simple table cell by cell. You can mark
header cells, correct a cell, and merge or split cells, and the part of the
page each cell came from stays available. Exports that understand tables keep
the structure you reviewed.

To see which reading model handles a page best, **Read > Compare reading
models on this page...** reads it with each model ready on your computer, such
as Windows OCR, RapidOCR and Tesseract, and lets you take the best line or the
whole of one result. Nothing changes until you choose. The
original page picture and your edited copy are always kept apart, and if Scan
closes in the middle of a job, **File > Recover interrupted session...** brings
the work back.

### Review your mail

**Page > Review mail fields...** reads a letter as mail. It gathers the kind
of letter, the sender, who signed it, the recipient, the date, the due date,
the amount, the minimum payment and a category, each shown beside the words on
the page that suggested it, so you can check them and correct them. All of
this happens on your computer. Scan never sends, pays or files anything.

### Keep everything in a library

**File > Save to session library** puts the current session on a searchable
shelf on your computer, and **File > Search session library...** finds it again
by its page text, notes, details, tags, bookmarks or mail fields. The library
keeps favourites, can back up the sessions you select, moves sessions to a
trash you can restore from, and makes a backup of the whole library that it
checks and can restore in one go.

When you want the words somewhere else, **File > Save all text...** writes
plain text, Markdown, HTML, Word, EPUB or braille-ready BRF. **File > Export as
PDF...** makes a PDF, and the **File > Export** submenu saves selected page
pictures as PNG or JPEG, or every page together with its text.

### Bring in pages from watched folders

**Batch > Watch folders (preview)...** picks up new files as they arrive, and
remembers them between sessions if you turn that on. You choose whether each
arrival is saved as its own document or added to the session you are working
on. An item added to your session is only marked as handled once the session
is saved, so nothing slips away if Scan closes first. Watching can be paused
and resumed at any time.

### Ask AI for a second opinion

The **AI** menu has new requests, and none of them replaces your own
judgement. **Compare OCR Results with AI** points out the words the reading
models disagreed on, with the page, the model and the line for each.
**Suggest Table Structure with AI** proposes headers and cells for a table you
are reviewing. **Explain Handwriting, Chart or Diagram** describes a page
picture you approve. **Verify Mail Fields with AI** checks mail fields against
the page text. **Ask Across Saved Sessions** answers a question from only the
sessions you choose.

Before anything leaves your computer, Scan names what it would send and asks
first, with Send and Don't send, unless you have told it to stop asking.
Sensitive card sides are never sent. An answer is shown to you; it never
changes your corrected words, your tables, your mail fields or your library on
its own.

Read the [QUILL Scan user guide](userguide.html) for each task step by step,
or open [What's new in QUILL Scan](CHANGELOG.html), also on **Help > What's
new**, for the detailed history of changes.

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
