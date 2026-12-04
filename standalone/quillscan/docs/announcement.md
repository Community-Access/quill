# Draft announcement for review

QUILL Scan is taking shape as a small, keyboard-first application for turning a paper page into editable text. Put a page on a flatbed, choose your scanner and press F5. The proposed workflow brings the recognized words into the main window, where you can read them with your usual text commands, correct a name or number, and keep a text copy. The original image has its own save command.

If a scan comes in sideways, you can now select it and choose **Check this page**, rotate its working copy, and try recognition again. Read the new result before deciding whether to replace your edits. The original image and its OCR stay in the session. You can also save the rotated image as a separate PNG.

The development build uses Pneuma Solutions PageScan for acquisition and QUILL's local Windows OCR integration for recognition. Early tests have exercised the editor with simulated pages and verified the native PageScan dependency on Windows x64. Physical scanner coverage, screen-reader testing and application packaging are still being qualified. We will share availability and supported configurations after those checks.

This is a review draft. It has not been published.

The Batch Inbox development workflow adds local PNG/JPEG pages and recognizes selected or all waiting and failed pages. Readers can keep editing while recognition runs and inspect page-specific evidence afterward. Issue [#4040](https://github.com/Community-Access/quill/issues/4040) tracks subsequent book, feeder, assembly and searchable PDF work. Manual scanner and assistive-technology verification remains pending.

The Book workflow adds named Read, Archive and Book flatbed presets, F8 next-page capture and a spoken cue after the image is stored. Ctrl+F searches corrected text across pages. Physical scanner and live screen-reader checks remain pending.
