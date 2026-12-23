# QUILL 1.0.0 is here

## A writing suite for people who work by ear and by touch

*From Community Access. Free. AI only if you want it. Your documents stay on your
computer. QUILL 1.0.0 is being prepared for release.*

Picture a braille transcriber at the end of a long day. A file has arrived with no
label and no note, and she has no idea which braille code it uses. In most programs
she would guess, back-translate, get nonsense, and guess again. In QUILL she chooses
one command, and QUILL tells her the answer before she has even started guessing:
"Detected UEB Grade 2 (contracted)." She gets on with the job.

That small moment is what QUILL is for. It is a complete writing and document
program for blind and print-disabled readers, writers, students, proofreaders and
braille transcribers, and for anyone who uses the keyboard instead of a mouse. If
you work without looking at the screen, you know how most software goes: the
feature technically works, and using it wears you out.

QUILL was built the other way round. Every feature started with two questions: what
will you hear, and what will your fingers read? If a feature could not be made to
work well by ear, it was redesigned until it could, or it was left out. That is
what 1.0.0 is.

## Start here

If you read nothing else, these are the things to know:

- QUILL talks to you through your own screen reader, and also through braille, sound
  and the status line, so you always know where you are.
- Every command is on a menu, in the Command Palette (**Ctrl+Shift+P**), and on a key
  you can change. When you do not know where something lives, press **F11** and say
  what you want.
- Braille files open and save exactly as they were, byte for byte.
- Word, Markdown, HTML, PDF, EPUB and many more formats are handled the right way for
  each one, and changing a document's format really converts it.
- Dictation and reading aloud run on your own computer by default.
- AI is optional, stays silent until you set it up, and never changes your document
  without asking.
- You can write for your website, build accessible forms, and work on GitHub, all
  from the same editor.

The sections below take each of these in turn.

## It talks to you properly

Everything QUILL says goes out on four channels at once: speech, braille, sound and
the status line. Speech goes through your own screen reader, so you hear it in your
own voice at your own rate. QUILL works with JAWS, NVDA and Narrator on Windows, and
VoiceOver on macOS. While a screen reader is running, QUILL's own built-in voice
stays silent, so it never talks over you.

Sounds carry some of the meaning too, and a sound never talks over your screen
reader. Starting a selection plays a rising two-note sound, and finishing it plays
the same two notes falling. The top of a document answers with a ceiling tick and
the end with a floor thud.

QUILL also tells you things your screen reader cannot know. In an ordinary Windows
edit box, a heading is just a line and a nested list is just some dashes. So QUILL
says it for you: **"Heading 2, Installing"** when you arrive on a heading,
**"Bulleted list, 5 items"** as you enter a list, **"Level 2, 3 items"** one level
down, **"Out of list"** on the way out, and **"Table, 4 rows, 3 columns"** when you
walk into a table. This works in Markdown and HTML, for bulleted, numbered and
definition lists, and you hear the level even right after Ctrl+Home, when your
screen reader starts talking again. When you are simply reading and do not need to
hear a document's structure, each of these cues has a key that switches it off
where you are.

Tables get the same care. Inside one, the arrow keys read it cell by cell: Up and
Down go to the cell above and below and say it, and Right and Left step from one
cell to the next, so your screen reader no longer reads a whole row as one line.
Tab moves cell to cell as in Word, and adds a row in the last cell. In a rich text
document a table is a real table, one your screen reader, Word and WordPad all read
as a table, and **Insert Table** (**Ctrl+Alt+T**) makes one. It works the same with
JAWS, NVDA and Narrator, with nothing to install.

You decide how much QUILL says. There are four verbosity profiles, plus Quiet Mode
and Meeting Mode for when you need it to stop talking right now. If you missed
something, the **Spoken Echo** (**Alt+Shift+E**) keeps the last twenty
announcements in a list you can arrow through, and the Announcement Self-Test tells
you which channels actually reached you.

## The keyboard is the interface

QUILL has hundreds of named commands, and you can reach every one three ways: from
the menu bar, from the Command Palette (**Ctrl+Shift+P**), and from a shortcut you
assign. Nothing hides in a toolbar without a menu item. In the palette you can type
words in any order, or type a shortcut to find its command, and each result is read
with its shortcut, so you pick up the faster way as you go. The palette has
everything the menus have, down to your recent files and your open documents. Even
the status bar is a control panel: arrow to any cell and press Enter to act on it.

And when you know what you want but not where it lives, press **F11** and say it in
your own words: "turn it down a bit", "go to line 120", "make this bold". Say or
Type a Command does only what the window in front of you can do right now, and asks
before anything that closes, clears or stops. It is free and works offline. If you
agree, Jev, TypeSafe's decision model, or your own AI helps with the requests the
matcher on your computer cannot settle. **What Can I Say Here?**
(**Ctrl+Alt+Shift+F1**) lists everything you can ask for, wherever you are.

## Markup other people can use

QUILL helps you write HTML that works for everyone who meets it. The HTML picker
offers 111 elements and, above them, twenty whole form controls: a labelled
dropdown, a radio group in a fieldset with one shared name, a required field tied to
its hint and its error.

Here is why that matters. A dropdown on its own is only half a dropdown. The other
half is the label that is tied to it, and you cannot see that tie on screen. QUILL
writes both halves together, checks that no other field in your document already
uses the same name, and turns whatever you had selected into the label. Both pickers
search by what a thing does, so "glossary" finds a definition list, "subtitles"
finds a caption track, and "error message" finds the whole pattern for a checked
field.

## Braille files, kept exactly as they are

QUILL opens and saves `.brf`, `.brl`, `.pef` and `.ueb` files without changing
their bytes. Form feeds, line endings and layout come back out exactly as they went
in, and a round trip gives you an identical file. For a transcriber, that is what
matters most.

Text in QUILL starts in braille cell 1, not cell 2, fixing the offset that the
Windows edit controls share with Microsoft Word. Selected text shows dots 7 and 8,
so you can feel your selection again. Both fixes are on by default, because braille
readers tried them and asked for them.

Back-translation is where the story at the top of this page comes from. In most
programs you have to know a file's braille code before you can turn it back into
print, and a wrong guess gives you nonsense with no explanation. Back-Translate to
Text (Auto-Detect Code) does the guessing for you: QUILL checks the file against
every English braille code it knows and tells you the winner. Around it you also
get print-page navigation, page-by-page proofing status, layout checking, and a
report you can export.

> **QUILLBert found something.** He opened a braille file nobody had labelled,
> chose Back-Translate to Text (Auto-Detect Code), and QUILL told him what code it
> was before he had even started guessing. He has been opening mystery files ever
> since.

## Every format, handled the right way

Plain text, Markdown, HTML, Word, RTF, OpenDocument, EPUB, PowerPoint, spreadsheets,
PDF, LaTeX, CSV, JSON, XML, braille formats, and images through text recognition.
The PDF and spreadsheet readers come with every install, so a brand-new copy opens a
PDF or a spreadsheet without downloading anything first.

Press **Ctrl+B** and you get bold the right way for the document you are in:
asterisks around a Markdown selection, a strong tag in HTML, and real bold in Word or
RTF. Formatting sits beside your text as hidden codes, which is why search, spell
check, Read Aloud, bookmarks and braille all behave the same however much formatting
a document has. **Reveal Codes** (**Alt+F3**) shows every code and reads it to you
whenever you want. If you miss that feature from WordPerfect, it is back, built for
screen readers.

Changing a document's format really converts it. Format, Document Format moves the
document you are in between plain text, Markdown, HTML and Rich Text, and everything
comes with it: headings, bold, italic, underline, strikethrough, superscript and
subscript, fonts, sizes, colours, highlights, lists, links, code, quotes, alignment,
spacing, indents, named styles, page breaks, tables and images. Switch to HTML and
back a dozen times and you still have the document you started with. Rich Text is
written with Word's own styles, so a file you send opens in Word with real Heading 1
and Quote styles. And **Ctrl+Enter** is a page break, the same as in Word: a real one
in a Word or rich text document, kept when you save.

Plain text has two sensible answers, so QUILL asks which you want. It can take the
heading and bold marks off for strictly plain text, or keep them as ordinary
characters, because a text file is allowed to contain them and plenty of people keep
their notes that way.

QUILL also tells you what it cannot do. If a Word file has features QUILL cannot
carry, it names them and asks how you want to go on, and the first rich save over a
file like that makes a timestamped backup beside it. QUILL never quietly rewrites a
complex file and leaves you hoping everything survived.

## Reading, speaking and dictating

Read Aloud speaks the whole document, a section or a selection, and leaves out
Markdown punctuation so you hear words, not a string of hash marks. Voices include
Windows SAPI 5, DECtalk, eSpeak-NG, the local neural engines Piper and Kokoro, the
macOS system voice, and optional cloud voices with your own key. Audiobook and Batch
Speech turns a whole folder into chaptered audio, with real MP3 chapter markers and
the loudness that audiobook stores expect.

Dictation runs on your own computer by default. The built-in Moonshine and Whisper
need no download, and larger models such as NVIDIA's Nemotron and Parakeet and the
wider Whisper family are there when you want them. Every model is labelled
Lightweight, Balanced or High accuracy, and QUILL recommends the one that suits your
computer, with its reasons. If you already pay for a cloud speech service, OpenAI or
twelve speech providers such as Microsoft Azure and Google Cloud can do the
listening with your own account, off until you choose one and say yes. Your audio
is saved before transcription starts, so a failed transcription never costs you a
session. **Live Dictation** (**Ctrl+F11**) writes each phrase at the cursor as you
pause, in English or in Spanish.

## AI, only if you want it

QUILL's AI is optional. It stays off and silent until you set it up, and if you
never do, no menu nags you. When you do, you have plenty of choice. QUILL has a free
AI of its own, hosted by the QUILL project, with no account to make. If you already
pay for ChatGPT or GitHub Copilot, or have your own key, you can use that instead.
You can run Ollama and keep everything on your own computer at no cost, or pick
OpenRouter, where the setup chooses a free model for you and marks every free model
"Free." QUILL bundles no keys and takes no cut.

One window, **Choose Your AI** (**Ctrl+4**), lists them all, and **Which AI Am I
Using** (**Ctrl+8**) tells you in one line which one is answering. Sign out of the
one in use and nothing quietly takes its place: QUILL waits for you to choose. On
Copilot, Codex or a supported provider you set up with your own key, **Do a Document
Task** (**Ctrl+3**) works through a job with several steps, asking before each
change. Every answer is text you can read, never a chart.

If you would rather not choose for every request, Choose Your AI also offers Auto.
It is never picked for you. When you select it, QUILL chooses a ready AI that can do
each action and tells you who will receive your request before sending it. If an
ordinary request hits a connection problem, QUILL may offer one retry through
another provider, tells you where the request would go and that the provider may
count it toward limits or billing, and then waits for your yes. A document task is
never retried automatically, and a provider you chose yourself stays the one you
chose.

One rule runs through every AI feature: **the AI proposes, you decide.** Every
suggested edit stops at a review window you can judge by ear. Each change is
announced as what it is, and you can hear the sentence before and after it, so you
get the same context a sighted reviewer gets from a highlight. Nothing touches your
document until you agree, and then the change is a single undo step.

Copilot signs in with a short code your screen reader spells out, already on the
clipboard, and everything Copilot needs comes with QUILL, so there is nothing else
to install. Access and usage come from your own GitHub Copilot account; QUILL does
not provide or pay for a Copilot plan. For longer jobs, the AI Hub can keep your
sessions on your computer, so you can pick one up again later, delete it, or share a
skill. Nothing is kept or shared until you turn it on.

## For people who write code

Choose the Developer profile (Help, Feature Profiles, Switch Profile) and QUILL can
work on a folder of code with an AI: GitHub Copilot, Codex, Claude with your own
key, or Ollama on your own computer for practice. Open the folder with File, Open
Project Folder, press Ctrl+3, and say what you want done. The agent tells you its
plan first. Every change waits for you in Review Changes, one change at a time with
line numbers, and every command waits for you to allow it, with the exact text in
front of you and a plain warning when it may reach the internet or delete files.
Results come back as one sentence. One command, Undo Last Agent Turn, puts back
everything a turn changed, and coach mode lets the agent teach instead of type, for
anyone learning. Nothing moves your focus, and nothing chatters.

GitHub lives in one window, the GitHub Workbench: a tree of places, a list and
details, the way Outlook works. Your Inbox gathers what needs you. A pull request
opens as an outline you walk with the arrow keys, with its one-sentence summary,
changed files, conversations and checks. **Alt+Enter** on anything opens its
Properties, where you change what GitHub lets you change, one item or many, and
**Ctrl+Z** takes it back. Each account has a level, Read Only, Organize or Full;
Dry Run tries a command without sending it; and a practice repository with ten
lessons is one command away. QUILL Lite opens the same Workbench from its File menu.
The [GitHub Guide](../user%20guide/github-guide/github-guide.md) walks through it in
14 chapters.

Most GitHub questions start on a line of a file, so GitHub, From This Line answers
them right there: copy a link to the line that keeps pointing at the same text, hear
who changed it and open the pull request that brought it, or turn your selection
into a new issue, with a preview first. In the Workbench, Export List takes any list
with you as an Excel workbook, a CSV file or a Markdown table, and Import Issues from
a Spreadsheet and New Issues from Lines make many issues at once, after a preview
that says which rows GitHub would refuse and why.

## Your website, from your editor

Perhaps you write a blog, or post the news to your organization's website. If you
have tried the WordPress block editor with a screen reader, you know it: floating
toolbars, a canvas built for a mouse, and a lot of guessing about where you are.
QUILL gives you another way in, in the editor you already use.

Connect your site once, with File, WordPress, Connect a Site. Your browser fetches
the password for you, and Windows keeps it safe. Then write a new post, open one
that is there already, or paste the address of a page you were reading. **Ctrl+S**
only ever saves on your computer. Save Draft to Site and Publish or Update are
separate commands, and Publish checks the page for missing alternative text, vague
links and skipped headings before it asks you to confirm. Pictures ask for their
alternative text as you put them in. You can schedule a post or go back to an
earlier version, and if somebody else changed the page while you worked, QUILL will
not overwrite their work.

Ordinary writing stays ordinary: a heading is a heading and a list is a list. A
button or a set of columns is one short line you can read, and anything QUILL does
not understand is kept exactly as it was, so opening a page in QUILL never breaks
it. Check This Page checks your published page the way a visitor meets it, with a
well-known accessibility checker that comes with QUILL.

As a site grows, so does what you can do. Comments, categories and tags, people,
menus and the Media Library are lists you can arrow through. A new page can join a
menu as soon as it is published, and Replace File swaps a file that pages already
use. When you want the whole picture, the WordPress Workbench puts every site you
look after in one tree, with what needs your attention at the top. Before anything
changes, it shows you what will change and asks; **Ctrl+Z** takes a change back, F1
says what any place is for, and where WordPress cannot do something from outside,
the Workbench says so and opens the right dashboard screen in your browser. From
there you can copy content to another of your sites, export a site to a WordPress
export file, and look after a shop, events, search results, memberships and
redirects on sites that have those plugins. The Practice Site, a WordPress site that
runs only on your own computer, lets you try all of it with nothing at stake.

The commands sit where Word users would look for them, and
**Ctrl+Alt+Shift+Grave**, then one letter, reaches the everyday ones: N for a new
post, P to publish, H for the Workbench.

### Forms you can hear before anyone fills them in

Building a form usually means dragging boxes around a canvas. In QUILL a form is a
short text document: a question per line, its settings underneath, and rules that
read back to you as sentences, such as "Show Company name when Type is Business."
Start from a template with File, New Form, add questions from a list, and let Check
This Form point out a missing label or a field that says it is required only with
an asterisk.

Then choose Fill It In Yourself, and QUILL builds your form as a real window and lets
you tab through it as a visitor would, with your own screen reader, in each of its
languages. When it is right, publish it to a WordPress site running the QUILL
Accessible Forms plugin and read the responses in a list, or save it as a web page,
a Word document, large print or braille-ready text from the same source, so the
paper form and the web form never disagree.

A form can also take a payment or a donation. The Forms tools prepare Stripe and
PayPal payment fields with the same keyboard commands, and every new form starts in
test mode. Before publishing, QUILL checks that the site's payment setup is ready,
and responses and exports include each payment's status, amount and provider.
Checkout itself happens on your site, through a separately installed version of the
QUILL Accessible Forms plugin that supports payments, and the provider keys and the
money stay there. That plugin is a separate release, so make sure your site has it,
and try a test payment, before you take real money. QUILL prepares and checks the
form; it never handles the money itself.

QUILL Lite has WordPress and Forms too, in the same places. The guide
[WordPress and Forms in QUILL](https://www.quillforall.org/docs/wordpress-forms-guide.html),
and the guided lessons in Help, Tutorials, take you through both.

## Your work is safe

A writing tool that loses your work, or does something other than what it said, is
worse than none, and more so when you cannot glance at the screen to catch it.
Autosave keeps copies of your documents all the time, formatting included. A save is
either complete or not done at all, never half written. Undo survives from one
session to the next. If your screen reader stops in the middle of a session, QUILL
saves a copy of every open document straight away, then tells you what happened with
whatever can still talk.

QUILL runs on your own computer. It opens your files from your disk and writes them
back to your disk, and it does not upload your documents. Every feature that uses
the internet is optional, asks before you use it the first time, and is turned off in
Safe Mode, which starts QUILL with extensions, AI and network features all switched
off.

## Start where you want to start

The first time you open QUILL, it asks one question: what kind of writing do you do?
Your answer picks a feature profile, from Just a Text Editor through Writer, Braille
Professional and AI-Powered Author to Full QUILL. Before you choose, you hear a plain
description of what each one turns on, and you can switch profiles at any time or
turn any single feature on or off. If something you read about here is not on your
menus, choose Help, Why Don't I See a Feature?

Install QUILL with the Windows installer, unpack the portable ZIP onto a USB stick,
or take the Offline Edition, which carries every optional part inside it for a
computer with no internet connection. Once it is installed, QUILL can be your text
editor in Windows, and even open in place of Notepad if you ask it to.

Help, Release Channel lets you stay on Stable, the version we recommend, or try new
features early on Beta. QUILL saves a copy of your settings before it moves, and
coming back to Stable is the same window. Help, What's New opens the list of
everything that changed, in your browser.

## Or take the small one

Not everybody wants a writing suite. QUILL Lite is QUILL's editor on its own: about
the size of Notepad, made for screen readers, and a separate download that installs
beside QUILL with its own settings. It has the same keys, the same status bar you
can actually read, and the same help when you press F1.

One promise holds the two together: QUILL Lite is never allowed to be ahead of
QUILL. Anything QUILL Lite can do, QUILL can do too, in the same release. Both
keyboards use the keys Word, WordPad and Notepad already taught you, and QUILL
picked up the things QUILL Lite had first, including spelling suggestions that spell
themselves out as you arrow through them.

If you use both, they can share one setup. Bring My QUILL Lite Settings copies your
preferences and changed keys into QUILL, and from then on the two share your
abbreviations, dictionary, copy tray, clips and bookmarks, so a change in one is a
change in both. It tells you what it will do before it does it, and it replaces
nothing you already had.

## Thank you

QUILL is free, and the people who use it helped shape it. The ranked spelling
workflow came from a longtime Kurzweil 1000 user's side-by-side comparison. The
braille cell fix became the default because braille readers tested it and told us.
The Offline Edition works with no connection at all because someone checked that
promise instead of trusting the label.

If something surprises you, good or bad, please tell us. Choose **Get Help from
Support** (**Ctrl+Alt+F2**) on the Help menu. It opens a message to
support@community-access.org in your own mail program. A message that says "this
works perfectly" helps as much as one that says it does not.

The full QUILL 1.0.0 release notes go through the editor feature by feature, and
cover the companion apps that come with it too.
