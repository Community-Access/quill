# QUILL Scan product requirements

The [authoritative QUILL Scan PRD and acceptance checklist, issue 3990](https://github.com/Community-Access/quill/issues/3990), governs scope and release decisions. This page points a reader to it.

## QUILL Scan 1.3.0 product scope

Special thanks to Stephen (Steve) Clower and the Dotted Page project for
independent behavior and design comparison work that informed this parity
plan. The Kurzweil reader is an independent implementation over the
BSD-licensed `olefile` parser.

QUILL Scan 1.3.0 provides one local-first reading workspace from acquisition to
library and export. The [user guide](userguide.html) explains each workflow;
the [changelog](CHANGELOG.html), also Help > What's new, records the release.

- Acquisition is profile-driven. Named profiles preserve source, device,
  resolution, colour, timeout, timed capture, native or manual duplex, book
  split/order, OCR/deferred OCR, reading and category choices, a recognition
  task (summary first and column order), table detection and omitting pages
  that looked blank and read empty. A searchable PDF is offered after a
  feeder run and after a flatbed profile scan. The flatbed,
  feeder and timed paths enforce the page, byte and configured free-space
  limits. Manual duplex validates pass counts before interleaving.
- Local intake covers images, multipage TIFF/PDF, protected PDF with one-time
  in-memory password, text/Markdown, `.qscan` and Kurzweil files. PDF and picture
  import no longer depend on a connected scanner. Original sources are not
  modified; `.qscan` import retains page data, corrections, metadata and history.
- Local recognition supports Windows OCR, RapidOCR/OpenVINO, PP-OCR variants
  and Tesseract. Background reading uses a SQLite-backed queue that survives
  restart, recovers interrupted jobs and tries a failed page at most three times.
  Batch > Failed recognition jobs lists each failed job's page, time and reason,
  with Retry and Remove. Model comparison, image
  correction and a later result never silently replace edited text.
- Reader behavior includes low-confidence and heading review, sentence
  navigation across pages, text-to-picture and valid picture-region-to-text
  location, position-aware bookmarks, conservative table reconstruction and
  editable table review. Missing, stale or ambiguous locations fail plainly.
- Sessions can be titled, categorized, tagged, noted and favorited. The local
  library recursively lists and searches page text, metadata, tags, notes,
  bookmarks and mail fields within set limits. Search and listing read the
  rebuilt FTS5 index when it agrees with every file, and read the session files
  otherwise, with the same results. It can save collision-safely, back up selections, move
  to reversible trash, restore and make/restore verified whole-library ZIPs; a
  whole-library ZIP replaces an existing one only atomically, after a yes.
- Mail extraction is local and reviewable. Sender, signer, recipient, dates,
  amount, minimum payment, kind and category carry source text and confidence,
  can be cleared or corrected, and can select the matching page phrase for the
  focused field without closing the review. No mail action is executed.
- Export supports TXT, Markdown, HTML, DOCX, EPUB, Liblouis BRF, PNG/JPEG page
  images, images-only/searchable PDF and complete page/text archives. Reviewed
  table structure is preserved in Markdown, HTML, DOCX and EPUB, and BRF carries
  it as a linear table, one row a line with cells named by column heading.
- Watched folders stage files durably. Separate documents save after explicit
  opt-in; current-session staging never reads pages and is acknowledged only
  after a session save. Legacy and queued imports keep retry, pause and
  recovery records without changing original files.

- Optional AI assistance stays reviewable. Compare OCR results produces
  page/model/line citations; table assistance proposes structure from OCR
  geometry; handwriting, chart and diagram explanation uses an approved page
  picture; mail verification cites the exact field source; selected-library
  questions cite the saved filename and page. No answer silently replaces
  corrected text, changes table or mail fields, moves a file, pays or sends
  mail, trains on a private document, or switches providers.

The core workflow is scan, recognize, read and correct text in the native main window, then save. Each page keeps its original image and OCR separately from corrections. The product is built for local acquisition and recognition, keyboard navigation, contextual help and independent use with a screen reader.

[Scribe integration](https://github.com/Community-Access/quill/issues/3997) is the explicit online conversion option. Acquisition and OCR stay local, and every other online command is optional, confirmed and blocked in Safe Mode.

Version 1.3.0 is for Windows x64. [ARM64 is planned for a later version](https://github.com/Community-Access/quill/issues/3996).

The Batch menu adds pages from pictures, PDFs and the clipboard, and Scan > From your phone adds them from a synced phone folder or a phone over the local Wi-Fi; Batch recognizes selected or all waiting pages while the reader keeps editing. Capture from camera adds a guided camera route. The Book workflow adds named Read, Archive and Book presets, Ctrl+Shift+F5 next-page capture (F8 until 1.3.0, which is QUILL's start-selection key), Book mode for F5 and a spoken cue once the image is stored. Feeder support uses the sources the scanner reports, with optional duplex, keeps completed images if a run is interrupted, and makes F5 repeat the last feeder run until a flatbed is chosen. Ctrl+F searches corrected text across pages.

Every page read is also checked for barcodes and QR codes, locally with zxing-cpp (added for 1.0.0 on 2026-12-09). One sentence after reading says how many and what each holds; Page information lists the contents as notes. A USPS label yields its tracking number and destination ZIP code once; binary content is reported, not read out; nothing a code holds is opened, looked up or sent, and sensitive card sides are never decoded.

Perspective Connect jobs are a beta feature, off until **Scan > Scanning options > Show beta features** is checked (added for 1.0.0 on 2026-12-09, and blocked in Safe Mode). A person or an AI agent sends pictures or PDFs to QUILL Scan through Perspective Connect; Scan signs in through the browser (OAuth with PKCE, the issued client ID, a loopback return on ports 49218 to 49222), lists waiting jobs, and on **Claim and read** downloads only that job's files and reads them on this computer like any other pages. **Send text** uploads one text file of that job's corrected pages and completes the job; **Fail job** returns a reason. Nothing else leaves the computer, the sign-in is kept in Windows Credential Manager, and the shared code (`quill/core/connect`) is ready for other family apps to receive jobs of their own.

The two-sided card workflow pairs a front and back locally, with crop, border diagram and mask review. [Issue 4044](https://github.com/Community-Access/quill/issues/4044) adds an opt-in, quality-only AI check of a redacted side.

The Picture Maker (AI menu) is the family's shared window, also in QUILL Studio, QUILLPress and QUILL. It makes a picture from words with the person's own OpenAI or Google Gemini key, changes any version with OpenAI's picture editor, and checks each new version with the picture AI, which describes first and gives its verdict (Yes, Partly or No) last. Revise this copy with AI opens it with the page as version 1, and Open a picture starts from any file. A version is kept as a new page, a copy, a web tag with Short, Medium or Long alternative text (with Try again), a copy with the alternative text embedded in IPTC, XMP and EXIF for phones, a local browser page, or a video with the person's own sound file (FFmpeg). Every send is confirmed, Safe Mode refuses it all, and the source picture is never changed.
