# QUILL Scan product requirements

The [authoritative QUILL Scan PRD and acceptance checklist, issue 3990](https://github.com/Community-Access/quill/issues/3990), governs scope and release decisions. This page points a reader to it.

The core workflow is scan, recognize, read and correct text in the native main window, then save. Each page keeps its original image and OCR separately from corrections. The product is built for local acquisition and recognition, keyboard navigation, contextual help and independent use with a screen reader.

[Scribe integration](https://github.com/Community-Access/quill/issues/3997) is the explicit online conversion option. Acquisition and OCR stay local, and every other online command is optional, confirmed and blocked in Safe Mode.

Version 1.0 is for Windows x64. [ARM64 is planned for version 1.1](https://github.com/Community-Access/quill/issues/3996).

The Batch menu adds pages from pictures, PDFs and the clipboard, and Scan > From your phone adds them from a synced phone folder or a phone over the local Wi-Fi; Batch recognizes selected or all waiting pages while the reader keeps editing. Capture from camera adds a guided camera route. The Book workflow adds named Read, Archive and Book presets, F8 next-page capture, Book mode for F5 and a spoken cue once the image is stored. Feeder support uses the sources the scanner reports, with optional duplex, keeps completed images if a run is interrupted, and makes F5 repeat the last feeder run until a flatbed is chosen. Ctrl+F searches corrected text across pages.

Every page read is also checked for barcodes and QR codes, locally with zxing-cpp (added for 1.0.0 on 2026-12-09). One sentence after reading says how many and what each holds; Page information lists the contents as notes. A USPS label yields its tracking number and destination ZIP code once; binary content is reported, not read out; nothing a code holds is opened, looked up or sent, and sensitive card sides are never decoded.

The two-sided card workflow pairs a front and back locally, with crop, border diagram and mask review. [Issue 4044](https://github.com/Community-Access/quill/issues/4044) adds an opt-in, quality-only AI check of a redacted side.

The Picture Maker (AI menu) is the family's shared window, also in QUILL Studio, QUILLPress and QUILL. It makes a picture from words with the person's own OpenAI or Google Gemini key, changes any version with OpenAI's picture editor, and checks each new version with the picture AI, which describes first and gives its verdict (Yes, Partly or No) last. Revise this copy with AI opens it with the page as version 1, and Open a picture starts from any file. A version is kept as a new page, a copy, a web tag with Short, Medium or Long alternative text (with Try again), a copy with the alternative text embedded in IPTC, XMP and EXIF for phones, a local browser page, or a video with the person's own sound file (FFmpeg). Every send is confirmed, Safe Mode refuses it all, and the source picture is never changed.
