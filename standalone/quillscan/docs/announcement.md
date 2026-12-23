# QUILL Scan announcements

## QUILL Scan 1.3.0: The scanner can sleep

A listener wrote to us with a simple request. She had a PDF saved on her
computer, and she wanted to read it in QUILL Scan without first switching on a
scanner. It sounds small. It turned out to be the question that shaped this
whole release: if the page is already here, why wait for the hardware?

So in QUILL Scan 1.3.0, the scanner can sleep. A PDF, a password-protected PDF,
a picture, a multipage TIFF, a text or Markdown file, a saved QUILL Scan
session or a Kurzweil 1000 document all open straight away, with nothing
plugged in. Your scanner still matters the moment paper reaches the glass. It
just no longer gets a vote when the paper is already on your computer.

Once the files were flowing, the next question was the work people do over
and over. Scanning a book is not the same job as opening the post, and opening
the post is not the same job as filing an archive. Scanner profiles now
remember the whole job: where the pages come from, the resolution and colour,
both sides or one, the countdown, how a book spread is split, the reading
language and more. Pick Book, Mail Sorter, Timed Flatbed or one of the other
built-in profiles, or make your own, and Scan sets itself up the way that job
needs. When a feeder can only scan one side, Scan tells you when to turn the
stack over, and if the two passes do not match up, it says so rather than
guessing at the order.

Reading flows more naturally too. Sentences carry on across the end of a
page, and a bookmark remembers the very words you marked, not just the page.
You can jump from words in the text to where they sit on the page picture. A
simple table can be checked cell by cell, with its headers and merged cells
kept. And a letter can be read as mail: the sender, the recipient, the dates,
the amount due and the minimum payment are gathered beside the exact words
they came from, for you to review. Scan never pays, files or forwards
anything.

Then there is somewhere to keep it all. The new session library is a
searchable shelf on your own computer, with notes, tags, favourites and
bookmarks, a trash you can restore from, and a backup of the whole library
that you can restore in one go. When you want the words somewhere else, export
them as plain text, Markdown, HTML, Word, EPUB, braille-ready BRF, PDF, page
pictures, or a complete set of every page and its text.

AI joins as a careful second reader, never as a replacement for your own
judgement. Ask it to point out the words the reading models disagreed on,
suggest a table's structure, explain handwriting, a chart or a diagram, check
mail fields against the page, or answer a question from the saved sessions you
choose. Before anything leaves your computer, Scan names what it would send
and asks first, unless you have told it to stop asking. Sensitive card sides
stay on your computer. And an answer never changes your corrected words, your
tables, your mail fields or your library on its own.

This release owes special thanks to **Stephen (Steve) Clower** and the Dotted
Page project, whose work gave us an important comparison for how QUILL Scan
should behave and feel. The new features are QUILL's own work. The
[QUILL Scan release notes](release-notes-1.0.html), the [QUILL Scan user
guide](userguide.html) and [What's new in QUILL Scan](CHANGELOG.html) tell the
complete story.

## 1.1: the letter that was almost lost

*An announcement of QUILL Scan 1.1 from QUILLbert, QUILLBee and the North Pole crew.*

Three days after QUILL Scan 1.0 arrived at the North Pole, the letters were flying through the workshop. Santa was reading faster than he had in years. Then Pip the post elf counted the stack.

“Three hundred and twelve letters in,” said Pip. “Three hundred and eleven read.”

One letter was missing, and nobody had thrown it away. Scan had looked at it, decided it was blank, and quietly skipped it, the way it skips the empty back of a sheet from the feeder. QUILLBee found the sheet still on the tray. It was from a girl called Wren, who had written her whole letter in yellow highlighter, because yellow was her favourite colour, and numbered the page in the corner in very faint pencil.

> “A page with something on it should be read,” said QUILLbert. “And a page Scan calls blank should say why.”

That is QUILL Scan 1.1.

### Wren’s letter is read

Scan 1.0 decided a page was blank from a small grey copy of it, and a small grey copy can lose a yellow highlight, a single faint line or a page number in the corner. Scan 1.1 checks the whole original page instead, every colour and the margins included, and skips only a sheet that is white throughout. When in doubt, it keeps the page and reads it. Wren’s letter came through on the first try.

Because Scan now errs on the side of reading, a shadow or a speck of dust can keep an empty sheet too, so Pip now checks the page count after a feeder run. **Page > Arrange > Undo last arrangement** still brings back a page that was skipped, and **Scan > Scanning options > Skip blank pages** turns skipping off. Off now really means off: every page is read by your reading model, even one that looks blank, and if the reading finds no text, Scan says so and why. (In 1.0, a page that looked blank was kept but still not read.)

### The scanner that only saw snow

The next morning, the old workshop scanner in the mailroom started handing back nothing but white. Every page, blank. Scan said “Page 1 looks blank”, and in 1.1 it says one thing more: which check judged it, Scan’s own blank check, before the reading model ever ran, and where to find out more.

QUILLBee pressed **Ctrl+Shift+B** for **Read > Diagnose blank page**. The report gave her the facts: the picture’s size, colour mode and resolution, the darkest, brightest and average value of each colour channel, how much of the picture was darker than the blank limit and how much was dark enough to be ink, where the page had come from, and which reading model had been chosen and never ran. This picture was white from edge to edge. The paper had words on it; the picture the scanner sent did not. So the report said what to try: test the scanner’s Windows driver in Windows Scan or Windows Fax and Scan, close the maker’s own scanning program, check the cable and the driver, and in the meantime scan with the maker’s software and bring the pages in with **Add files**.

The report has buttons too. **Read it anyway** reads a skipped page with the blank check ignored. **Turn off Skip blank pages** does what it says. **Copy** and **Save report** keep the words, and **Save diagnostic files** writes the report and its measurements to a folder for whoever is helping you, with the page picture only if you check the box for it. Nothing is sent anywhere.

### Another way to the mailroom scanner

The report had one more suggestion: some scanners also offer a TWAIN driver, and a scanner whose usual Windows driver sends white pages may do better through it. In 1.1, **F4** also asks the 64-bit TWAIN Data Source Manager on your computer which TWAIN sources it has, and lists them after your WIA scanners, marked “(TWAIN)” when a scanner appears both ways. (Since 1.3.0 the two rows read “(TWAIN driver)” and “(Windows scanning, WIA, recommended)”.) A TWAIN source is never chosen for you; pick it with **Alt+C** and the arrows. It scans one greyscale page at 300 DPI from the glass.

Only 64-bit sources work, and Scan installs no scanner drivers, so without
them no TWAIN rows appear. Your WIA scanner works exactly as it did in 1.0.

### Smaller gifts in the sack

- **Add files** has a key. **Ctrl+Shift+O**, in the **Batch** menu, opens the file picker for pictures and PDFs from anywhere in Scan, as many as you like at once. Pip used it for the mailroom pages while the scanner was being looked at.
- **The status window (F9) is a real window.** It names the reading model you chose and the one that read the selected page, or says that none did because the page was judged blank first. Its **Copy Text** button puts that page’s words on the clipboard.
- **Granite Docling installs in one step**, on Windows x64. In **Read > Reading models and settings**, select Granite Docling 258M and choose **Install Granite Docling** (**Alt+S**). Scan checks for 12 GB of free space first, and suggests RapidOCR if there is not room. It installs only CPU-only software, from a fixed list, with every file checked against its checksum, and nothing for a graphics card is downloaded. A Docling you installed yourself still comes first. Pictures inside a page now come back as a short marker rather than thousands of characters of encoded data.
- **Save as searchable PDF never replaces a file it was not told to.** If a file of the same name appears in the folder while Scan is still reading the pages, Scan says “PDF not saved” and why, rather than writing over it.
- **Steadier keys and help.** In the status bar (**F6**), the arrow keys stay in the bar at either end, and the numeric keypad’s arrows, Home and End work there too. **F1** no longer heads a control with a toolkit word such as “searchCtrl”. And a damaged saved window size no longer stops Scan from starting.

Wren’s letter, by the way, asked for a yellow bicycle. The elves are on it.

### Get QUILL Scan 1.1

QUILL Scan 1.1 is for Windows 10 or later, 64-bit, as an installer or a portable ZIP, and both are signed. To update, run the 1.1 installer over your copy of 1.0; for the portable ZIP, extract it to a new folder and copy your old `data` folder into it. Every letter, recipe and wish list is still read on your own computer, and nothing goes online unless you ask. Pages can come from a scanner, a camera, your phone over your own Wi-Fi, or files you already have. The optional AI commands use your own API key, and Safe Mode turns them off. Scanning is powered by PageScan, the MIT-licensed acquisition library from Pneuma Solutions. The [release notes](release-notes-1.0.html) give the full tour, the [user guide](userguide.html) walks through every task, and the [keyboard reference](keyboard-reference.html) keeps every key in one place.

## The 1.0 announcement: the Twelve Days of QUILLMas

*How QUILL Scan 1.0 came to the North Pole, told on 10 December 2026. Some keys and commands have changed since; the keyboard reference has the current ones.*

Santa’s vision is not what it used to be. The cookies are still easy to find, and the sleigh is doing wonderfully, but the letters from boys and girls have become a little hard to read.

An elf usually volunteers to read aloud. Then three thousand letters arrive before breakfast, and somebody asks what “handwriting” means in nineteen languages.

QUILLbert looks at the paper stack. QUILLBee finds the scanner.

> “Put one here, Santa. Press F5. Now press Ctrl+E. The paper stays paper. The words become yours.”

### The twelve days of QUILLMas

**On the first day**, Scan opened, found the workshop scanner and, since it was the only one, made it Santa's default without being asked. Santa laid down one letter and pressed F5 to scan and read it. A letter that was really a bill came with a short summary first: who it was from, the date and the amount due, and Save suggested a name from it. Ctrl+E took him straight to the words. For a drawing with no words at all, Shift+F5 kept the picture alone. Every page kept its original picture and its first reading, safely apart from anything Santa changed.

**On the second day**, Santa corrected a *kitten* that had been read as a *mitten*. The **Edit** menu had Undo, Redo, Cut, Copy, Paste, Delete and Select All on the keys his fingers already knew. Ctrl+F found “pony” in every letter at once, and F3 and Shift+F3 walked through the matches, saying the page and position of each. **Return from document match** put him back where he had been reading. F7 went straight to the next line the reading model had been unsure of, Ctrl+F7 spelled a word letter by letter so *rn* could be told from *m*, and F11 jumped from heading to heading. When a key could not do its job, Scan said why.

**On the third day**, a letter arrived upside down. Scan noticed, turned it the right way up and read it, and said so. A blank back from the feeder was skipped, with undo, and a page with its edge cut off came with a hint about which way to move it. For the one Scan could not guess, QUILLBee chose **Page > Check this page**, then **Rotate 180 degrees**, then **Read this page again**, and Santa read the retry before deciding whether to replace his own corrections. **Undo rotation** and **Reset orientation** stood by in case she turned one too far. The original stayed exactly as the child had drawn it, including a snowman who stood on his head on purpose.

**On the fourth day**, QUILLbert opened **Read > Reading models and settings**. Windows OCR read at the desk. RapidOCR PP-OCRv6 Small came in the box and needed no graphics card. **Get Tesseract** checked the installer and brought in Tesseract 5 for a letter in another language. Two PP-OCRv5 models, ONNX and OpenVINO, waited as optional downloads. Each asked first, naming its source, size, folder and licence, and every file was checked before it was used. A download could be cancelled, resumed or removed. An elf who had installed Docling himself could try Granite Docling on a page full of tables. When a page read poorly, Scan could try a compatible second model; the user guide explains the current limits. To try any ready model on one page, QUILLbert opened the page's context menu and chose **Read this page again with**. For one stubborn page, **Read > Compare reading models on this page** let two or more models read it side by side, with the time, confidence and line differences of each. The words changed only when Santa chose **Use This Result**, or took one line at a time, and the comparison was saved with the session. Every one of them read the page in the workshop and sent it nowhere.

**On the fifth day**, three thousand letters arrived before breakfast. Santa saved the workshop scanner as his **Book** preset, and F8 scanned a bound wish book page after page; with **Book mode** on, plain F5 did the same. Scan said when each page was stored and safe to turn. The **Read** and **Archive** presets waited for other jobs. **Scan from feeder** took a loose stack, one side or both, and kept the finished pages when a run was interrupted, and after that F5 ran the feeder again. The **Batch** menu read the pictures and PDFs the post elves had already saved, while Santa kept reading, and **Review batch pages** told him how each one had gone. Escape stopped whatever was running.

**On the sixth day**, an elf dropped the stack. Santa moved pages back into order, inserted the one found under the sleigh, replaced a smudged one, rescanned another and removed a grocery list, with up to 64 steps of undo. Ctrl+Shift+S put every page, picture and correction into one scan session, and Ctrl+O brought them back after supper, with no scanner switched on. When a reindeer tripped over the power cord, the next launch offered to restore the unsaved pages. For the most private letters, **File > Export > Recovery checkpoints** turned the recovery copy off.

**On the seventh day**, Santa kept his treasures. Ctrl+S saved one letter's corrected words. **Save original page image** kept the picture as it was scanned, and **Save working image copy** kept it the way Santa had turned it. **Save all text** gathered every letter into one file. **Save as searchable PDF**, now **File > Export as PDF**, made a book of them, once Tesseract was installed. **Save all pages and text** packed everything into one ZIP, with a manifest for the archive elf, and Ctrl+Shift+Q opened every letter's words in QUILL.

**On the eighth day**, the elves wanted to share a drawing of a turnip. **Alternative text for page image** let Santa describe it at four lengths, Concise, Short, Medium and Long, all kept with the page. **Suggest alt text** asked once, drafted all four and never replaced the words Santa had reviewed. When the picture changed, Scan flagged the description for another look. For a photo of the reindeer, **Describe this page** (Ctrl+D) said what the picture showed, and **Copy picture with description** asked how to copy it, then put the photo into an email with its description as alt text. **Safe copy to share** made a new PNG or JPEG, covered the return address with a black rectangle, removed the hidden details from the file and carried the description Santa had approved.

**On the ninth day**, Mrs. Claus renewed her sleigh licence. Santa scanned the front and the back and paired them as one sensitive card. He cropped each side by percentages and read the local border diagram to check the framing. Scan suggested a crop and a mask region, Santa decided, and the pair went out as one PDF. Was the picture any good? **Check redacted copy with AI** painted the accepted masks solid black, or hid everything inside the card's borders, showed Santa exactly what would leave the workshop, and sent each side only when he said yes. "Upright, all four corners, a little glare on the left," came the answer, and not one word about who Mrs. Claus is or whether her licence is real. That stays her business.

**On the tenth day**, Pip the post elf was out on the sleigh route with nothing but a phone, and the letters kept coming. Back at the workshop, QUILLBee chose **Scan > From your phone > Receive over Wi-Fi**, and a little square of black and white dots appeared under an address. Pip pointed the phone's camera at the screen, VoiceOver said it had found a link, and one double-tap opened a page called **Send to QUILL Scan**. **Take photo or choose files**, then **Send**: "3 pages sent to QUILL Scan. You can send more." At Santa's desk, the letters arrived and were read before Pip had put the phone away. No app, no account, no cloud, only the workshop Wi-Fi and a code that changed every time the window opened. The photos Pip's phone saved to the workshop's iCloud folder turned up too, because **Scan > From your phone > Phone folder** was watching it. Then Santa held a postcard up to the laptop's camera. **Capture from camera** told him "Move the page left", then "Hold still", and the picture took itself with the click of a real camera shutter. For the Christmas card, **Face in View** said "Face centered", took Santa's selfie and saved it in Pictures, Selfies. It knew where his face was, and never whose. The elves were not surprised. Everyone knows who he is.

**On the eleventh day**, some jobs needed help from outside, and each one asked first. **Scribe for Documents** named the file and the service before converting it. **Try online OCR** showed Santa the exact picture, waited for his yes, set the new reading beside his own words and changed nothing until he chose. **Revise this copy with AI** took a cocoa stain off a recipe card and handed back a separate candidate to compare, save or discard. The **AI** menu, the same one as in the rest of QuillVille, had **Ask** (Ctrl+6) about the words of a letter, never its picture, and **Ask About This Page** (Ctrl+F5) for one question about a wax seal. **Which AI Am I Using** (Ctrl+8) named the helper on duty and **Choose Your AI** (Ctrl+4) changed it. Each said who would receive what, No was always the default, and Safe Mode turned every one of them off.

**On the twelfth day**, the elves misplaced the instructions under a tray of gingerbread. F1 explained the focused control, and Ctrl+F1 opened the user guide. Find a Setting or Command, on Ctrl+Shift+P since 1.3.0, searched every command by name. F9 gave the status report, Shift+F12 repeated the last message in speech and braille, F6 moved between the scanners, the pages, the words and the status items, and Shift+F10 opened the menu for whatever had focus. **Help > Check this PC** listed everything Scan had found on the workshop computer. QUILLBee put the [keyboard reference](keyboard-reference.html) beside the [user guide](userguide.html), where the next elf on duty could find them, and chose **View > Minimize to tray** to tuck Scan into the notification area for the night.

### And on Christmas Eve: Mrs. Claus makes a card

Mrs. Claus wanted a holiday card that everyone could enjoy: the elves who see it, the reindeer who hear it, and the penguins who read it in braille. She pressed **Ctrl+Alt+Shift+J** for **AI > Picture Maker** and typed: "A warm watercolour holiday card: Santa and Mrs. Claus sit side by side in a red sleigh full of presents, pulled by reindeer over a snowy village at night, with the words Happy Holidays from the North Pole across the top." She approved the request, and the card arrived as Version 1. Scan checked it straight away with a different AI: "Yes. Santa and Mrs. Claus sitting together in a red sleigh filled with presents, pulled by four reindeer across a starry night sky."

Then she went to fetch the cocoa.

Rudolph, who had been watching, typed "Give everyone in the sleigh a big curly mustache" and chose **Revise this copy**. Version 2 was checked as soon as it arrived: "Partly. Both have been given big, curly mustaches. There are also stuffed animals and toys in the sleigh that do not have mustaches." The teddy bear had escaped.

![Version 2 of the card: Santa and Mrs. Claus in the sleigh, both now wearing big curly mustaches. A teddy bear among the presents has none. Across the top: Happy Holidays from the North Pole.](announcement-card-rudolph.jpg)

Mrs. Claus came back, heard the check, and did not laugh, or not for long. She typed "Remove the mustache from Mrs. Claus only. Santa keeps his. Change nothing else." Version 3 arrived with her face clean-shaven and Santa still magnificently curled.

![Version 3 of the card: Mrs. Claus is clean-shaven again, and Santa keeps his curly mustache. Across the top: Happy Holidays from the North Pole.](announcement-card-fixed.jpg)

Here the elves learned something. The first checkers, asked whether the mustache had gone, looked for a mustache and found one that was not there. So QUILL's check now describes the picture first, assumes nothing, and gives its verdict last, and Gemini answered: "Mrs. Claus sits beside him with a smiling face that has no mustache. Verdict: Yes." A check is one AI's opinion, so when it matters Mrs. Claus checks again with another AI, or chooses **View in browser** and asks an elf who can see.

Then she finished the card. **Picture tag and alt text** drafted Short, Medium and Long descriptions; she chose **Try again** once, kept the Short one, picked a width of 800 and chose **Copy tag** for the North Pole website. **Save with description** wrote the words inside a copy of the picture, so when she sent it to her sister's iPhone, VoiceOver read the card aloud. Finally she recorded a greeting as an MP3, chose **Make a video with this picture**, added a slow zoom, and had a holiday video ready for YouTube before the cocoa was cold. **Add as a page** kept the card in Scan with everything else.

On Christmas Eve night, one last job arrived without any paper at all. Taylor's assistant had sent a page through **Perspective Connect** with a note: "Please read this for me." QUILLBee had already checked **Show beta features** in **Scan > Scanning options**, so **Scan > Perspective Connect jobs (beta)** was in the menu. She signed in once in the browser, arrowed to the job, read its instructions and chose **Claim and read**. The page arrived and was read like any other. She fixed one word, chose **Send text to Perspective Connect (beta)**, and the text went back to Taylor with the job marked complete. Only that job's page came in, and only its text went out.

Rudolph has been given a different job for next year.

From the whole QUILL workshop: happy QUILLMas, readable letters and safe travels to Santa, QUILLbert, QUILLBee and the whole North Pole crew.
