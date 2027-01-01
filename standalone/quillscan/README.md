# QUILL Scan

QUILL Scan 1.4.0 turns paper, pictures and PDFs into words you can read, correct
and keep. Put a page on the scanner, press **F5**, and the text is waiting in an
ordinary editor for your screen reader, your braille display or your eyes.
Scanning and reading happen on your own computer, and every online command asks
first. It is free, for Windows 10 or later, 64-bit.

Get it from the [QUILL Scan page](https://www.quillforall.org/scan/).

## New in 1.4.0

- **Check just the pages you want** when you read pages, save text, export page
  pictures or import photos from a connected phone.
- **Read a finished page again** and keep your corrections until you have seen
  the new reading.
- **Turn business cards into contact files**, as an experiment that is off until
  you turn it on.

The [release notes](docs/release-notes-1.4.md) have the steps and the keys.

## What Scan can do

### Get pages

- Scan on a flatbed or a feeder, one side or both, or scan a book page by page.
- Take pages with a camera, with spoken help to line them up, or send them from
  your phone.
- Open pictures, PDFs (including password-protected ones), multipage TIFFs, text
  and Markdown, saved sessions and Kurzweil 1000 documents. No scanner is needed.
- Keep a scanner profile for each kind of job.

### Read and correct

- Read with Windows OCR, RapidOCR, PP-OCR, Tesseract or Granite Docling, and
  compare them on one page.
- Move by heading, sentence or bookmark, or straight to the lines worth checking.
- Turn, crop, straighten and clean up the picture, split a book spread, and undo.
- Check spelling, correct tables, and review the details in a letter or a bill.

### Keep and find

- Save plain text, Markdown, HTML, Word, EPUB, braille-ready BRF or PDF, or
  everything in one ZIP.
- Save page pictures, with a description inside them if you like.
- Keep sessions in a library and search their text, notes and tags.

### Ask an AI, if you want to

- Ask about a page, describe a picture, or have handwriting, a table or a chart
  explained. Scan shows what it will send and waits for your answer.

## Documentation

- [User guide](docs/userguide.md)
- [Keyboard reference](docs/keyboard-reference.md)
- [What's new](docs/whats-new-1.4.0.md)
- [Changelog](docs/CHANGELOG.md)

## Run from source

From the repository root, with QUILL's wxPython dependencies installed, run
`python -m standalone.quillscan.launcher`. The workspace opens without a
scanner. Acquisition needs the pneuma-pagescan 0.1.1 wheel built by the
`quillscan-pagescan.yml` workflow.

## Build

`scripts/build_release.ps1` freezes the app, stages licence notices, and makes
the portable ZIP and the installer. Pass `-Sign` for an Authenticode-signed
release build. The `QUILL Scan package` workflow runs it on Windows, installs
the result, starts it twice and uninstalls it.

## Acknowledgment

Special thanks to Stephen (Steve) Clower and the Dotted Page project for
behavioral comparison and design inspiration. QUILL Scan's own features,
including its Kurzweil 1000 reader over the standard `olefile` parser, are
independently implemented.
