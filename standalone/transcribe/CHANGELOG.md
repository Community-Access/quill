# Changelog -- QUILL Transcribe

All notable changes to QUILL Transcribe are recorded here. The fuller version
lives in `docs/CHANGELOG.md` (and its HTML and EPUB twins) and ships with the
app.

## 1.0.0 - not yet released

- **Use a key another QUILL app has.** When the key you choose for dictation
  already belongs to a QUILL app, QUILL Transcribe now says which app and which
  command use it and lets you choose **Use This Shortcut Anyway** or **Choose
  Another Key**. It used to refuse. If Windows will not give it the key, you keep
  the one you had. Set Up no longer suggests Ctrl+Alt+PageUp, which JAWS uses for
  its speech rate.

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F12) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.
  Restore is not on Ctrl+Shift+F11 here, because that is Switch Dictation Language.

- **Insert your abbreviations and clips by voice.** "QUILL insert abbreviation
  sig" and "QUILL insert clip 3" (or a clip's name) type your Quill Inkwell
  abbreviations and clip slots into the program you are dictating into, whether
  or not Inkwell is running. Fields are asked out loud; nothing is typed when
  nothing matches. On the Options menu: Insert Abbreviations and Clips by Voice.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

Testing rebuild: **1.0.0 (build 3)**. The packages have not been published
yet. 1.0.0 is the first public release, planned for 1 November 2026, so
everything here is new in it, including what the first test builds already
did. This is the short list, grouped by area in the same order as
`docs/CHANGELOG.md`, which has the detail.

### Keys (2026-12-14)

- **Find a Setting or Command is on Ctrl+Shift+P**, the key that opens the Command Palette in every QUILL app; it was Ctrl+Alt+Shift+S. **Practice Dictation**, which had Ctrl+Shift+P, is now Ctrl+Alt+P, P for practice.
- **Resume Key's menu letter is E** (Alt+F, then E). It shared U with Transcriptions on This Computer, so Alt+F, U cycled between the two instead of choosing one.

### AI menu (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.

### Since build 3 (2026-10-31)

- **A second sound scheme: VS Code Signals** (2026-11-02). QUILL Transcribe
  plays the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and QUILL Transcribe
  plays it from the next time it starts. Anything it has no sound for stays
  quiet, or is spoken instead.
- **Speakers, sections and summary** (2026-11-01). Speakers, Sections and
  Summary... on the AI menu (Ctrl+F3) has GitHub Copilot or Codex read a transcript as
  text, name the speakers where the words make it clear, add headings, and
  finish with a summary and an action list. You read the whole result before
  it goes into Review Dictation, as one change Undo Change takes back. Only
  text goes; your voice never does.

- **Its own AI menu, and its own sign-in** (2026-11-01). QUILL Transcribe
  has an AI menu: Choose Your AI (Ctrl+Shift+F8), Which AI Am I Using
  (Ctrl+F8; twice opens Choose Your AI), Ask (Ctrl+Shift+8), AI Usage and
  the account rows, and an AI line in its window. It signs in to ChatGPT as
  QUILL Transcribe and no longer uses QUILL's sign-in; Review Dictation says
  so once, the first time it needs a plan you have not signed in to.

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Transcribe does not itself expose GLOW. Its exact source, and
  that of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Sharp text at any display scaling** (2026-10-31). QUILL Transcribe now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702).
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so QUILL Transcribe's third-party notices list it.

### Dictating into other programs

- The first release: dictation into the program you are using, locked to the
  field you started in, paused and held when the focus moves, with QUILL's own
  local speech models, a tray menu, setup, and Transcribe a Recording.
  Password fields, programs running as administrator and QUILL's own windows
  are refused with a sentence that says why.
- The start and stop key is Alt+Shift+Backslash from the start, chosen in
  **File > Start and Stop Key...** (Ctrl+Alt+Shift+D), and every key box has
  Record Key. Three more optional keys: Dictation Status, Resume and Discard
  Held Words.
- Hold the key to talk, and the wake phrase "Quill dictate", both off until you
  turn them on.
- Programs dictation never types into (More Dictation Settings, Alt+N).
- A user guide section on the programs it has been tested with.

### What you hear, and what is typed

- Your screen reader no longer says "c" with each phrase; with phrase feedback a tone or nothing,
  no "period" either. The same phrase said twice is written twice.
- A soft tick while a phrase is still being worked on, after the first second,
  and "Still working on that phrase." once a session after four.
- A calmer spoken preview, dictation on your braille display, and Dictation
  Status (Alt+F9).
- Emoji and rarer characters are typed whole.

### Commands, spelling and correcting

- The command word ("QUILL scratch that"), command mode, the Command Key and
  Speak a Command (F11).
- Spell an address across pauses; a Markdown link by voice.
- "insert snippet", "insert abbreviation" and "paste clip" work in any program,
  with snippet blanks asked for by voice.
- "What can I say" is a spoken answer while dictating.
- Correcting in another program ("correct that", "replace ... with ...",
  "change that to", "delete last sentence"), with a second opinion from the
  other built-in engine.
- Dictation profiles (Ctrl+Shift+F), bold and italic by voice, fixing it when
  you correct yourself, and a dictation style.

### Review and polish

- Review Dictation (Shift+F4, "QUILL review that"), and polishing with AI only
  when you ask.

### Your words, settings and history

- Dictation settings shared with the family (Alt+Q in More Dictation
  Settings); the word list's new home; Import and Export in My Words and
  Phrases; backslashes in your phrases kept.
- The editors' dictation keys work here: Ctrl+F11, Alt+Shift+F6, Alt+Shift+F10
  (My Words and Phrases, new here), Ctrl+Shift+F11 (Switch Dictation Language,
  new here) and Shift+F5. Ctrl+D, Ctrl+, and Ctrl+O still work.
- Recent Phrases (Shift+F11), words that could not be typed kept until you
  type or discard them, and a dictation history that is off unless you turn
  it on.

### Models, microphone and speech providers

- Choose Model and Choose Microphone; the model you chose is the one that runs.
- Recommended for this computer, with tiers (Lightweight, Balanced, High
  accuracy), from tests on real speech; Switch to Recommended Model and an
  offer to delete the old model's files; five English-only models removed;
  twelve speech providers with your own account; a full "Models" chapter in
  the user guide.

### Practice and lessons

- Practice Dictation (Ctrl+Alt+P), the recognition test, and five tutorials
  (Ctrl+Alt+F1).

### Recordings

- Transcribe a Recording translates Spanish into English (Alt+E), and Review
  Transcript can type the transcript into a field (Alt+F).

### Setup, the window, the tray and sounds

- **Options > App Sounds Play On...** (Ctrl+Shift+S) and Alt+Shift+M to turn
  QUILL Transcribe's sounds off. Alt+W opens the Window menu again; Discard Held
  Words is Alt+C.

### QUILL Transcribe and the QuillVille family

- Released on 1 November 2026, and from then on the QuillVille menu and tray
  menus of the other apps (Alt+Q, then T; Alt+U, then T in Quill Converter),
  with a download offer that asks first. Its own QuillVille menu opens the
  others on Ctrl+Alt+Shift+F7 to F11.
- Quill Cast's and Quill Radio's **Edit > Dictate Here** (Ctrl+F11) dictates
  into the box you are in through QUILL Transcribe, in every copy.
- One microphone across QUILL (Locked Dictation too), QUILL Lite, QUILL
  Transcribe and Quill Inkwell: a second start is refused with the name of the
  program listening and the key that stops it. QUILL Lite's window is refused
  like QUILL's, with "press Ctrl+F11 to dictate here".

### Help, updates and release channels

- **Help > What's New** (Ctrl+Shift+F1, new in build 3) opens the changelog in
  your browser.
- Help > Release Channel... (Alt+H, L): Stable, Beta or Dev.

### Installing and Safe Mode

- Runs on Python 3.14; older Python 3.13 runtimes no app uses are removed by
  the installer.
- Safe Mode listens to nothing, registers no keys and downloads nothing.
