# QUILL Scan 1.0 release notes

Paper, meet words. QUILL Scan 1.0 turns the page on your scanner into text you can read, correct and keep, with a screen reader, a braille display or your own eyes. Lay a page on the glass, press **F5**, press **Ctrl+E**, and you are reading. Scanning, recognition, editing and saving all happen on your own Windows x64 computer, and nothing goes online unless you ask it to and say yes.

This is the first release, and it is a big one. Here is the tour. The user guide walks through every task step by step, and the keyboard reference lists every key; both open from the Help menu.

## Read your first page in three keys

- **F5** scans and recognizes a page. **Shift+F5** captures the picture alone.
- **Ctrl+E** takes you to the text, in an ordinary editor where your usual reading and editing keys just work.
- **Ctrl+S** saves the page's text. Every page keeps its original picture and original reading safely apart from your corrections, so you can never lose either.

Choose a USB or network flatbed that Windows knows about, make it your default, and Scan remembers it next time.

## Correct and find like you would anywhere else

- The **Edit** menu has Undo, Redo, Cut, Copy, Paste, Delete and Select All on the keys your fingers already know.
- **Ctrl+F** finds a word across every page at once. **F3** and **Shift+F3** walk through the matches and say where each one is, for example "Page 3, match 2 of 7."
- **F9** reports the status, **Shift+F12** repeats the last message, **F6** reaches the status items and **F1** explains whatever has the focus. Every command answers, even when it cannot run, so you are never left wondering.

## Take on the whole stack

- **Books:** press **F8** for each page. Scan tells you when the page is stored and it is safe to turn.
- **Feeders:** capture a stack from a document feeder, one side or both.
- **Pictures you already have:** drop PNG and JPEG files into the **Batch Inbox** and let Scan read them while you carry on reading.
- **Tidy up:** move, insert, replace, rescan and remove pages, with undo for every step.
- **Upside down? Off-center?** Check a page, rotate the working copy and read it again without rescanning. Your corrections stay put.

## Pick the reader that suits the page

Open **Scan > OCR settings** and choose who reads your pages: Windows OCR, the built-in RapidOCR PP-OCRv6 Small, Tesseract 5 with its huge range of languages, or an optional extra model. Optional models download only after a question that tells you exactly where they come from, how big they are and where they go, and every file is checked before it is used. They all read on your computer.

Not sure which is best for a tricky page? **Compare OCR models on this page** lets two or more read it side by side, shows you where they disagree, and lets you keep the reading you like.

## Keep it, share it, never lose it

- Save the whole document as a `.qscan` session and reopen it any time, scanner or no scanner.
- Export a page's text or picture, the corrected text of every page, a searchable PDF, or one ZIP with every picture and every version of the text.
- **Safe copy to share** covers private details with solid black, strips hidden file details and can carry alternative text you have approved.
- **Alternative text for page image** lets you describe a picture at four lengths, kept with the page.
- If the power goes out mid-stack, the next launch offers to bring your unsaved pages back. For documents you would rather not keep a recovery copy of, switch recovery copies off.
- Tuck Scan into the Windows notification area when you want it out of the way.

## Cards, front and back

Scan a driver's licence, a membership card or an insurance card on both sides and pair them as one sensitive card. Rotate and crop each side, check its framing with a local border diagram, cover private details with suggested masks and export the pair as a PDF, all on your computer.

New in 1.0: **Check redacted copy with AI** asks whether the picture came out well (upright, corners in frame, no glare, no blur) after hiding the private parts. Send the side with its solid black masks, or only the card's borders with everything inside painted out. You see the exact picture first and choose Send. The answer is about picture quality only, never about whether a card is genuine.

## Help from outside, only when you ask

Nothing in this group runs by itself. Each command shows what would be sent and who receives it, Cancel or No is always the default, and Safe Mode turns them all off.

- **Scribe for Documents** converts a page or saved file to other formats with your Scribe account.
- The **AI** menu matches the rest of QuillVille: **Ask** (Ctrl+6) about the page's text, **Ask About This Page** (Ctrl+F5) about its picture, **Compare OCR Results with AI**, **Which AI Am I Using** (Ctrl+8), **Choose Your AI** (Ctrl+4) and **Accounts and Usage**.
- **Try online OCR**, **Suggest alt text** and **Revise this copy with AI** each send one reviewed page picture to your own billing-enabled API key.

## Good to know

- QUILL Scan 1.0 is for Windows x64. [ARM64 is on the way in a later version](https://github.com/Community-Access/quill/issues/3996).
- Flatbed scans are 300 DPI grayscale, the sweet spot for reading text.
- Searchable PDF export uses Tesseract, so install it from **Scan > Get Tesseract** first.
- With a duplex feeder, pages arrive in the order your scanner's driver sends them.
- The AI commands use your own API key, chosen in QUILL's **Choose Your AI**.

## Thank you

Scanning is powered by PageScan, the MIT-licensed acquisition library from Pneuma Solutions. **Help > About** links to its project, licence and third-party notices, and the installed copy carries the notices for every bundled component.

Happy scanning.
