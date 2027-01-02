# QUILL Scan changelog

## 1.4.0

### Added

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Check exactly the pages and photos you want.** **Batch > Read selected
  pages**, **File > Save all text**, **File > Export > Export selected page
  images** and **Scan > From your phone > Connected phone photos** use a list of
  check boxes. Space checks a row. **Check all** (Alt+K), **Clear checks** (Alt+H)
  and **Invert checks** (Alt+V) change the whole list, and **Checked items
  summary** names what is checked. Nothing starts until you go ahead. Exports keep
  the pages in document order.
- **Business Cards to Contacts (Experimental)**, off until you turn it on in
  **Scan > Experimental Features**. **Ctrl+Alt+B** reads up to ten cards from the
  flatbed or a page, on this computer, and suggests a contact for each. Review
  each one, see what Scan read (Alt+R), turn or rescan the card, undo, add its
  back, then verify or skip it. **Ctrl+S** saves vCard 3.0 or 4.0 files, on a USB
  stick too, and never replaces a file. Nothing is sent to an AI or added to your
  address book.

### Changed

- **Closing a window no longer says "Exited".** Your screen reader alone says
  where you are.
- **The installer asks first.** It shows the license, and lets you choose the
  documentation and a desktop icon.
- **Read selected pages reads finished pages again.** The new reading waits in
  **Read > Use the second reading**. The first reading and your corrections stay
  until you accept it. **Read all waiting pages** and background reading still
  leave finished pages alone.
- **Save all text says what the file holds**: your corrected text and the tables
  you reviewed. It used to say that tables were left out. Plain text (.txt) has
  the page text only.
- **Connected phone photos keeps your checks when you list the photos again**, for
  exactly the same photos. New photos arrive unchecked.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0)**, up from 4.3.2. This is the
  toolkit that draws the windows, menus and lists. Your menus and keys are where
  they were, and your settings carry over.

### Fixed

- **Closing QUILL Scan while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.

## 1.3.4

This version was not released on its own. If you have 1.3.3, these changes come
with 1.4.0.

- **Install and restart now says what it is doing.** QUILL Scan closes and a small
  window titled "Updating QUILL Scan" follows the update in words and with a
  progress bar: waiting for QUILL Scan to close, preparing, closing programs,
  installing the shared runtime or QUILL Scan with its percentage, finishing.
  Each new step is spoken at most every thirty seconds. Cancel stops the
  update before anything is changed and is offered only while that is safe;
  when it goes, one sentence says why. Close, or Escape, closes only the
  window and never stops the update. When it is done, Scan opens again and
  says "Updated to" and the version; a failed update goes back to the version you
  had, as before, and says so. The installer runs quietly unless
  QuillVille's Options, Show Each Installer's Full Setup Window, is on. The
  version you already have starts this window, so you first meet it when you
  update from 1.4.0.
- **The installer reports its progress, and a quiet first install from
  QuillVille gives you a desktop icon and leaves out the documentation.**

## 1.3.3

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- **Your scanner profiles and book presets come along.** Back Up Family Settings now also carries QUILL Scan's scanner profiles, book presets and the Scan key you chose, and every other app's settings and content too. When the backup is saved, the app names each account you will sign in to again on the new computer, and anything large it left out, with its folder and size, so you can copy it by hand; the zip file keeps the same list in What is in this backup.txt. After the restore, the message names each account to sign in to again, by service and name, such as Mastodon or WordPress. Passwords and keys still never travel. A backup made before this change still restores.

- **Scan's own settings follow the Data Folder.** While the family keeps its data in a folder you chose, such as one OneDrive keeps in step, QUILL Scan's own settings live in a QUILL Scan folder inside it and move with it. The scanner, camera and paired phone, and Scan's logs, stay on each computer.

- **Moving to a new computer.** **File > Back up family settings...** (Ctrl+Shift+F10) saves the settings of every QUILL app on this computer in one zip file: Scan's options, reading, description, folder, page-label and tray settings, and the other apps' settings too. On the new computer, **File > Restore family settings...** (Ctrl+Shift+F11) says which apps' settings the backup changes, asks you to close any other QUILL app that is open, and writes nothing until you choose Yes; then close QUILL Scan, and the settings are put back when it next starts. It is the same file QuillVille's Tools menu makes, and QuillVille is not needed. Your scanned documents, caches and logs stay behind, and so do saved keys, scanner choices and the phone pairing, which belong to one computer. The guide: https://www.quillforall.org/moving-to-a-new-computer.html

- **Data folder.** **Scan > Scanning options > Data folder...** opens the family's Data Folder window, to keep the folder QUILL Scan shares with the other QUILL apps (sounds and AI choices) somewhere else, such as a folder your cloud service keeps in step between computers. The move happens the next time QUILL Scan starts.

## 1.3.2

- **A PDF whose cut-down name ends in a space opens.** Scan names each PDF's working folder after the first 20 characters of its file name. When those ended in a space, as in "The Weekly Avocet - #733.pdf", Windows made the folder without the space, the first page could not be written there ("No such file or directory"), and the PDF could not be opened. The folder name now drops trailing spaces and dots, so the PDF opens. Kurzweil 1000 files and text files had the same problem and are fixed too.

## 1.3.1

- **F5 with no scanner says how to open files.** With no scanner chosen, F5 said only "That is not available right now." It now does what F5 is meant to: it gets a page from whichever **Get pages from** choice you made, so with **Pictures or PDFs on this computer** chosen it opens the file chooser, and with the flatbed it looks for a scanner. When none is found, and wherever Scan says no scanner was found, it adds: "PDFs, pictures and documents open without a scanner: choose Batch, Add files (Ctrl+Shift+O)."

## 1.3.0

- **Email support copies first.** Help > Email support puts the address and the subject on the clipboard before it asks your mail program, and says both in one sentence. If no mail program opens, paste them into any email.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Scan never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Scan is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Scan. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Scan cannot reach it, Notifications says so once, and QUILL Scan still never starts a second voice over your screen reader.

- **Rebuilt menus give their window IDs back.** Earlier builds could run out of window IDs during a long session and show "Out of window IDs".
- **Acknowledgment of the Dotted Page work.** QUILL Scan gives special
  attribution to Stephen (Steve) Clower and the Dotted Page project for the
  behavioral comparison and design inspiration that informed this release.
  New parity implementations are independent. QUILL's Kurzweil reader uses
  the BSD-licensed `olefile` parser rather than Dotted Page implementation code.

- **An Image menu.** Everything that changes a page's picture now has its own
  top-level menu, **Image** (Alt+M), after Page, and every row has a key:
  Crop (Ctrl+Shift+X: to content, from estimated margins, or by percentages,
  in one place), Straighten (Ctrl+Shift+T, in one step), Rotate left, right
  and 180 degrees (Ctrl+Shift+L, R and U), the new Flip horizontal and Flip
  vertical (Ctrl+Shift+H and J), Clean up image (Ctrl+Shift+I, the Correct
  page image window renamed, now with a Brightness setting and a Dark photo
  preset), Split book spread (Ctrl+Shift+K), Replace image from file
  (Ctrl+Shift+F), the new Undo image change (Alt+Shift+Z) and the new Revert
  to original image (Ctrl+Shift+F12), which asks first. Page > Arrange keeps
  page order only, and Page > Rotate is gone: the picture tools are no longer
  in their old places.

- **Spelling, the family's.** Edit > Spelling checks the page text with the
  spell checker, dictionaries and personal dictionary QUILL and QUILL Lite
  use, on their keys: F7 Spelling, Ctrl+F7 or Alt+F7 next misspelling,
  Ctrl+Shift+F7 previous, Alt+Shift+F7 spelling for this word, Alt+Shift+L
  the misspelling list and Ctrl+Alt+F9 add a word. Check spelling as I type
  (Ctrl+Alt+F7) is off at first. The text box's context menu offers
  suggestions for a misspelled word. To make room, Next and Previous line to
  check moved from F7 and Shift+F7 to Ctrl+Alt+. and Ctrl+Alt+, (Next and
  Previous Problem in QUILL), and Spell the word at the cursor from Ctrl+F7
  to Ctrl+Alt+;.

- **The F8 keys mean what they mean in QUILL.** In QUILL and QUILL Lite the
  F8 keys select and copy text, so Scan no longer spends them on its own
  commands. Ctrl+F8 is Copy page text, QUILL's Copy All. **Scan next book
  page moved from F8 to Ctrl+Shift+F5**, beside F5 Scan and Shift+F5; Book
  mode still makes plain F5 scan the next book page. F8,
  Ctrl+Shift+F8 and Alt+F8 now do nothing in Scan rather than something
  different from QUILL. Next and Previous bookmark get QUILL's bookmark
  keys, F2 and Shift+F2.

- **A portable copy is offered only a portable update.** Help > Check for
  updates (Ctrl+Alt+U) now gives a portable copy the newest portable ZIP it
  can use; before, it could offer the installer. When a newer version has
  only the installer, it says so: the
  installer would set up a separate installed copy, so nothing was changed.
  An installed copy still gets the installer.

- **Named scanner profiles.** Scan can create, edit, copy, rename, delete,
  restore and run named profiles. Profiles keep the scanner and source,
  resolution, colour, native or manual duplex, timeout, timed countdown, book
  split and side order, language/model, denoise, deferred OCR, reading,
  skip-blank and category choices. A recognition task chooses whether a page
  read as it is scanned says a summary first and whether two columns are put
  in reading order (receipts and statements keep each line in order); Detect
  and review tables says when a page looks like a table; and Flag and omit
  blank pages removes, with undo, a page that looked blank and read empty. A
  profile's searchable PDF is offered after a flatbed scan too, so the Archive
  profile now offers one. The original image format choice was removed:
  sessions keep page pictures as PNG. Manual duplex interleaves
  the front pass with the reversed back pass only after the counts match.

- **A practical session library.** Choose a library folder, save the current
  session into it, list or search documents recursively, rebuild the local
  search index and open a result at its saved place. Search covers corrected
  text, notes, metadata, mail fields, tags and bookmarks. Sessions can be
  backed up, moved to reversible trash, restored or permanently removed after
  confirmation. Whole-library backups are verified before publication and
  restore without overwriting existing files; replacing an existing backup
  after the Save dialog's question works, in one step, and a failure keeps the
  old one. Search and List all use the index when it agrees with every file,
  and read the session files otherwise, with the same results and limits.

- **Durable background reading.** With **Read waiting pages in the background**
  on, the pages waiting to be read are kept in a local queue. A page being read
  when Scan closed is queued again on the next start, a page is never queued
  twice, and a page that fails is tried at most three times. The queue uses
  Scan's own OCR and never changes a user-edited result without a separate
  review. Batch > Failed recognition jobs lists each page the queue gave up
  on, when and why, with Retry and Remove.

- **Fuller text and image export.** File > Save all text exports the corrected
  text of the pages you select as TXT, Markdown, HTML, Word (DOCX), EPUB or
  braille-ready BRF (translated with Liblouis). Page order and empty positions
  are kept, and Markdown and HTML label each page's number. Scan does not guess
  headings; table cells, header rows and merged cells you reviewed with Read >
  Review table are kept where the format supports them, and BRF gives each
  reviewed table as a linear table, one row a line. File > Export > Export
  selected page images saves working images as PNG or JPEG. Scan asks before
  replacing a file.

- **More local input choices.** Batch > Add files accepts text/Markdown and
  QUILL Scan sessions in addition to pictures, PDFs and Kurzweil files.
  Multipage TIFFs become ordered pages, 16-bit pictures are normalized safely,
  and protected PDFs can be opened with a one-time password that is never
  stored. Add files, paste, drop and folder import do not wait for a scanner.

- **Reader and table workflows.** Page metadata can hold title, author,
  description, language, category, tags, notes, favorites and position-aware
  bookmarks. Next/previous sentence and bookmark commands move across pages.
  Picture regions can locate matching OCR lines. Read > Review table provides
  cell navigation, editable values, row/column merges, splitting and header
  confirmation, with saved source-location and stale-review state.

- **Mail review with source navigation.** Review mail fields extracts kind,
  sender, signer, recipient, document date, due date, amount, minimum payment
  and category locally. Each field carries OCR source text and confidence;
  Show source in page text selects the matched passage of the field you were
  in, keeping the review open with your changes. Nothing is submitted or sorted
  automatically.

- **Optional AI review, with the source attached.** Compare OCR results can
  now explain disagreements, sending your corrected text and each model's
  lines, labelled by page, model and line, with each line's confidence where
  the model gave one; the question before it lists exactly that. AI can also
  propose table structure, explain handwriting, a chart or a diagram from an
  approved page picture, verify mail fields against their exact source phrases,
  or answer from saved sessions the person explicitly selects. Every request
  names what is sent and requires a separate Send choice. Sensitive card sides
  stay local; AI never silently changes OCR, tables, mail fields or sessions.

- **Book, margin and duplex support.** Image > Split book spread
  (Ctrl+Shift+K) splits a spread at the middle, in the page order you choose.
  A Book scanner profile can also split at a detected gutter and keep only the
  left or right side. Undo retains the original. Image > Crop (Ctrl+Shift+X)
  can crop from estimated margins, which you can undo. A named manual-duplex
  feeder profile checks that the front and back passes have the same number of
  pages before it puts them in order.

- **Safer automatic second readings.** Scan no longer assumes that Windows
  OCR, multilingual RapidOCR or a non-English Tesseract configuration is
  reading English. Automatic fallback is limited to established
  English-compatible routes; otherwise Scan explains that models can be
  compared manually. This intentionally reduces automatic retries, without
  changing the selected model or the setting. See the user guide for details.

- **Watched folders.** Batch > Watch folders can stage supported files
  from multiple local or synced folders, preserve the originals and show queue
  status. Choose existing or new files, subfolders and manual delivery to the
  current session or a separate `.qscan`. Optionally save separate documents
  automatically to a chosen folder while watching is active. Failed automatic
  saves wait for an explicit retry; a manual request pauses automatic delivery
  for that item until retried. Saving is required before queue
  acknowledgement; pages are not automatically read. A reopened session can
  confirm a complete prior import without duplicating its pages if a crash
  occurred before queue confirmation. Incomplete or older imports require
  review. Pause persists across launches, and removing a folder retains sources
  and staged items. An explicit, confirmed action removes a completed item's
  private staged copy without removing its source, saved document or queue
  record. For separate documents, a private receipt lets a retry in the same
  folder confirm an unchanged prior save after an interrupted acknowledgement;
  missing or mismatched receipts and changed files require review. This is not
  a Windows service or direct phone-device access.
  Automatic current-session staging can be explicitly enabled; it adds pages
  without reading them and still requires a durable session save before queue
  acknowledgement. See the user guide for retry, storage and recovery limits.

- **Separate documents from a folder.** Batch > Save folder as separate
  documents saves one `.qscan` per supported file without overwriting existing
  outputs or modifying the sources. Multi-page inputs stay together; embedded
  text is retained when available. Choose subfolders and an output location,
  stop between files, and review saved, skipped and failed inputs.

- **Connected phone photos.** Choose a local copy folder, explicitly
  allow Windows device access, select a device and check the photos to import.
  Originals remain on the device and local copies are retained. Optional
  short-lived monitoring only offers new photos; it never imports automatically.
  This has been tested with simulated devices, not yet with real phones.

- **Safer legacy phone-folder imports.** Scan waits for two stable observations,
  processes one picture at a time and records it only after import succeeds.
  It reports folder and settings failures, detects changed files under the same
  name, and blocks automatic retries of failed names to avoid duplicate partial
  pages. This is not a durable session-save acknowledgement; check and save your
  work, keep originals and follow the guide when recovering from a failure.


- **Optional working-image correction.** **Image > Clean up image** (Ctrl+Shift+I) offers grayscale, inversion, contrast, median noise removal, slight deskew, content crop and global, local or manual black-and-white thresholding. Press Escape to request a cooperative stop while processing; an individual image operation may need to finish first. A stopped correction preserves the prior image, text and undo history. The original is retained; earlier text is kept and marked for review, and old OCR positions are cleared rather than incorrectly mapped. Undo can restore the preceding working image and recognition, including one snapshot after reopening a session. Automatic corrections are estimates, and corrected sessions need the updated session reader. See the user guide for limits and operation.
- **Correction presets.** Optional light cleanup, uneven-lighting and
  straightening presets reset the correction controls to a starting point;
  they do not apply changes until confirmed and can be adjusted individually.
  Scan announces selected correction operations as they begin.
- **Safer image coordinates.** New coordinate provenance records image identity,
  including when a changed file has the same dimensions. Reading or correction
  detects a change during processing and refuses that result; older coordinates
  without identity information are unavailable.
- **Coordinate provenance groundwork.** Supported orientation, rotation,
  correction crop and deskew transforms and OCR geometry can be retained in
  version-3 sessions; clipped or unsupported positions fail closed.
- **Locate text on page picture.** From an unchanged recognized line, choose
  **Read > Locate text on page picture** for an approximate spoken position in
  the original stored image. Ambiguous text, edits and unverifiable image
  identity are reported as unavailable. This does not highlight the picture
  or use visual-only feedback. **Read > Find text in picture by region** goes
  the other way while the page's positions are still valid.

- **Timed flatbed sequences.** Choose **Scan > Timed flatbed sequence** to capture successive pages with a 2–300 second delay, a spoken countdown and Escape to stop. Each capture waits for the previous save and optional reading to finish. Captured pages are kept; errors, a skipped blank, any other command, a scanning option change, an open dialog, a scanner change or the page limit stop the sequence. See the user guide for details and scanner-testing limits.

- **More optional local reading models.** Read > Reading models and settings now offers the same PP-OCRv5 mobile detector and recognizers used by Dotted Page: English, Latin, Cyrillic, Greek, Arabic script and Devanagari. Each is a separate download of about 12 MB. The larger Dotted Page detector and recognizer are also offered as PP-OCRv5 Enhanced English, about 165 MB. Downloads require confirmation and are checksum-verified; reading runs offline through Scan's own RapidOCR processing, so results can differ from Dotted Page. Scan applies right-to-left text handling and orders positioned line fragments for the Arabic-script model. The user guide lists the languages and explains setup, comparison, removal and limitations.
- **Your reading choice stays yours.** These additions do not change the default model or automatically select a new one. Automatic second reading is restricted to compatible English routes; use Compare reading models to choose alternatives yourself. Check all readings: small print and non-English text may be misread.

- **Start a new session without closing Scan (File > New session, Ctrl+N).** When one document is done, Ctrl+N clears the pages and their text so you can scan the next. If there is unsaved work, Scan first asks whether to save it: Save, Don't Save, or Cancel, which is the default and changes nothing. After Don't Save, File > Recover interrupted session can still bring the pages back until you close Scan. Pictures you added from your own folders are never touched, and your scanner and settings stay as they are.

- **Find a Setting or Command is on Ctrl+Shift+P.** Help > Find a Setting or Command now opens on Ctrl+Shift+P, the key that opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S, which is now free for the Scan key for any program.

- **Open Kurzweil 1000 documents.** Batch > Add files (Ctrl+Shift+O), a drop,
  a paste and a folder take Kurzweil 1000 documents (`.kes`) as well as
  pictures and PDFs. Pages keep Kurzweil's order, image and recognized text;
  Read this page again can still use a QUILL reading model. A typed page has
  a blank image and a note. QUILL reads the Kurzweil format with its own code,
  using the BSD-licensed `olefile` parser for the container.
- **Export as PDF, including images only (File > Export as PDF).** A listener asked whether Scan exports to PDF. It did, but only a searchable PDF, which needs Tesseract. File > Export as PDF (Alt+F, then P) now asks which kind, and remembers your choice: a **Searchable PDF** (the page pictures with hidden text, as before) or an **Images-only PDF**: just the page pictures, one per page, exactly as scanned, with no text, for sending a signed form or a photo as it is.

  Each page is the size of its paper (a letter scanned at 300 dots per inch is a letter page; a phone photo is fitted to a letter page), greyscale stays greyscale and colour stays colour, text and forms are stored without loss, and a JPEG goes in without being compressed again.

  Scan says once when it is done, for example "Saved 12 pages as an images-only PDF, report.pdf." The PDF is titled with its file name, and your own picture files are only read. Without Tesseract the window opens on Images-only PDF and says why Searchable PDF cannot be made.

  Page > Card sides > Export pair as PDF asks the same question. This replaces File > Save as searchable PDF, and the question before it, whose warning (your corrections are not in a searchable PDF) is now in the window.
- **"My scanner is listed twice" is answered in the list.** Reported by a listener on Scan 1.2.0: one Epson Perfection V600 was listed as "EPSON Perfection V600" and "EPSON Perfection V600#3". It is one scanner reached two ways, through Windows scanning (WIA) and through Epson's TWAIN driver, and the "#3" is a number Windows adds when it has set the same scanner up more than once. Scan labelled the two only when their names matched exactly, and the "#3" stopped that.

  Now, whenever the list has anything to tell apart, each row says how it reaches the scanner, the one to use says so, and Windows' number is left off a lone scanner's name: "EPSON Perfection V600 (Windows scanning, WIA, recommended)" and "EPSON Perfection V600 (TWAIN driver)". A row listed twice over is listed once; two scanners of the same model are still both listed.

  F1 on Flatbed scanner explains which to choose, Scanner details names the interface, and the user guide has a new section, "My scanner is listed twice".
- **A PEARL shows up once, the way that works.** With Freedom Scientific's Document Camera Driver installed, the camera list showed both "PEARL Proxy", which gives pictures, and Freedom Scientific's own "PEARL" device, which only OpenBook and JAWS may open, so choosing it gave no picture. Scan now leaves the private device out when PEARL Proxy is listed. Without the driver, the PEARL row says what to install: "PEARL (install Freedom Scientific's Document Camera Driver, 64-bit, to use it)".
- **Scan > Scanners > Also list TWAIN drivers.** On by default, as before. Turn it off to use Windows scanning only: the TWAIN rows leave the list at once and Scan never starts a TWAIN driver, or its helper, until you turn it back on and press F4.
- **F1 answers for every control in every window.** All 156 controls in
  QUILL Scan's windows now have their own help. F1 reads the help for the
  control you are on first, then what the window is for. Before, most
  windows gave only a general paragraph.
- **Watch folders: each button has its own access key.** In the watch-folders
  window, Retry failed staging is now Alt+S and Refresh is Alt+E, so Alt+R
  reaches Resume watching again. Before, three buttons shared Alt+R and
  pressing it only moved between them.
- **Updating from 1.2.0 with Install and restart now finishes cleanly.**
  After Install and restart now, the update waits for the new version to say
  it has started, and goes back if it never does. QUILL Scan 1.1.1 and 1.2.0
  never said so, and used QUILL's own update records. So the update waited
  two minutes for nothing, and on a computer where QUILL had updated itself
  recently, it could then close Scan and reinstall QUILL's previous version.
  QUILL Scan 1.3.0 says it has started as soon as it opens, so the wait ends
  at once and nothing of QUILL's is touched. Its own later updates keep
  Scan's records apart from QUILL's.
- **Help > Release Channel, and QUILL Scan in QuillVille.** QUILL Scan is now on the
  QUILL family's signed update list. Help > Check for updates (Ctrl+Alt+U)
  reads that list, and checks each download against it before it is installed.
  Help > Release Channel... (Alt+H, then R), the same window as in every QUILL
  app, says which releases you are offered and lets you change that.
  QuillVille now lists QUILL Scan, installs it and keeps it up to date.
- **Tested with simulated devices.** Scanner profiles, manual duplex, timed
  flatbed sequences and connected phone photos were tested with simulated
  scanners and devices, not yet with physical scanners or phones. Please tell us
  how they work with yours, with Help > Report an issue.

## 1.2.0

- **Use your ChatGPT plan for image questions and alternative text.** In AI, sign in to your ChatGPT subscription and choose a model that accepts images. Ask About This Page and Suggest alt text review the selected page image and the request with you before sending. This counts toward your plan allowance and needs no API key. If you prefer a provider key, that option remains available. Local reading and sensitive-card safeguards are unchanged.
- **Describe this page (Ctrl+D) works on your ChatGPT plan too.** With only a ChatGPT plan signed in, Describe said it needed your own AI key and never opened; it now opens and describes on the plan, after the same review of the page image and request.
- **More secure sites connect.** A site address with capital letters in its name now connects, and a site whose first address drops the connection is tried at its next address, the way a web browser does.

## 1.1.1

Updates from inside Scan, a way to reach support from the Help menu, and a scanner that was hidden comes back.

- **A USB scanner is no longer hidden behind a network printer (issue #4423).** On a computer with a USB scanner and a network printer that Windows installs twice (through WSD and through its eSCL driver), the scanning library Scan uses could mistake the USB scanner for the printer's second entry and leave it out of the Flatbed scanner list, while listing the printer twice. Reported with an Epson Perfection V39 beside a Brother DCP-L2550DW. Scan now checks the library's list against the scanners Windows itself reports: a scanner that was left out comes back, and the printer's second entry is listed once. Thank you to its reporter, whose evidence found the cause.
- **Help > Check for updates (Ctrl+Alt+U).** Scan can now tell you when a newer version is out. It shows what changed, downloads it when you say so, checks it against its published SHA-256, and offers to install it and restart. An installed copy gets the installer and a portable copy the portable ZIP.
- **Help > Report an issue (Ctrl+Alt+F2) and Help > Email support.** Report an issue opens the QUILL support form and writes the whole report, with your versions, into your own mail program; Email support opens a blank message. Both go to support@community-access.org, and nothing is sent until you press Send.
- **A scanner that is off or asleep says so.** Scan now uses PageScan 0.1.1, which reports a scanner that is off, asleep or unplugged as not found, and Scan says "Scanner not found. Turn it on, then refresh scanners." instead of a general scanner error.

## 1.1.0

A page called blank now says who judged it and why, files come in on one key, the status window copies text, fewer pages are lost to blank-page skipping, and a safer searchable PDF.

- **Diagnose blank page (Read menu, Ctrl+Shift+B).** When Scan says a page looks blank, it now says which check judged it (Scan's own blank check, before your reading model ran) and points here.

  The report gives the facts: the picture's size, colour mode and resolution; each colour channel's darkest, brightest and average value; how much of it is darker than the blank limit (251 of 255) and how much is dark enough to be ink; where the page came from (the scanner, flatbed or feeder, and the 300 dots per inch greyscale picture Scan asked for, or the file's name); the reading model chosen and that it never ran; and your Scan and Windows versions.

  Then what to try, from those facts: for a completely white picture from a scanner, test the scanner's Windows driver in Windows Scan or Windows Fax and Scan, close the maker's scanning program, check the cable and driver, and meanwhile scan with the maker's software and use Add files.

  Buttons: Copy, Save report, Read it anyway (brings a skipped page back and reads it with the blank check ignored), Turn off Skip blank pages (so every page is read), and Save diagnostic files, which writes the report and its measurements to a folder you choose, with the page picture only if you check the box for it. Nothing is sent anywhere.
- **TWAIN scanners.** F4 asks the installed 64-bit TWAIN Data Source Manager
  for its sources in the background and lists them after the WIA scanners.
  WIA continues to work as before. A TWAIN source is never chosen for you;
  choose it with Alt+C and the arrows or make it your default. One TWAIN scan
  is a greyscale page at 300 DPI from the glass, without a driver window. Scan
  bundles no scanner driver or TWAIN manager, so each source depends on its own
  installation. Diagnose blank page can suggest trying a TWAIN entry when a
  WIA picture came through white.
- **Add files (Batch menu, Ctrl+Shift+O).** The file picker for pictures and PDFs, choosing several at once, now has a key and a shorter name (it was Add pictures or PDFs from this computer). Files chosen there go the same way as a pasted or dropped file.
- **The status window (F9) names the reading model and copies text.** It was a message box; it is now a window with the status, the reading model chosen, and which model read the selected page, or that none did because the page was judged blank first. Its **Copy Text** button puts the selected page's recognized text on the clipboard. Page information keeps the same blank-page note.
- **Faint and sparse pages are read, not skipped as blank.** Scan used to decide a page was blank from a small grey copy of it, which could lose a page number, a single faint line, a narrow stroke or a yellow highlight, and skip a page that had something on it. It now checks the whole original, every colour and the margins included, and skips only a sheet that is white throughout. When in doubt it keeps the page and reads it. A shadow or dust can now keep an empty sheet too, so check the page count after a feeder scan; Page > Arrange > Undo last arrangement still brings back a skipped page, and Scan > Scanning options > Skip blank pages turns skipping off.
- **Skip blank pages off now means every page is read.** With the option off, a page that looked blank used to be kept but still not read ("Page 1 looks blank, so it was not read."). Now it is read by your reading model like any other page. Its page information notes that it looked blank to Scan's check and was read anyway, and if the reading finds no text, Scan says so and why, and Diagnose blank page can explain it.
- **Save as searchable PDF never replaces a file it was not told to.** If a file of the same name appears in the folder while Scan is still reading the pages, Scan now says "PDF not saved" and why, instead of writing over it. Replacing a file you chose in the Save dialog, and agreed to replace, works as before.
- **Granite Docling installs in one step (Windows x64).** In Read > Reading models and settings, select Granite Docling 258M and choose Install Granite Docling (Alt+S).
  - Before asking, Scan checks for 12 GB free and suggests RapidOCR if there isn't room. It warns, without refusing, when the computer has less than 8 GB of memory.
  - Setup installs a private Python, Docling and CPU-only PyTorch from a fixed list, with every package checked against its SHA-256, and downloads the model files, each checked against a pinned SHA-256. Nothing for a graphics card is downloaded.
  - It tests a PyTorch calculation on the processor before fetching the model, and it proves recognition offline on a generated image.
  - A Docling you installed yourself still comes first: Scan uses the program named in Scan's own Docling setting, then QUILL_DOCLING_PATH, then the private install, then PATH. Setup never clears that setting.
  - Remove Model removes only the private install. Model setup is off in Safe Mode.
- **Granite Docling text is cleaner.** An image inside a page comes back as a short marker, its description in square brackets or "[Image]", instead of thousands of characters of encoded picture data. A page whose full Windows path Docling used to misread as a web address is now read.
- **The status bar keeps its arrow keys.** After F6 reaches the status items, Right Arrow on the last item and Left Arrow on the first no longer walk out of the bar; the numeric keypad's arrows, Home and End work there too.
- **F1 help names controls properly.** A control with no name of its own was sometimes headed with a toolkit word such as "searchCtrl" or "gauge" in the F1 window; it now gets a plain heading.
- **A damaged saved window size no longer stops Scan from starting.** A width or height saved as an impossible number is ignored, and the window opens at its normal size.

## 1.0.1

A fix for your own AI key, and a note for PEARL owners.

- **A Google Gemini key works again for new accounts.** Google stopped offering Gemini 2.5 Flash, the model Scan asked for by default, to new keys, so a good key was answered with "404 ... no longer available" and every AI command failed (issue #4156). The default is now Gemini 3.5 Flash, and when a provider retires a model, Scan asks your account which models it offers and uses the closest one, the same kind as before. That choice is remembered for every QuillVille app on this computer, so it happens once.
- **Freedom Scientific PEARL cameras.** The user guide now says how to use one with Scan: a PEARL needs Freedom Scientific's free Document Camera Driver (FSCamDSBridge), 64-bit, before any program other than Freedom Scientific's own can see it ("A Freedom Scientific PEARL camera", under "Capture a page with a camera").

## 1.0.0

The first release of QUILL Scan, for Windows x64: paper in, words out, on your own computer.

### Scan and read

- **Get pages from: scanner, camera, phone or files.** A group at the top of the window that never changes shape; F5 gets the next page from the one chosen. With no scanner, the flatbed choice says "none found, Scan is watching" and F5 uses the camera; Scan does not check over and over: Windows tells it the moment a scanner is connected, switched on or removed, and only then does it look, once; a change while you are elsewhere is looked at when you come back. When a scanner appears it switches back and says so; when one goes, F5 moves to the camera. **Scan > Scanners > Windows Printers and scanners** shows whether Windows can see it.
- **AI in Scan is your own key, or Auto.** Choose Your AI offers only those two, and Use My Own AI Key only OpenAI, Google Gemini and Anthropic Claude, the keys that read pictures. Auto finds the saved key for every AI command (it once said no picture AI was set up). Every question before sending has **Send**, **Don't send** and **Don't ask again before sending to AI**, with **Ask before sending to AI** in Scanning options to start asking again.
- **Nine menus instead of one long Scan menu.** File, Edit, View, Scan, Page, Read, Batch, AI and Help. Scan gets paper into the computer (with a Scanners submenu); Page acts on the page in front of you (Rotate, Arrange and Card sides submenus); Read turns the picture into text and holds the reading models and settings; Batch works on many pages at once. Saving lives in File, with the rarer exports in File > Export. Every row has its own underlined letter.
- **Receive over Wi-Fi** (Scan > From your phone, with Phone folder beside it): open an address on your phone, or point the phone's camera at the QR code beside it, then take a photo or choose files, and Send. No app or account; listens only while the window is open, guarded by a code that changes each time.
- **Read waiting pages in the background** and **say a page's summary and description when you pause on it**, two switches in Scan > Scanning options, both off by default.
- **A Scan key for any program** (none until you choose one), **start quietly at sign-in**, and **results that wait** while you are in another program, said when you come back.
- **Help > Check this PC**: reading models, Tesseract, scanners, camera access, the face model, editor, keys and folders in one report.
- **Describe this page (Ctrl+D)** in four types (Accessible, Detailed, Brief, Diagram) with wording you can change; describing again keeps the earlier one to compare.
- **Copy picture with description (Ctrl+Shift+D)**, and the same button in the Alternative text window, asks how to copy: the picture with its description as alt text (tried in Word and Outlook), a bitmap, PNG, the description as text, the picture as a file, or all of them at once. The list opens on your last choice until Scan closes, and you hear once which was copied. A decorative picture copies with empty alt text, and as a file with no words inside.
- **Save described picture** writes the description and read text inside a new PNG or JPEG: the IPTC alt-text fields in either, and File Explorer's Title and Comments in a JPEG. With no description, the read text is the alt text; a decorative page gets no words at all. Your own pictures are never changed.
- **AI picture answers arrive as plain words.** Markdown markup, such as the stars around a bold word, and invisible characters are taken out of a picture description before it is shown, spoken, copied or saved.
- **The page reads as paragraphs.** The reading models find a page in fragments of a line; Scan now joins them into rows and then into paragraphs, column by column and block by block, so Down Arrow moves a paragraph or a line at a time instead of a few words. A notice beside a shipping label, or two columns, never run into each other.
- **A reading view to match.** The page's heading ("Page 2 of 5", which model read it, how many lines are worth checking), its text in a larger reading size, and the picture beside it on its own panel, with a divider you can drag. Only the system's colours, so High Contrast and dark themes are followed.
- **Barcodes and QR codes are read**, on your computer with zxing-cpp: the sentence after a page is read says how many and what each holds ("1 QR code: a web address"), and Page information lists their contents to read and copy. A USPS label gives its tracking number and destination ZIP code, once; codes that hold computer data are said to, not read out; nothing is opened or sent, and sensitive card sides are never decoded.
- **One Alternative text box.** Suggest alt text puts its suggestion straight into the box you write in, ready to read and change, and asks before replacing words of your own; there is no second box to copy from.
- **Paste or drop a whole folder** and its pictures and PDFs become one batch, in file-name order (page 2 before page 10). When folders inside it hold pictures too, Scan asks whether to add them, with Do not ask again; the answer is kept in Scan > Scanning options. Files that are not pictures are counted in the closing sentence rather than skipped in silence.
- **Batch report** of every page, as an accessible web page or a CSV.
- **Pages from anywhere.** Paste a picture or screenshot (Ctrl+V outside the text, or Ctrl+Shift+V), drop files on the window, add HEIC, BMP, TIFF, WebP and PDFs (a PDF page with its own text keeps it), or point Scan > From your phone > Phone folder at your phone's synced camera roll and new pictures become pages.
- **Phone photos become pages**, including the JPEGs recent phones save with a second picture inside. Receive from phone checks each picture before it answers, so the phone says what was sent and what was not, and why.
- **Delete in the page list removes a page.** When the page came from a picture file (a selfie, a phone photo), Scan asks whether to send that file to the Recycle Bin too. Two switches in Scan > Scanning options let you stop being asked and choose what happens to the file. Undo last arrangement brings the page back.
- **Page information (Alt+Enter)** and **View > Page labels**, which choose what each page row says and in what order.
- **F6 and Shift+F6 move between areas**: Get pages from, scanners, pages, text and status items.
- **A short summary first.** Letters, bills and receipts are summarized locally (who from, date, amount due, due date) before the rest of the sentence; Save dialogs suggest a name from it, in the folder last used for that kind of document.
- **Two-column pages in reading order**, and a hint when a page may be handwriting.
- **Open in QUILL (Ctrl+Shift+Q).** Every page's text, in QUILL, or QUILL Lite when that is what is installed, or your text editor when neither is.
- **Proofread by the doubtful lines.** F7 and Shift+F7 move to the next and previous line the model was unsure of and say it; Ctrl+F7 spells the word at the cursor. F11 and Shift+F11 move to the next and previous line that looks like a heading.
- **Read a page again with any ready model, from the context menu.** **Read this page again with** lists the reading models ready on this computer and reads the page once with the one you pick, leaving your chosen model alone; **Rescan this page** is on the same menu.
- **Take one line at a time in Compare.** Lines that differ from your page lists each disagreement; Enter or Use This Line takes that model's line and leaves the rest of your text alone.
- **Hear a scan.** Read each page aloud when it is read (off by default) and Play sound cues (on), both in Scan > Scanning options.
- **Scan notices things about a page.** It turns a sideways or upside-down page that reads better another way up, skips blank pages (with undo), says when a page looks the same as the one before it, and says when text runs off an edge (and which way to move the paper) or the page is tilted. Each has a switch in **Scan > Scanning options**; the original image is never changed.
- **A second reading when a page reads poorly, on by default.** When the chosen model reads a page unsurely or fails, Scan may try a compatible ready model and says which result it used. Current compatibility limits are described in the user guide. **Read > Try a second model when a page reads poorly** turns it off.
- **The first launch picks a model for you.** With no saved choice, Scan uses the best model already on the computer (RapidOCR, then Tesseract, then Windows OCR) and says so with the scanner count.
- **Models in plain words.** The model list and the comparison picker lead with what each model is best at, such as "Best for many languages (Tesseract)", and the details end with where the model was found on this computer.
- **F5 does the right thing.** With no scanner chosen yet, F5 looks for one and scans as soon as one is found. After **Scan from feeder**, F5 runs the same feeder again, every sheet, until you choose a flatbed in Flatbed scanner. With **Scan > Book mode: F5 scans the next book page** on, F5 scans the next book page and says when it is safe to turn it.
- **Reading is a toggle.** **Scan** (F5) scans a page, and **Scan > Read pages after scanning**, on by default, decides whether Scan then reads it. Turn it off to keep pictures only; Shift+F5 always scans one page the other way, and its menu label says which. The choice is kept between sessions.
- **Commands say why they cannot run, instead of greying out.** Every Scan command stays in its menu and answers its key; when it cannot run yet it says why and what to do next, such as "There is no page yet. Press F5 to scan one." The Edit menu and the AI menu's own rows still dim, as Windows and the family AI menu do.
- **A Tesseract installed "just for me" is found.** Scan now looks in `AppData\Local\Programs\Tesseract-OCR`, where a per-user install goes, and Read > Reading models and settings says where it found Tesseract, so the optional path boxes being empty no longer reads as "not installed".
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
- Native context menus for the scanner selector, scanned pages and recognized text. The status items are one of the F6 areas, each with its own actions, Copy and help.

### Camera

- **Capture from camera (Ctrl+Shift+C)** reads a page you hold up to a laptop's built-in camera, a webcam or a USB document camera, or a phone used as a webcam. Scan remembers the camera you last used.
- **Spoken guidance as you place the page**, said only when it changes: "Page found, top edge cut off." "Move the page left." "Tilted about 10 degrees." "Glare at the bottom right." "Too dark." "Hold still." The same words are in the Guidance box.
- **Line up by ear with the guiding tone** (Position sound, best with headphones). One smooth tone tells you where the page or your face is: it comes from the side it is on and slides to the middle as you centre it, is higher when too high and lower when too low, and is quiet when too far away and loud when too close, never above your sound volume. A two-note chime means hold still, then the shutter. It steps back while Scan speaks. **Rising beeps**, ten steps from low to high, are the other choice, for one ear or one speaker, and **Off** leaves the spoken guidance alone.
- **The picture takes itself** when the page has been fully in view and still for about a second, with the sound of a real camera shutter (one of the sound cues in Scan > Scanning options); Space takes it at any time, and a switch turns the automatic picture off. Each page is straightened from its four corners, cropped and read like a scanned page. Keep the window open to capture page after page.
- **Face in View** (Scan > Take a selfie with Face in View, or F in the Camera window) helps you frame yourself without sight, for a selfie or before a video call: "Face near the left of the picture. Move the camera to your right." "Face is small; move closer." "Too close; move back." "Face centered." The selfie is saved in Pictures\Selfies and added as a page, so Describe this page can say what is in it. It finds where a face is, never whose, and keeps nothing about it. The small face-finding model (227 KB, OpenCV, MIT licence) downloads once, after asking, or ahead of time from **Help > Get the face model for Face in View**.
- **Opens cameras that the newer Windows camera route will not**: Scan tries Media Foundation first, then DirectShow, so a laptop webcam that only opens one way still works.
- **Cameras by name, at full detail**: the camera list says "Integrated Webcam" rather than "Camera 1"; every camera is asked for up to 1920 by 1080 (DirectShow otherwise gives 640 by 480, too little to read a page well); Scan remembers which way each camera opens and tries that first; and Check this PC lists each camera and how it last opened.
- **Says when Windows blocks the camera**, and where to turn it on. The camera's frames are looked at and dropped; only the pictures you take are kept.

### Edit and find

- An **Edit** menu after File, and View after Edit, as in QUILL, Word and Notepad: Undo (Ctrl+Z), Redo (Ctrl+Y), Cut (Ctrl+X), Copy (Ctrl+C), Paste (Ctrl+V), Delete (Del) and Select All (Ctrl+A), acting on the focused text field. Redo runs only straight after Undo, so it can never take back fresh typing.
- **Find in all pages** (Ctrl+F) across the corrected text of every page, with Return from document match.
- **Find next** (F3) and **Find previous** (Shift+F3) repeat the last search across all pages, wrap around and say the page and position, for example "Page 3, match 2 of 7." With no earlier search, F3 opens Find.
- F3, Shift+F3, Ctrl+F and Ctrl+F5 always answer: when they cannot run, Scan says why.

### Many pages

- **Book scanning:** Read, Archive and Book presets, **F8** for the next page (or F5 with **Book mode** on), and a spoken cue when the page is stored and safe to turn.
- **Scan from feeder** for the feeder sources a scanner reports, one side or both. Completed pages are kept if a run is interrupted, and F5 then scans from the same feeder.
- **Batch:** add pictures or PDFs, read the selected pages or every waiting one while you keep reading, and review each page's result.
- **Page assembly:** move, insert, replace, rescan and remove pages, with up to 64 steps of undo.

### Recognition

- **Reading models** in Read > Reading models and settings: Windows OCR, the included RapidOCR PP-OCRv6 Small, Tesseract 5, optional PP-OCRv5 ONNX and OpenVINO downloads, and an external Granite Docling route. Optional models download only after a question naming the source, size, folder and licence, are checked against a pinned SHA-256, can be cancelled and resumed, and can be removed. Every engine runs on your computer.
- **Get Tesseract** verifies the installer and opens Windows setup after confirmation, with language settings and retry without rescanning.
- **Read > Compare reading models on this page:** two or more models read the same page, with time, confidence and line differences, and the text changes only when you choose Use This Result. The comparison is saved with the session.
- **Page > Check this page** for dimensions, working rotation and OCR status, plus working-copy rotation, undo and reset. Retrying OCR keeps the acquired image and original OCR; the editor changes only when you choose.

### Save, export and share

- **Pictures and their alternative text travel together** (2026-12-09). Save described picture and Safe copy to share write through the same code as QUILL Studio's Save Described Copies: IPTC Alt Text and Extended Description (Accessibility), the description photo apps show, and a note of which app saved it. Long words are never cut; a JPEG too small for them says so. A picture you add that already carries alternative text offers it as the page's alternative text to review, and never replaces text the page already has.
- Atomic save and open for `.qscan` sessions, with original and corrected text, images, page order and selection.
- Page PNG and UTF-8 text exports, original and working image exports, **Save all text**, **Save as searchable PDF** and **Save all pages and text** (one ZIP with a manifest).
- **Safe copy to share** for PNG and JPEG: flatten solid redactions, review the rendered picture and embed approved accessibility text in a new file.
- **Alternative text for page image** at Concise, Short, Medium and Long lengths, kept per page, saved in the session and flagged for review when the picture changes.
- **A purpose for every picture:** Informative, Decorative, Functional, Image of text or Complex, in the W3C images tutorial's order. Each one steers what the AI writes: a link is described by where it goes, a picture of words by its exact words (and only the words it can read), a chart by its point with the data in the long description. The purpose is kept with the page and saved in the session; sessions saved earlier open as Informative.
- **Decorative pictures:** their alternative text is empty on purpose, so screen readers skip them. Nothing is sent to AI, your written words are set aside rather than deleted, the tag is `alt=""` and never a figure, Copy alternative text and Save with description say why they have nothing to give, and Describe this page keeps no description for a decorative page.
- **Recovery of an interrupted session:** one private, atomically replaced copy while work is unsaved, offered back at the next launch, with File > Export > Recovery checkpoints to turn it off for sensitive work.
- Optional **notification area** preferences, a tray command menu and focus restoration. Both options are off by default.

### Two-sided cards

- Pair a front and back as a sensitive card, crop by percentages, review a local border diagram, get suggested crops and mask regions, and export the pair as a PDF.
- **Check redacted copy with AI:** an optional picture-quality check of one card side, sent only as a new PNG with its accepted solid masks or with the whole card interior hidden. You review the exact picture and approve each side. The answer covers upright, cut-off corners, glare, blur and framing only; an answer that strays into whether a card is genuine is discarded. Safe Mode, a missing mask, a missing outline, a changed side or Cancel sends nothing.

### Optional online commands

- **AI > Check AI Description** (Alt+Shift+F3): describes one small sample picture that comes with Scan, nothing of yours, after you confirm, and checks the answer names its three shapes and colours. The result is said once and kept for the diagnostic bundle, so you can tell whether your key and model can describe pictures before blaming a page.
- **Scribe for Documents** conversion of a selected page image or saved file, with transfer confirmation, shared account handling and a Safe Mode guard.
- The family **AI** menu before Help: Ask (Ctrl+6) about the selected page's text, Which AI Am I Using (Ctrl+8), Choose Your AI (Ctrl+4) and Accounts and Usage. Ask never sends the page picture or a file path, and sends no text from a sensitive card side.
- **AI > Ask About This Page** (Ctrl+F5): one typed question about the page picture, sent once to your own billing-enabled key after a confirmation naming the provider, model, endpoint and picture.
- **AI > Compare OCR Results with AI**, also a button in the comparison dialog: only the comparison text is sent, never the page image, and your text is not changed.
- **Choose Your AI lists only what Scan can use:** your own key and Auto. Every AI command in Scan reads or makes a picture with your own key, so QUILL's free AI, a ChatGPT plan, GitHub Copilot and Codex have no row here, are never picked by Auto and have no line in AI Usage.
- **AI commands are unavailable while no AI can receive anything:** in Safe Mode, with AI turned off, or when the plan or key you chose was signed out or removed. The AI menu's Ask, Ask About This Page, Compare OCR Results with AI, Picture Maker and Check AI Description dim together and come back when you sign in or choose another AI; Revise this copy with AI and Try online OCR, in the Read menu, stay available and say why they cannot run. Which AI Am I Using, Choose Your AI and Accounts and Usage never dim, and Which AI Am I Using says "No AI is in use. Choose one."
- **Try online OCR** for one reviewed, non-sensitive page or PDF page, shown beside your text and applied only if you choose.
- **Suggest alt text** drafts all four lengths in one confirmed request and never replaces reviewed text.
- **Picture Maker** (AI menu, Ctrl+Alt+Shift+J): make a picture from words with your own OpenAI or Google Gemini key, change it with OpenAI's picture editor as often as you like, and have every version checked by your picture AI, which describes what it sees and then answers Yes, Partly or No. Start from words, from any picture file (**Open a picture**), or from a page: **Revise this copy with AI** now opens the Picture Maker with the page as Version 1. Keep a version as a new page, with Save As, as a video, or as a web tag. The page itself never changes.
- **Pictures for anyone who can see the screen:** the main window shows the current page beside its text, the camera window shows the live view, and the Picture Maker shows the chosen version. None is a stop for Tab or F6, and none is spoken: the words beside each already say what it shows.
- **The camera no longer mistakes a bright wall for a page.** Only a solid, straight-edged shape counts, so with nothing held up the guiding tone stays quiet instead of pulling to one side. After four seconds with nothing to guide towards, Scan says how to hold the page (or, for a selfie, the camera), and again every 15 seconds.
- **The Picture Maker uses the key you chose in QUILL Scan.** It read the QUILL editor's AI choice instead, so with Google Gemini chosen and signed in to in Scan (Auto included), Make the picture said no picture key was saved. It now reads Scan's own Choose Your AI, in the portable copy's data folder or the installed copy's settings, whether or not QUILL is installed.
- **The Picture Maker opens without a picture-making key,** so a picture of your own can be checked, tagged, saved with its description and made into a video with whichever AI you use. Make and Revise still say which key they need.
- **Picture tag and alt text:** Short, Medium or Long alternative text drafted by your picture AI, **Try again** for new drafts, a width with shrink to fit small screens, the tag read-only and updated as you choose, and Copy tag. A long description becomes a figure caption.
- **Picture tag and alt text** has **Purpose of the picture** (Alt+P) and **Where it is used** (Alt+U) at the top. Complex picks the long length, Functional and Image of text the short one, and changing the purpose says when the drafts were written for another.
- **Save with description:** a copy of the picture with its alternative text written inside (IPTC accessibility alt text, and the description iPhone Photos shows and VoiceOver reads), so the words travel with it to a phone.
- **Save As carries the description:** a checked version is saved with what the AI saw written inside the file, as alt text and description, so it travels with the picture.
- **View in browser:** a simple local page with the picture, its words and its tag, for anyone who can see the screen.
- **Make a video with this picture:** the picture and a sound file, such as an MP3 greeting or a podcast episode, become an MP4 for YouTube, made on your computer. Needs FFmpeg.
- **Google Gemini makes pictures again**, on `gemini-2.5-flash-image`, after Google retired the model QUILL used. **OpenAI pictures use `gpt-image-2`** after OpenAI retired `gpt-image-1`.
- **A decorative page's safe copy embeds nothing.** Review safe copy showed the words kept for a Decorative page, so checking the approval box would have written them into the picture. Now it shows no words, approval is unavailable with a sentence saying why, and the kept words are untouched.
- **A key that cannot be saved says so.** Use My Own AI Key reported success when the key file could not be written; worse, a key file that was locked or damaged was read as empty, and the next save wrote a file holding only the new key over every other key (#2427, #2353). Now a locked file is left alone and the save refused in words, a damaged one is kept beside the new file as `keys.enc.damaged-<time>`, and an environment variable that overrides the key is named.
- **Large PDFs:** pages are drawn one at a time (not every page before the first is read), Escape stops between pages and keeps those drawn, a PDF over 500 pages is refused up front, and a huge page is drawn smaller to stay under 40 million pixels (#3638, #2854).
- **A very large picture** sent to AI is refused with a sentence instead of an error report, and large JPEGs are shrunk as they open (#2813).

### Beta features

- **Show beta features** (Scan > Scanning options, off by default) adds commands that work but may still change. Scan says when they are on or off and remembers the choice.
- **Perspective Connect jobs (beta)** (Scan menu): sign in to Perspective Connect in your browser, see the jobs people and their AI agents sent to QUILL Scan, claim one, and its pictures and PDFs are added and read as pages. **Send text to Perspective Connect (beta)** sends the corrected text of that job's pages back as one text file and completes the job; **Fail job** tells the sender in one line why it cannot be done. Nothing is sent until you choose Send text, only the job's own pages are included, your sign-in is kept in Windows protected storage, and Safe Mode turns it off.

### Packaging

- A Windows x64 installer, `QuillScan-Setup-1.0.0-x64os.exe`, and a portable ZIP, with PageScan credits and licence notices for every bundled component.
- **The portable ZIP unpacks into one `QuillScan` folder**, like every other QuillVille portable, instead of spilling its files into the folder you chose. Its name carries the version: `QuillScan-Portable-1.0.0-amd64.zip`.
- **The portable copy keeps everything in its own `data` folder**, like a portable QUILL: settings, logs, the recovery copy, downloaded models, saved keys and temporary files. It never writes to the computer's AppData folder and never adds itself to Windows sign-in. The installer has no `data` folder and keeps its settings in `%APPDATA%\QUILL Scan` as before.
- **Speech and braille are part of the build.** QUILL Scan collects Prism by
  the name it is imported under and stops with an error naming what is missing
  if speech, braille, the scanner library or the window library is absent from
  the finished folder.
