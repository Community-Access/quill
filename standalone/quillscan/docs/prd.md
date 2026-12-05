# QUILL Scan product requirements

The [authoritative QUILL Scan PRD and acceptance checklist, issue 3990](https://github.com/Community-Access/quill/issues/3990), governs scope and release decisions. This repository pointer accompanies the development documentation so a reader can find the current requirements, dependencies, verification evidence and outstanding work.

The first usable workflow is scan, recognize, read and correct text in the native main window, then save. Each page retains its original image and OCR separately from corrections. The product targets local acquisition and recognition, keyboard navigation, contextual help and independent use with a screen reader.

[Scribe integration](https://github.com/Community-Access/quill/issues/3997) is the explicit online conversion option. The normal acquisition and OCR path stays local.

The initial release and merge acceptance target Windows x64 only. [ARM64 qualification for version 1.1](https://github.com/Community-Access/quill/issues/3996) is deferred.

Track x64 dependency qualification in [issue 3991](https://github.com/Community-Access/quill/issues/3991), the standalone workflow in [issue 3993](https://github.com/Community-Access/quill/issues/3993), and packaging in [issue 3995](https://github.com/Community-Access/quill/issues/3995). Record actual hardware, assistive-technology, automated and packaging evidence in the corresponding issue. Update the parent checklist only after its criteria are met.

The Batch Inbox development workflow adds local PNG/JPEG pages and recognizes selected or all waiting and failed pages. Readers can keep editing while recognition runs and inspect page-specific evidence afterward. Issue [#4040](https://github.com/Community-Access/quill/issues/4040) tracks subsequent book, feeder, assembly and searchable PDF work. Manual scanner and assistive-technology verification remains pending.

The Book workflow adds named Read, Archive and Book flatbed presets, F8 next-page capture and a spoken cue after the image is stored. Ctrl+F searches corrected text across pages. Physical scanner and live screen-reader checks remain pending.

Feeder development support uses explicit reported sources and optional duplex, streams ordered pages to bounded local storage, and retains completed images on interruption. Physical USB and network simplex/duplex, cancellation and assistive-technology checks remain open.
