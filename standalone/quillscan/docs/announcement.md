# QUILL Scan 1.3.0: the whole job, not just the page

*26 December 2026*

A stack of post on the table. A PDF someone emailed you. A recipe book with a
cracked spine. Until now, QUILL Scan was best at one thing: one page on the
glass, read aloud. QUILL Scan 1.3.0 handles the whole job. It sets itself up
for the kind of paper in front of you. It opens the files you already have
with no scanner switched on. It picks out what matters in a letter, and it
keeps everything on a shelf you can search. It all runs on your own
computer, with your screen reader.

## Open the post

Choose the **Mail Sorter** profile and scan the first letter. **Page > Review
mail fields** lists the sender, the signer, the recipient, the date, the due
date, the amount and the minimum payment. Each one comes with the words on the
page it was read from, and how sure the reading was. Not sure a number is
right? **Show source in page text** selects the passage it came from, so you
can read it yourself. Scan never pays, files or forwards anything.

When that letter is done, **File > New session** (**Ctrl+N**) clears the
pages for the next one. If you have not saved, Scan asks first, and Cancel is
the default. **File > Save to session library** keeps each letter, so next
month you can find the gas bill by searching for "gas".

## Pages that are already on your computer

Your scanner can stay switched off. **Batch > Add files** (**Ctrl+Shift+O**)
opens pictures, PDFs (including password-protected ones), multipage TIFFs,
text and Markdown files, saved QUILL Scan sessions and Kurzweil 1000
documents. A protected PDF asks for its password once, and Scan never stores
it. A Kurzweil document keeps its pages in order, with their pictures and
their text.

## One profile for each kind of job

Reading a book is a different job from opening the post or filing records.
A scanner profile remembers the whole job: the scanner and source, the
resolution and colour, one side or both, a countdown, how a book spread is
split, the reading language and what happens after each page. Start with
**Book**, **Mail Sorter**, **Timed Flatbed** or **Archive**, or make your own
in **Scan > Manage scanner profiles**.

With a feeder that scans only one side, Scan tells you when to turn the stack
over. If the two passes do not have the same number of pages, it says so
instead of guessing the order. At a flatbed, **Scan > Timed flatbed
sequence** scans page after page with a spoken countdown, so your hands stay
on the paper. Press **Escape** to stop.

## Read, correct and keep

- **Spelling, the same as in QUILL.** **F7** checks the page text with the
  spell checker and personal dictionary QUILL and QUILL Lite use, on the same
  keys.
- **Tables, cell by cell.** **Read > Review table** moves through a table one
  cell at a time. You can correct a value, join or split cells, and confirm
  the header row. The table keeps that shape when you export.
- **Your place, kept.** A bookmark remembers the words you marked, not just
  the page. Next and previous sentence carry on across the end of a page.
- **A library to search.** **File > Search session library** finds words in
  your corrected text, notes, tags, bookmarks and mail fields, and opens the
  document where you left it. Backups, and a trash you can restore from, are
  part of it too.
- **Words where you need them.** **File > Save all text** saves the pages
  you choose as plain text, Markdown, HTML, Word, EPUB or braille-ready BRF.
  **File > Export as PDF** now asks which kind you want. An images-only PDF
  keeps each page exactly as scanned, and it needs no extra software.

## A tidier window

- **An Image menu** (**Alt+M**) holds every tool that changes a page's
  picture, each on its own key: crop, straighten, rotate, flip, clean up,
  split a book spread, undo and revert to the original.
- **F1 answers everywhere.** Every one of Scan's 156 controls has its own
  help. F1 reads the control you are on first, then what the window is for.
- **Find a Setting or Command** is on **Ctrl+Shift+P**, as in every QUILL
  app.
- **A scanner listed twice says why.** When one scanner appears twice, each
  row says how it reaches the scanner, and the one to use says
  "recommended".

## The AI is still optional, and still asks first

AI can point out where two reading models disagreed, suggest how a table is
laid out, or explain handwriting, a chart or a diagram. It can also check
mail fields against the page, or answer a question from saved sessions you
choose. Before anything is sent, Scan names what would go and asks first.
A card you mark as sensitive, such as the back of a driver's licence,
never leaves your computer. An answer never changes your
words, tables, mail fields or library by itself, and Safe Mode turns AI off.

## Updating

QUILL Scan is now in QuillVille, the QUILL family's app store, which installs
it and keeps it up to date. If you have 1.1.1 or 1.2.0, **Help > Check for
updates** (**Ctrl+Alt+U**) offers 1.3.0, and your scanner, reading model and settings carry over. An
update from 1.2.0 with **Install and restart now** now finishes as soon as
Scan opens, without the two-minute wait. A portable copy is now offered the
portable ZIP, never the installer. **Help > Release Channel...** is new
too, the same window as in every QUILL app.

Some of this release was tested with simulated scanners and phones, not yet
with real ones: profiles, manual duplex, timed flatbed sequences and connected
phone photos. Please tell us how they work with yours, with **Help > Report an
issue** (**Ctrl+Alt+F2**).

QUILL Scan 1.3.0 runs on Windows 10 or later, 64-bit, as an installer or a
portable ZIP, and both are signed. It is free.

Special thanks to **Stephen (Steve) Clower** and the Dotted Page project.
Their work was the comparison we measured this release against. The new
features are QUILL's own work.

The [QUILL Scan 1.3.0 release notes](release-notes-1.3.html) cover every
part of this release, and the [QUILL Scan user guide](userguide.html) walks
through each task. The [QUILL Scan keyboard reference](keyboard-reference.html)
lists every key. Earlier versions are described in the
[QUILL Scan changelog](CHANGELOG.html).
