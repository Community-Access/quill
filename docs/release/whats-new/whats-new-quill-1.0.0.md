# What's new in QUILL 1.0

QUILL 1.0 is the first general release. These are the newest parts; the full release notes cover everything else.

## WordPress

- **Write and publish from QUILL.** File > WordPress > Connect a Site fetches the password with your browser. Then New Post, or Open by Web Address.
- **Ctrl+S saves on this computer only.** Save Draft to Site and Publish or Update are separate, Publish checks the page first, and nothing someone else changed is overwritten. Save Draft on a published post asks first.
- **Pictures** ask for alternative text. Scheduling and earlier versions are there too.
- **Blocks, made plain:** Next Block and Where Am I in Edit > WordPress. A block QUILL does not know goes back untouched.
- **Checking:** Check This Page with axe-core, and Check the Whole Site with safe fixes in bulk.
- **Looking after the site:** comments, categories and tags, people, menus and the Media Library.
- **The WordPress Workbench** (Ctrl+Alt+Shift+Grave, then H) runs the whole site, with a preview before every change, Ctrl+Z, Needs My Attention and F1.
- **Moving and copying:** WXR files, Copy to Site, snapshots, and a Practice Site to try it all. Six plugins, from WooCommerce to Gravity Forms.

### Forms

- **File > New Form** writes an accessible form as a short `.qaf` text document, in the language of the QUILL Accessible Forms plugin (formerly BITS Accessible Forms).
- **Tools > Forms > Fill It In Yourself** lets you tab through your own form as a visitor would, before anyone else sees it.
- Check This Form, rules read as sentences in Format > Form Rules, and saving as a web page, Word, large print or braille-ready text. Publish and Responses work with sites running the plugin.
- **Payments:** Stripe and PayPal fields, set up and verified in test mode first. Publishing checks the site is ready, and Responses show each payment. Chapter 18 of the guide walks through it.

## Scribe for Documents

- **Tools > Scribe for Documents** sends a scanned or badly made document to Pneuma Solutions, with your say each time, for Word, tagged PDF, DAISY with audio, MP3 or braille. 100 free pages; chapter 19. Six other apps use it too.

## GitHub

- **From the line you are on:** GitHub > From This Line copies a link to the line, says who changed it, opens its pull request, or starts an issue from your selection.
- **The GitHub Workbench:** one window for all of GitHub. Alt+Enter changes anything, Ctrl+Z undoes it, and Dry Run tries a command first. Help > Practice on GitHub gives you a repository to learn on.

## Say or Type a Command

- **F11:** type what you want in your own words, such as "make this bold". It does only what this window can, free and offline. If you say yes, Jev or your own AI helps when it is not sure. **What Can I Say Here? (Ctrl+Alt+Shift+F1)** lists the rest.

## AI and code

- **Choose Your AI (Ctrl+4)** lists QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex and your own key. **Which AI Am I Using (Ctrl+8)** says where your words go.
- **Do a Document Task (Ctrl+3)** gives Copilot or Codex a job with several steps, and asks before each change.
- **Project tasks,** in the Developer profile: open a folder of code, press Ctrl+3, and review every change and every command before it happens. Undo Last Agent Turn puts everything back.

## Writing

- **Ctrl+Enter** inserts a page break, as in Word. Word documents keep their page breaks now.
- **The Command Palette (Ctrl+Shift+P)** finds every menu item, recent files and open documents included.
- **Tables** you can read cell by cell, and Insert Table (Ctrl+Alt+T). **Find in Open Documents** (Ctrl+Shift+F10).

## More

- **Phonon English voices** are a one-time download of about 75 MB.
  Choose Phonon in **Speech (Offline)** and press Enter in Voices.
  Older copies work as before. The voices run offline.
  **Ctrl+Shift+PageUp** opens Progress and **Ctrl+Shift+PageDown** reports it.

**Help > What's New** (Alt+H, W) opens the full changelog. QUILL Lite has all of this too, in the same places. The full release notes: https://www.quillforall.org/docs/release1.0.0.html. The WordPress and Forms guide: https://www.quillforall.org/docs/wordpress-forms-guide.html. Stuck? Help > Get Help from Support (Ctrl+Alt+F2).

## Find a finished job

Choose a notification to read the transcript or reach the exact failed
recording or download in **Progress**. Press **Ctrl+Shift+PageUp** to open
Progress, or **Shift+F9** to review recent speech model downloads after a
restart.

## Choose where recordings and words go

Captions and offline Watch Folders can use an installed shared recording
model. An older engine you selected stays available. For automatic OpenAI
transcription, read **AI consent details** in the watch profile and agree
there. **Then make** can send transcript words to the selected AI. Preview
the action before saving.

For local speaker labels, choose **Find speakers** in **Transcribe a
Recording** (**Shift+F5**). If you used a Deepgram key in AI Hub, open
**Dictation Settings** (**Alt+Shift+F6**), press **Alt+V** and choose
**Deepgram**. Leave **Key** blank and press **Alt+S**. If a key can move,
QUILL asks before transferring it for live dictation.

## Choose the sections and format for a recording

Press **Shift+F5**, then **Alt+U** for **Output and Sections**.
Open your transcript in a new document or insert it at the cursor when
you open the result. A selection stays intact. Pick a format, use existing
chapters or find them on this computer, then choose the speaker labels
and times you want to read.

**Transcribe a Recording** is directly under **Tools > Speech**.
The offline audio or video row and the AI menu's Transcribe Audio File
open the same recording window. WordPress captions and audio transcripts
use the same local models and return to the WordPress review.

## Follow one voice in a transcript

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched. **Open Result** opens a
copy of older jobs that have no saved destination.

In **Progress** (**Ctrl+Shift+PageUp**), select a finished recording.
Press **Alt+A** for **Read Transcript**. Opening the reader leaves your
current document alone. **Open Result** still opens the result in its
usual place.

Press **Alt+N** in a read-only transcript to explore the commands.
Use **S** to skip to a change of speaker or **Alt+S** to stay with one
person. Press **W** to ask where you are. **F2** renames a speaker.
**V** controls names and **T** chooses timestamps. **Alt+A** saves
every turn in your chosen format. Timed captions keep their times.

## Choose who transcribes a recording

Use **Alt+I** to try the first minute with a model on this computer.
The preview never sends audio. In cloud setup you can keep reading the
details during Test. Removing a service returns focus to **Service**.

Press **Shift+F5**, then **Alt+V** to set up Google Gemini, OpenAI or
Microsoft Azure with your own key. Test asks before sending three seconds
of generated silence. Check the estimated cost and privacy details first.
Choose Yes or No separately for each file. A model on your computer is
still the default. Safe Mode blocks cloud transcription.

## Follow a conversation by speaker

Press **Shift+F5** and use **Alt+F** for **Find speakers**. The first time,
you can download the local models in **Speech Models** (about 42 MB).
Find speakers starts off. This editor remembers your choice. Use **Alt+H** to give the number
of speakers, from 2 to 8, or choose **Not sure**. Review the labels before
sharing, especially with three or more voices.
