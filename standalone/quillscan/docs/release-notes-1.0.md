# QUILL Scan 1.0 release notes

QUILL Scan turns paper into text you can read, correct and keep. Put a page on a flatbed scanner, press F5, and the recognized words arrive in an ordinary text editor in the main window. Scanning, recognition, editing and saving all happen on your computer. Version 1.0 is for Windows x64.

These notes say what is in 1.0, what has been tested and what has not. The user guide gives the steps for each task, and the keyboard reference lists every key. Both open from the Help menu.

## What you can do

### Scan, read and correct

- Choose a USB or network flatbed that Windows recognizes, and make it your default scanner.
- Press **F5** to scan and recognize a page, or **Shift+F5** for the image alone. Each scan adds a page; your place in the page you are reading is kept.
- Read and correct the text with your usual editing keys. **Ctrl+E** moves to it from anywhere. Each page keeps its original image and original OCR apart from your corrections.
- Use the **Edit** menu's Undo, Redo, Cut, Copy, Paste, Delete and Select All on their usual Windows keys.
- Find text across every page with **Ctrl+F**, then **F3** and **Shift+F3** for the next and previous match. Scan says the page and position of each match.
- Press **F9** for a status report, **Shift+F12** to hear the last message again, **F6** for the status items and **F1** for help on the focused control.

### Work with more than one page

- Scan a book with **F8**: Scan says when the page is stored and it is safe to turn the page.
- Capture a stack from a document feeder, one side or both where the scanner offers it.
- Add PNG or JPEG pictures you already have to the Batch Inbox and recognize them while you keep reading.
- Move, insert, replace and remove pages, with undo.
- Pair the two sides of a card and keep them marked as sensitive, so they stay on your computer.

### Choose how pages are recognized

- Pick a local OCR model in **Scan > OCR settings**: Windows OCR, the included RapidOCR PP-OCRv6 Small, Tesseract 5, and optional downloads. Optional models are fetched only after a question that names the source, size, folder and licence, and each file is checked before use.
- Compare two or more models on one page, read each result with its differences, and choose which to keep.
- Check a page's size, rotation and OCR result, rotate the working copy and retry recognition without rescanning.

### Save and share

- Save the whole document as a `.qscan` session and reopen it later, with or without a scanner.
- Export one page's text or image, the corrected text of every page, a searchable PDF, or one ZIP of every image and text version.
- Make a **Safe copy to share**: cover private details with black rectangles, remove metadata and embed alternative text you have approved.
- Write alternative text for a page image at four lengths, kept with the page.
- If Scan stops unexpectedly, the next launch offers to restore your unsaved pages. You can turn recovery copies off for documents you do not want kept in your profile.
- Keep Scan in the Windows notification area if you want it out of the way.

### Optional online commands

Nothing in this group runs by itself. A command that sends a page picture or comparison text asks first, names who receives it, and has No or Cancel as the default answer. Safe Mode turns all of them off, and the sides of a sensitive card are never sent.

- **Scribe for Documents** converts a page image or saved file to other formats with your Scribe account.
- The **AI** menu is the same as in the other QuillVille apps: **Ask** (Ctrl+6) about the selected page's text, **Which AI Am I Using** (Ctrl+8), **Choose Your AI** (Ctrl+4), and **Accounts and Usage**.
- **Ask About This Page** (Ctrl+F5) sends one typed question with the page picture to your own billing-enabled key.
- **Compare OCR Results with AI** sends only the text of an OCR comparison and asks the AI you chose to explain the differences.
- **Try online OCR**, **Suggest alt text** and **Revise this copy with AI** each send one reviewed page picture to your own billing-enabled key.

## What has been tested

- Automated tests cover the commands above with stand-in scanners, synthetic pages and stand-in online services.
- On Windows x64, the packaged build has been installed, started twice and uninstalled without error on a build machine, and has recognized a generated page with Tesseract after rotating it.

## What has not been tested yet

- **Physical scanners.** No USB or network flatbed, feeder or duplex unit has been used with this version.
- **Screen readers and braille.** No check with JAWS, NVDA or Narrator has been recorded.
- **Real online requests.** The AI commands, online OCR and Scribe conversion have only been run against stand-in services.
- **Installing over an earlier build.**

If you try any of these, please tell us what happened through the [QUILL Scan requirements issue](https://github.com/Community-Access/quill/issues/3990).

## Known limits

- Windows x64 only. [ARM64 is planned for a later version](https://github.com/Community-Access/quill/issues/3996).
- Flatbed scans are 300 DPI grayscale.
- Searchable PDF export needs Tesseract installed, and the PDF has no accessibility tags.
- A feeder's duplex pages arrive in the order the driver sends them; Scan cannot tell which side is which.
- Signing in to GitHub Copilot from inside QUILL Scan is not available.
- An AI check of a redacted card is not part of this version.

## Credits

Scanning uses PageScan, the MIT-licensed acquisition library from Pneuma Solutions. **Help > About** links to its project, licence and third-party notices, and the installed copy includes the notices for every bundled component.
