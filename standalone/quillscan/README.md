# QUILL Scan development build

From the repository root in a QUILL Python environment with wxPython, run
`python -m standalone.quillscan.launcher`. The workspace opens without a
scanner. For acquisition, the build environment needs pneuma-pagescan 0.1.0.
Windows OCR uses the system recognition languages.

Press F4 to refresh, select an OS-recognized flatbed, and press F5 for a
300 DPI grayscale scan and offline recognition. Shift+F5 acquires the image
alone. Ctrl+E focuses editable page text. Use the page list to revisit an
earlier page. Later scans preserve edits and the original OCR separately.
Ctrl+S exports the selected page's edited text. File > Save page image exports
its PNG. Use Ctrl+Shift+S to save the entire workspace and Ctrl+O to reopen it.

F1 explains the focused control. F9 reports status. Help > Find a Setting or
Command searches the menus. About includes PageScan project and license links.

## Initial platform

Windows x64 is the initial product target.

## Verification

Run `python -m standalone.quillscan.tests.editor_smoke` in a desktop session
with an active window manager. It invokes the standalone launcher, supplies a
synthetic scanner and OCR result, and exercises two acquisitions, native
keyboard focus, clipboard editing, page switching and selection restoration.
Physical device, Windows OCR, screen-reader and installer qualification remain
tracked in #3990. No feeder, duplex or restart recovery is claimed for this slice.
