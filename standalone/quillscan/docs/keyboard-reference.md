# QUILL Scan 1.0 keyboard reference

## The first keyboard rule

Every shortcut below is a default and can be changed in **Tools > Keyboard
Shortcuts** (`Ctrl+Alt+Shift+Space`). QUILL's menu labels and Command Palette
update when a binding changes.

Tab and Shift+Tab move among the scanner, pages, recognized text, the AI line
and status cells. Arrow keys choose a scanner or page. The recognized-text
control uses familiar Notepad-style navigation and clipboard keys.

Alt+F opens File, Alt+E Edit, Alt+V View, Alt+S Scan, Alt+T Tools, Alt+A AI and
Alt+H Help. Alt+B reaches the Flatbed scanner field, preserving Alt+F for File.

## Daily scanning and saving

| Key | Action |
| --- | --- |
| F4 | Refresh the Windows flatbed scanner list. |
| F5 | Quick scan and read one page with the configured OCR model. |
| Ctrl+F5 | Scan another page and keep the session, text focus and selection. |
| Shift+F5 | Scan and retain the image without OCR. |
| Escape | Request cancellation of the active scan or OCR. |
| Ctrl+E | Focus recognized text. |
| Ctrl+O | Open a saved `.qscan` session. |
| Ctrl+Shift+S | Save the complete editable scan session. |
| Ctrl+Shift+E | Save all page images, original OCR, corrected text and model outputs in one ZIP. |
| Ctrl+S | Save the current page's corrected text. |

## Editing and search

| Key | Action |
| --- | --- |
| Ctrl+Z / Ctrl+Y | Undo / Redo in recognized text. |
| Ctrl+X / Ctrl+C / Ctrl+V | Cut / Copy / Paste. |
| Delete | Delete the selected text. |
| Ctrl+A | Select all recognized text. |
| Ctrl+F | Find in all scanned pages. |
| F3 / Shift+F3 | Next / previous match, wrapping across pages. |
| Shift+F10 or Applications key | Open the focused control's rich context menu. |

## OCR models and comparison

| Key | Action |
| --- | --- |
| Ctrl+, | Open Preferences and the OCR Models manager. |
| Ctrl+Alt+M | Compare two or more ready local OCR models on the saved page. |
| Ctrl+Alt+T | Check or obtain Tesseract. |

The current-page submenu **Scan > Recognize current page** contains direct
routes for:

- the configured engine
- Windows OCR
- Tesseract
- RapidOCR PP-OCRv6 Small
- PP-OCRv5 ONNX
- PP-OCRv5 OpenVINO
- Granite Docling 258M

Those uncommon recognition verbs are available from the menu and Command
Palette rather than consuming short chords used by scanning.

## AI about this scan

| Key | Action |
| --- | --- |
| Ctrl+6 | Ask a conversation question about this scan and its consented facts. |
| Ctrl+Alt+F5 | Ask About This Page with a prepared page image. |
| Ctrl+Alt+C | Ask AI to explain disagreements after a local OCR comparison. |
| Ctrl+8 | Which AI Am I Using; press twice to open Choose Your AI. |
| Ctrl+4 | Choose Your AI. |
| Alt+F2 | Use My Own AI Key. |
| Alt+F5 | Use My ChatGPT Subscription. |
| Ctrl+Alt+Shift+F4 | Connect or Sign Out. |
| Ctrl+Alt+Shift+F2 | Read AI Usage. |
| Ctrl+9 | Read Web Searches Left. |
| Ctrl+Alt+Shift+K | Read or change the Privacy Agreement. |

Page questions and comparison text use explicit consent. They never silently
fall back from a local engine, and AI never applies an answer to the corrected
text without a separate user choice.

## View, commands and family tools

| Key | Action |
| --- | --- |
| Ctrl+Shift+P | Open the searchable Command Palette. |
| Ctrl+Alt+Shift+Space | Open Keyboard Shortcuts and its diagnostics. |
| F6 | Enter the focusable six-cell status bar. |
| F9 | Open the complete readable status summary. |
| Shift+F9 | Repeat the last spoken or braille message. |
| F1 | Explain the focused control. |
| Ctrl+F1 | Open this user guide. |
| Ctrl+Alt+K | Open this keyboard reference. |
| Shift+F1 | Open the QUILL Scan 1.0 release notes. |
| Ctrl+Shift+F1 | Read What's New. |

In the status bar, Left/Right and Up/Down move between cells, Home/End jump to
the first/last cell, Enter repeats one value and Escape returns to the prior
control.

## Help and release support

| Key | Action |
| --- | --- |
| Ctrl+Alt+F2 | Get Help from Support; prepare an unsent message in your mail app. |
| Ctrl+Alt+D | Save a redacted diagnostics bundle. |
| Ctrl+Alt+U | Check for a published QUILL Scan update. |
| Alt+F1 | About QUILL Scan, versions and installed license notices. |
| Alt+F4 | Close QUILL Scan. |

## Find a missing command

If the menu chord above no longer matches what the menu says, open
**Ctrl+Alt+Shift+Space**, type the command name and read the actual saved
binding. That is the source of truth for the current user on the current
computer. `Ctrl+Shift+P` is the other always-available route.
