# QUILL Scan product requirements

The [authoritative QUILL Scan PRD and acceptance checklist, issue 3990](https://github.com/Community-Access/quill/issues/3990), governs scope and release decisions. This page points a reader to it.

The core workflow is scan, recognize, read and correct text in the native main window, then save. Each page keeps its original image and OCR separately from corrections. The product is built for local acquisition and recognition, keyboard navigation, contextual help and independent use with a screen reader.

[Scribe integration](https://github.com/Community-Access/quill/issues/3997) is the explicit online conversion option. Acquisition and OCR stay local, and every other online command is optional, confirmed and blocked in Safe Mode.

Version 1.0 is for Windows x64. [ARM64 is planned for version 1.1](https://github.com/Community-Access/quill/issues/3996).

The Batch Inbox adds local PNG and JPEG pages and recognizes selected or all waiting pages while the reader keeps editing. The Book workflow adds named Read, Archive and Book presets, F8 next-page capture and a spoken cue once the image is stored. Feeder support uses the sources the scanner reports, with optional duplex, and keeps completed images if a run is interrupted. Ctrl+F searches corrected text across pages.

The two-sided card workflow pairs a front and back locally, with crop, border diagram and mask review. [Issue 4044](https://github.com/Community-Access/quill/issues/4044) adds an opt-in, quality-only AI check of a redacted side.
