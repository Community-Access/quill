# QUILL Scan

Special thanks to Stephen (Steve) Clower and the Dotted Page project for
behavioral comparison and design inspiration. QUILL Scan's parity work,
including its Kurzweil 1000 reader over the standard `olefile` parser, is
independently implemented.

QUILL Scan 1.3.0 turns paper, pictures, PDFs and other local documents into
page images and editable text for Windows x64. Scanning and recognition run on
your computer, and every online command asks first. Perspective Connect jobs, a beta
feature behind **Scan > Scanning options > Show beta features**, receive pages
sent through Perspective Connect and send their text back; the shared client
is `quill/core/connect`. The user guide, keyboard reference, release notes
and changelog are in `docs/`.

## What Scan can do

- Acquire flatbed, feeder, native-duplex, two-pass manual-duplex, camera and
  phone/watched-folder input; scan books with timed and book-specific presets.
- Import PDFs, protected PDFs, pictures, multipage TIFF, text/Markdown,
  `.qscan`, and Kurzweil 1000 documents without requiring an attached scanner.
- Keep named scanner profiles, preserve original and working page images, undo
  arrangements, split book spreads, estimate margins and run optional local
  image correction.
- Recognize with Windows OCR, RapidOCR/OpenVINO, PP-OCR variants or Tesseract;
  compare local models; background reading keeps a queue that recovers after
  restart.
- Read continuously, navigate low-confidence lines, headings and sentences,
  review simple tables, add position-aware bookmarks and locate recognized text
  on the original picture or in the opposite direction.
- Review local mail fields with their source text, record metadata and tags, and
  search corrected text, notes and reviewed fields in a local session library.
- Ask optional AI for cited OCR, table, handwriting, chart, mail-field or
  selected-library review without allowing it to change the document.
- Export TXT, Markdown, semantic HTML, DOCX, EPUB, Liblouis BRF, selected page
  images, PDFs and complete page/text archives. Save sessions to the library,
  back them up, move them to trash and restore them without overwriting
  existing files.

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
