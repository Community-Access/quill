# QUILL Scan 1.3.0 Release Notes

QUILL Scan 1.3.0 was released on 26 December 2026, and 1.3.1 and 1.3.2
follow it. These notes cover everything that is new since 1.2.0, grouped by
what you are doing. The [QUILL Scan changelog](CHANGELOG.html) has the same
changes in one list, with every earlier version. Help > About shows the exact
version and build you have.

## 1.3.2

QUILL Scan 1.3.2 fixes a PDF that would not open. Scan keeps each PDF's pages
in a working folder named after the first 20 characters of its file name.
When those ended in a space, as they did for a user's PDF named "The Weekly
Avocet - #733.pdf", Windows made the folder without the space, the first page
could not be written into it, and the PDF could not be opened. The folder name
no longer ends in a space or a dot, so the PDF opens. Kurzweil 1000 files and
text files had the same problem and open too. Help > Check for Updates offers
1.3.2 to 1.3.0 and 1.3.1, and your scanner, reading model and settings carry
over.

## 1.3.1

QUILL Scan 1.3.1 fixes F5 for anyone without a scanner. In 1.3.0, F5 said
only "That is not available right now" whenever no scanner was chosen, even
with **Get pages from** set to **Pictures or PDFs on this computer**, so a PDF
could not be opened with F5. F5 now gets a page from whichever Get pages from
choice you made: the file chooser, the camera or the phone over Wi-Fi, and
with the flatbed chosen it looks for a scanner. When none is found, and
wherever Scan says no scanner was found, it adds: "PDFs, pictures and
documents open without a scanner: choose Batch, Add files (Ctrl+Shift+O)."
Help > Check for Updates offers 1.3.1 to 1.3.0, and your scanner, reading
model and settings carry over.

## Start here

- **Profiles set Scan up for the job.** Book, Mail Sorter, Timed Flatbed,
  Archive or your own: Scan > Manage scanner profiles.
- **Files open without a scanner.** Batch > Add files (**Ctrl+Shift+O**)
  takes pictures, PDFs (including password-protected ones), multipage TIFFs,
  text, saved sessions and Kurzweil 1000 documents.
- **Letters are read as mail.** Page > Review mail fields gathers the sender,
  dates and amounts, each beside the words it came from.
- **A library you can search.** File > Save to session library, and File >
  Search session library.
- **In QuillVille.** QuillVille now installs QUILL Scan and keeps it up to
  date, and Help > Release Channel... is the same as in every QUILL app.
- **More ways out.** File > Save all text saves TXT, Markdown, HTML, Word,
  EPUB or braille-ready BRF, and File > Export as PDF can make an images-only
  PDF.
- **An Image menu** (**Alt+M**) for every change to a page's picture.

## Before you update: keys that moved

Some keys changed so that Scan matches QUILL and QUILL Lite.

- **Scan next book page** moved from F8 to **Ctrl+Shift+F5**. With Book mode
  on, plain F5 still scans the next book page.
- **F7 is Spelling.** Three commands moved to make room:
  - Next line to check: from F7 to **Ctrl+Alt+.** (period)
  - Previous line to check: from Shift+F7 to **Ctrl+Alt+,** (comma)
  - Spell the word at the cursor: from Ctrl+F7 to **Ctrl+Alt+;** (semicolon)
- **Ctrl+F8 is Copy page text.** F8, Ctrl+Shift+F8 and Alt+F8 now do nothing
  in Scan.
- **Next and Previous bookmark** are **F2** and **Shift+F2**.
- **Find a Setting or Command** moved from Ctrl+Alt+Shift+S to
  **Ctrl+Shift+P**.
- **Rotate, crop and straighten** moved from the Page menu to the new
  **Image** menu (Alt+M). Page > Arrange keeps page order only.

Your scanner, reading model and settings carry over when you
update.

## Scanning and scanner profiles

- **Named scanner profiles.** Create, edit, copy, rename, delete, restore
  and run profiles from Scan > Manage scanner profiles. A profile remembers
  the scanner and source, the resolution and colour, one side or both, how
  long to wait, the countdown, how a book spread is split, the reading
  language and model, whether the picture is cleaned up, whether each page is
  read straight away or later, whether blank pages are skipped, and which
  category a page gets.
- **What a profile can do after each page.** It can say a short summary
  first when a page is read. It can put two columns into reading order;
  receipts and statements keep each line as it is. It can tell you when a
  page looks like a table, and remove a page that looked blank and read
  empty, which you can undo. The Archive profile now offers a searchable PDF
  after a flatbed scan too.
- **Page pictures are kept as PNG.** The choice of image format has been
  removed.
- **Turning the stack over by hand.** With manual duplex, Scan puts the
  fronts and backs in order only after checking that both passes have the
  same number of pages.

- **Book, margin and duplex support.** Image > Split book spread
  (Ctrl+Shift+K) splits a spread at the middle, in the page order you choose.
  A Book scanner profile can also split at a detected gutter and keep only the
  left or right side. Undo retains the original. Image > Crop (Ctrl+Shift+X)
  can crop from estimated margins, which you can undo. A named manual-duplex
  feeder profile checks that the front and back passes have the same number of
  pages before it puts them in order.

- **Timed flatbed sequences.** Choose Scan > Timed flatbed sequence to scan
  page after page with a delay of 2 to 300 seconds and a spoken countdown.
  Press **Escape** to stop. Each page waits until the one before it has been
  saved, and read if you asked for that. Pages already scanned are kept. The
  sequence also stops on an error, a skipped blank page, any other command, a
  change to a scanning option or the scanner, an open window, or the page
  limit. The user guide has the details, including what has not yet been
  tried on real scanners.

- **"My scanner is listed twice" is answered in the list.** Reported by a listener on Scan 1.2.0: one Epson Perfection V600 was listed as "EPSON Perfection V600" and "EPSON Perfection V600#3". It is one scanner reached two ways, through Windows scanning (WIA) and through Epson's TWAIN driver, and the "#3" is a number Windows adds when it has set the same scanner up more than once. Scan labelled the two only when their names matched exactly, and the "#3" stopped that.

  Now, whenever the list has anything to tell apart, each row says how it reaches the scanner, the one to use says so, and Windows' number is left off a lone scanner's name: "EPSON Perfection V600 (Windows scanning, WIA, recommended)" and "EPSON Perfection V600 (TWAIN driver)". A row listed twice over is listed once; two scanners of the same model are still both listed.

  F1 on Flatbed scanner explains which to choose, Scanner details names the interface, and the user guide has a new section, "My scanner is listed twice".

- **A PEARL shows up once, the way that works.** With Freedom Scientific's Document Camera Driver installed, the camera list showed both "PEARL Proxy", which gives pictures, and Freedom Scientific's own "PEARL" device, which only OpenBook and JAWS may open, so choosing it gave no picture. Scan now leaves the private device out when PEARL Proxy is listed. Without the driver, the PEARL row says what to install: "PEARL (install Freedom Scientific's Document Camera Driver, 64-bit, to use it)".

- **Scan > Scanners > Also list TWAIN drivers.** On by default, as before. Turn it off to use Windows scanning only: the TWAIN rows leave the list at once and Scan never starts a TWAIN driver, or its helper, until you turn it back on and press F4.

- **Tested with simulated devices.** Scanner profiles, manual duplex, timed
  flatbed sequences and connected phone photos were tested with simulated
  scanners and devices, not yet with physical scanners or phones. Please tell us
  how they work with yours, with Help > Report an issue.

## Pages from files and folders

- **More local input choices.** Batch > Add files accepts text/Markdown and
  QUILL Scan sessions in addition to pictures, PDFs and Kurzweil files.
  Multipage TIFFs become ordered pages, high-colour (16-bit) pictures open correctly,
  and protected PDFs can be opened with a one-time password that is never
  stored. Add files, paste, drop and folder import do not wait for a scanner.

- **Open Kurzweil 1000 documents.** Batch > Add files (Ctrl+Shift+O), a drop,
  a paste and a folder take Kurzweil 1000 documents (`.kes`) as well as
  pictures and PDFs. Pages keep Kurzweil's order, image and recognized text;
  Read this page again can still use a QUILL reading model. A typed page has
  a blank image and a note. QUILL reads the Kurzweil format with its own code.

- **Watched folders, as a preview.** Batch > Watch folders brings in
  pictures, PDFs and other supported files from folders you choose, on this
  computer or in a synced folder, and never changes the originals. A list
  shows what is waiting. You choose whether to include files already there and
  subfolders, and whether new files go into the current session or each become
  a separate saved session, which Scan can save automatically to a folder you
  choose. Pages that arrive are not read until you ask. A file counts as done
  only once its pages are safely saved, so if Scan closes unexpectedly nothing
  is lost or brought in twice, and anything Scan cannot be sure of is left for
  you to review. A save that fails waits for you to choose Retry. Pausing is
  remembered the next time you start Scan, and removing a folder from the list
  keeps its files. This is not a Windows service, and it does not reach a
  phone directly. The user guide explains retrying, storage and recovery.

- **Separate documents from a folder.** Batch > Save folder as separate
  documents saves one `.qscan` per supported file without overwriting existing
  outputs or modifying the sources. Multi-page inputs stay together; embedded
  text is retained when available. Choose subfolders and an output location,
  stop between files, and review saved, skipped and failed inputs.

- **Connected phone photos.** Choose a local copy folder, explicitly
  allow Windows device access, select a device and check the photos to import.
  Originals remain on the device and local copies are retained. You can also
  have Scan watch the phone for a short while: it offers new photos as they
  appear and never brings them in on its own.
  This has been tested with simulated devices, not yet with real phones.

- **Safer phone-folder imports.** Scan waits until each picture in the
  phone folder has stopped changing, brings them in one at a time, and marks
  one as done only after it has been added. It tells you when the folder or a
  setting has a problem, notices a different file saved under an old name,
  and does not keep retrying a file that failed, so you do not get
  half-finished duplicate pages. Unlike watched folders, this does not wait
  for your session to be saved: save your work, keep the originals, and
  follow the user guide if something goes wrong.

## Reading and correcting

- **Spelling, the same as in QUILL.** Edit > Spelling checks the page text
  with the spell checker, dictionaries and personal dictionary QUILL and
  QUILL Lite use, on the same keys:
  - **F7**: Spelling
  - **Ctrl+F7** or **Alt+F7**: next misspelling
  - **Ctrl+Shift+F7**: previous misspelling
  - **Alt+Shift+F7**: spelling for this word
  - **Alt+Shift+L**: the misspelling list
  - **Ctrl+Alt+F9**: add a word to your dictionary
  - **Ctrl+Alt+F7**: Check spelling as I type, which is off at first

  The text box's context menu offers suggestions for a misspelled word. The
  keys this replaced are listed under Before you update.

- **The F8 keys mean what they mean in QUILL.** In QUILL and QUILL Lite the
  F8 keys select and copy text, so Scan no longer spends them on its own
  commands. Ctrl+F8 is Copy page text, QUILL's Copy All. **Scan next book
  page moved from F8 to Ctrl+Shift+F5**, beside F5 Scan and Shift+F5; Book
  mode still makes plain F5 scan the next book page. F8,
  Ctrl+Shift+F8 and Alt+F8 now do nothing in Scan rather than something
  different from QUILL. Next and Previous bookmark get QUILL's bookmark
  keys, F2 and Shift+F2.

- **Details, bookmarks and tables.** Each page can hold a title, author,
  description, language, category, tags, notes and favorites, and bookmarks
  that remember the words you marked, not just the page. Next and previous
  sentence, and the bookmark commands, carry on from one page to the next.
  Read > Review table moves through a table one cell at a time: you can
  correct a value, join or split cells and confirm the header row. Scan keeps
  your review with the page and tells you if the page has changed since.

- **Locate text on page picture.** From an unchanged recognized line, choose
  **Read > Locate text on page picture** for an approximate spoken position in
  the original stored image. Ambiguous text, edits and unverifiable image
  identity are reported as unavailable. This does not highlight the picture
  or use visual-only feedback. **Read > Find text in picture by region** goes
  the other way while the page's positions are still valid.

- **More reading models, in more languages.** Read > Reading models and
  settings now offers the same small PP-OCRv5 reading models Dotted Page
  uses, for English, Latin-alphabet languages, Cyrillic, Greek, Arabic script
  and Devanagari. Each is a separate download of about 12 MB. There is also a
  larger English model, PP-OCRv5 Enhanced English, of about 165 MB. Scan asks
  before each download and checks the file before using it. Reading then
  happens on your computer with no internet connection, and results can
  differ from Dotted Page's. Arabic-script text is read right to left. The
  user guide lists the languages and explains setup, comparing and removing
  models.

- **Your reading choice stays yours.** Adding a model never changes the one
  you use. Scan used to assume that Windows OCR, and some models set up for
  other languages, were reading English, and tried a second reading
  automatically. Now it tries one only when both readings are English.
  Otherwise it tells you that Compare reading models lets you choose for
  yourself. Check what you read: small print and non-English text may be
  misread.

- **Durable background reading.** With **Read waiting pages in the background**
  on, the pages waiting to be read are kept in a local queue. A page being read
  when Scan closed is queued again on the next start, a page is never queued
  twice, and a page that fails is tried at most three times. The queue uses
  Scan's own OCR and never changes a user-edited result without a separate
  review. Batch > Failed recognition jobs lists each page the queue gave up
  on, when and why, with Retry and Remove.

## Mail

- **Mail review with source navigation.** Review mail fields extracts kind,
  sender, signer, recipient, document date, due date, amount, minimum payment
  and category locally. Each field carries OCR source text and confidence;
  Show source in page text selects the matched passage of the field you were
  in, keeping the review open with your changes. Nothing is submitted or sorted
  automatically.

## The session library

- **A session library you can search.** Choose a library folder, save the
  current session into it, and list or search everything in it, including
  subfolders. Search covers your corrected text, notes, page details, mail
  fields, tags and bookmarks, and opens a result where you left it. You can
  rebuild the search index if results look wrong. Sessions can be backed up,
  moved to a trash you can restore from, or deleted for good once you
  confirm. A backup of the whole library is checked before it is saved, and
  restoring it never overwrites a file. Replacing an existing backup happens
  in one step, and if it fails the old backup is kept.

## Pictures

- **An Image menu.** Everything that changes a page's picture now has its
  own menu, Image (**Alt+M**), after Page, and every command on it has a key.
  Page > Arrange keeps page order only, and Page > Rotate is gone.
  - Crop (**Ctrl+Shift+X**): to the content, from estimated margins, or by
    percentages
  - Straighten (**Ctrl+Shift+T**), in one step
  - Rotate left (**Ctrl+Shift+L**), Rotate right (**Ctrl+Shift+R**) and
    Rotate 180 degrees (**Ctrl+Shift+U**)
  - Flip horizontal (**Ctrl+Shift+H**) and Flip vertical
    (**Ctrl+Shift+J**), both new
  - Clean up image (**Ctrl+Shift+I**): the Correct page image window under
    a new name, now with a Brightness setting and a Dark photo preset
  - Split book spread (**Ctrl+Shift+K**)
  - Replace image from file (**Ctrl+Shift+F**)
  - Undo image change (**Alt+Shift+Z**), new
  - Revert to original image (**Ctrl+Shift+F12**), new, which asks first

- **Clean up image.** Image > Clean up image (**Ctrl+Shift+I**) can make a
  page grey or black and white (automatically, or at a level you set), swap
  dark and light, raise the contrast, remove specks, straighten a slight tilt
  and crop to the content. Press **Escape** to stop. The step already under
  way may finish first, and stopping leaves the picture, text and undo
  history as they were. The original picture is always kept. After a
  clean-up, the earlier text is kept and marked for review. Undo brings back
  the previous picture and its reading, once even after you reopen a session.
  The automatic settings are estimates. A cleaned-up session needs this
  version of QUILL Scan or later to open. The user guide explains each
  setting.

- **Correction presets.** Optional light cleanup, uneven-lighting and
  straightening presets reset the correction controls to a starting point;
  they do not apply changes until confirmed and can be adjusted individually.
  Scan announces selected correction operations as they begin.

- **Page positions stay accurate.** Scan now remembers exactly which
  picture a page's word positions belong to. If the picture changes while it
  is being read or cleaned up, Scan discards that result rather than give
  wrong positions, and positions it cannot be sure of are reported as
  unavailable.

## Saving and exporting

- **Fuller text and image export.** File > Save all text exports the corrected
  text of the pages you select as TXT, Markdown, HTML, Word (DOCX), EPUB or
  braille-ready BRF (translated with Liblouis). Page order and empty positions
  are kept, and Markdown and HTML label each page's number. Scan does not guess
  headings; table cells, header rows and merged cells you reviewed with Read >
  Review table are kept where the format supports them, and BRF gives each
  reviewed table as a linear table, one row a line. File > Export > Export
  selected page images saves working images as PNG or JPEG. Scan asks before
  replacing a file.

- **Export as PDF, including images only (File > Export as PDF).** A listener asked whether Scan exports to PDF. It did, but only a searchable PDF, which needs Tesseract. File > Export as PDF (Alt+F, then P) now asks which kind, and remembers your choice: a **Searchable PDF** (the page pictures with hidden text, as before) or an **Images-only PDF**: just the page pictures, one per page, exactly as scanned, with no text, for sending a signed form or a photo as it is.

  Each page is the size of its paper (a letter scanned at 300 dots per inch is a letter page; a phone photo is fitted to a letter page), greyscale stays greyscale and colour stays colour, text and forms are stored without loss, and a JPEG goes in without being compressed again.

  Scan says once when it is done, for example "Saved 12 pages as an images-only PDF, report.pdf." The PDF is titled with its file name, and your own picture files are only read. Without Tesseract the window opens on Images-only PDF and says why Searchable PDF cannot be made.

  Page > Card sides > Export pair as PDF asks the same question. This replaces File > Save as searchable PDF, and the question before it, whose warning (your corrections are not in a searchable PDF) is now in the window.

## AI

- **Optional AI review, with the source attached.** Compare OCR results can
  now explain disagreements, sending your corrected text and each model's
  lines, labelled by page, model and line, with each line's confidence where
  the model gave one; the question before it lists exactly that. AI can also
  propose table structure, explain handwriting, a chart or a diagram from an
  approved page picture, verify mail fields against their exact source phrases,
  or answer from saved sessions you choose. Every request
  names what is sent and requires a separate Send choice. Sensitive card sides
  stay local; AI never silently changes OCR, tables, mail fields or sessions.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Scan is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. Set it in AI > Choose Your AI (**Ctrl+4**).

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Scan. A box says what is unfinished, and the update is installed when you close the app.

## Help, support and updates

- **F1 answers for every control in every window.** All 156 controls in
  QUILL Scan's windows now have their own help. F1 reads the help for the
  control you are on first, then what the window is for. Before, most
  windows gave only a general paragraph.

- **Watch folders: each button has its own access key.** In the watch-folders
  window, Retry failed staging is now Alt+S and Refresh is Alt+E, so Alt+R
  reaches Resume watching again. Before, three buttons shared Alt+R and
  pressing it only moved between them.

- **Find a Setting or Command is on Ctrl+Shift+P.** Help > Find a Setting or Command now opens on Ctrl+Shift+P, the key that opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S, which you can now choose for View > Scan key for any program, the key that scans a page from whatever program you are in.

- **Start a new session without closing Scan (File > New session, Ctrl+N).** When one document is done, Ctrl+N clears the pages and their text so you can scan the next. If there is unsaved work, Scan first asks whether to save it: Save, Don't Save, or Cancel, which is the default and changes nothing. After Don't Save, File > Recover interrupted session can still bring the pages back until you close Scan. Pictures you added from your own folders are never touched, and your scanner and settings stay as they are.

- **Email support copies first.** Help > Email support puts the address and the subject on the clipboard before it asks your mail program, and says both in one sentence. If no mail program opens, paste them into any email.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Scan cannot reach it, QUILL Scan tells you once, and still never starts a second voice over your screen reader.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Scan never asks for it anywhere else; once it is installed, the line and the button are gone. Every app in the family does the same.

- **Help > Release Channel, and QUILL Scan in QuillVille.** QUILL Scan is now on the
  QUILL family's signed update list. Help > Check for updates (**Ctrl+Alt+U**)
  reads that list, and checks each download against it before it is installed.
  Help > Release Channel... (Alt+H, then R), the same window as in every QUILL
  app, says which releases you are offered and lets you change that.
  QuillVille now lists QUILL Scan, installs it and keeps it up to date.

- **A portable copy is now offered the portable ZIP, never the installer.** Help > Check for
  updates (**Ctrl+Alt+U**) now gives a portable copy the newest portable ZIP it
  can use; before, it could offer the installer. When a newer version has
  only the installer, it says so: the
  installer would set up a separate installed copy, and nothing is changed.
  An installed copy still gets the installer.

- **Updating from 1.2.0 with Install and restart now finishes cleanly.**
  After Install and restart now, the update waits for the new version to say
  it has started, and goes back if it never does. QUILL Scan 1.1.1 and 1.2.0
  never said so, and used QUILL's own update records. So the update waited
  two minutes for nothing, and on a computer where QUILL had updated itself
  recently, it could then close Scan and reinstall QUILL's previous version.
  QUILL Scan 1.3.0 says it has started as soon as it opens, so the wait ends
  at once and nothing of QUILL's is touched. Its own later updates keep
  Scan's records apart from QUILL's.

- **No more "Out of window IDs".** In a long session, earlier versions
  could run out of window IDs and show "Out of window IDs". That no longer
  happens.

## Thanks

- **Thank you to Dotted Page.** Special thanks to Stephen (Steve) Clower
  and the Dotted Page project. Their work was the comparison we measured this
  release against, and it inspired much of its design. The new features are
  QUILL's own work.
