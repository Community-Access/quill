# Chapter 10: AI, when you want it

This chapter is about the AI help built into QUILL, and the first thing to know
is that you never have to use it. QUILL is a complete editor without it, and
nothing you write is sent anywhere until you ask. If you would like a paragraph
summarised, tidied or explained, QUILL's own free AI is ready with no account
and no key. If you already pay for ChatGPT or GitHub Copilot, or have your own
key, you can use those instead: **Choose Your AI** (`Ctrl+4`) is the one place
to pick, and **Which AI Am I Using** (`Ctrl+8`) tells you which one answers.
Further on you will find document tasks, which hand a job with several steps to
Copilot, Codex or a supported provider you chose in My own key, and the library
where you can save your own prompts, skills and agents. Every answer is text:
no AI in QUILL draws charts, diagrams or pictures.

## QUILL's own free AI

You do not need an account, a key, or a decision about which company sees your
writing. QUILL runs its own AI service, it is free, and it is the first thing in
the **AI** menu (the `&AI` menu, so `Alt` then `A` opens it).

### What the AI menu offers

The AI menu reads in four groups, and every app in the family uses the same
order, so once you know one AI menu you know them all. Every command keeps its
key wherever it sits.

**Ask:**

| Key | Command | What it does |
|---|---|---|
| `Ctrl+Alt+G` | Free AI Assistant... | Summarise, rewrite, proofread, shorten or explain the passage you are in |
| `Ctrl+Alt+Z` | Ask About This Document... | Ask a question about what you are writing |
| `Ctrl+6` | Ask AI a Question... | Ask: a conversation about this document, with the AI in use |
| `Ctrl+7` | Prompt Library... | Run one of your saved prompts on the selection, on the AI in use |
| `Ctrl+F5` | Ask About an Image... | A picture described, on any AI in use that can see pictures |
| `Ctrl+Shift+Grave, J` | Find in Saved Conversations... | Search the text of every saved conversation, and open the one you choose on the message that matched |

**Work on your document:**

| Key | Command | What it does |
|---|---|---|
| `Ctrl+3` | Do a Document Task... | Tell a task-capable AI what to do to this document |
| | Propose Alt Text... | Alt text for every picture that has none, one at a time, for you to approve |
| | Do a Project Task... | In the Developer profile, with a project folder open, `Ctrl+3` opens this instead: a task in a folder of code |
| `Ctrl+F3` | Tidy Dictated Text... | Dictation's misheard words and punctuation corrected, nothing else changed |
| `Ctrl+F10` | Dictionary > Word Explorer... | Everything about the word you are on, as used in this sentence |
| `Ctrl+Alt+Shift+'` | Dictionary > Define in Context | What the word means here, and what you might be confusing it with |
| `Ctrl+Shift+;` | Dictionary > Synonyms That Fit | Replacements that keep the sentence's meaning, already in the right form |
| `Ctrl+Alt+Shift+]` | Dictionary > Find the Word For... | The reverse dictionary: describe the meaning, get the word |

**Which AI:**

| Key | Command | What it does |
|---|---|---|
| `Ctrl+8` | Which AI Am I Using | Says which AI is in use; pressed twice, opens Choose Your AI |
| `Ctrl+4` | Choose Your AI... | The one window for where your AI comes from |

**Accounts and Usage** (a submenu: windows you open now and then, each still on its own key):

| Key | Command | What it does |
|---|---|---|
| `Alt+F2` | Use My Own AI Key... | Your own key from OpenAI, Google Gemini, Anthropic Claude, OpenRouter or Ollama Cloud, a service of your own, or Ollama on this computer, free and private |
| `Alt+F5` | Use My ChatGPT Subscription... | Choose Your AI on your plan's row, ready to sign in |
| `Ctrl+Alt+Shift+F4` | Connect or Sign Out... | Connect this computer, or disconnect it |
| `Ctrl+Alt+Shift+F2` | AI Usage... | One list: what each AI you have set up has used |
| `Ctrl+9` | Web Searches Left | How many of this month's web searches are left |
| `Ctrl+Alt+Shift+K` | Privacy Agreement... | Read what is sent, and accept or withdraw |

QUILL Lite has every command in this table, so anything you learn in one editor
you have learned in both, and all but two of the keys are the same. Usage and
Connect differ: QUILL uses `Ctrl+Alt+Shift+F2` and `F4` for those two, while
QUILL Lite uses `Ctrl+Alt+Shift+F9` and `F10`. Choose Your AI,
Which AI Am I Using and Do a Document Task (`Ctrl+4`, `Ctrl+8` and `Ctrl+3`)
are on the same keys in both.

Each command runs on whichever AI is in use: QUILL's free AI, your ChatGPT
plan, GitHub Copilot, Codex or your own key. *Choose Your AI*, later in this
chapter, is where you pick. A few need something the free AI does not have
(pictures, document tasks, the dictionary, Tidy Dictated Text), and when the AI
in use cannot do a command, its menu name says what it needs.

### What it works on

The free AI works on the selection. With nothing selected it takes the
paragraph you are in, or else the section. It never sends the whole file.

Nothing is applied without a keystroke from you. Every answer arrives in a
window with **Replace** and **Insert** buttons, and both go through the ordinary
undo list. If you typed over the text while the answer was on its way, Replace
is not offered, and QUILL tells you so instead of writing the answer somewhere
it does not belong.

Beside Replace is **Review Changes...**. It opens **Review AI Changes**, the
same review window QUILL's AI agents use: every change the answer would make to
your selection, one per line, and for a small change the exact words that
differ and the sentence they are in. Uncheck any change you want to keep as it
was, then apply the rest. It goes in as one edit, so `Ctrl+Z` takes it all back.

### Where the answer goes

The pad has a list called **Put the answer in**, with three choices:

- **The AI Result window** (the first choice and the starting one). You read
  the answer first and then choose Replace, Review Changes, Insert Below, Copy,
  Try Again or Follow Up.
- **My document, at the cursor.** The answer goes straight into your document
  where the cursor is, as one edit `Ctrl+Z` takes back, and QUILL reads it
  aloud. It only ever goes into the document you asked from. If you closed
  that document or moved to another tab while the answer was on its way, the
  answer opens in the AI Result window instead, and QUILL says why.
- **The clipboard.** The answer goes on the clipboard and QUILL reads it aloud.
  Your document does not change.

QUILL remembers your choice (the setting `ai_answer_delivery`) until you change
it, and it applies to every answer: from the pad, the Chat Key and the Prompt
Library.

### How AI answers are spoken

AI models write their answers in Markdown, the plain-text formatting with `#`
for headings, `**` for bold and `-` for list items. On screen that is
harmless. Read aloud, it is noise: your screen reader would say "star star"
and "hash hash", and read every link's whole web address. So whenever QUILL
**speaks** an AI answer, it speaks the words and leaves the symbols out.

This applies everywhere an answer is spoken:

- an answer put **at the cursor** or **on the clipboard** (above), which QUILL
  reads aloud because focus does not move;
- each reply in an **AI Conversation**, in this window or a saved one;
- **Ask Quill**'s replies, whether announced, read aloud by QUILL's own voice
  or by the AI voice (see *Asking out loud and hearing the answer*), and the
  progress Ask Quill announces while a long answer is still arriving.

**What you hear, and what you get.** Only the spoken copy changes. What goes
into your document, onto the clipboard, into the AI Result window or into the
conversation transcript is the answer exactly as it arrived, Markdown and all.
If you asked for a Markdown table, you get a Markdown table.

**An example.** You set **Put the answer in** to **My document, at the
cursor** and ask for a summary. The AI sends back:

```text
## Summary

**Three** points:

- Costs went down.
- See [the report](https://example.com/report).
```

Your document gets those six lines exactly. You hear: "Answer inserted at the
cursor. Press Control Z to undo. Summary Three points: Costs went down. See
the report."

**What is left out, and what is kept:**

- Heading marks, bold and italic marks, list bullets and quote marks are
  dropped; the words they mark are kept.
- A link is read by its words ("the report"), never by its address.
- A picture is read as "image" and its description.
- A block of code is read as "code block". Code read aloud a symbol at a time
  is rarely what you want from an announcement; the code itself is in your
  document or the window, where you can read it character by character.

The answer in the AI Result window is not read out for you: focus lands on it
and your screen reader reads it as text, symbols included, so you can check
the formatting before you use it.

### Ask (Ctrl+6)

Press `Ctrl+6` (**AI > Ask AI a Question...**) to open the **AI Conversation**
window about the document you are in. Its first line says which AI you are
asking, such as "Asking My ChatGPT plan about this document." Type your
question and send it with `Enter`, or `Ctrl+Enter` if you chose that. With each message QUILL sends your selection, or
else the paragraph or section the cursor is in, the document's title and its
headings, read fresh every time, so you can move around the document between
questions. It never sends the whole file. **Ask Quill** (`Alt+Q`) is still
there for the advanced companion; it has not changed.

### Your prompts on the AI in use (Ctrl+7)

`Ctrl+7` (**AI > Prompt Library...**) opens the **Prompt Library**,
with the same prompts as the Prompts tab of **AI > AI Library...**: QUILL's
built-in prompts, the ones you wrote, and
the ones your Quillins add. Choose a prompt and press **Run with AI**. The
window closes, your selection is put where the prompt says `{selection}`, and
the prompt goes to the AI in use as a general question; on the free AI that is
one request. The answer arrives the way you chose. On the free AI, if the
prompt with your text in it is bigger than the free limit allows, QUILL says so
and sends nothing.

**One list of your prompts, for the whole family.** The prompts you save are
kept in one file, `prompts.json` in QUILL's data folder, and QUILL Lite's
Prompt Library reads the same file. The first time this version starts, QUILL
brings in the prompts you had saved elsewhere: Prompt Studio's, the image
description styles you wrote, and QUILL Lite's own list. A prompt that is the
same in two places becomes one. Two different prompts with the same name are
both kept, and the second is named after where it came from, for example
"Tighten (from QUILL Lite)". This happens once, quietly, in the background, and
the old files are left exactly as they were for one release in case anything
needs checking.

### Searching the web (Ctrl+9)

QUILL's free service can search the web for you, ten times a month. When the
service has search switched on, the pad's list ends with **Search the web**:
type a question, press **Send**, and the answer comes back with the sites it
used. Each search also uses one ordinary request.

Press `Ctrl+9` (**AI > Accounts and Usage > Web Searches Left**) to hear how many of this month's
searches are left and when they start again. If the service is not offering
web search at the moment, `Ctrl+9` says that instead. The pad's **Search the
web** choice and its ten searches are part of the free service only. On your
ChatGPT plan, the model can search for itself once you check **Allow web
search** in **Plan Options...** (see *Choose Your AI*, below); with your own key
there is no web search.

You never wait for it, either. Requests run in the background, so you can keep
typing, save, switch documents or close the window while an answer is coming.

> **QUILLBee's tip:** Changed your mind about an AI edit? Press `Ctrl+Z`. It
> comes back out exactly like anything else you typed.

### The Free AI Assistant pad (Ctrl+Alt+G)

The pad has a list called **What do you want done?** with seventeen choices.
Press a letter in the list to jump.

- The four basics: Summarize, Rewrite, Proofread and Explain.
- Ten writing tools: **Shorten**, **Simplify**, **Make more formal**, **Make
  friendlier**, **Turn into a list**, **Find action items**, **Suggest
  headings**, **Continue writing**, **Write an email reply** and **Translate**.
  When you choose Translate, a **Translate into** list appears with twenty
  languages. If the answer comes back the same as your text, QUILL says so
  rather than showing it as a translation: the text may already be in that
  language, or the AI could not tell what language it was in.
- Three that need you to type: Ask a question about the document, Ask a
  general question, and Have a conversation.

Every one of them is a single request of the same size, so the writing tools
cost no more of your allowance than Summarize.

### New tools from QUILL's free service

QUILL's free service can add a tool without a new version of QUILL. A tool it
offers that your copy does not have built in appears at the end of the **What
do you want done?** list, after **Have a conversation**. Press `F1` on it to
hear what it does. **Send** runs it like any other choice, and it uses one
request.

The first time you open the pad, a new tool can take a moment to appear at the
end of the list. These tools are offered only on QUILL's free service: with
your own API key or your ChatGPT plan, the list has the seventeen built-in
choices.

### Having a conversation

Choose **Have a conversation** in the pad, or press **Follow Up** in any answer
window, and the **AI Conversation** window opens. Here you can talk back and
forth, and each reply remembers what was said before.

1. Focus is in **Your message**. Type, then send it with `Enter`, or `Ctrl+Enter` if you chose that.
   `Shift+Enter` makes a new line (see *Sending a prompt, and new lines*, below).
2. Each reply is added to the **Conversation** above. A short reply is read
   aloud as it arrives; a long one is announced by its first sentence and its
   length (see *Long answers*, below). Press `Shift+Tab` to reach the
   conversation.
3. Beside Send are **Copy Last Reply**, **Insert Last Reply Below**, **New
   Conversation**, **Messages...** and **Export Conversation...** (both
   described below). On a second row, before Close, are **Read in QUILL**
   and **Links and Files...**.

If you started with a question about the document, each follow-up keeps
sending the same passages, so you can keep asking about them.

Every conversation is saved on this computer as it goes, in the same place Ask
Quill keeps its sessions, so **AI Session Branches** shows them too. Press
**Saved Conversations...** in the conversation window to see them, newest
first. Press `Enter` on one to open it and carry on where it left off, or
**Delete** to remove it (QUILL asks first). **New Conversation** starts a new
saved conversation; the old one stays saved.

A reply always stays with the conversation it answers. If you press **New
Conversation**, or open a saved one, while a reply is still on its way, the
reply is saved with the earlier conversation and QUILL says so in one
sentence; it is not added to the conversation in front of you. If you close
the window while waiting, the reply is read aloud once and saved, so you can
find it again in **Saved Conversations**.

**When the AI declines.** If the AI refuses a message, answers with nothing,
or its service refuses it under a content or safety policy, the reply is not
treated as an answer or as a fault. It appears in the conversation as "AI,
declined:" followed by the AI's own reason, and QUILL says "Declined" once,
with that reason. The message is not sent again, and no other AI is asked.
Rewording it, or asking for a smaller part, often helps. A declined reply is
saved with the conversation like any other, and is still marked when you open
the conversation again.

**Going back over the conversation.** In the conversation window:

- `Alt+1` reads the newest message aloud, `Alt+2` the one before it, and so on
  up to `Alt+0` for the tenth newest. Each is said with its place and its
  speaker, for example "Message 4 of 9, AI: ...", and the newest starts with
  "Newest". Focus stays in **Your message** and your half-typed message stays
  where it is. With fewer messages than the key asks for, you hear how many
  there are, for example "There are only 2 messages so far. Alt+2 reads the
  oldest."
- **Messages...** lists every message, oldest first, one row each. A row is
  the message's place, its speaker and then the whole message, so arrowing to
  a row reads it all; press the arrow again when you have heard enough.
  **Hear First Sentence** (`Alt+F`) says only how the chosen message begins
  and how many more words it has. Press
  `Enter` to open a message in a reading window where its headings and
  tables are real ones (in browse mode, `H` moves by heading and `T` by
  table), or **Read as Text** to see it exactly as it arrived in a plain text
  box. Close it with `Escape` and you are back on the same row; the list opens
  on that row again next time.
- **Export Conversation...** saves the whole conversation as a **Word
  document** or a **Text file** you name. Every message is kept in order with
  who said it: in Word, each message is a level-2 heading such as "Message 3
  of 8, AI" with the message beneath it and its tables as real Word tables; in
  a text file, each message is a paragraph starting "You:" or "AI:". The Save
  As window asks before replacing a file, **Cancel** writes nothing, and your
  document is never changed. If the file cannot be written, you hear why and
  any file already there is left as it was.
- A reply that arrives while you are reading the **Conversation** box does
  not move your place in it. If you are not in the box, it shows the end, as
  before.

Example: you ask "Plan a three-day trip to Lisbon", then "Make day two
cheaper". Press `Alt+3` to hear the first plan again, and **Export
Conversation...** to keep both plans in a Word file, each under its own
heading.

These work the same on QUILL's free AI, your own key, your ChatGPT plan and
GitHub Copilot, and every one saves to the same **Saved Conversations**.

#### Sending a prompt, and new lines

Every AI prompt box in QUILL works the same way: **Your message** here and in
Ask, **Your side question** in Ask Aside, and **Instruction** in Do a Document
Task, Do a Project Task and the AI task of every other QuillVille app. Each box
holds more than one line, so you can write a prompt in paragraphs.

These are the rules, and there are no others:

- `Enter` sends. `Shift+Enter` makes a new line.
- `Ctrl+Enter` always sends, whichever way you have set the keys, so you never
  have to remember which way that is.
- While the cursor is inside a code block you opened with three backticks
  (```` ``` ````) and have not closed yet, `Enter` makes a new line instead of
  sending, because inside code the line break is what you meant. Type the
  closing three backticks and `Enter` sends again. Only what is before the
  cursor counts. The first time this happens, QUILL says once: "New line, not
  sent: you are inside a code block."
- `Enter` in an empty box does nothing, and says nothing.
- Pasting never sends. Text with line breaks that you paste stays in the box,
  line breaks and all, until you press a key that sends.
- While a task is running, sending queues your message, and `Ctrl+Shift+Enter`
  steers the task, as described under Do a Document Task.

If you would rather `Enter` always made a new line, check **Enter makes a new
line; Control+Enter sends**, one `Tab` after the prompt box in each of these
windows. Then `Ctrl+Enter` sends and `Enter` and `Shift+Enter` both make a new
line. It is the same choice as **Key that sends an AI prompt** on the **AI and
Assistant** page of Settings (`ai_prompt_send_key`): change it in either place
and every AI window follows at once.

#### Long answers

A long reply is not read out when it arrives. For a reply of more than about
60 words, QUILL says its first sentence and then how much more there is, for
example "The migration ran cleanly. And 412 more words." If the reply starts
with a heading, you hear the heading and the sentence under it. The whole
reply is in the **Conversation** box exactly as it arrived. There is no
setting for this.

A block of code is never read out as part of a reply. You hear what it is and
how long it is, for example "Code block, Python, 14 lines". The code itself
is in the conversation, where you can read it line by line.

To hear or read the rest:

- `Alt+1` reads the whole newest message aloud.
- `Shift+Tab` goes to the **Conversation** box, where you can read by line,
  word or character.
- **Read in QUILL** (`Alt+R`) opens the whole conversation as a document in
  the editor. Each message is under its own level-2 heading, such as "Message
  4 of 9, AI", and a reply's own headings sit beneath it, so heading
  navigation, Find, bookmarks, braille and Read Aloud all work. The cursor
  starts on the newest message. The document is a read-only copy kept in
  QUILL's own data folder, so you cannot change the conversation by typing in
  it. Press `Escape` in that document to go back to the conversation window.

The same rule applies to an answer put **at the cursor** or **on the
clipboard**: a long one is announced by its first sentence and its length.

Example: you ask for a migration plan and the reply is 600 words with three
headings. You hear "Migration plan. Start by backing up the database. And 588
more words." Press `Alt+R`, then move by heading to **Rollback**, and press
`Escape` to return and ask your next question.

#### Links and files in a reply

AI replies often name a file or a web address. **Links and Files...**
(`Alt+K`) in the conversation window lists every one the AI's replies
have named, newest reply first, so you do not have to retype a path. Each row
says the name, what kind of thing it is and the folder it is in, for example
"notes.md, document, in C:\Work" or "setup.exe, program, in C:\Downloads".

Three buttons act on the chosen row:

- **Open** (`Alt+O`, or `Enter` on the row) asks first, showing the
  whole path or address, with **No** as the default answer. A document opens
  in QUILL to read. A folder opens in File Explorer. A web link opens in
  your browser.
- **Open Folder** (`Alt+F`) shows the file in File Explorer, selected in
  its folder. It does not open the file.
- **Copy** (`Alt+C`) copies the path or the address.

QUILL is careful with these, because a reply can contain any path the AI
was led to write:

- Nothing in a reply opens by itself, and **Open** never runs anything.
- **Programs, scripts and shortcuts are never opened.** For those, **Open**
  says why, and **Open Folder** and **Copy** still work. A script here means
  a file Windows can run, such as a `.bat`, `.cmd`, `.ps1` or `.vbs` file.
- **Python and JavaScript files open as text.** A `.py` or `.js` file is
  source code you read, so **Open** asks first and then opens it in
  QUILL like any document. It is opened in the editor only and is never
  run.
- The item is checked again at the moment you press the button. If the file
  was replaced after the list was made, you hear "It has changed since it was
  listed" and it is judged as what it is now. A program that has been renamed
  to look like a document is still refused.
- A path on the network is listed without being contacted. It is checked only
  when you ask to open it.
- A web link opens only if it starts with `http` or `https` and does not point
  at this computer or a private network. Other links can only be copied.
- A path that was not found, or that is not an ordinary file path, can only be
  copied.

A path written without a drive, such as `src/readme.md`, is listed only when
that file exists in the open project folder, or in the folder of the document
you are working on.

Example: the AI says it wrote its notes to `C:\Work\plan.md` and that you
should run `C:\Work\setup.vbs`. Press `Alt+K`. On "plan.md,
document", press `Enter` and answer **Yes** to read it. On "setup.vbs,
script", **Open** says it is a script and will not be opened; **Open Folder**
shows you where it is.

On the free AI each message counts as one request, and conversations have a
monthly share of 40 of your 100 requests. The conversation so far goes with
each message only as far as the ordinary size limit allows, so no message costs
more than any other, and a long conversation slowly forgets its beginning. The
window tells you the first time that happens. With your own OpenAI or Gemini
key there is no such limit: the whole conversation goes, billed to your
account.

There is a monthly, a daily and an hourly allowance, and a smaller one for a
computer's first 48 hours. Free AI limits, later in this chapter, has every
number and every rule.

#### Ask Aside: a question that is not recorded

In a long conversation you sometimes want to check something, such as "what
was the second option again?", without that question becoming part of the
conversation. **Ask Aside...** (`Alt+A`) in the conversation window opens a
small window for exactly that.

Type the question and send it with `Enter`, or `Ctrl+Enter` if you chose that. It is sent to the AI with the
conversation so far, so the AI can answer about it, and it uses a request
like any other message. The answer is announced when it arrives, all of a
short answer and the first sentence of a long one, and the whole answer is in
the **Answer** box.

Neither the question nor the answer is added to the conversation, its
transcript, an export, or the saved conversation. Your next message goes out
as if the aside had never been asked. An aside cannot change your document or
anything else.

**Earlier asides** lists the asides you have asked from this conversation
window, newest first, each with its whole answer. They are kept only until
you close the conversation window; they are never saved.

`Escape` stops a question that is still being answered, and nothing is kept
from it. With no question on its way, `Escape` closes the window.

#### Find in saved conversations

When you remember "the answer about the regex" but not which conversation it
was in, **Find in Saved Conversations...** searches the text of every saved
conversation. It is in the **AI** menu (`Ctrl+Shift+Grave, J`: press the QUILL key, then J), so you can search
straight from your document, and it is a button in the conversation window
(`Alt+F`).

Type the words you remember and press `Enter`. A message matches when it
contains every word, in any order and in capitals or not. Put words in double
quotes to find them together, for example "look behind". Every conversation
is searched, including earlier branches of a conversation that you went back
and continued differently.

The search runs in the background. You hear how many conversations are being
searched, then how far it has got every ten seconds if it takes that long,
and the number of matches when it ends. `Escape` stops a search that is
running and keeps what it had found.

Each result is one sentence: the conversation, when the message was said, who
said it, and the words around the match, for example "Build, yesterday 10:42,
AI: ...the database migration ran...". `Enter` on a result opens that
conversation in the conversation window with the cursor on that message, so
your screen reader reads it, and your next message carries that conversation
on. When you searched from the AI menu, a conversation window opens for it.

The results are kept for ten minutes. If you close the window to read
something and come back, the same words and results are there.

Nothing is sent anywhere by a search: saved conversations are on this
computer.

#### Second opinion: ask another AI to review an answer

If you have more than one AI set up in Choose Your AI, you can ask a second
one to review what the first one said. **Second Opinion...** (`Alt+O`) in
the conversation window opens a window for the last answer in the
conversation.

1. **Review with** lists the other AIs you have set up. The one that wrote the
   answer is not listed, and Auto is never used here. Choose one.
2. **Before you send** says what will go, how many words, and to which AI.
   **What will be sent** holds the exact text, all of it: one instruction
   asking for a review, your last question, and the AI's last answer.
   Nothing else from the conversation and nothing from your document is sent.
3. **Send for Review** is the next stop with `Tab` after those two, and has
   no access key, so you pass what will be sent before you reach it. It
   sends the text to the AI you chose, and only to
   that one. Nothing is sent before you choose this button, and you hear where
   it is going as it goes. It counts against that AI's own limits or cost,
   like any other request to it.

The review appears in **Second opinion**, under a line that says which AI
wrote it and that these are not your words. It is announced when it arrives.
**The first answer** is just above it, so you can read one and then the
other.

The review goes nowhere else. It is not added to the conversation, it is not
sent back to the first AI, and it is not saved. If you want the first AI to
see it, copy it and send it yourself. A review can never answer a question
QUILL asks you, and it can never approve anything on your behalf.

If the AI you chose does not answer, you hear why, and nothing is tried with
a different AI. `Escape` stops a review that is on its way.

### Nothing is sent until you ask

The free AI makes no request when QUILL starts, while you type, when you save,
when you are idle or when focus moves. If you leave it switched on and never
use it, QUILL makes no network call for it at all.

The first time you reach for it, QUILL shows you exactly what is sent and what
is kept, and nothing leaves your computer until you accept. You can come to that
same agreement three ways: **AI > Accounts and Usage > Privacy Agreement...** (`Ctrl+Alt+Shift+K`),
Preferences, and Customize Features. All three show the same answer, so they
never disagree.

If you withdraw, QUILL signs this computer out of the free AI as well, so no
sign-in is left behind for a service you have said no to. QUILL remembers which
version of the agreement you accepted (the setting
`ai_privacy_accepted_version`), so if what is sent ever changes in an important
way, you are asked again.

## Basic and Advanced menus

The AI menu starts out **Basic**. It shows the five free AI commands above, the
**Use Artificial Intelligence** switch, and **Show advanced AI features**. Basic
is for everybody who just wants a paragraph tidied up.

The full menu has much more: provider setup, Ask Quill, the agents, Proofread,
Transform, Translate, Read Aloud, Transcribe, More, the AI Library and the AI
Hub. It is worth having once you have chosen which company should see your
writing and have a key to paste in.

Nothing is taken away in Basic. Every advanced command keeps its keyboard
shortcut and stays in the Command Palette; Basic only changes what the menu
offers. Check **Show advanced AI features** near the bottom of the AI menu and
everything comes back at once. QUILL remembers your choice.

If you already had AI set up when you updated (you had run the wizard, or saved
a provider key), QUILL leaves you in Advanced, so no menu you were using
disappears.

## Setting up AI with the wizard

The first item in the AI menu is **Set Up AI...**, labelled "start here" until
you have used it. It is a short wizard that gets you to working AI in a minute,
in plain words.

1. **Welcome.** A short note on what QUILL's AI does, and that it is optional,
   shown to you before anything changes, and private by default.
2. **How would you like AI to run?** Pick one:
   - **On your device with Ollama.** Private and free. It runs on your computer
     with no account or key, and QUILL connects to Ollama installed there.
   - **Use an AI account.** The most capable models. Connect Claude, OpenAI,
     Gemini, OpenRouter or Ollama Cloud with a key you paste once, which QUILL
     stores safely on this computer.
   - **Not right now.** AI stays off, and you can set it up any time later.
3. **Connect.** For an account, pick a provider, paste your key, and press
   **Test connection** before you go on. For on-device AI, QUILL points itself
   at Ollama.
4. **You're all set.** A short summary of what you can now do, and a **Keep it
   simple** checkbox that turns on **Basic mode**.

QUILL also offers the wizard when you reach for AI before it is set up, for
example when you ask for minutes from a transcript, so you never hit a dead
end. Run **Set Up AI** again whenever you want to change provider or mode.

Basic mode is the default on a new install, and it hides the whole advanced
menu, not just the agents. The wizard's **Keep it simple** checkbox turns it
on, and **Show advanced AI features** turns it off.

## Using AI for free

You never have to pay to use AI in QUILL. Besides QUILL's own free AI, the
Connect step of the wizard recommends two free paths and picks good settings
for you.

- **Most private, free.** Pick **Ollama (on your device)**. A model runs on your
  own computer: no account, no key, it works offline, and nothing you write
  leaves your machine. The quality is more modest than the big cloud models.
  If Ollama is not installed yet, do not install it by hand. **AI > Set Up Local
  AI (Ollama)...** does the whole job: it reports your computer's memory,
  graphics card and free disk space, downloads and starts the official
  installer, downloads a model that suits your computer, and connects QUILL to
  it. Each step tells you what to do next, and it never moves on without you.
- **Best quality, free.** Pick **OpenRouter**. Choose **Get API key** to open
  OpenRouter's key page in your browser, create a free key and paste it back.
  QUILL picks a strong free writing model for you (at the moment a free Llama
  3.3 70B model). The model's description says **Free**, so you always know a
  choice costs nothing.

Every provider that needs a key has a **Get API key** button beside the key box
that opens the right sign-up page.

A few honest notes:

- Free cloud models can be **slower** and are **rate-limited**. Because the
  key is **your own**, that limit is yours alone; nobody else shares it, and it
  costs nobody anything.
- Free hosted models may keep or train on what you send, under their own terms.
  If your writing is confidential, use the private **on-device** option.
- **What works on free models:** everyday help works well, such as Rewrite,
  Summarize, Expand, Continue, Fix Grammar, Table of Contents, translating and
  proofreading. **Ask Quill** works too; on a small model it keeps its steps
  simple so it answers instead of stalling. The longest multi-step agent tasks
  are where a stronger paid model still does better. QUILL tells you when a
  task would benefit from one, but never stops you trying on a free model.
- **QUILL tidies on-device answers for you.** Small on-device models have a few
  habits. When you use Rewrite, Summarize, Expand, Continue or Shorten on the
  on-device model, QUILL gives the model worked examples first, then checks the
  answer for hedging ("it seems", "arguably"), editorialising ("clearly",
  "obviously") and filler openings ("In today's world", "It is important to
  note"), and tries once more to remove them. Fix Grammar and Improve Reading
  Order are left alone, so your own wording is never changed. This happens only
  on the on-device model; cloud answers are left as they come.

You can change your provider or model any time in **Use My Own AI Key**
(`Alt+F2`). The AI Hub no longer has a provider list of its own.

## AI Assistant

Beyond the free AI's own commands, QUILL has a full AI assistant: Ask Quill,
the agents, spell check, grammar, translate, Document Q&A, the thesaurus,
rewrite and summarize, Describe Image, Improve Reading Order, Train Writing
Style, the watch folder's AI actions and Picture Maker.

### One AI for everything

Every AI Assistant command listed above uses the AI you choose in **Choose Your
AI** (`Ctrl+4`),
the same one the rest of the AI menu uses, and **Which AI Am I Using**
(`Ctrl+8`) tells you which it is. They follow the same rules:

- If the AI you chose is not ready, QUILL says why and sends nothing.
- If a request would go to a different company from the one you chose, QUILL
  asks first. No is the default, and No sends nothing.
- Under Auto, QUILL names the AI it picked before anything is sent.
- QUILL's free AI asks you to accept its Privacy Agreement first.
- The first time you send a picture to a company, QUILL asks first and names
  the company.
- The first AI request in each app asks first. No is the default.

Earlier versions kept a second, separate choice for these commands, in the AI
Hub. The first time you start this version, QUILL moves that choice to My own
key in Choose Your AI, if My own key was not already set up. It says so once.
My own key is the row that **Use My Own AI Key** (`Alt+F2`) sets up; they are
the same place.

Keys are kept in the Windows Credential Manager, with an encrypted file that
only your Windows account can open as a fallback, and are never written to disk
as plain text. A key is only ever sent to the company it belongs to.
[Where your keys are kept](#where-your-keys-are-kept), later in this chapter,
has the details.

### Setting up an AI provider

Open **AI > Accounts and Usage > Use My Own AI Key...** (`Alt+F2`) to choose a provider, save its
key and pick a model. It used to be the AI Hub's job; the Hub's Provider page
now just says which provider is in use and opens Use My Own AI Key.

- **OpenRouter.** Paste your OpenRouter key. One OpenRouter key reaches many
  models, including Claude, GPT-6 and Gemini.
- **OpenAI.** Paste your OpenAI API key.
- **Ollama on this computer.** No key needed. Install Ollama (`ollama serve`)
  and choose it; QUILL looks for it at `http://localhost:11434`. If Ollama runs
  on a different port or computer, change the Server address.

You can also set a **Default model for prompt runs**
(`ai_prompt_default_model`). Leave it blank and Ask AI and the Prompt Library
use the same model, or name a more capable model here for prompt library work.

### Ask Quill (Alt+Q) and Ask AI

**AI > Ask Quill...** (`Alt+Q`) opens the assistant as a conversation.
You can ask questions, draft text, suggest edits, and run QUILL commands, and
nothing changes until you approve it. The window shows the AI in use. Its
switch button opens Choose Your AI, so a change there is a change everywhere.

Earlier versions also had a separate, plain Ask AI question window. It has
been folded into **AI > Ask Quill...**, which is now the one chat window for
questions with your own AI provider. For a quick conversation about the
document on whichever AI is in use, use **AI > Ask AI a Question...**
(`Ctrl+6`), described earlier in this chapter.

### Check Grammar with AI

**AI > Proofread > Check Grammar with AI...** sends the selected text, or the
whole document if nothing is selected, to your AI model and asks it to review
the grammar. The answer lists each correction as the original phrase, the
corrected phrase and the reason. Nothing is changed for you; you make the
corrections yourself.

Out of the box, the model is told to list only the corrections needed and not
to rewrite the passage. To give it different instructions, open the Prompt
Library, find the built-in "Check Grammar" prompt and edit its text. The
command uses your version from then on.

## Free AI limits, and when they start again

QUILL's free AI is free because everybody shares it, so it has limits. Here is
every one of them in one place. **AI Usage** (`Ctrl+Alt+Shift+F2`) shows
where you stand.

### Your allowance at a glance

These are the service's current settings. QUILL reads them from the service
each time, so they can change without an update, and **Usage** always shows the
numbers that apply to you right now.

| Limit | How many | Starts again |
|---|---|---|
| Requests a month | 100 | The 1st of the month |
| Requests a day | 20 | Every night |
| Requests an hour | 8 | At the top of each hour |
| Any one kind of request a month | 60 | The 1st of the month |
| A new connection's first 48 hours | 15 | Rises to 100 on its own |

"Any one kind" means Summarize, Rewrite, Proofread, Explain and Ask About This
Document each have a monthly share of 60, so no single one can use up the whole
month. The daily and hourly limits are there to stop something running away
with a month's worth in an afternoon. Ordinary work rarely comes near them.

### When the counts start again

The service keeps time in **UTC**, not your own time zone.

- **The hour** starts again on the hour.
- **The day** starts again at **midnight UTC**. That is **8 PM Eastern** or
  **5 PM Pacific** in summer, an hour earlier in winter, so in North America
  the new day's requests arrive in the evening.
- **The month** starts again at **midnight UTC on the 1st**. Usage shows the
  exact date.

### What counts as a request

One request is one press of **Send** that comes back with an answer. **Try
Again** is another request. A request that brings no answer is **not
counted**: if it was too long, if there was no connection, if the service had a
problem, or if you had already reached a limit, nothing is used. Opening Usage
or About never uses anything.

### When the AI service is busy

Every AI service has busy moments: too many people at once, a server
restarting, a request that took too long. QUILL now handles them the same way
on the free AI, your own OpenAI or Google Gemini key, and a ChatGPT plan:

- It **tries the request up to three times**, one second apart and then two,
  when the service answers that it is busy, overloaded, timed out or asked to
  slow down (the HTTP answers 408, 409, 429, 500, 502, 503 and 504).
- When the service says how long to wait, QUILL waits that long instead, up to
  20 seconds. If it asks for longer, QUILL tells you now rather than leave you
  listening to silence.
- It **never sends a request twice when the service says not to**, because a
  second copy might be counted, or charged, twice. Your free AI allowance being
  used up, or your ChatGPT plan's usage, is said at once too: trying again
  cannot change it.
- **You only hear the end of it.** While QUILL is trying again you hear
  nothing new; if the last try fails, you hear that one failure, in the same
  words as before. If a try succeeds, you just get your answer.
- A streamed answer that has already started to arrive is never started again,
  so you never hear the beginning twice.

For example, you press Summarize at a busy moment. The first try is answered
"the service is busy", QUILL waits a second and tries again, and the answer
arrives. All you notice is that it took a second longer.

### When you reach a limit

The AI window tells you **which** limit you reached and **when it starts
again**, and focus moves to that message so you can read it again with the
arrow keys. It ends with an error code, `QUILL-AI-GATEWAY-QUOTA` for a limit,
which is worth including if you write to support. Nothing is used, nothing in
your document changes, and the rest of QUILL carries on as normal. Wait until
the time it gives you, or ask for more (see Asking for more, below).

If the message says QUILL's free AI is **paused**, it is not about you. The
service has one spending ceiling for everybody together, and when that is
reached the free AI pauses for everyone until the 1st. This is rare, and QUILL
tells you when it happens.

### A new connection starts smaller

For its **first 48 hours**, a computer that has just connected gets **15
requests**, and then the full allowance starts **on its own**. You do not need
to do anything. It stops somebody connecting over and over for a fresh
allowance each time, and someone trying the free AI out rarely uses 15 on the
first day. While it applies, **Usage** and **About** say so and tell you exactly
when it ends. Signing out and connecting again starts a new connection, so it
never gets you more.

### Computers that share an internet connection

A household, a classroom or a library usually reaches the internet through one
address, and a few limits apply to that address as a whole: how many computers
can be connected from it at once, how many new connections it can make in an
hour, and a monthly total shared by every computer on it. They are generous for
a home. The exact numbers are not published, so that nobody can use them to
make connections by the hundred. Signing a computer out gives its place back.

If a class or a lab runs into these limits, write to support. Helping with
exactly this is part of their job.

### Asking for more

Choose **Get Help from Support** in the Help menu, and say what you need and
why: a course, a deadline, a book. When this computer is connected, its
**support ID** goes into the message by itself, and that is all support needs
to find you; there is no account name or password to give. Support can raise
your monthly allowance, and can end the new-connection allowance early. The
change applies from your next request. You do not need to sign out, reconnect
or update, and Usage shows the new number the next time you open it.

Your support ID is also in **Help > About Quill**, if you would rather
write from somewhere else.

## Using your own AI key

If you have an account with OpenAI, Google Gemini, Anthropic, OpenRouter,
Ollama Cloud or another OpenAI-compatible service, or Ollama on your own
computer, you can use **your own key** instead of QUILL's free service, and
**every limit goes away**: no
monthly, daily or hourly allowance, no 2,250-word ceiling, and no smaller first
48 hours.

### Setting up your key (Alt+F2)

**AI > Accounts and Usage > Use My Own AI Key...** (`Alt+F2`) opens one window. Its parts, in Tab
order:

- **Provider.** **OpenAI**, **Google Gemini**, **Anthropic Claude**,
  **OpenRouter**, **Ollama Cloud**, **Custom OpenAI-compatible service**, or
  **Ollama on this computer**. The last five used to live in the AI Hub's
  Provider list; that list is gone and they are all here now. Everything else
  in the window follows this choice: where your text goes, which key, which
  models and whose prices. AI help uses the key saved for the provider you
  choose here, never another one. The choice is saved with your settings
  (`ai_own_key_provider`), and QUILL never guesses it from a key or a model
  name.
- **About this.** A read-only box that says exactly where your text goes. Arrow
  through it once.
- **API key.** Paste the key for the provider you chose. An OpenAI key comes
  from platform.openai.com, under API keys, and starts with `sk-`. A Gemini key
  comes from Google AI Studio at aistudio.google.com/apikey. The About box
  says where to get a key for each of the others.
- **Server address.** Only for a custom service and for Ollama on this
  computer; it is off for the others, whose address never changes. Ollama
  usually listens at `http://localhost:11434`. An address you saved in the AI
  Hub before is filled in for you.
- **Model.** Every model your key can use for text, filled in from your account
  once the key is checked. For OpenAI, **Luna 6 first, then the other GPT-6
  models**; for Gemini, **2.5 Flash first, then 2.5 Pro**; then the rest by
  name. Each row says roughly what it costs, for example "gpt-6-luna, about
  $0.57 per 100 requests (estimate)", so arrowing down the list is enough to
  compare them. Your choice is saved as `ai_own_key_model`. Models that cannot
  answer in text (speech, transcription, images, embeddings) are left out.
- **Cost estimate.** The chosen model's estimated cost per request and per 100
  requests, at that provider's prices. **These are estimates to help you
  compare, not the provider's prices.** A typical request is about a page in
  and a paragraph back. The real prices are at openai.com/api/pricing and
  ai.google.dev/pricing.
- **Status.** Whether a key is saved for the chosen provider, what the last test
  said, and whether a key for the other provider is saved too.
- **Test the Key.** Checks the key with your provider, fills the model list,
  then sends one tiny request to the chosen model and tells you whether it
  answered. That request costs a fraction of a cent.
- **Remove the Saved Key.** Forgets the chosen provider's key **at once**. If
  your own key was the AI in use, no AI is in use until you choose one; QUILL
  does not move you to the free AI by itself.

Press **OK** and the key is saved. QUILL says "AI help uses your own OpenAI key,
with no limits", or names your own Google Gemini key.

To change the model later, press `Alt+F2`. With a key saved, the list of models
is there straight away. Pick another and press OK.

Saving a key is choosing it: press OK with a key saved and your own key is the
AI in use, the same as **Use This** on its row in **Choose Your AI**. Remove the
key while it is in use and no AI is in use until you pick one; the next AI
command says "No AI is in use. Choose one." Nothing goes to the free AI
instead unless you choose it.

**Ollama on this computer needs no key.** Install Ollama from ollama.com,
pull a model, and choose **Ollama on this computer**. The About box starts with
"Runs on this computer. Nothing is sent.", and that is the whole story: the
model runs on your own computer, nothing is billed and nothing leaves it. The
key box is off, the Model list is whatever Ollama says it has, and the test
button reads **Test the Connection**, which checks Ollama is running. A model
that Ollama says can read pictures answers Ask About an Image too.

**One choice for all of QUILL's AI.** When you press OK, the provider you chose
is also the one the advanced AI features use (Ask Quill, Run Agent, the AI
Library, Proofread, Transform and the rest). You no longer set it up twice.

You can save both keys. The Provider list decides which one is used. With
OpenAI chosen, a saved Gemini key just waits; the Status line tells you it is
there, and choosing Google Gemini puts it to work. QUILL never decides from
which key exists or from a model's name, so a request never goes to a company
you did not choose.

With a Gemini key, **Ask About an Image** works too. Gemini's models can read
pictures, so `Ctrl+F5` answers on a Gemini key just as it does on a ChatGPT
plan. Ollama on this computer can too, with a model Ollama says reads pictures.
The free service, and an OpenAI, Anthropic, OpenRouter, Ollama Cloud or custom
key here, cannot; with one of those in use, Ask About an Image says what it
needs and offers to switch.

### What changes with your own key

- Your text goes **straight from this computer to the provider you chose**, on
  your account. Nothing passes through QUILL's servers, so QUILL records
  nothing at all, not even the count it keeps for the free service. With
  Ollama on this computer, nothing leaves the computer at all.
- **That company bills you** for each request, under its own terms and privacy
  policy. Ollama on this computer bills nothing.
- While an answer is on its way, **Send** becomes **Stop** (`Alt+S`). Stopping
  closes a Gemini stream immediately; for another route it discards that
  request's eventual answer. It never stops a request from another AI window.
- **AI Usage** (`Ctrl+Alt+Shift+F2`) has a row for your key: how many
  requests are left this minute, from the provider's last answer, where it
  reports one. **Manage Usage** opens your provider's usage page, such as your
  OpenAI or Google AI Studio account, where your requests and charges are. **Help > About**
  also shows the model and that page's address instead of the free allowance.
- You do not need to connect this computer, and you are not asked to accept the
  free service's agreement, which covers QUILL's servers. Your own key never
  touches them.
- The pad, what it can do, and what comes back are the same, down to the
  instructions sent with your text.
- **There are no limits.** Nothing is refused for being too long, the answer is
  not cut short, and **Ask a question about the document** sends the whole
  document instead of the three passages that match best, so nothing is missed.
- **You get warnings instead of limits.** The *About to send* line tells you
  how many words are going and roughly what they cost with the model you chose
  (an estimate, not your provider's bill), and that the answer costs extra. It
  also tells you when the text is more than the free service would accept, and,
  for something very large, that it may be more than the model can read at
  once. In that case the provider refuses it and charges nothing.

### Where your own key is kept

In Windows' own credential store, not a settings file. Once saved it is never
shown again: the box stays empty and says a key is saved. A portable copy of
QUILL keeps it in an encrypted file instead. QUILL and QUILL Lite share the
key, so a key saved in either works in both, and removing it in either removes
it from both.

### If a request fails

You hear why, followed by the error code `QUILL-AI-OWN-KEY-FAILED`, and the
message names the provider. The usual causes are a mistyped key, a model your
account cannot use, an account with no credit, or the wrong provider chosen for
the key you saved. **Test the Key** tells you which.

## Which AI is in use

QUILL keeps one record of which AI answers you: QUILL's free AI, your ChatGPT
plan, your GitHub Copilot, Codex, or your own key. The choice is saved with
your settings as `ai_connection`.

The first time you start this version, QUILL keeps what you already had. If you
were signed in with ChatGPT, your plan stays in use. If not, and you had a key
saved, your key stays in use. Otherwise it is the free AI. Nothing changes for
you.

After that, signing in is choosing. Sign in with ChatGPT and your plan is in
use. Sign in to GitHub Copilot and Copilot is in use. Save a key in **Use My
Own AI Key** and your key is in use. Connect the free AI and the free AI is in
use. **Use This** in **Choose Your AI** switches to a row you are already
signed in to, without signing anything.

If you sign out of the one in use, no AI is in use until you pick one. QUILL
does not quietly send your text to the free AI or to your key instead. The next
AI command says "No AI is in use. Choose one."

If OpenAI ends your ChatGPT sign-in itself, you hear "Your ChatGPT plan sign-in
has ended. Nothing was sent. Press Ctrl+4 to sign in again or choose another."
GitHub ending a Copilot sign-in is said the same way. Nothing is retried, and
nothing goes anywhere else. A limit works the same way, on any AI: you hear it
once, for example "Your ChatGPT plan's limit for QUILL is reached. Nothing was
sent. Manage usage is in the Usage window.", and QUILL neither tries again nor
switches.

QUILL counts the requests it sends on your ChatGPT plan, today and this week,
along with the token counts OpenAI reports back. That count stays on this
computer and is always called a local count. OpenAI's own usage page is the
real answer about your plan.

Two more settings hold a model each: `ai_copilot_model` for GitHub Copilot and
`ai_codex_model` for Codex. Empty means the service picks.

Answers are always plain text. QUILL asks every AI not to draw charts, graphs or
diagrams, and if one sends something like that anyway, you get it as text, not
a picture.

## Choose Your AI

**Choose Your AI** is the one window for where your AI comes from. Press
`Ctrl+4`, or choose **AI > Choose Your AI...**. Focus lands on the list, on the
one in use, and the window has five things in it, in Tab order:

- **Connections**, a list. Each row says its name, then whether it is in use,
  signed in or not set up: "QUILL's free AI, in use", "My ChatGPT plan, signed
  in", "My GitHub Copilot, not set up", "Codex, for tasks, signed in", "My own
  key, OpenAI, signed in", "Auto, not set up".
- **About this connection**, a short read-only line: what it can do, and who
  gets your text and what it costs. For example "Text and pictures, per model.
  Agent tasks: yes. Goes to OpenAI and counts toward your ChatGPT plan."
- **Model**, the models that connection offers, from its own list. The first
  one is the service's recommendation and says "(recommended)". The free AI
  says "QUILL chooses the model", and a row you have not signed in to says
  "Sign in to see the models". Arrow through the list to hear what is there;
  your choice is saved when you leave the list with `Tab` or close the window.
- **One button that follows the row.** **Use This** on a row you are signed in
  to, **Sign In...** on one that is not set up, and **Sign Out** on the one in
  use.
- **Close**. `Escape` closes the window too.

`Enter` on a row does what the button says. `Delete` on a row you are signed in
to asks whether to sign out of it, and **No** is the default, so a stray key
does nothing.

A row can say three more things. "Signed out by OpenAI" or "signed out by
GitHub" means the company ended the sign-in itself; **Sign In...** starts it
again. "Not available yet" means this copy of QUILL cannot offer that
connection; the Copilot and Codex paragraphs below say when. "Not available for your
account" means your organisation has switched Copilot off for you; About says
so in one sentence.

QUILL does not talk over your screen reader here. When the window opens, or you
move along the list, your screen reader already reads the row and its state, so
QUILL says nothing. It only speaks when something happens that your screen
reader cannot know: "Now using My ChatGPT plan.", "Signed in to My ChatGPT plan.
It is now in use.", or "Signed out. No AI is in use until you choose one." The
row's own words change at the same moment, so arrowing away and back tells you
the truth.

Signing in uses what you already know. **My ChatGPT plan** opens a small step
with **Open the Page**, which takes you to OpenAI's sign-in page; approve QUILL
there and the step closes by itself. **My own key** opens **Use My Own AI Key**,
with its Provider list. **QUILL's free AI** opens its Connect step, the same one
as before, and only when you ask for it.

**My GitHub Copilot** uses the same small step, with one more field: a short
code from GitHub. QUILL spaces the code out so your screen reader reads one
character at a time, says it once, and puts it on the clipboard. **Open the
Page** takes you to GitHub's page, where you paste or type the code and approve
QUILL. The step closes by itself and you hear "Signed in to My GitHub Copilot.
It is now in use." **Cancel** stops waiting straight away. GitHub determines
which Copilot models and usage allowance are available to your account, and
bills any usage under that account. QUILL does not provide free Copilot access.
The model list comes from GitHub and may differ by account or plan.

QUILL includes the Copilot SDK runtime, but that does not include a Copilot
subscription or allowance. If GitHub sign-in is unavailable or the bundled
runtime cannot start, QUILL reports that and leaves your other AI choices
available. Your Copilot sign-in is separate from QUILL Lite and from the
GitHub sign-in the Quill GitHub app uses.

**Copilot options are in AI Hub > Sessions.** Auto priority is Efficiency,
Balanced or Intelligence, and applies only when you choose Copilot Auto; it
changes model priority within Copilot, not which AI provider is in use. This
is separate from the **Auto** row in Choose Your AI, which you can explicitly
select to let QUILL choose a ready provider that supports each action.
Session retention, long-task
context summaries and sharing enabled AI Library skills are all off until you
opt in. Long-task summaries require retention and may use additional Copilot
account usage. With retention on,
Refresh lists saved local session IDs and update times. Choose **Use selected
session for the next task**, save the AI Hub settings with **OK**, and the next
Copilot task continues that conversation. Permanent deletion requires an
explicit confirmation check box. Conversation content is not displayed in the
list. Temporary work files are still cleared. You can turn retention off and
start another Copilot task to remove retained session data.
Credential-free system proxy settings are honored; QUILL does not collect
proxy credentials.

Once you are signed in and Copilot is in use, the pad, Ask, the Prompt Library
and Ask About an Image (on a Copilot model that can see) all go to Copilot on
your plan. If Copilot answers with an error, you hear it once; QUILL does not
try again and does not switch to another AI.

**Auto is optional and never selected for you.** Choose **Auto** in the
Connections list to use a ready provider that can perform each action. Before
QUILL sends a request, it says which provider will receive it; for Ollama on
this computer it says the request stays on your computer. A text request, an
image request and a document task may therefore use different providers.
Which AI Am I Using says when Auto is active. If no ready provider can do the
action, nothing is sent.

For a connectivity failure during a one-off request, conversation or image
request, QUILL may offer one retry through another eligible provider. The
confirmation says where the same request will go and that it may count toward
that provider's limits or billing. **No** sends no retry. A limit, sign-in
failure or document task is never automatically retried. When you select a
specific provider instead of Auto, its failures never switch you to another
provider.

For multi-step tasks, choosing **My own key** can use the Copilot SDK with
OpenAI-compatible or Gemini providers. Your selected provider's key, terms and
billing apply; this does not use or require GitHub Copilot sign-in. The Auto
provider choice can also route a task, but only to a ready provider that can
run tasks, and it tells you the destination before starting. Copilot Auto
priority never chooses or switches providers for you.

**Codex, for tasks** runs on your ChatGPT plan, with the same sign-in. Once you
are signed in to your plan, **Use This** on the Codex row is the only key to
press. Codex is there for document tasks (below), through OpenAI's own Codex
program, and is being verified on real plans. While it is in use, single
requests such as a rewrite, Ask or Ask About an Image go straight to your plan,
the same as on the ChatGPT row, and the Codex program itself starts only when
you begin a document task. Its usage is your plan's, so AI Usage shows it on
the ChatGPT row. If this copy of QUILL does not include the Codex engine, the
row says "not available yet" and About says so. Your ChatGPT plan also runs
tasks on its own row, through QUILL's own loop, so you can use either.

While your ChatGPT plan's row, or Codex's, is selected and signed in, one more
button appears beside the action button: **Plan Options...**. It
opens two choices that used to live in the plan's own window. **Allow web
search** is a check box: when it is checked, the model may search the web
through OpenAI to answer you, and it is saved as soon as you change it.
**Forget on This Computer** forgets the sign-in here without telling OpenAI,
for a computer that is offline or a sign-in you already removed in ChatGPT's
settings. QUILL stays listed under Apps in ChatGPT's settings until you remove
it there. If your plan, or Codex, was the AI in use, no AI is in use afterwards.
**Close** closes the options; every choice is already saved.

The older commands keep their keys and now open this window on their own row,
with the sign-in step ready: **Use My Own AI Key** (`Alt+F2`), **Use My ChatGPT
Subscription** (`Alt+F5`) and **Connect or Sign Out** (`Ctrl+Alt+Shift+F4`).

In Safe Mode the window still opens, says that AI is off in Safe Mode, and
nothing can be signed in.

### Which AI Am I Using (Ctrl+8)

Press `Ctrl+8` and QUILL says, in one line, which AI is in use, the model, and
one thing about usage when there is something to say. On your ChatGPT plan that
is the plan, the model you chose, and "3 requests today from QUILL, counted on
this computer." On GitHub Copilot it adds GitHub's own count, such as "41 of 300
premium requests this month, by GitHub's count." The first time, that waits a
moment for GitHub's answer; after that it is said at once. On Codex it says
"Codex, on your ChatGPT plan. Single requests go to the plan directly." Press
`Ctrl+8` twice quickly and it opens **Choose Your AI** instead. With no AI in
use it says so: "No AI is in use. Choose one."

### The AI cell in the status bar

The status bar has a cell called **AI**, near the end, that says the same thing
shorter: "AI: free", "AI: ChatGPT plan", "AI: Copilot, Auto", "AI: Codex" or
"AI: own key". It says "AI: none" when no AI is in use, and "AI: off" when AI
help is switched off. Press `F6` to reach the status bar, arrow to it, and press
`Enter` to open **Choose Your AI**.

### AI Usage

**AI > Accounts and Usage > AI Usage...** (`Ctrl+Alt+Shift+F2`) opens one list, with one sentence
for each AI you have set up, and each sentence says whose count it is. A count
QUILL keeps on this computer is always called that; a number from a service is
named as that service's. For example:

- "QUILL's free AI: 14 of 50 requests today, by QUILL's count. Resets at
  midnight."
- "My ChatGPT plan: 23 requests today from QUILL, counted on this computer.
  OpenAI sets the limits; Manage usage opens them."
- "My GitHub Copilot: 41 of 300 premium requests this month, by GitHub's
  count." QUILL asks GitHub when the list opens and says that row once when the
  answer arrives.

**Manage Usage** opens the selected one's own page in your browser. It is all
text. There is no meter, gauge or chart.

### When the AI in use cannot do something

Every AI command stays in the menu with its key. When the AI in use cannot do
one, its menu name says what it needs, for example **Ask About an Image (needs
a connection that sees)...**. Pressing it sends nothing. QUILL asks instead,
"Pictures need a connection that can see. My ChatGPT plan can. Switch to it and
ask?", with **Yes** as the default because you just asked for it. **Yes**
switches and carries on. If nothing you have set up can do it, **Yes** opens
**Choose Your AI** on a row that can.

## Do a Document Task (Ctrl+3)

Some jobs take more than one step: "Fix the heading levels, then build a table
of contents, then list broken links", or "Turn these notes into actions grouped
by owner." **AI > Do a Document Task...** (`Ctrl+3`) hands a job like that to
**My ChatGPT plan**, **GitHub Copilot**, **Codex** or a supported provider in
My own key, whichever is in use, and it works through the steps with QUILL's
own editing tools.

My ChatGPT plan, GitHub Copilot, Codex and supported providers in My own key
can do tasks. On My ChatGPT plan, QUILL sends your task and QUILL's own tools
to OpenAI, and every step still asks before it changes anything, the same as on
any other AI. Each step counts toward your plan's usage. If your plan's usage
limit is reached, the task pauses and QUILL plays the limit sound; QUILL
cannot tell when the limit resets, and nothing is sent again until you ask. On
another AI the menu says **Do a Document Task (needs an AI that runs
tasks)...**, and pressing it sends nothing and offers to switch, the same way
as any other AI command.

The window has these things in it, in Tab order:

- **Conversation**, a read-only record of the task: what you asked, each step,
  and the summary at the end.
- **Status**, which says which AI is doing the task, such as "Using GitHub
  Copilot", "Using your ChatGPT plan" or "Using Codex on your ChatGPT plan",
  and whether it is working.
- **Instruction**, where focus starts. Type what you want done and send
  it with `Enter`, or `Ctrl+Enter` if you chose that; `Shift+Enter` makes a new line (see
  *Sending a prompt, and new lines*). While a task is running, sending queues
  what you typed for when the turn ends.
- **Enter makes a new line; Control+Enter sends**, the check box that chooses
  the send key for every AI window.
- **Queued messages**, a list that is there only while a message is waiting.
- **Send**, which does the same as `Enter`.
- **Steer**, which adds what you typed to the task that is running.
- **Stop**, which stops the task straight away. Changes already made
  stay, and each one undoes with `Ctrl+Z`.
- **Messages...**, **Read in QUILL** (`Alt+R`) and **Ask Aside...**, described
  below.
- **Close**, which also stops a task that is still running.

Nothing changes without you. Before a step that changes something, a small
window, **Allow This Step?**, says in one sentence what will happen. Choose
**Allow once** (`Alt+O`), **Allow for this task** (`Alt+T`) to stop being asked
about that kind of step until this task ends, or **Don't allow** (`Alt+D`).
`Enter` on the sentence answers nothing, so reading it can never allow a step
by accident. `Escape` is **Answer later**: nothing is allowed or refused, the
task waits, and **Answer Question** (`Alt+N`) in the task window asks again. Every edit to your document then opens **Review AI Changes**, the same
review you already know, so you can accept or reject each change. Nothing
carries over to the next task: it asks again.

QUILL says only what your screen reader cannot know. When the task ends, you
hear its summary, for example "Done. 2 changes applied: Changed the document;
Ran a command. Each is one Undo." The summary is built from
what actually happened, not from what the AI says it did, and it also tells you
how many changes you declined. A task you stop starts "Stopped."; one that
could not finish starts "The task could not finish." The AI's own reply
is said after the summary: all of a short reply, and the first sentence and
its length of a long one, for example "The headings now run in order. And 230
more words." The whole reply is in the conversation. With **Spoken progress**
set to Quiet the reply is not said, and a task that failed or paused says only
why. The conversation and status fill in quietly; `Shift+Tab` takes you to
them.

**Reading the task back.** **Messages...** lists every instruction you gave
and every reply, oldest first, each row the whole message, the same list as in
the AI Conversation window, with **Hear First Sentence**. **Read in QUILL**
(`Alt+R`) opens the task as a read-only document with a heading for each
message and the cursor on the newest, so you can move by heading and use Find;
`Escape` in that document comes back to the task window. (A project task has
**Transcript** on `Alt+R` instead, which does the same for a project.)

**Ask Aside in a task.** **Ask Aside...** asks a side question about the task,
such as "what did you change in the last file?", without it becoming part of
the task. It opens the same Ask Aside window as the conversation window. The
question goes to the AI doing the task, with the task so far, in a separate
request that may only read the project's files (read, search and list),
never change, write or run anything; anything more it asks for is refused.
Neither the question nor the answer is added to the task, its conversation or
Messages. `Escape` stops a question still being answered. Asides are kept in
that window's list until the task window closes. Before any task has run,
there is nothing to ask about, and nothing is sent.

**Queue a message, or steer the running task.** You do not have to stop a task
to change its direction, and nothing you type is lost.

- Send while a task runs (`Enter`, or `Ctrl+Enter` if you chose that) and your message is **queued**. You hear
  "Queued." It goes out as the next turn when the current one ends, and the
  conversation then says "Sent your queued message."
- Press `Ctrl+Shift+Enter`, or `Alt+E` for **Steer**, and your message is
  added to the turn that is running, without stopping it. You hear
  "Steering. Your note is read after this step." The step in hand is never
  interrupted; the AI reads your note when that step ends, and you hear
  "Steering taken in." A steered note never answers a question the task has
  asked you: **Allow This Step?** still waits for your own answer.
- If the turn ends before your note is read, it comes back to **Instruction**
  and QUILL says so. If you have typed something else by then, it is queued
  instead.
- My ChatGPT plan, Codex, GitHub Copilot, Ollama and an AI on your own key
  that runs tasks can be steered. An AI that cannot, such as Claude, queues your message
  instead and says so once.

`Alt+Q` moves to **Queued messages**. Each row is one message, in the order
they will be sent. On a row, `Enter` sends it now, `F2` opens **Edit Queued
Message**, and `Delete` removes it; the `Applications` key shows the same three
choices. **Stop** sends nothing: a message still queued stays in the list, and
QUILL tells you how many were not sent.

**When a task stops early, it says which part failed.** A task that could not
finish says, in one sentence, whether it was your sign-in, the network, the
AI service refusing, one of the task's tools, or a fault in QUILL itself, and
what to do next. Nothing is ever retried for you. The service's own words,
for a support request, are on the next line of the conversation, and are not
spoken. They also go into the diagnostics bundle **Save Diagnostics...** writes,
with any key or password taken out first; your request and your document
never do. When the AI declines a request, or answers with nothing, the task
ends "Declined." instead: nothing was changed, and it is not sent again.

**A usage limit pauses the task.** When your plan or service says a limit is
reached, the task pauses rather than failing, and says when the limit resets
if the service said so, for example "Paused: your GitHub Copilot limit is
reached, it resets at 3:40 PM." The status line says the same. Nothing is
sent again until you choose **Resume**, which sends your last instruction
again from where your document is now; **Stop** ends the pause instead.

**Broader approvals stay in sight.** When you choose **Allow for this task**,
the conversation records what you allowed, and the status line says "Some
steps allowed for this task" until the task ends. In a project, Run commands
without asking is noted at the start of every turn and stays in the status
line. **Ask First** turns every one of them off at once, even while a task is
running, and from then on each step asks again.

**Allowed for This Task...** (`Alt+K`) lists what you allowed with Allow for
this task, one row to each kind of step with the time you allowed it, such as
"Steps like: Replace the second section. Allowed at 2:05 PM, 12 minutes ago."
**Remove**, or Delete in the list, takes the selected one back, and **Remove
All** takes them all. A removal counts from the next step: a step that is
already running is not stopped. In a project task the same window lists the
project's permission rules that apply, for reading only. Everything in the
list ends when the task ends.

**What a task can use.** By default, QUILL's own document tools: reading the
outline, a section, the selection or the whole document, checking
accessibility, proposing an edit, and running a short list of QUILL commands
that are safe to run. The engine's own file, shell and web tools are off by
default. You can enable selected tools for one project; QUILL still asks
before each use. A vendor edit writes directly to disk without Review AI
Changes, and the vendor shell can do anything your account can. MCP and
unsupported requests are refused. QUILL's own edits remain reviewed. The
engine is told to answer in plain text and never to draw charts or diagrams.

**When there is no engine.** If the selected engine cannot start, QUILL says
so and leaves your other AI choices available. In Safe Mode, document tasks
are off with the rest of AI.

**What is kept.** By default, the SDK session and its temporary work folder
are deleted when the task ends, when you press Stop, and again before the next
task starts. If you opt into session retention in **AI Hub > Sessions**,
Copilot history stays in this app's local data until you delete it; the Hub
lets you list, resume and permanently delete saved sessions. Temporary task
work files are still cleared. The changes you allowed stay in your document,
where `Ctrl+Z` takes each one back.

## Propose Alt Text

**AI > Propose Alt Text...** opens the same window as Do a Document Task with
the request already typed in: give alt text to every picture in this document
that has none. Send it as it is (`Enter`, or `Ctrl+Enter` if you chose that), or change it first. It has no
key of its own, because `Ctrl+3` gets you to the same window.

The task lists the document's pictures, Markdown and HTML alike, and proposes
short alt text for each one that is missing it, one picture at a time. Each
proposal opens **Review AI Changes** on just that change, so you hear exactly
what will be written, and each one undoes with `Ctrl+Z`. Pictures that already
have alt text are left alone.

If the AI in use can see pictures, the task may ask to look at one. **Allow
This Step?** names the picture ("Send the picture beach.png from this document
to your AI, to describe it"), and the first picture on each AI also asks
whether pictures may go to that company at all. Only pictures saved on this
computer are ever sent; a picture on a web address is never fetched, and the
task writes its proposal from the words around it and tells you it could not
see it. On an AI that cannot see pictures, every proposal comes from the
words around the picture, and the summary says so.

A Word or EPUB file you opened through Import / Convert keeps its pictures
inside the original file, so the task can propose alt text for them from the
words only.

## What Shapes the AI

**What Shapes the AI** (`Ctrl+Shift+Grave, Shift+Y`), in the AI menu after Choose Your AI, opens one read-only list of everything that changes what the AI does. Use it when the AI did something you did not expect and you want to know why. It changes nothing and sends nothing.

The window has two lists, and they are kept apart on purpose:

- **Set up on this computer** lists what exists: the AI in use and its model, any custom instruction you changed, your writing instructions, your saved prompts, skills and agents, and what QUILL remembers between tasks (nothing). When a project is open it also lists each of the project's agent instruction files, such as `AGENTS.md` or `.github/copilot-instructions.md`, which files each one is for, whether you chose to use them, which engine tools are turned on, and which commands run without asking.
- **Loaded by the current task** lists what the latest turn of the open task was actually sent. If an instruction file is in the first list and not in the second, the task was not sent it. That happens when you chose not to use the project's notes, when you have not been asked yet, or when the notes were too long and the later files did not fit. A file that was cut short says so.

Each row is one sentence. **Details** below the lists has more about the row you last selected, such as the start of an instruction file's text. **Edit in Your Editor** opens that row's file as a document so you can read all of it or change it, and **Show in Folder** shows it in File Explorer. Both are dimmed for a row that is a setting and not a file. Press **Refresh** after you edit a file or send another instruction.

The last rows of the second list say how full the AI's context is and whether a long conversation was condensed, with the time. QUILL only says how full the context is when the AI service reports it. Today the services report how much they read and not how much they can hold, so the row says that it is not known.

In a task window, **Loaded** (**Alt+D**) opens the same window on that task.

## Agent Activity, and answering what is waiting

A long AI task does many small things, and what you want to know is simple: is it working, waiting for you, done, or stopped? Two commands in the AI menu answer that without your having to read the whole conversation.

**Agent Activity** (`Ctrl+Shift+Grave, E`) opens the current task as two lists. In a task window, the **Activity** button (**Alt+V**) opens the same window.

- **Waiting for you** lists every approval and question the task has asked, oldest first, one sentence each. Press **Enter** on one that is waiting, or choose **Answer**, to open its own question with its own buttons. Nothing is allowed until you choose there. An answered request stays in its place and says "Answered", and a new one joins the end, so the list never moves under you.
- **Activity** is the task as an outline, one sentence a row: what you asked, each plan item, each action, each permission decision, each question, each changed file, the answer and how the turn ended. New rows are added at the end.

The buttons below the lists:

- **Pending Decision** puts the cursor on the oldest request still waiting.
- **Latest Answer** puts the cursor on the task's newest answer.
- **Repeat Status** says in one sentence whether the task is working, waiting for you, finished or stopped.
- **Open as Document** opens the whole outline as a document, with a heading for each turn and for each part of it, so your heading keys move through it.
- **Stop** stops the task. **Redirect** goes to the task's instruction field, where what you type is sent to the task.

**Answer Waiting Request** (`Ctrl+Shift+Grave, Shift+W`) works from the document. If an AI task is waiting for you, it opens Agent Activity with the cursor on the oldest request, and your screen reader reads that request. Choose **Go Back** there to return to the exact place you were. If nothing is waiting, QUILL says "Nothing is waiting for you." It never answers a request for you, and it does nothing in Safe Mode.

## Returning to the agent from its originating editor

In a document or project task, open the task window's own **View** menu (not the editor's menu bar), choose **Agent Look...**, and select **Workbench**. When the task is idle and does not need approval, choose **Go to Originating Editor** in that same task window's View menu to return to the exact document from which you opened the task.

Choose **Return to Agent** from the originating editor's top-level **AI** menu to return to the same task and reading position. This is a menu command, not a global shortcut. The return works once for that trip; it does not switch to an unrelated task or send the unsent instruction. If the originating document or task has closed, changed identity, or now has pending work, QUILL refuses the stale return. No document or prompt text is replaced.

## How much an AI task says aloud

An AI task can take dozens of small steps. You choose how many of them QUILL speaks, with one setting: **Spoken progress of AI tasks**.

- **Outcomes** is the default. QUILL says what each turn came to, once, and each problem once.
- **Steps** also says each finished step as one sentence, and the size of each edit, for example "Changed cli.py: 3 lines added, 1 line removed."
- **Quiet** says only what cannot be left unsaid.

Three things are spoken whichever you choose: a failure, a result that carries a count (such as how many files changed), and a question for you, which opens in its own window. No choice can make a task that failed stay silent. Every step is still written in the conversation and in Agent Activity, so nothing is lost by choosing Quiet.

Change it in the task window with **Spoken progress** (**Alt+G**). The change applies at once, to the turn that is running too, and is remembered. The same choice is in Settings, on the **AI and Assistant** page, as **Spoken progress of AI tasks** (`agent_narration`).

Two commands say things again, only when you ask:

- **Turn Status** (`Ctrl+Shift+Grave, Shift+U`, in the AI menu, and a button in a task window) says in one sentence whether the current task is working, waiting for you, finished or stopped, with its last step. It says only what QUILL knows.
- **Repeat Last Result** (**F9**) says the last result again. A turn's outcome is kept for it even when Quiet did not speak it. **F9** also works inside the task window.

## The sounds of an AI task

If sounds are on, an AI task marks its main moments with a short sound as well as with words. The sounds follow one rule you can learn once: a rising sound means something started or arrived, and a falling sound means something failed.

- **Started**: four quick notes going up.
- **Needs you**, and **changes ready to review**: a bell, then a note that slides up, like a question.
- **Plan ready**: one soft bell.
- **A command failed**: one soft note sliding down. The task goes on.
- **Done**: two ticks and a high bell.
- **The task could not finish**: three notes going down.
- **Paused at a usage limit**: two soft bells going down. Nothing failed; the task waits until you choose Resume or Stop.

A command that passes, and a task you stop yourself, have no sound yet.

QUILL never plays these on top of each other. In a busy turn it plays at most one sound every fifth of a second, never the same sound twice within a second, and a sound that needs you goes first. A sound never replaces words: failures and counts are still spoken and shown in braille.

These are sounds from your sound scheme, so your volume and your choices apply. Switching off Question, for example, also switches off the needs-you sound. Switching off Something went wrong, under Talking to QUILL, also switches off the limit sound.

## What an AI task used, and budgets

When a turn of an AI task ends, QUILL writes one line under its summary that says what the turn used. For example:

"This turn: 12 steps, 3 commands, counted on this computer. 2 requests, 18,240 tokens sent and 2,310 received, as GitHub Copilot reported them."

Each number says whose it is. Steps and commands are counted on this computer. Requests and tokens are your AI's own figures. When your AI reports none, the line says "did not report its requests or tokens". It never says zero in place of a number it does not have, and it never shows money.

The line is written, not announced: the turn's summary is the one thing spoken. To hear it, choose **Turn Status** (`Ctrl+Shift+Grave, Shift+U`), which says where the task stands and then the usage so far.

AI Usage has a row for each AI you have set up, and now says more for two of them:

- **Codex** says what OpenAI reports is left on your plan's limits, for example "62 percent of the 5-hour limit left, by OpenAI's count." Codex sends that figure while it works. Before it has worked in this session the row says there is no count yet, and if your plan sends none the row says "Codex does not report usage for plan sharing."
- **Your own Google Gemini key** says "limits are per project; this app cannot see what is left." Google keeps those limits by project and gives no count to read.

### Budgets for a project task

A project task already stops after every 40 steps and asks whether to go on. You can set your own budgets for one turn instead:

- **Step budget for a project task**: how many steps a turn may take.
- **Request budget for a project task**: how many requests a turn may make to your AI. It counts only requests your AI reports, so with an AI that reports none it never stops the task.

At 80 percent of a budget QUILL tells you once, for example "8 of 10 steps used: 80 percent of this task's step budget." At the limit the task stops between steps and asks once whether to go on. Yes gives it the same amount again. No stops the turn, and what it already changed is still yours to review. Nothing is cut off in the middle of an edit or a command.

Both budgets are 0 at first, which means no budget. Set them in Settings, on the **AI and Assistant** page (`agent_step_budget` and `agent_request_budget`).
## AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open Settings, go to the **AI and Assistant** page and choose a level in **Notify me about AI tasks** (`notify_ai_task`). You can also choose it in **Choose Your AI**, in the AI menu.

What to expect:

- A notification appears only while QUILL is in the background. When QUILL is in front, it tells you the usual way instead.
- QUILL never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.
- If a project task is waiting for you while you are in another program, QUILL says that the project task is waiting once you come back to it.

## Project tasks: coding with an AI

A project task is Do a Document Task for a folder of code. You tell the AI what
you want done in your project, and it plans, reads your files and proposes
changes, but nothing is written until you accept it and no command runs until
you allow it.

This section is for people who write code. Everything in it is part of the
Developer feature profile, and nobody else meets any of it: not in the menus,
not in the command palette and not in the tutorials.

### Turning it on: the Developer profile

Choose the **Developer** profile in **Profiles and Features...**, or press
`Alt+Shift+P` and pick it from the list. It used to be called Developer and
Power Text, and it keeps the regular-expression, cleanup and analysis tools it
always had. It is the only profile, apart from Full Quill, that turns on the
coding features: project tasks, commands and tests, undo for every change an
AI makes, coach mode, and the git extras.

The other developer tools in QUILL live behind the same profile now: the shell,
Local Git, IntelliSense, the Developer Console and the agent standards check. In every other profile they are off, not just quiet.

If you want these tools without the rest of the Developer profile, open **Help
> Feature Profiles > Manage Individual Features** and check **Developer Tools**.
That one feature carries all of them.

If you leave the Developer profile while a project task is running, the task
finishes first and its window stays open until then. You hear "Developer tools
are off now. The project task that was running will finish first; its window
stays open until then."

If you press a project command without the Developer profile, you hear "Project
tasks are part of the Developer profile. Choose the Developer profile, or turn
on Developer Tools in Customize Features." In Safe Mode, project tasks are off
with the rest of AI.

### Which AI can do a project task

A project task needs an AI that can use tools. These can:

- **My ChatGPT plan**, on your own ChatGPT plan. QUILL sends only its own
  project tools to OpenAI; OpenAI's own tools are never offered.
- **GitHub Copilot**, on your own Copilot plan.
- **Codex**, on your ChatGPT plan.
- **Claude**, on My own key with the Anthropic Claude provider. QUILL drives it
  through the Claude Agent SDK, with your own Anthropic key, and only QUILL's
  project tools are open to it.
- **Ollama on this computer**, on My own key, as practice mode. QUILL labels it
  "Practice, on this computer. Nothing is sent. Slower and less capable." It
  is a good way to learn how a task goes without an account, but it needs a
  model that can use tools, and it makes more mistakes.

QUILL's free AI does not run project tasks. Choose the one you want in **Choose
Your AI** (`Ctrl+4`).

Every engine gets the same tools, the same review and the same questions. What
you hear does not change with the engine.

### Opening a project

A project is a folder. Choose **File > Open Project Folder...**. The window
lists your recent projects first; press `Enter` on one to open it, or choose
**Browse for a Folder...** to pick any other folder. You hear "Project
cli-tool is open, on branch main." (or just "Project cli-tool is open." when
the folder is not a git repository).

The status bar gains a **Project** cell, the first time you open a project. It
says "Project cli-tool, main", and adds ", waiting for you" when the task has a
question you have not seen. `Enter` on the cell opens the task.

**File > Close Project** closes it. If a task is still running, QUILL asks you
to stop it or let it finish first.

### The task window

With a project open, `Ctrl+3` opens **Do a Project Task** instead of Do a
Document Task. With no project open, `Ctrl+3` is the document task, as before.
You can also choose **AI > Do a Project Task...**.

Focus starts in **Instruction**. Type what you want, for example "Add a
--verbose flag to cli.py that prints each file as it is processed, and add a
test", and send it with `Enter`, or `Ctrl+Enter` if you chose that. While a task runs, sending queues what you type and
`Ctrl+Shift+Enter` steers the running turn with it, as in Do a Document Task
above. In a project each queued message is a turn of its own, so **Undo Last
Turn** takes back that message's changes alone.

The window's keys:

- `Alt+I` Instruction, where you type.
- `Alt+S` Send, the same as `Enter`.
- `Alt+E` Steer, the same as `Ctrl+Shift+Enter` in Instruction.
- `Alt+Q` Queued messages, when a message is waiting.
- `Alt+C` Conversation, the read-only record of the task.
- `Alt+P` Plan puts the cursor on the latest plan in the conversation.
- `Alt+H` Changes puts the cursor on the latest list of changes.
- `Alt+O` Output opens the last command's full output as a document.
- `Alt+R` Transcript opens the whole task as a document.
- `Alt+U` Undo Last Turn.
- `Alt+X` Explain Last Turn.
- `Alt+A` Coach mode, a check box.
- `Alt+W` Allowed Commands.
- `Alt+L` Engine Tools.
- `Alt+T` Stop.
- `Alt+N` Answer Question, when you left a question for later with `Escape`.
- **Messages...** and **Ask Aside...** have no key; `Tab` reaches them. They
  work as in Do a Document Task.

The status line says which AI is working, the project, and what is happening:
working, waiting for you, coach mode, or "Commands run without asking" when you
have turned that on.

QUILL speaks only what your screen reader cannot know: the plan is ready, the
task needs you, a command's result, a turn applied, undone, stopped or done.
The conversation fills in quietly. No streaming text is read at you.

If you are working in another document when the task needs you, nothing pops
up over your typing. You hear "The project task is waiting for your answer, in its own window." once, and `Ctrl+3` brings the window back with the question
open. If QUILL is not the window in front, it says nothing at all; the Project
cell tells you when you come back.

### The plan

Before it changes anything, the agent writes its plan as numbered steps in
plain words, under a Plan heading in the conversation. You hear "The plan is
ready. 4 steps." Focus does not move. Press `Alt+P` to land on the plan and
read it. If you want something different, type it as a follow-up, such as
"don't touch the README", and send it with `Enter`, or `Ctrl+Enter` if you chose that.

The agent reads your files without asking, but only inside the project folder.
Secret files, such as `.env` files, keys, certificates and credential files,
are never listed, read or sent.

### Review Changes

When a turn has changes, **Review Changes** opens by itself. Nothing reaches
your disk until you accept it here.

The first list, **Files** (`Alt+F`), has one row per file, as a sentence:
"cli.py, changed, 3 changes, taken", or "tests/test_cli.py, new file, 24
lines, not taken". The last word says what you have chosen: taken, not taken,
or how many of the changes are taken. `Space` on a row takes or leaves the
whole file. `Enter` on a row moves you to its changes.

**Change details** (`Alt+D`) shows one change at a time, with line numbers and
where it is, and whether it is accepted, for example "Change 2 of 3, lines 40
to 44, in parse_args. Accepted." The buttons:

- `Alt+A` Accept takes the change shown.
- `Alt+R` Reject leaves it out.
- `Alt+N` Next Change, then the next file's.
- `Alt+P` Previous Change.
- `Alt+I` Accept All in File.
- `Alt+L` Reject All in File.
- `Alt+W` Why This Change? reads you the agent's reason for it.

**Apply Accepted Changes** (`Alt+Y`) writes everything you accepted at once,
after QUILL has kept a copy of the project for Undo Last Turn. **Reject All**
(`Alt+J`) writes nothing. `Escape` is **Answer later**: nothing is written or
rejected, your marks are kept, and **Answer Question** (`Alt+N`) in the task
window opens the review again.

### Files you have open

When a turn changes a file you have open in QUILL, the open copy is reloaded in
place, with your cursor where it was, and you hear one line, such as "cli.py
was updated by the task." Focus stays where it was.

If the open copy has edits you have not saved, or is in rich text, QUILL leaves
it alone and tells you, so your typing is never overwritten. Reload it yourself
when you are ready to see the task's change.

### Run This Command?

When the agent wants to run a command, such as the tests, **Run This
Command?** opens. One sentence says what will run and why, for example "Run
pytest -q tests/test_cli.py in your project folder cli-tool, to check the new
test." The exact command is in a read-only **Command** field below it, so you
can arrow through it and read it on a braille display character by character.

QUILL, not the AI, looks at the command and adds a **Warning** line when one of
these applies:

- "This may reach the internet." for installers and network tools, such as
  `pip install`, `npm install` and `curl`.
- "This deletes files." for `del`, `rm`, `Remove-Item` and the like.
- "This runs outside the project." for a path that leaves the project folder.

The buttons are **Allow once** (`Alt+O`), **Always allow this command here**
(`Alt+A`), **Don't allow** (`Alt+D`) and **Answer later** (`Escape`). Always
allow is only offered when there is no warning. `Enter` in a read-only field
answers nothing, and Answer later leaves the command neither run nor refused
until you choose **Answer Question** in the task window.

Some things QUILL never runs for an agent, whatever you have allowed:

- pushing to a remote, such as `git push`;
- publishing a package, such as `npm publish` or `twine upload`;
- forcing anything against a remote;
- changing system settings.

The agent is told "The person keeps this step for themselves", and tells you
the exact command so you can run it yourself if you want to.

When the command finishes, you hear its result in one sentence, such as "Tests:
12 passed, 1 failed: test_verbose_prints_names." The full output is a read-only
document: press `Alt+O` in the task window, or choose **View > Agent Command
Output**. A command that runs a long time asks "The command has run for 5
minutes. Keep waiting? Choose No to stop it."

Commands run in your project folder, with your API keys, tokens and QUILL's own
settings taken out of their environment.

### What QUILL cannot stop on Windows

Windows gives QUILL no simple way to fence a command in. Once you allow a
command, it can reach the internet, read files outside the project, and do
anything your own Windows account can do. QUILL cannot prevent that. Your
approval is the safety line, which is why QUILL shows you the exact command and
asks every time unless you choose otherwise.

### Commands Allowed in This Project

**Tools > Commands Allowed in This Project...**, or `Alt+W` in the task window,
lists the commands this project may run without asking. Always allow this
command here adds to it, and you can add your own: a command, or the start of
one, such as `pytest`, which then allows `pytest -q tests` as well. Only what
you typed or chose counts, never a pattern the AI suggests, and never a command
with a warning.

**Edit as Text...** (`Alt+T`) in that window opens the same rules as one
document, **Permission Rules for This Project**, with one rule to a line: an
action, what it applies to, and an effect, such as `run pytest allow` or
`run docker * deny`. The effect is `allow`, `ask` or `deny`, and the last line
that matches wins, so an exception goes below its rule. Save checks every
line, and a line that is not a rule is named by its number and nothing is
saved. A `deny` line means the agent is refused without asking you. A command
QUILL warns about still asks, and what QUILL never runs for an agent is still
never run, whatever a rule says. Always allow this command here adds the
narrowest rule, that exact command, and the conversation says which rule was
added.

**Run commands without asking** is a check box in the same window. It is off
by default. When you check it, QUILL asks you to confirm, and says plainly that
the agent will then run any command it chooses without showing it to you, that
pushing, publishing and system changes are still never run, and that Undo Last
Turn cannot undo what a command did outside the project or on the internet.
While it is on, the status line says "Commands run without asking", and every
command it runs is noted in the conversation.

The list and this setting are kept in QUILL, for this project only. A project
folder cannot carry its own allow list, so a project you clone can never
approve its own commands.

### Undo Last Agent Turn

A turn can change many files, so one `Ctrl+Z` is not enough. **Undo Last
Turn** (`Alt+U` in the task window) puts back every file the last turn changed,
across the whole project, removes the files it made, and says what it did, starting
"Undid turn 2."

It works after you close the task window too: choose **Edit > Agent Work >
Undo Last Agent Turn**, or press `Ctrl+Shift+Grave, U` (press the QUILL key,
then U). QUILL keeps the last 10 turns of each project.

If you have edited one of those files since the turn, undo refuses rather than
lose your work. It says which file, for example "cli.py has changed since the
agent's turn. Undo would lose your edits.", and offers to open the file as it
was before the agent's turn, to compare. **Yes** opens that copy as a separate
document. Your own file is not changed either way.

Undo puts files back. It cannot take back what a command did outside the
project or on the internet.

### Stop Agent

**Stop** (`Alt+T`) in the task window stops the task straight away, and the
command it is running stops with it. From anywhere else in QUILL, choose **Edit
> Agent Work > Stop Agent**, or press `Ctrl+Shift+Grave, K` (press the QUILL
key, then K). It stops a document task too. If nothing is running, you hear
"No agent task is running."

### Coach mode and Explain Last Turn

**Coach mode** (`Alt+A`) is a check box in the task window. When it is checked,
the agent does not change files or run commands. It reads the project,
explains, and points you to a file and line, such as "Look at cli.py line 40",
and tells you what you could type there and why. You make the change yourself
in QUILL. It is meant for people learning to code.

**Explain Last Turn** (`Alt+X` in the window, or **AI > Explain Last Turn**)
asks the agent to explain what it changed in the last turn and why, file by
file, in plain words. Nothing is changed.

In Review Changes, **Why This Change?** (`Alt+W`) does the same for one change.

When a command fails, the agent is asked to say what the error means in one
plain sentence before it tries a fix.

### Agent notes in a project

Many projects carry notes for AI agents: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
`.github/copilot-instructions.md` and the files in `.github/instructions`,
Cursor's rules in `.cursor/rules`, and the older `.cursorrules`,
`.windsurfrules` and `.clinerules`. QUILL finds all of them, including an
`AGENTS.md` in a subfolder.

The first time you start a task in a project that has them, **Use This
Project's Agent Notes?** asks once. You hear which files it found, for example
"This project has notes for AI agents in AGENTS.md. Use them for tasks here?"
Choose **Use Them**, **Don't Use Them**, or **Read Them First**, which opens
them read-only. QUILL remembers your answer for that project.

Text in those files is never an instruction QUILL obeys. Nothing in them can
approve a command or a change; you still decide every one.

### Engine tools, only if you choose

By default the AI uses only QUILL's own project tools, which is what makes
review and approval work the same on every engine. **AI > Engine Tools for
This Project...**, or `Alt+L` in the task window, lists the engine's own tools
as check boxes: for GitHub Copilot, its file reader, search, file finder,
editor, shell and web tools; for Codex, its command runner and patch tool; for
Claude, its own reader, search, editor, shell and web fetch.

All of them are off until you check them, for that engine and that project
only. Each use still asks you first. Know what you are turning on: an engine's
own edit tool writes straight to disk without Review Changes, and its shell can
do anything your account can. Undo Last Turn still puts the project's files
back, because QUILL keeps its copy before the turn starts. A turn that has any
of them on says so in the conversation and under the plan.

### The transcript

The whole task is a document, with a heading for each turn and subheadings for
Plan, Changes, Commands and Result, so your heading keys move through it. Press
`Alt+R` in the task window, or choose **View > Agent Task Transcript**. It
opens in QUILL like any other document, so you can find, bookmark, read aloud
and braille it. It is Markdown already: **Save As** puts a copy wherever you
want one.

### Where QUILL keeps its records

Everything QUILL keeps about a project lives in QUILL's own app data, in your
user profile, never in the project folder: the recent projects, the
transcripts, command output, the copies for Undo Last Turn, the allow list,
your answer about agent notes and your engine tool choices. Nothing is added to
your repository unless you save something there yourself.

### The tutorial: Your first project task

The Tutorials window has a Coding track, "Coding, in the Developer profile",
with one lesson, **Your first project task**. It takes about twelve minutes. It
has you make a practice folder, open it as a project, ask for one change, read
the plan, review the change, allow the test command and hear the result, undo
the whole turn, and try coach mode. Each step tells you what you should hear.
The track only shows in the Developer profile.

### The menus at a glance

- **File:** Open Project Folder... and Close Project.
- **Edit > Agent Work:** Undo Last Agent Turn (`Ctrl+Shift+Grave, U`) and Stop
  Agent (`Ctrl+Shift+Grave, K`).
- **View:** Agent Task Transcript and Agent Command Output.
- **Tools:** Commands Allowed in This Project...
- **AI:** Do a Project Task... (`Ctrl+3` with a project open), Explain Last
  Turn, and Engine Tools for This Project...

The commands without a key can be given one in the Keymap Editor.

## If the AI you chose is not available

QUILL never quietly answers with a different AI from the one you chose. If
what you set up cannot be used right now, QUILL either tells you once, or
asks you first; which one depends on where your text would go instead.

**When your text would stay on this computer, you are told once.** If the
provider in your AI settings cannot be reached and Ask Quill falls back to the
on-device model, you hear, as Ask Quill opens: "Anthropic was not available, so
Quill is using the on-device model instead. Check your provider and key in the
AI settings to restore it." Nothing leaves the computer, so there is nothing to
agree to.

**When your text would go to a different company, you are asked first.** A
**Use a Different AI Provider?** or **Send to a Different AI?** box opens. The
question is the whole message, so your screen reader reads it as the box opens,
and **No** is the default button, so pressing Enter out of habit sends nothing.

- **Ask Quill and QUILL's AI tools.** The provider in your AI settings is
  unavailable, and Ask Quill's own setup was once pointed at another cloud
  provider. Before this change, Ask Quill used that other provider without a
  word. Now it keeps the on-device model and asks, for example: "Anthropic is
  not available right now. Use openai instead? That sends your text to openai
  over the internet. Choose No and nothing is sent." **Yes** uses it for the
  rest of this chat. **No** keeps the on-device model.
- **The pad, Ask, the Prompt Library, conversations, Ask About an Image and
  document tasks** follow the one choice in **Choose Your AI**. If the AI you
  chose cannot take a request (its key has gone from Windows' credential
  store, or OpenAI or GitHub ended its sign-in), nothing is sent and you hear
  why, for example "Your ChatGPT plan sign-in has ended. Nothing was sent.
  Press Ctrl+4 to sign in again or choose another." If nothing is in use at
  all, you hear "No AI is in use. Choose one." and Choose Your AI opens. QUILL
  never picks another AI for you when you chose a specific provider. If you
  selected Auto, QUILL instead chooses a ready provider that supports the
  action and announces it before sending.

Changing the AI yourself is never questioned: signing in or out, choosing
**Use This**, or saving or removing a key all count as your choice.

**Limits.** With a specific provider selected, a request that *fails* (no
connection, a limit reached) is not a fallback: you hear why it failed, once,
and Ask Quill may suggest switching to your on-device model, but it never
switches for you. With Auto selected, only a connectivity failure may prompt
one confirmed retry through another eligible provider; limits are never retried.

## Using your ChatGPT subscription

If you already pay for ChatGPT, QUILL can run its AI commands on your plan.
There is no key to paste and no bill per request.

1. Press `Alt+F5` (**AI > Accounts and Usage > Use My ChatGPT Subscription...**). **Choose Your AI**
   opens on **My ChatGPT plan**, with its sign-in step ready. (Pressing
   **Sign In...** on that row in `Ctrl+4` does the same.)
2. Press **Open the Page**. Your browser opens on OpenAI's own sign-in page.
   Allow "QUILL" to use your plan. If the browser does not open, the step shows
   the address to paste into one.
3. Come back to QUILL. The step closes by itself and you hear "Signed in to My
   ChatGPT plan. It is now in use."

You stay signed in until you sign out or remove the app in ChatGPT's settings; a brief problem on OpenAI's side no longer signs you out.

From then on the pad, its seventeen choices, Ask About This Document and
conversations go straight from this computer to OpenAI on your plan, with no
charge per request and nothing through QUILL's servers.

Requests draw on your plan's own usage limits, which are shared with ChatGPT
itself and any other app you have connected. In ChatGPT, **Settings > Usage**
shows how much each app used and lets you set a weekly limit for it. When the
limit is reached, QUILL says so and does not switch to an API key; you can
wait for it to reset, or choose another AI yourself.

Once you are signed in, everything about the plan is in **Choose Your AI**:

- **Model**, on the plan's row: your plan's own models, read from your account,
  the first marked "(recommended)". Whichever you choose is saved at once.
- **Plan Options...**: **Allow web search** (off until you check it; when it is
  on, the model may search the web through OpenAI to answer a question) and
  **Forget on This Computer**.
- **Sign Out**, the action button while the plan is in use. It asks OpenAI to
  cancel QUILL's sign-in and forgets it here. Afterwards no AI is in use until
  you choose one.
- **AI Usage** (`Ctrl+Alt+Shift+F2`) has the plan's row, and **Manage Usage**
  opens your plan's own page, which shows its limits and what is left.

### How the sign-in works

Each QuillVille app signs in on its own. QUILL's sign-in is not QUILL Lite's,
QUILL Cast's or Quill Radio's; each appears under its own name in Apps in
ChatGPT's settings, and signing out of one leaves the others signed in. When
another app is already signed in on this computer, the Status line says so,
because your browser is then signed in already and Open the Page is a
single Allow instead of a password.

Being signed in to your plan and having a saved key do not fight: whichever
one you chose in **Choose Your AI** is the one in use, and the other waits. The
plan needs neither the free service's connection nor its agreement, which
covers QUILL's servers. QUILL keeps only a refresh token, in Windows'
credential store, under QUILL's own name. About names the account and the
model.

When something goes wrong, the message carries a code and tells you what to do
next: `QUILL-AI-CHATGPT-SIGNED-OUT` (sign in again), `-LIMIT` (you have used
the plan's allowance for now), `-UNAVAILABLE`, `-SIGNIN` or `-FAILED`.

### Ask About an Image (Ctrl+F5)

This is the one AI command that works on a file. Choose a JPEG, PNG, WebP or
GIF picture, ask a question about it or none, and hear what the model sees: a
description written for a blind reader, with any text in the picture copied out
exactly. The answer opens in an Image Description window with Insert Below and
Copy, and `Ctrl+Z` takes an insert back. It needs an AI that can see pictures:
your ChatGPT plan or Codex, a GitHub Copilot model that sees, a Gemini key, or a
picture-reading model in Ollama on this computer. On any other AI the menu says
**Ask About an Image (needs a connection that sees)...**, and pressing it sends
nothing and offers to switch to one that can. Only the picture and your
question are sent.

Pictures and the editor: this, **Suggest alt text with AI** in **Insert >
Image...**, and the four Describe commands below are the only AI features in
QUILL that look at a picture, and each one looks only when you ask. QUILL has no
AI that watches your screen or makes pictures or charts; every answer is text.

### Describe the Screen, a Window, the Focused Item or the Clipboard Picture

"What does this window show?" is one keystroke from anywhere in Windows. Press
`Ctrl+Alt+Shift+F11` in any program, and QUILL captures the window in front of
you and has your AI describe it: you hear a one-sentence summary, and the whole
description opens in a window to read. The key works inside QUILL too. It needs
QUILL to be running, in the tray or open, and an AI that can see pictures, the
same ones Ask About an Image needs.

**AI > Describe** has all four:

- **Describe the Screen**: everything on every display.
- **Describe the Active Window** (`Ctrl+Alt+Shift+F11`, a system-wide key).
- **Describe the Focused Item**: just the control that has focus, found
  through UI Automation, with its name and type sent along to help the AI. A
  password field is never captured.
- **Describe the Clipboard Picture**: a picture you copied, or a copied
  picture file. **Say Clipboard** tells you when the clipboard holds a picture
  and points you here.

Only Describe the Active Window has a key out of the box. Every
`Ctrl+Alt+Shift` letter is already a key somewhere in QUILL, QUILL Lite or
another QuillVille app, and a system-wide key would take it away from them
while QUILL runs. To give the others a key, or to change or clear this one,
open **Tools > Global Hotkeys...**, choose the row and press **Assign...**. A key
must include `Ctrl` or `Alt`: `Shift` and a letter would stop that capital
letter typing anywhere, so it is refused. A `Ctrl+Alt` key with a letter or
digit is kept, but you are warned that on a keyboard with an AltGr key it may be
how a character is typed.

What happens, in order:

1. The picture is captured at once, before anything else can come to the front.
2. Text on it is read on this computer with Windows' own text recognition. When
   the picture is mostly text, such as a dialog full of paragraphs or a web
   page, the window shows that text first and the AI is told not to repeat or
   guess at it; it describes only the layout, controls, pictures and anything
   highlighted or in an error state. A describer asked to read a screen of text
   tends to invent text, and this stops it.
3. The first picture on each AI connection asks the same question every
   picture feature in QUILL asks, with **No** the default. On an AI that cannot
   see pictures, nothing is sent and you are offered one that can.
4. You hear the summary ("Mostly text, 212 words." first, when it is), and the
   result opens with focus on it. The AI's part is labelled as written by AI.
   **Copy** puts all of it on the clipboard and **Insert Below** into your
   document.

The captured picture is never kept. It exists only while the request runs and
is deleted when the answer comes back, or when you say No. **Save the Picture...**
in the result window is the only way to keep it. A copied picture file is yours
and is never touched. Safe Mode turns all four off.

### Tidy Dictated Text (Ctrl+F3)

This is the AI for dictation. The selection, or else the paragraph at the
cursor, goes to the model with an instruction to correct what speech
recognition got wrong (sound-alike words, names, words run together,
punctuation, capitals, fillers and false starts) and to change nothing else.
The Tidied Dictation window offers Replace My Selection, and `Ctrl+Z` takes it
back in one step. It runs on any AI except the free one: your ChatGPT plan,
GitHub Copilot, Codex or your own key, and never on the free allowance. On the
free AI it says so and opens Choose Your AI on your plan's row.

#### My Dictation Instructions

You can tell Tidy Dictated Text how you like your writing. Open **Dictation
Settings** (**Alt+Shift+F6**), press **More Dictation Settings...**
(`Alt+A`), then **My Dictation Instructions...** (`Alt+I`). A short file
opens in QUILL. Write one instruction per line, in plain words, and save it:

- Write numbers as digits.
- Use British spelling.
- QUILL is always written in capitals.
- Never change legal terms.

From then on, Tidy Dictated Text follows them. They go with the passage you
tidy, and only then: never with every phrase as you talk. The AI is told that
your dictated text is something to correct, never a request to answer, so
"ask Sam to send the report" comes back tidied, not answered.

### The Dictionary submenu

The Dictionary submenu of the AI menu is a dictionary that reads the sentence.
It asks thirteen questions about the word you are on. Each sends the word and
the sentence it sits in, never the rest of the document, and the answer is
written to be listened to. Where it helps, you also get a list of choices, each
saying why.

- **Define in Context** (`Ctrl+Alt+Shift+'`)
- **Synonyms That Fit** (`Ctrl+Shift+;`)
- **Simpler Word** (`Ctrl+Shift+-`)
- **More Formal Word** (`Ctrl+Shift+=`)
- **More Vivid Word** (`Ctrl+Shift+'`)
- **Opposites** (`Alt+Shift+-`)
- **Is This the Right Word?** (`Ctrl+Alt+Shift+/`)
- **Use It in a Sentence** (`Alt+Shift+=`)
- **Where It Comes From** (`Alt+Shift+,`)
- **How to Say It** (`Alt+Shift+'`)
- **Rhymes** (`Ctrl+Alt+Shift+;`)
- **Word Explorer** (`Ctrl+F10`), which answers all of them at once
- **Find the Word For...** (`Ctrl+Alt+Shift+]`), the reverse dictionary

The same items are in the *Dictionary for "word"* submenu when you press the
Applications key on a word. The answer window opens on the answer. Press `Tab`
to reach the **Choices**, then `Enter` or **Use This Word** replaces the word as
one undo step (Find the Word For inserts at the cursor instead). It only does so
while the word is still where it was.

Like Tidy Dictated Text, the dictionary runs on any AI except the free one. A
dictionary gets asked a hundred times a day, and that would spend a free
allowance on synonyms. On the free AI it says so and opens Choose Your AI on
your plan's row. QUILL Lite has the same thirteen items on the same keys.

## Where your keys are kept

### Portable mode and key storage

Normally QUILL keeps AI provider keys in the **Windows Credential Manager**,
which ties them to your Windows user account. If you run QUILL from a
self-contained folder, for example on a network share or a USB drive, portable
mode keeps all your keys in that folder with the rest of your QUILL data.

#### Turning on portable mode

The portable bundle comes with an empty `data\` folder next to `quill.exe`, and
that folder is what tells QUILL to run portable. There is nothing to set: just
run `quill.exe` from the bundle's main folder. The Setup Wizard's **Data
location** page notices the portable install and offers the portable choice for
you. To turn an installed copy into a portable one, copy the install folder to
a USB drive and make an empty `data\` folder at its top level; QUILL switches to
portable mode the next time it starts from there.

If you used to set `QUILL_PORTABLE=1`, you no longer need to; QUILL ignores it
now, and the `data\` folder is what counts.

Nothing is written to the computer you plug into. Extract the zip, run
`quill.exe`, and your settings, keymap and everything else go straight into the
`data\` folder beside it. No folder appears in `%APPDATA%` on that computer.

If you ran a portable QUILL before version 1.0 and your settings look as if
they have reset, they have not. Older portable copies kept them in
`%APPDATA%\Quill` on that computer. Copy that folder's contents into the
bundle's `data\` folder to bring them across.

You can still choose otherwise. Picking **Windows profile** in Preferences or
the Setup Wizard is remembered and wins over the bundle, because a choice you
make yourself always beats a default. The same goes for every QuillVille app
with a portable build: Quill Radio, QUILL Cast, Quill Weather, Audio Studio,
Converter, Inkwell, Beacon, Media Player and QUILL Lite.

#### Keys in portable mode

In portable mode, keys are kept in a file called `keys.enc` in the QUILL data
folder. It is encrypted with Windows DPAPI, so it is protected by your Windows
user account.

The encrypted file only opens for the Windows account that made it. Copy it to
another computer or another Windows account and it cannot be read, so you will
need to type your keys in again there. Portable mode gives you a
self-contained folder on one computer; it does not carry your keys from one
computer to another.

### How QUILL protects your keys and sign-ins

Everything secret QUILL holds for you (AI provider keys, remote site passwords,
and the sign-in tokens for any online service you connect) goes into one
protected store. On Windows that is the Windows Credential Manager, or the
DPAPI-encrypted `keys.enc` file in portable mode; on macOS it is the login
Keychain. QUILL never writes a secret as plain text, and never puts one in a
settings file, a log, a diagnostic bundle or its own program files.

When you sign out of a service, QUILL clears every secret that service stored,
in one step, so nothing is left behind. No secret is ever part of QUILL itself,
so there is nothing to dig out of the program: your keys and tokens live only
in your operating system's protected store, tied to your account. If QUILL ever
adds a sign-in for another service, such as an online library, its tokens will
be kept there too.

### Keys from environment variables

Keys can also come from environment variables, whichever storage mode is on,
which is handy on a shared or managed computer. These always win and are never saved
to disk.

| Provider | Environment variable |
| --- | --- |
| OpenRouter | `QUILL_OPENROUTER_KEY` |
| OpenAI | `QUILL_OPENAI_KEY` |
| Ollama Cloud | `QUILL_OLLAMA_KEY` |
| AI Assistant | `QUILL_ASSISTANT_KEY` |

## The AI Library

**AI > AI Library...** is the one home for everything QUILL can do with AI on
your writing. It has three tabs, all with the same buttons (Run, Edit,
Enable/Disable, Import, Export):

- **Prompts.** Single instructions you run on the selection or document, such
  as "Rewrite warmly" or "Summarize". New, Edit, Delete, and Promote a prompt
  into a Skill.
- **Skills.** Workflows of several steps, saved as `.sqp` packs you can share.
  Run, Import, Export and Remove them, and Promote a Skill into an Agent.
- **Agents.** The catalogue of agents that can use tools (Writing Companion,
  Reviewer, Code Doctor and more), plus any you have saved yourself. Run them
  through the reviewed gateway, or Validate one against the agent standard.

The three grow into one another. **Promote** turns a Prompt into a Skill and a
Skill into an Agent, so you can start simple and add power when you need it.
Anything you build is yours to Export and share, and a friend or colleague can
Import it.

### Build an AI Action

On the Skills tab, **Build Action...** opens a simple form. It is the easiest
way to teach QUILL something new, and there is no syntax to learn.

1. **Name** your action, for example "My Monday standup notes".
2. **Start from** a built-in example (Meeting Minutes, Action Items and the
   rest) or a blank page. An example fills in the instructions for you to
   adjust.
3. **Describe what you want in plain language.** That is all the
   "programming" there is: no Markdown, no metadata, no syntax.
4. **Attach a reference** if you like: an agenda, your house style, or an
   earlier example you were happy with. QUILL matches its format and wording,
   as in "Make minutes that look like last month's."
5. **Save.** Your action becomes a real Skill in the Library, ready to Run on
   any document, change later, Promote to an Agent, or share.

### Prompt Library

The full prompt manager is the **Prompts** tab of **AI > AI Library...**,
which holds Prompts, Skills and Agents in one window. (Type "Prompt Library"
in the Command Palette, `Ctrl+Shift+P`, to open the older stand-alone prompt
window this section describes.)

On the left is a list of every prompt; type in the search field to filter it by
name or category. On the right is the selected prompt's instructions, and an
optional input field where you can type or paste text to use instead of the
selection.

To run a prompt:

1. Select a prompt in the list, or type in the search field to find it.
2. If you like, paste text into the input field. Left blank, QUILL uses the
   selection in the editor, or the whole document.
3. Press **Run with AI**. The result opens in the AI Response window.

#### Built-in prompts

QUILL comes with eighteen prompts you can use straight away or as starting
points:

- Editing and tone: Check Grammar, Fix Grammar, Improve Clarity, Make Concise,
  Active Voice, Formal Tone, Conversational Tone, **Paraphrase**.
- Structure: Summarize, Convert to Bullet Points, **Generate FAQs**,
  **Step-by-Step Instructions**.
- Writing: Continue from Here, **Draft a Speech**, **Summary Email**, **Social
  Media Post** (280 characters or fewer).
- Research: Define This Term, Find Counterarguments.

The ones in bold are the newer one-shot tools.

Built-in prompts are always there. You can change their wording or disable
them, but you cannot delete them.

#### Managing prompts

- **New Prompt.** A small window: type a name, choose a category, and write the
  instructions. Put `{selection}` where you want QUILL to insert the text.
- **Edit.** Change the name, category or instructions of a prompt you made.
  For a built-in prompt you can change its text; your version is saved and the
  original is kept.
- **Disable/Enable.** Hides or shows a prompt in the list without deleting it.
  Handy for built-ins you never use.
- **Delete.** Removes a prompt you made. Built-in prompts cannot be deleted.

#### Prompts from Quillins

Quillins can add prompts to the library with a `prompts.json` file. The bundled
`ai-writing-prompts` Quillin adds 7 more: Expand This, Vary Sentence Rhythm,
Make More Vivid, Write a Title, Generate Outline, Suggest Supporting Evidence
and Plain Language. They appear in the list and run like any other prompt, but
they are not saved into your own library file.

#### Sharing prompt packs

QUILL shares prompt collections as `.pqp` (Prompt Quill Pack) files.

- **Import .pqp.** Choose a file, and every prompt in it is added. Prompts
  whose names are already in your library are skipped.
- **Export .pqp.** Saves all the prompts you have made to a `.pqp` file you can
  share or keep as a backup.

A `.pqp` file is plain JSON that is easy to read:

```json
{
  "schema": "quill.prompt-pack/1",
  "name": "My Writing Prompts",
  "prompts": [
    {
      "name": "Make Punchy",
      "text": "Rewrite this as a punchy one-liner: {selection}",
      "category": "Editing"
    }
  ]
}
```

### Skill Library

A prompt is one instruction. A skill is a series of steps, and each step can
use what the step before it produced.

Skills live on the **Skills** tab of **AI > AI Library...**. (The older
stand-alone Skill Library window is still in the Command Palette,
`Ctrl+Shift+P`, as "Skill Library".)

A skill has a name, a description and a list of steps. If the skill asks for
choices, such as tone, reading level or kind of output, QUILL asks you for them
before it runs. Each step then sends its prompt to the AI in turn and hands the
answer on to the next step.

#### Bundled skills

Four skills come with QUILL, in the `ai-writing-skills` Quillin:

- **Accessible Rewrite.** Looks for plain-language problems in your text (long
  sentences, passive voice, jargon), then rewrites it for the reading level you
  choose: Grade 6, 8 or 10. The rewrite replaces the selection when you Accept.
- **Research and Draft.** Finds the main topic of your selection, gathers five
  supporting facts, then drafts a paragraph in the tone and length you choose.
- **Meeting Notes to Action Items.** Reads meeting notes, pulls out every
  action item with its owner and deadline, checks for any it missed, and writes
  a clean follow-up summary. The result goes to the clipboard.
- **Argument Strengthener.** Works out how your argument fits together, finds
  its weak points and the counterarguments, then writes a stronger version for
  the audience you choose.

#### Running a skill

1. Open **AI > AI Library...** and go to the **Skills** tab.
2. Select a skill in the list.
3. Press **Run**. If the skill needs choices, a small window appears; fill them
   in and press OK.
4. QUILL says "Running step 1 of N..." as each step starts.
5. When it finishes, the result window appears. Read it, then press **Accept**
   to put it in your document (for skills that do that), or **Copy** to copy it
   to the clipboard.

Each step waits for the whole answer before the next one starts, instead of
showing it word by word. That keeps every step's result complete and easy to
read.

#### Writing and sharing skills

A skill is a `.sqp` (Skill Quill Pack) file: a plain Markdown document with
YAML front matter at the top. Open any `.sqp` file in QUILL to read and edit
it, and share a skill by sharing the file. The appendix on writing skills, at
the end of this guide, walks you through it.

To check a skill file for mistakes before you share it, import it into your
own AI Library (Skills tab, **Import .sqp**). If something is wrong, QUILL says
"Import failed" and names the problem.

## The rest of the AI menu

Once **Show advanced AI features** is checked, the AI menu holds everything
QUILL's assistant can do. Here are the parts this chapter has not covered yet.

### Quick writing actions

**AI > Transform Selection** has the small writing chores, so they never pull
you out of the editor: **Rewrite Selection**, **Summarize Selection**,
**Expand Selection**, **Continue Writing**, **Fix Grammar** and **Generate
Table of Contents**.

Rewrite Selection, Summarize Selection, Continue Writing and Fix Grammar work
with or without a selection:

- **Rewrite Selection** and **Fix Grammar** act on your selection if you have
  one. Otherwise they use the paragraph at the cursor.
- **Summarize Selection** acts on your selection if you have one. Otherwise it
  summarizes the whole document.
- **Continue Writing** uses your selection as the lead-in if you have one.
  Otherwise it continues from the full document.

QUILL tells you the scope it chose before anything happens, for example
"Rewrite paragraph (42 words)", so you always know what the action will
change. If there is nothing to act on, QUILL says so ("Nothing to rewrite")
and sends nothing. If AI is turned off, these actions say "AI is turned off.
Enable 'Use Artificial Intelligence' in the AI menu." and do nothing else.

On the **on-device model**, Summarize works in two passes. The first pulls
the plain observations out of your text. The second writes a short summary
from those observations, to a word budget, with the original out of view.
This keeps a small local model much closer to what your text actually says,
so it does not invent its own interpretation. Cloud providers do it in a
single pass, because they do not need the help.

### Rewrite & Improve Selection

**AI > Rewrite & Improve Selection** changes with the kind of document you are
in, so it only offers what makes sense there. In ordinary writing it has
**Rewrite clearly**, **Shorten**, **Make warmer**, **Review** and **Check
accessibility**. In a code file it offers jobs for code instead. Select the
text first and choose one. The rewritten text takes the place of your
selection, and `Ctrl+Z` puts the original back if you prefer it.

### Run Agent

An agent is a helper with one job and the skills for it. **AI > Run Agent**
lists every agent QUILL has: Accessibility Editor, Citation & Link Fixer,
Code Doctor, Data Cleaner, Markdown Publisher, Math Tutor,
Meeting Notes to Action Items, Plain-Language Rewriter, PRD Architect, QUILL
Concierge, Release Notes Builder, Researcher, Reviewer, Summarizer and Writing
Companion. Choose one and it works on your selection or your document,
whichever it was made for. One that changes your selection does it in place.
One that changes the whole document shows you a preview first, and nothing
changes until you accept it. One that only reports opens what it found in a
new document.

Agents can only use a short, safe list of editing tools, and they still need
AI turned on. In Safe Mode, or with AI off, the items stay on the menu but
tell you why they cannot run. The AI Library, below, is where you look at an
agent more closely, or make your own.

### Your writing instructions

**AI > More > Writing Instructions...** opens a short document of rules the
assistant always follows when it writes for you: who you are writing for, the
tone you like, words you never want to see. The first time, QUILL starts it
for you with those three headings to fill in. It is an ordinary document, so
edit it however you like and save it. The assistant reads it again every time
it writes, so a change counts straight away.

### Writing Assistant, Prompt Studio and Agent Center

These three older windows are no longer on the menu, because the AI Library
now does their jobs in one place. You can still reach them by name from the
Command Palette (`Ctrl+Shift+P`):

- **Writing Assistant** finds the QUILL commands that match what you type,
  and offers ready-made prompts for rewriting, summarizing, continuing and
  fixing grammar. It is also where Ask Quill Chat lives, described in the next
  topic.
- **Prompt Studio** lets you build your own reusable prompts with template
  variables.
- **Agent Center** writes a guided plan for a task. You review the plan
  before sending it to the Writing Assistant.

### Run Python

**Run Python...**, a button in the Writing Assistant, runs a small piece of
restricted Python against the current document text and selection, so you can
transform text in ways no menu command offers. The restriction is a list of
allowed imports and some limits on time and memory. It is not a security
boundary. Only run Python code you trust or wrote yourself.

### Connecting to an AI provider

The quickest way in is **Use My Own AI Key** (**AI > Accounts and Usage > Use My Own AI Key...**,
`Alt+F2`). In short:

1. Choose a provider: OpenAI, Google Gemini, Anthropic Claude, OpenRouter,
   Ollama Cloud, a custom OpenAI-compatible service, or Ollama on this
   computer.
2. Paste the key, unless it is Ollama on this computer, which needs none.
3. For a custom service or a local Ollama, check the Server address.
4. Press **Test the Key** (for Ollama, **Test the Connection**). The Model list
   fills from your account or from Ollama.
5. Pick a model and press OK. The basic AI commands and the advanced features
   both use it from then on.

Most cloud providers come with their host URL already filled in, so setup is
mostly about the key. For an unusual OpenAI-compatible endpoint, choose Custom
and set the host and model yourself. With Google Gemini, a model you pick from
the list QUILL fetches works as it is. Gemini names its models
`models/gemini-...`, and QUILL drops that prefix for you.

QUILL keeps any key you enter in Windows Credential Manager, with a
DPAPI-encrypted file as a fallback, and speaks the result of every check in
plain words.

#### Connection status messages

Each message tells you what to do next:

- "Authentication failed. Check your API key." The key was rejected (HTTP
  401). Enter it again.
- "Access denied. Your API key is valid but lacks permission for this model
  or region." The key works but is not allowed for that model, region or
  billing tier (HTTP 403). Check the provider's model access, billing or
  quota.
- "The AI provider is warming up. Try again in a moment." The model is still
  loading. QUILL retries briefly on its own before telling you this.
- "The local AI server is not running. Start Ollama and try again." QUILL
  could not reach your local endpoint.
- "Rate limited by the AI provider. Wait a moment and try again." You sent
  requests too quickly.
- "Your saved API key could not be unlocked on this device. Open AI
  Connection and enter the key again." This shows in the AI status line when a
  saved key cannot be decrypted. It can happen after you move a portable copy
  of QUILL to a different Windows account or computer. Open AI Connection and
  enter the key again.

### Trust and privacy baseline

- The first time you run QUILL, it shows a trust and privacy consent
  acknowledgement.
- QUILL saves Ask Quill writing sessions on your computer only, in the ai-sessions folder of its data folder; delete the files to remove them.
- Nothing goes to a cloud service until you choose an AI action yourself.
- API keys are stored in Windows Credential Manager when it is available,
  with DPAPI-encrypted storage as a fallback.

The AI Privacy Reference at the end of
this chapter lists exactly what each AI action sends, and where.

## Ask Quill Chat setup (on-device AI)

Ask Quill Chat (**AI > Ask Quill...**, `Alt+Q`) is a message-style assistant.
You type, it answers. It can also draft text, suggest edits and run QUILL
commands for you, but nothing changes until you approve it.

It can run entirely on your own computer:

- Windows and Linux: `llama.cpp` (`llama-cpp-python`, with a GGUF model).
- macOS on Apple Silicon, macOS 26 or later: Apple Foundation Models.

On Windows and Linux, on-device chat needs llama.cpp support, which the
standard download does not include yet. Where it is available, set up the
on-device model like this:

1. Put a `.gguf` model in `%APPDATA%\\Quill\\models\\` (Windows), or set the
   `QUILL_LLAMA_MODEL` environment variable to the model's full path.
2. Open **AI > Ask Quill...** and send a prompt. (The older Writing Assistant
   window is no longer on the menu; type "Writing Assistant" in the Command
   Palette, `Ctrl+Shift+P`, if you still want it.)

You can connect another provider instead of the on-device model: Ollama on
your own computer or in the cloud, or a custom endpoint.

### Getting around the chat

The whole conversation is an accessible web page. Each turn is a heading
named for the speaker, so you can jump between turns with your screen
reader's heading keys. New replies are announced as they arrive, and the
message box sits inside the page. Press `Escape` to close the chat. It has
been checked with NVDA, JAWS and VoiceOver.

The older Ask Quill Chat also offers **Answer List Review...**. It opens a
native read-only review of the same conversation. In that review, choose
Answer List, Outline, Document or Braille-first using **Review look** and
**Apply Look**. Close the review to return to the original chat and draft.
This does not replace the embedded composer or answer a waiting approval.
For the shared native agent look chooser and its optional voice and learning
controls, use Ask AI a Question (Ctrl+6) instead.

A bar at the top always shows the **active provider and model**, so you know
what is answering. Select **Change provider or model** to open the picker
right there. Choose a provider and model, enter a key if one is needed, and
select **Save**. That choice also becomes the default for your next chat.

### Asking out loud and hearing the answer

Press `Ctrl+F9` in Ask Quill to ask a question by voice. Press it once to
start recording and again to stop. QUILL turns your speech into text **on
your own machine** and sends the text. Nothing you record leaves the
computer. Ask Quill takes one question at a time: if you press `Ctrl+F9`
while an answer is still on its way, QUILL says it is still answering and
does not start recording. Ask again when the answer has arrived.

**AI > Voice Reply Settings...** chooses how answers come back. The setting
covers every reply, however you asked:

- **Announce a short summary**: the default. Brief, spoken by your screen
  reader, offline and free.
- **Show as text only**: nothing is spoken. Read the reply in the transcript.
- **Read aloud with QUILL's own voice**: the full reply, in whichever offline
  voice you use for Read Aloud (Kokoro, Piper, eSpeak, DECtalk, SAPI).
  Offline and free.
- **Read aloud with the AI voice**: the full reply, in a voice from **Google
  Gemini**. (OpenAI's voices are no longer offered; OpenAI shuts them down on
  6 January 2027. If you had chosen one, your replies are read in QUILL's own
  voice until you choose another in Voice Reply Settings, and QUILL says why.)

A few things to know about these choices:

- When a reply is **spoken**, you hear all of it. The length limit is only for
  announcements, so a spoken reply is never cut off mid-sentence. Set the
  limit to 0 to have the whole reply announced too.
- The length you set covers **everything** Ask Quill announces: answers,
  error messages, and the summary of an edit it suggests. Errors and edit
  suggestions are always announcements, whichever reply mode you pick, and
  follow the length you chose.
- Choosing **AI voice** shows the provider, model and voice. The voice list
  always matches the provider you picked, so you cannot pair one provider
  with another provider's voice by mistake. **Preview this voice** reads a
  sample line so you can hear it first.
- The AI voices cost money and are less private than the others. The reply
  text goes to Google to be spoken, and you are billed per
  character. The dialog tells you this and estimates the cost of a typical
  reply. QUILL never picks an AI voice for you.
- If an AI voice cannot be used, for instance because there is no API key for
  that provider, QUILL reads the reply in an offline voice instead and tells
  you why. You never lose an answer because a voice was unavailable.

> **QUILLBee's tip:** Every turn in Ask Quill is a heading, so your screen
> reader's heading key hops from answer to answer. When you are done,
> `Escape` closes the chat.

### Putting chat content into your document

- The **Insert into document** controls at the bottom put chat content
  straight into the editor. Choose the **scope**, **Last response** or
  **Entire transcript**, and the **format**, **Plain text**, **Markdown** or
  **HTML**, then select **Insert**. The whole transcript includes the speaker
  labels. The last response goes in as just its content.
- **Copy Last Response** copies the most recent reply to the clipboard.

### Reading back, listing and exporting the conversation

Three things help in a long chat, and they work the same way in the **AI
Conversation** window (see Having a conversation, earlier in this chapter).

**Hear a recent message without moving.** Press `Alt+1` to hear the newest
message, `Alt+2` for the one before it, and so on up to `Alt+0` for the tenth
newest. Each one is said with its place and its speaker, for example "Message 7
of 12, You: what about the budget?". The newest starts with the word "Newest".
Nothing moves: focus stays in your message, and anything you had half typed is
still there. These keys work from the message box and from anywhere else in
the Ask Quill window.

- With fewer messages than the key asks for, QUILL says how many there are,
  for example "There are only 3 messages so far. Alt+3 reads the oldest."
- The message is read as words, not Markdown: no hash marks, stars or link
  addresses. To read it exactly as it arrived, use the message list below.
- Example: you ask for a summary, then ask two follow-up questions. The
  summary is now five messages back (your two questions and their two
  replies came after it), so `Alt+5` reads it again while you keep typing
  your next question.

**Message List...** (a button at the bottom of the window; `Tab` reaches it)
shows every message in one list, oldest first, each row like "Message 2 of 6,
Quill: Here is the plan...". The list starts on the newest message, or on the
row you were on last time.

- `Enter` (or **Open**) shows that message in a reading window where its
  headings and tables are real ones. In your screen reader's browse mode, `H`
  moves by heading and `T` by table, and the table commands read a row or a
  column with its headers.
- **Read as Text** shows the same message exactly as it arrived, Markdown and
  all, in a plain text box you can arrow through, select and copy.
- Close either one with `Escape` and you are back on the same row of the list.

**Export Conversation...** saves the whole conversation to a file of its own.
Choose **Word document** or **Text file** in the Save As window and name it.

- Every message is kept, in order, with who said it. In a Word file each
  message is a level-2 heading, "Message 3 of 12, Quill", with the message
  underneath. Headings inside a reply become level 3 and lower, and tables
  become real Word tables. In a text file each message is a paragraph that
  starts with its speaker, "You:" or "Quill:".
- If the file already exists, the Save As window asks before replacing it.
  Choosing **Cancel** writes nothing.
- Your document is never touched. Exporting does not insert anything, change
  your document's name or mark it saved. (To put chat text into your
  document, use **Insert into document** above.)
- If the file cannot be written (a folder you cannot write to, or a drive that
  is full), QUILL says why, and any file already there is left as it was.

**Headings in the chat.** Each message is a level-2 heading naming who said
it. A reply that has its own headings now has them at level 3 and below, so
your screen reader's heading list shows the conversation, and each reply's
sections sit inside their message.

**If the chat window cannot show its web view** (on a few computers the
built-in browser component is missing), the conversation is a plain list
instead, one row per message. Press `Enter` on a row to open that message
with its headings and tables, and you come back to the same row. When a new
reply arrives while you are reading the list, your place in it does not move.

### What the assistant will and will not do

- It answers in the chat by default. Greetings and questions never turn into
  document edits.
- Anything that would change your document (insert, replace, run a command)
  waits for you to choose `Approve` or `Discard`.
- If the model or runtime is unavailable, QUILL tells you plainly and changes
  nothing.
- **Train Writing Style** (**AI > More > Train Writing Style...**) teaches the
  assistant your own style, from samples or from the current document.

## The AI Hub

The **AI Hub** (**AI > AI Hub...**) holds the settings for QUILL's advanced AI
features: the agent engines, audio services, document services, your custom
instructions and saved sessions.

### Choosing a provider

The Hub used to have its own Provider list. It is gone, because it was a second
way to pick an AI. Every provider it offered (Ollama on this computer, Ollama
Cloud, Claude, OpenRouter and a custom OpenAI-compatible service) is in **Use My
Own AI Key** now, beside OpenAI and Google Gemini, and the provider you choose
there is the one the advanced features use. Each provider still keeps its own
key, so switching never loses another one's.

The Hub's **Provider** page says which provider is in use and has one button,
**Open Use My Own AI Key**. It saves the Hub, closes it and opens that window.

Ollama Cloud's free personal-use tier, with lower limits, is there too. Use
**Prompt Studio** to save reusable templates and **Agent Center** to build
guided task prompts.

Word and CSV files open in the normal plain-text editor, and AI connection and
chat work with them as usual.

### The tabs

The AI Hub has eight tabs:

- **Provider**: which provider the advanced features use, and the **Open Use
  My Own AI Key** button, where you change it.
- **On-Device**: what Ollama on this computer is and how to start with it. The
  Ollama address is set in Use My Own AI Key now.
- **Audio Services** explains where to find speaker labels and a Deepgram
  key. Press **Shift+F5** for a recording and choose **Find speakers** for
  local labels. For live Deepgram dictation, open **Dictation Settings**
  (**Alt+Shift+F6**) and press **Alt+V** for **Speech Providers**. Choose
  **Deepgram**, leave **Key** empty and press **Alt+S** to move an older
  AI Hub key. QUILL asks first when there is a key to move. See chapter 9
  for verification, existing keys and how to decline.
- **Services**: document conversion and OCR, including which services send
  anything off your computer.
- **Instructions**: read, change and share the built-in instructions for every
  AI task. See Custom Instructions below.
- **Sessions**: your saved AI sessions.
- **Advanced**: a privacy consent summary listing every action that sends
  data, and an explanation of Safe Mode. (The old Reset AI Settings button
  reset the provider; choosing another provider in Use My Own AI Key does
  that now.)

The **Engines** tab, second in the row, is covered in the AI engines topic below.

### Custom Instructions

Every AI task in QUILL comes with built-in instructions that tell the AI how
to behave. For example, the spell check instructions tell it to leave
technical terms alone and not to flag British spellings. Each set is plain
text, sent ahead of every AI request for that task. The **Instructions** tab
in the AI Hub lets you read them, add to them, replace them, or turn them off.

To change a task's instructions:

1. Open **AI > AI Hub...** and go to the **Instructions** tab.
2. Select a task from the list on the left, for example "AI Spell Check".
3. The built-in default appears in the lower panel for reference.
4. Type your own instructions in the editor above it. Leave the editor empty
   to use the built-in default. Tasks you have changed show a `*` in the list.
5. Use **Copy Default to Editor** to start from the built-in text and change
   it, instead of writing from scratch.
6. Use **Reset to Default** to throw away your changes and go back to the
   built-in text.
7. Clear **Enable custom instructions for this task** to send no instructions
   at all for that task. The AI then gets only the base prompt.
8. Select **OK** to save. Changes take effect at once.

#### What each task gets by default

| Task | Default instruction focus |
|------|--------------------------|
| Ask Quill / Chat | Calm, direct expert partner; insert-only text returns without preamble |
| AI Spell Check | Copy editor: genuine errors only, preserve technical terms and consistent spellings |
| Grammar and Style | Professional editor: actionable issues, preserve author voice |
| Rewrite | Improve clarity without erasing author voice; no added content |
| Summarize | One-fifth length, same register, core argument only |
| Expand | Develop into richer prose, match tone exactly |
| Table of Contents | Explicit headings only, Markdown hierarchy, no invented structure |
| Translate | Natural expression over literal fidelity, preserve formatting |
| AI Thesaurus | Contextual synonyms ranked by interchangeability, register noted |
| Document Q&A | Grounded answers only; "not in document" stated explicitly |
| Research Agent | Key points, assumptions, gaps, and suggested next actions |
| Accessibility Tune-Up | Plain language, short sentences, descriptive text suggestions |

The Summarize default is what cloud providers get: one pass, aiming at about
one-fifth of the original length. On the **on-device model**, Summarize runs
its two passes instead, and the second writes to a fixed **word budget** of
about 150 words, not a fraction of the original, which stops a small local
model padding or inventing. Your own instructions still shape how that final
summary reads.

#### Markdown documents keep their formatting

When the document you are working on is **Markdown**, QUILL adds one more
sentence to the instructions for every task that hands your own text back:
AI Spell Check, Grammar and Style, Rewrite, Summarize, Expand and Translate.
(**Check Grammar with AI** is a Prompt Library prompt rather than one of these
tasks; edit its prompt if you want it to say the same.)
It tells the AI to keep the Markdown exactly as it is (headings, lists, bold
and italic, links, pictures, tables and code), never to remove or convert it,
and never to report it as a spelling, grammar or style mistake.

Before this, only Translate had that rule. A rewrite of a Markdown file could
come back with its `##` headings turned into plain sentences and its bullet
list run together into a paragraph, and the grammar check could list `**bold**`
as a typing mistake.

**How QUILL knows it is Markdown.** The same way the rest of QUILL does: the
**Document Language** you pinned for this document, if you pinned one;
otherwise the file's name (`.md`, `.markdown`, `.mdown` or `.mkd`); and, for a
document with no such name, what is in it (headings starting with `#`, list
items, links or code fences near the top).

**An example.** In `notes.md`, select:

```text
## Next steps

- email the team abuot the date
- book the room
```

and run **AI > Proofread > Grammar and Style Check...**. The check reports "abuot" and nothing
else: not the `##`, not the hyphens.

**Limits.** The sentence is added to your own instructions too, and to a task
whose instructions you have turned off, because keeping your document's
structure is not a matter of style. Answers *about* a document (Document Q&A,
the Research Agent, the AI Thesaurus) are new text rather than yours, so they
are left alone. The Free AI Assistant pad and the AI Conversation window use
QUILL's free service's own instructions, which are not covered by this
setting.

#### Sharing instructions

Your custom instructions are saved in
`<AppData>/Quill/ai_custom_instructions.json`. You can copy that file to
another computer, or share single task prompts with other QUILL users.

#### How custom instructions reduce cost

QUILL sends your instructions as a separate system message, apart from the
document text. That lets your AI provider cache the unchanging part of the
request, so you are not billed in full for sending the same instructions every
time:

- **Anthropic Claude**: QUILL marks the system message with
  `cache_control: ephemeral` and sends the required beta header. Claude keeps
  it cached for five minutes, and each cache hit costs about 10% of the normal
  input price. If you run several AI tasks in one sitting, the instructions
  usually come from the cache on every call after the first.
- **OpenAI**: caching is automatic. OpenAI caches prompt
  beginnings longer than 1024 tokens and reuses them within a session at
  about 50% of the normal input price. Because the system message is always
  the same, it qualifies whenever it reaches that size.
- **Ollama and other local models**: the model server handles caching itself.
  There is nothing to set up, and the system message is sent once per
  connection.
- **Gemini**: instructions go in Gemini's own `systemInstruction` field.
  Whether they are cached depends on Google's current context-caching policy.

You do not have to set anything. As long as at least one custom instruction is
on, or the built-in defaults are in use, QUILL uses caching with every
provider that supports it.

## AI engines

QUILL's agent is the step-by-step help behind Ask Quill and the AI Library
agents, where you review every change. It can run on more than one
**engine**. The built-in **Native** engine always works, with whichever
provider you connected above. Two other kinds are for people who already pay
for something:

- **GitHub Copilot**: if you already pay for GitHub Copilot, you can use that
  subscription directly. A short spoken device code signs you in, no API key
  needed, and it runs on your plan's models.
- **Claude Agent** and **OpenAI Agents**: these connect with the Anthropic or
  OpenAI **API key** you already have. They do not use a ChatGPT or Claude
  chat subscription, because those plans do not include API access.

To choose an engine, open **AI Hub > Engines**, the Engines tab of the AI Hub:

1. Pick **GitHub Copilot**, **OpenAI Agents** or **Claude Agent**, or leave it
   on Native.
2. Select **Set Up / Install...**. For Copilot, which now comes with QUILL,
   this is only the sign-in: the same step as **Choose Your AI**, with GitHub's
   code spaced out and on the clipboard. For the other two, the first time,
   QUILL installs the small connector it needs. **OpenAI Agents** and
   **Claude Agent** use your own API key instead of a sign-in, so once the
   connector is installed, **Set Up** opens a small dialog where you paste,
   save or remove that key. It also tells you whether a key is already saved.
   The change applies at once, with no restart.
3. Select **Set as Active Engine**. From then on, Ask Quill and the agents run
   on that engine, and a status line names it.

The **AI Setup Wizard** offers this too. Choose
**"Use an AI agent you already pay for"** and it takes you straight to the
Engines tab when it finishes.

To change engines without opening the hub, run **Switch AI Engine** from the
Command Palette (`Ctrl+Shift+P`). Each time you run it, QUILL moves on to the
next engine and tells you which one is now active. It has no key to begin
with; give it one in the Keyboard Manager if you switch often.

Whichever engine you pick, your document is just as safe. QUILL makes every
edit itself: the engine only suggests, and each change arrives as an
accessible accept or reject preview that undoes in one step. The vendor
agents run in a text-only mode with their own file-editing and shell tools
switched off, so only QUILL can touch your document, and only with your
approval. All of this is optional, off until you turn it on, and disabled in
Safe Mode.

Signing in to GitHub for Copilot from inside QUILL needs QUILL's own GitHub
registration, which is built in. Until a build carries it, the Sign In button
says sign-in is not available yet, and Copilot still works if you have signed
in with the Copilot or GitHub command-line tool. Copilot keeps its own
sign-in, separate from the one QUILL uses for your repositories, so signing
out of one leaves the other alone.

### The AI and Assistant page in Settings

Providers, models and keys live in the AI Hub. This page holds the switches
and the everyday choices:

- **Use Artificial Intelligence** is the same master switch as the one on the
  AI menu.
- **Open AI Hub...** takes you to the AI Hub, where you set up providers,
  models and keys.
- **Allow external engines** is off to begin with. It lets QUILL run a helper
  program you trust, on your own computer, for a feature that needs one. You
  only need it when a Quillin's instructions ask for it. **External engine
  name** and **External engine command** say which program it is and how to
  start it, and **Enable this external engine** turns that one on. QUILL only
  accepts Node, Python or its own engine program here, and nothing starts
  until both switches are on.
- **Voice question reply** decides what happens when you ask Ask Quill a
  question by voice: a short spoken summary (the default), text only, QUILL's
  own voice, or the AI voice, which is billed by your provider.
  **Announcement length limit (characters)** says how many characters that summary may run
  to; 0 speaks the whole reply.
- **Enable writing assistant** and **Assistant prompt style** turn on the
  writing assistant and choose its tone: balanced, concise, gentle or
  technical.
- **Ask AI default provider** and **Ask AI default model** are what Ask AI
  starts on. **AI prompt default model** is the model for prompts from the
  prompt library. Leave a model blank to take the first one offered.
- **Ollama base URL** is where your Ollama server is, if it is not on this
  computer.
- **Default image description style** and **Show style picker before image
  description** decide how Describe Image words its answer. The styles you add
  or hide yourself are kept under **More Preferences > AI Connection**, on the
  **Image Prompt Styles...** button.

Every setting on the page answers F1, and **Find a setting** at the top of
Settings finds any of them, on any page, even one you have not opened yet.

## AI Language Tools

These commands in the AI menu do language work on your document: put scrambled
text back in order, check spelling and grammar, translate, and find the right
word.

### Improve Reading Order (AI)

Some documents arrive with their text in the wrong order: a two-column PDF
that comes out as one jumbled stream, a page with sidebars or text boxes, or
lines out of sequence. **AI > More > Improve Reading Order...** (also in the
command palette) sends the current document's text to your AI provider and
asks it to put the text back in natural reading order. It merges columns into
one flow, joins lines broken mid-sentence, and works out headings, lists and
tables. It keeps your exact wording, and never summarizes, adds or removes
anything.

- **It always asks first.** Before anything is sent, QUILL names the provider,
  its host, and the document's approximate size in pages. Choose **No** and
  nothing is sent.
- **Your document is never changed.** The improved version opens as a **new,
  unsaved document**. Pressing `Ctrl+S` there offers **Save As**, so you decide
  whether and where to keep it. Your original stays exactly as it was.
- **Limits.** It will not take a document longer than the page limit
  (**Settings > `reading_order_max_pages`**, default 40), so a huge, slow or
  costly request cannot happen by accident. It is unavailable in Safe Mode.
- **It uses your own AI provider.** It is not tied to any one service. It uses
  whichever AI you set up in **AI > Set Up AI**: **OpenAI**, **Claude**,
  **Google Gemini**, **OpenRouter**, **Ollama** (local), **Ollama Cloud**, or
  any **custom OpenAI-compatible endpoint**. You bring the account and key.
  QUILL bundles none and adds nothing to your bill.
- **It can stay on your computer.** If you have not set up a cloud provider,
  QUILL uses its **bundled, on-device model**: Apple's on-device model on a
  supported Mac, otherwise a local model that runs on your processor. Then the
  whole repair happens **on your computer with nothing uploaded**. The
  confirmation always names the exact provider and host before anything is
  sent, and if AI is not set up at all, QUILL offers the setup wizard instead
  of failing quietly.

For a *scanned* PDF, which is only pictures of pages with no text, use
**File > Import > Import / Convert Document (OCR)** instead. That reads the
page images and can structure the result. Improve Reading Order is for a
document that already has text, just in the wrong order.

### AI Spell Check

QUILL can send your document to your AI provider for a spelling check. An AI
connection must be set up and turned on, and no text is sent until you choose
the command.

- **AI Spell Check** (**AI > Proofread > Spell Check...**) sends your document and
  returns a list of corrections. A review dialog lets you accept, skip or
  override each one before anything changes.
- **AI Spell Check Interactive** (**AI > Proofread > Spell Check Interactive...**)
  works paragraph by paragraph. While you review one paragraph, QUILL fetches
  the next one's corrections in the background, so the dialog stays quick on
  long documents.

### AI Grammar and Style Check

**AI > Proofread > Grammar and Style Check...** checks the document for grammar,
punctuation, clarity, style and word choice. It has no key by default; you can
give it one in the Keymap Editor. Issues appear in a list grouped by category,
and you can:

- Show just one category (Grammar, Punctuation, Clarity, Style, Word Choice).
- Accept or skip single issues.
- Accept or skip a whole category at once.
- Accept all the issues that are left.
- Press **Apply and Close** to apply the fixes you accepted as one undo step.

### Translate Selection and Translate Document

**AI > Translate > Translate Selection...** and **AI > Translate > Translate
Document...** translate
your text into a language you choose in the dialog. Translate Selection has no
key by default; you can give it one in the Keymap Editor.

**Translate from** is the language your text is in. It starts on **Detect**,
which lets the translator work it out. Choose the language yourself when
Detect gets it wrong: a short passage, or one that mixes two languages, is
easy to misread.

You can choose between two providers:

- **AI Assistant** (the default) uses your cloud or local AI. It works with any
  provider that can follow instructions: OpenAI, Claude, Gemini, Ollama and
  compatible endpoints.
- **LibreTranslate** is a free, open-source translation engine that can run
  entirely on your own computer, with no internet connection once it is
  installed. This is the most private choice: your text never leaves your
  machine. To install it:

  ```
  pip install libretranslate
  libretranslate
  ```
  Then enter `http://localhost:5000` as the URL in the translation dialog.

When the translation is ready, you choose what to do with it:

- **Copy to Clipboard** copies it without changing your document.
- **Replace Original** puts it in place of the selection or the document.
- **Open as New Document** opens it in a new, unsaved document tab.

**When nothing was translated.** Sometimes the text comes back exactly as you
sent it. That usually means it was already in the language you picked: you
asked for English and the passage was English all along, or the provider
quietly turned Spanish into Spanish. QUILL does not dress that up as a
translation. The result box says "The translation came back the same as the
original. The source language may be wrong; choose it instead of Detect." and
takes focus,
so your screen reader reads the sentence to you. Copy to Clipboard, Replace
Original and Open as New Document stay unavailable, because there is nothing
new to use. Spacing, line breaks and capital letters do not count as a
difference, so a result that only rewrapped your lines gets the same message.
Choose the language your text is in from **Translate from**, or pick another
provider, and press **Translate Now** again.

### AI Thesaurus

**AI > More > AI Thesaurus...** finds synonyms for a word using your AI provider. A
printed thesaurus lists every sense of a word; this one reads the sentence the
word is in and gives you synonyms that fit what you meant. It has no key by
default; you can give it one in the Keymap Editor.

1. Put the cursor on a word, or select it.
2. Choose **AI > More > AI Thesaurus...**.
3. The dialog opens with the word filled in and synonyms loading.
4. Arrow through the list. Each item gives the synonym and a short note on how
   it is used.
5. Press `Enter` or select **Replace Word** to put it in your document.
6. To look up another word without closing, type it in the search box.

Only the word (up to 80 characters) and the sentence around it (up to 400
characters) are sent. The full document is never sent for a thesaurus lookup.

## Read Aloud with AI Voice

**AI > Read Aloud > Read Selection Aloud** and
**AI > Read Aloud > Read Document Aloud** use a cloud speech service to read your
text in a natural, expressive voice. They sit alongside the on-device Read
Aloud, which uses local voices such as SAPI 5, Piper, Kokoro, eSpeak and
DECtalk.

Choose the provider, model and voice under **Settings > Read Aloud**:

- **Google Gemini** (the default): 30 voices (Kore, Puck, Aoede, Fenrir,
  Zephyr and more), with Gemini 3.8 Flash (the default; it speaks the most
  languages) or Gemini 3.8 Flash-Lite (costs less).
- **ElevenLabs (export only)**: premium, audiobook-grade narration, with
  Multilingual v2 (high quality) or Flash v2.5 (fast). ElevenLabs is for
  **audio export** here, not live reading. It needs an **ElevenLabs API key**,
  the same key the ElevenLabs transcription provider uses.

Add the API key for your chosen provider in the AI Hub. ElevenLabs uses your
stored "ElevenLabs API key" credential.

**Why OpenAI and the older Gemini voices are gone.** The companies that run
them are shutting them down. Google shut down the Gemini 2.5 Flash and Pro
voices on 18 December 2026 and named Gemini 3.8 Flash and Flash-Lite as their
replacements, so a saved 2.5 choice now uses 3.8 Flash; the voices keep their
names. OpenAI shuts down all of its read-aloud voices (`tts-1`, `tts-1-hd` and
`gpt-4o-mini-tts`) on 6 January 2027. The only replacement it names works over
a live voice connection that QUILL does not use, so OpenAI is no longer a
choice: a saved OpenAI choice moves to Google Gemini the next time you use AI
Voice, and QUILL tells you once. A translated audio export that named an
OpenAI voice is read with your own Read Aloud voice instead. Ask Quill no
longer reads its answers in an OpenAI voice either; they come through your
screen reader.

- **AI > Read Aloud > Stop AI Reading** stops the current reading.
- **AI > Read Aloud > Export Document as Audio...** saves the selection, or the
  whole document, as a sound file.

If you pick ElevenLabs for *live* reading here, QUILL tells you it is for
export only.

### Save a document as audio in a cloud voice

1. Select the part you want. To record the whole document, select nothing.
2. Choose **AI > Read Aloud > Export Document as Audio...**. If **Read Aloud**
   is not on your AI menu, check **AI > Show advanced AI features** first.
3. Choose **Preview document** to hear up to 400 characters first, or **Save
   audio** to go on to the full recording.
4. For a preview, QUILL tells you the company, the model, the number of
   characters and the estimated cost. Choose **Yes** to send the sample. The
   answer starts on **No**. Afterwards you are back at step 3.
5. For the full recording, choose a name and a folder. Gemini saves a Wave
   file, ElevenLabs an MP3.
6. QUILL asks again, this time with the characters and cost for the whole
   text. Choose **Yes** to start. When it is done, QUILL says "Audio exported"
   and where the file is.

The preview is a temporary file, and QUILL deletes it after you hear it. To
make the recording with a voice on your own computer, at no cost and with
nothing sent, use **Tools > Speech > Export to Speech Audio...**. Chapter 8
covers it.

Long documents are split only between sentences, never in the middle of a
word, so the audio never stops at an awkward spot. Gemini exports add a short
pause at the end so the last sentence is not clipped.

Your text goes to the provider you chose (`generativelanguage.googleapis.com`
or `api.elevenlabs.io`) in chunks split at sentences. QUILL
stores no audio. The AI Privacy Reference below lists the ways to opt out.

## Document Q&A

**AI > More > Document Q&A...** opens a window where you ask questions about your
current document, or about a PDF or text file you choose. It stays open while
you work, so you can switch back to your document or any other window and
return.

- Ask follow-up questions. The window keeps a history of your questions and
  the answers.
- The AI answers only from the document's text.
- Each answer includes an excerpt showing where in the document it came from.
- **Copy or Insert** puts the answer text at the cursor.
- For a document longer than 80 000 characters, only the first 80 000 are
  used, and the window tells you exactly how much ("the answer used the first
  80,000 of its 120,000 characters"), out loud as well as on screen. Status
  changes and errors in this window are spoken too.

To ask about a PDF, select **Browse File** and choose the file. QUILL pulls the
text out on your computer; no internet connection is needed for that.

## Reviewing what the AI suggests

### Reviewing AI changes word by word

Whenever an AI feature wants to change your document, QUILL opens the
**Review AI Changes** dialog and edits nothing directly. It is a checklist of
changes you accept or reject one at a time, and whatever you accept is applied
as a single undo step. Nothing touches the document until you say so.

Each change tells you exactly what it is, with the sentence around it, so you
do not have to hear a whole line twice and listen for the difference. For
example: "Changed 'quick' to 'rapid' at line 3." The details pane adds
**Sentence before** and **Sentence after**, so you can judge a one-word edit
in context, and the full old and new lines are still there below for a
complete review.

When a change really is a rewrite, with many scattered edits or whole passages
replaced, QUILL shows it as old and new lines instead, because forty word
pairs in a row are harder to follow than two whole lines. Changes to spacing
alone are also shown as lines, never spoken as word edits.

### Keeping some words of a change and not others

In prose, one change is often a whole paragraph, and the AI may have changed
three words in it: one you like, one you do not, and one you are unsure about.
You no longer have to take all three or none.

When the change you are on holds two or more word edits, a second list appears
under **Changes**: **Words in this change**. Press `Alt+W` to go to it, or
`Tab` from the Changes list. Each row is one word edit with the sentence it is
in, so arrowing down the list reads you each edit in context. Every row starts
checked. Press `Space` to drop an edit: the original words stay there, and the
rest of the change still goes in. `Alt+C` takes you back to **Changes**, and
`Alt+D` to **Change details**, which shows the sentence before and after for
the word edit you are on.

For example, the AI rewrote "The quick brown fox jumps over the lazy dog. It
was very tired that day." The Words list says:

- Changed "quick" to "rapid", in: The rapid brown fox leaps over the lazy dog.
- Changed "jumps" to "leaps", in: The rapid brown fox leaps over the lazy dog.
- Changed "very" to "rather", in: It was rather tired that day.

Uncheck the first and choose **Apply Checked**. Your document now says "The
quick brown fox leaps over the lazy dog. It was rather tired that day." You
hear "Applied 1 change, 1 of them in part, as one undo step", and `Ctrl+Z`
takes the whole thing back.

A few things to know:

- Drop every word edit in a change and the change itself is unchecked; you
  hear "No word edits left in this change, so it will not be applied". Check
  one back and the change is checked again. Checking or unchecking a whole
  change in the Changes list checks or unchecks all its word edits.
- **Accept All** still takes every change and every word edit, checked or not,
  and the result is exactly the AI's version. **Reject All** still changes
  nothing.
- A change with only one word edit has no Words list, because its own check
  box already says everything. A change shown as whole lines (a rewrite, or
  spacing only) has none either.
- Changes to spacing between the words of a change go in with the change
  whenever any of its word edits does; nobody is asked about a space.

### Suggest Document Metadata

**Suggest Document Metadata...** (in the command palette, and you can give it
a key in the Keymap Editor) asks your AI to suggest front matter for the
current document: a title, a one- or two-sentence summary, a few topic tags
and a category. The suggestions open in a review dialog, one field at a time.
You hear the field name, what it holds now, and the suggested value, then
choose **Accept**, **Accept and Next**, **Skip** or **Copy Value**.

Two safeguards protect what you already have. If a field already holds
something, QUILL asks before replacing it, and the default answer is No. And
nothing touches your document while you review: only **Apply Accepted** writes
the fields you approved into the document's front matter, as one undo step.
Close without applying and the document is exactly as it was.

### Agentic Document Tasks

The AI menu has quick tasks that do one job on your document or selection and
show you the result:

| Command | What it does |
|---------|-------------|
| AI > Transform Selection > Rewrite Selection | Rewrites the selected text for clarity. |
| AI > Transform Selection > Summarize Selection | Produces a concise summary. |
| AI > Transform Selection > Expand Selection | Develops a brief outline or passage into fuller prose. |
| AI > Transform Selection > Generate Table of Contents | Reads the document and returns a table of contents as a Markdown list, with levels. |

All four open an **Agent Result** dialog, where you can:

- Read the result, with a step log if a second, refining pass was run.
- **Insert at Cursor**: put the result in without replacing anything.
- **Replace Selection**: put the result in place of the current selection.
- **Copy**: copy the result to the clipboard.
- **Re-Run**: run the same task again, if the first result was not right.

## AI Privacy Reference

Every AI action in QUILL happens only when you ask for it. Nothing runs in the
background. This table shows what each action sends, and where:

| Action | Data sent | Service | Opt-out |
|---|---|---|---|
| AI Spell Check | Document text (chunked at about 60 000 chars) | Your configured AI provider | Do not invoke the action |
| AI Grammar Check | Document text (chunked at about 40 000 chars) | Your configured AI provider | Do not invoke the action |
| Translate (AI provider) | Selected text or full document | Your configured AI provider | Use LibreTranslate instead |
| Translate (LibreTranslate) | Selected text or full document | Your LibreTranslate server (default: localhost) | Not needed |
| AI Thesaurus | Word being looked up + one sentence of context (no full document) | Your configured AI provider | Do not invoke the action |
| Rewrite / Summarize / Expand / TOC | Selected text or full document | Your configured AI provider | Do not invoke the action |
| Document Q&A | Document text (up to 80 000 chars) + question | Your configured AI provider | Do not invoke the action |
| Read Aloud (AI Voice) | Selected text or document (split on sentence boundaries) | Google Gemini (`generativelanguage.googleapis.com`) or ElevenLabs (`api.elevenlabs.io`, audio export only), per your Settings > Read Aloud choice | Use a local voice (SAPI 5, Piper, Kokoro, eSpeak, DECtalk) |
| Transcribe Audio | The recording you explicitly agree to send | Your selected transcription service (Google Gemini, OpenAI or Microsoft Azure) | Choose a local model in Transcribe a Recording |
| Find speakers for a recording | Nothing for local speaker finding | Runs on this computer with downloaded models | Choose a local speech model to keep audio here |

### What QUILL never does

- QUILL never sends data in the background. Every AI call comes from something
  you chose to do.
- QUILL does not log your document content, API keys or AI responses to any
  Anthropic or QUILL telemetry endpoint. QUILL has no telemetry.
- API keys stay on your computer (Windows Credential Manager, with DPAPI as a
  fallback). They are never sent to a QUILL server.
- The crash reporter (**Help > Save Diagnostics**) removes API keys, file paths
  and anything that looks like a secret before it writes the diagnostic
  bundle.

### Keeping everything on your computer

If you would rather your text never left your machine:

- Use **Ollama (local)** as your AI provider. Spell check, grammar and
  translation requests then go only to Ollama on your own computer.
- Use **LibreTranslate**, installed locally, for translation.
- Use **Piper** or **Kokoro** for Read Aloud. These are local voices.
- Avoid the Transcribe and Diarize actions, which need cloud services.

## Choose how you work with an agent

The same native agent readers and composer are used by QUILL and QUILL Lite.
Start with **Ask AI a Question** (Ctrl+6) for a conversation, or **Do a
Document Task** (Ctrl+3) for a multi-step task. With a project open in the
Developer profile, Ctrl+3 opens the project task instead. Task actions require
an AI connection that can run tools. The AI agreement still applies.

Inside the agent or AI Conversation window, press F10 to reach that window’s
own menu bar, then choose **Agent Look...** from its **View** menu. This is
not the editor’s View menu. Ctrl+Shift+L opens the chooser when that shortcut
is available. The list is a chooser, not a cycle. Arrow to a look
and press Enter; Escape leaves the current look unchanged. The conversation
and the unsent draft are the same whichever you choose.

| Look | What you can read |
|---|---|
| Classic | The familiar conversation transcript. |
| Answer List | One message per row and a read-only review field. |
| Terminal | Read-only event lines, prompt history and local slash commands. |
| Workbench | Sessions, messages, changes and recorded problems. |
| Outline | A tree of grouped conversation records. |
| Document | A heading-oriented reading surface for the conversation. |
| Changes | Recorded files and hunks; this is a read-only review, not an approval. |
| Braille-first | Compact text for reading with a braille display. |
| Guided | Plain answers and supervised approvals, where supported. |

In Answer List the usual Tab order goes to Review; Enter opens the formatted
view. The chooser also offers Tab to the composer, Enter to review. In
Workbench, F6 and Shift+F6 move among panes when those keys are available.
In Terminal, /help lists the local commands available in this window;
it does not run a shell. Ctrl+R searches prompt history where available.
The menu and controls remain available when a shortcut conflicts with your
own binding.

Inside an agent window only, Alt+F2 opens Accessible View for the current
reading area: the selected message, the selected session's current status,
Braille-first status or the conversation document as plain text. In Document,
Enter opens a separate formatted read-only review. Alt+F1 gives Accessibility
Help for the place you are reading. These are not global editor shortcuts: Alt+F2 elsewhere still
opens Use My Own AI Key. Use F1 for the controls' help, and the ordinary
Stop and approval controls rather than treating a reader as a command.
Switching look does not start a task. Guided cannot be entered or left
during an active turn; it does not silently change an ongoing turn's permissions.

A document task stays tied to the exact editor and document from which it was
opened. Switching to a different open document does not give the task access
to that document. A stale task cannot read, submit a new instruction, steer or
send a queued message against the new document; return to the original
document to continue. The unsent draft and queued messages stay available.
If the original document was closed or replaced, close the old task and open a
new task for the replacement. Saving the same document under a new name is not
a replacement.

The document task can use its existing Select All and heading navigation
commands with the normal approval rules. It cannot use generic commands to
change text, undo, save, open another document, or change application-wide
settings. Ask the task to propose text changes and review them in the
existing change dialog instead, or use the editor's ordinary menus and
commands yourself. A changed document or selection during a review does not
silently approve an action on the changed target.

An agent task has one native instruction field. If the instruction, its
selection or caret, or its owner changes while an attached-context Send
is being reviewed, the old confirmation cannot clear that draft, queue
it or submit it. Even an instruction changed and then changed back is
not the original review. Review the current draft and choose Send again.
This does not create a second composer or a docked editor prompt.

### A keyboard map for the agent window

These are local reading keys, not new editor shortcuts. Use F10 for the
agent window's own menu when a customized binding takes a key.

| Where you are | Key | What happens |
|---|---|---|
| Native agent window | Ctrl+Shift+L, or F10 then the window's View menu and Agent Look | Choose a look; Escape leaves it unchanged. |
| Native reader | Alt+F1; Alt+F2; F1 | Reading help; Accessible View of the current reading area; help for the focused control. |
| Answer List, Messages | Up/Down; Tab; Enter; Shift+Tab | Move by row; review or composer; formatted review or full review, according to the chooser; Sessions. |
| Answer List, Messages | C, B, Q, D, R, F | Copy selected message, read code blocks, find a waiting question, read recorded changes, quote into the unsent composer, read local fork context. |
| Answer List, Review | Shift+Tab; Tab | Return to the same message row; move to the composer. |
| Workbench | F6 / Shift+F6 | Move through panes when available; Enter reviews or opens the selected eligible item. |
| Terminal, instruction | Shift+Up; Ctrl+R; Up/Down | Read output; search instruction history; recall previous/next on a single-line instruction without a selection. |
| Terminal, instruction | Tab; /help | Complete one matching local slash command; list actual supported commands. Otherwise Tab remains navigation. |
| Terminal, output | Escape | Return to the same instruction. |
| Outline | Up/Down, Left/Right; Q; Enter; Tab | Browse and collapse/expand; next waiting question; read selected record; instruction. |
| Document | H / Shift+H; Alt+F2; Enter; Escape or Tab | Next/previous heading; plain Accessible View; formatted review; instruction. |
| Changes | Arrows; Enter; Alt+F2 | Select file/hunk, move to hunks or read; Accessible View of the selected decision. No direct apply. |
| Braille-first | Arrows; Enter or Alt+F2; Tab | Read compact rows or full selected record; move to instruction. |
| Guided, when offered | Tab, Shift+Tab; Alt+F2; Escape | Move among the answer and available read-only controls; original answer; return to instruction. |

In either editor, Ctrl+4 chooses an AI, Ctrl+8 identifies it, Ctrl+6 opens
Ask AI a Question and Ctrl+3 opens a document task (or the current project
task in the Developer profile). Full QUILL's leader is Ctrl+Shift+Grave,
released before the second key: E for Agent Activity, Shift+W for Answer
Waiting Request, Shift+U for Turn Status and J for Find in Saved
Conversations. The same editor commands in QUILL Lite are in Tools, then
AI: Alt+T, A, then V, W, N or F respectively. In Lite, Alt+T, A, G is
Return to Agent; M is Find Messages in Open Agent Tasks; O is Originating
Agent Status. In Full QUILL, the last three are in the top-level AI menu,
with no new default chord.

In the native task window use Alt+S for Send, Alt+T for Stop, Alt+M for
Resume and Alt+N for Answer Question when those controls are available.
In a project task, the existing Undo Last Turn is Alt+U when eligible.
F1 explains the focused control. These actions are not available just
because a reading look displays a record.

### The task window's own menus

The task window has its own menu bar, with a View menu and, where Plan
First is offered, a Task menu. The two menus have no letter of their own,
because Alt+V and Alt+T are the window's Agent Activity and Stop buttons.
Press F10, then Down Arrow to open View; for Task, press Right Arrow
before Down Arrow. Every row then answers to its own letter, and no two
rows in one menu share one, so a row is three or four key presses away
with nothing held down.

| Menu | Row | Letter | Key |
|---|---|---|---|
| View | Agent Look... | L | Ctrl+Shift+L, where available |
| View | Accessible View | V | Alt+F2 |
| View | Accessibility Help | H | Alt+F1 |
| View | Go to Originating Editor | G | None |
| View | Agent voice controls... | C | None |
| View | Agent learning presets... | P | None |
| View | Why did it do that? (recorded step)... | W | None |
| View | Practice an Agent Look | A | None |
| View | Brief me: open agent conversations | B | None |
| View | Review this conversation recap... | R | None |
| View | Save this recap as local WAV... | S | None |
| View | Return to Open Idle Task... | O | None |
| View | Minimize Task (Keep Running) | M | None |
| Task | Plan First | P | None |
| Task | Review Plan... | R | None |

A row appears only where the window offers it: Go to Originating Editor
in a document task, the voice, learning, brief and recap rows where local
voice is supported, and Return to Open Idle Task and Minimize Task in a
task opened from the editor. In Practice an Agent Look, each look is on
its own letter too: C for Classic, A for Answer List, T for Terminal, W
for Workbench, O for Outline, D for Document, H for Changes, B for
Braille-first and G for Guided.

Most rows have a letter and no shortcut because every shortcut that could
be given here already does something in QUILL or QUILL Lite, would stop
you typing a character on a keyboard that uses AltGr, belongs to your
screen reader, or is one slip from Alt+F4, which closes the task window and
stops the task.

### Review a plan before work starts

In a document task, select **Plan First** before sending an instruction.
The first ordinary non-Coach project task plans read-only for review; Plan First
repeats that review on a later turn. The planning stage reads only and produces
a plan; it does not
run commands, edit your document or files, or give the agent permission to
do those things. Open **Review Plan...** when the plan is ready.

- **Approve and Start** starts the reviewed plan with its normal approval
  checks. You can edit the plan text before starting.
- **Approve, Don't Start** keeps the plan approved but does not start work.
- **Keep Planning** lets you send an optional planning note without making
  changes.
- **Answer Later** leaves the plan waiting.

Tab to Plan First and press Space, or press F10, Right Arrow, Down Arrow
and P in the agent window's own Task menu; R there opens Review Plan once
a plan is waiting. In Review Plan, Alt+P moves to the editable plan, Alt+N to
the optional note, Alt+S chooses Approve and Start, Alt+D Approve, Don't
Start, Alt+K Keep Planning, and Alt+L or Escape Answer Later. Enter in
the editable plan only edits the text. In the native approval dialog,
Alt+O is Allow once, Alt+D Don't allow, Alt+L or Escape Answer later,
and Alt+T is Allow for this task only if offered. Guided never grants
the whole task. Use Tab and Enter or Space to choose the actual labeled
button at any time; no reader or spoken command answers for you.

A completed plan is not permission to accept changes or run a command.
A stopped or failed planning stage is not an approved plan. In a project,
choose attachments with the project context controls and review the exact
text before sending it. Pinning retains the selection, not permission to
send its content again; another send needs a fresh context review.

### Sessions, saved conversations and supervised work

Answer List and Workbench include a Sessions reader. You can return to an
open conversation, and, where saved chats are offered, open a saved chat.
Opening a saved chat will not replace an unsent draft or an active reply.
**Find in Saved Conversations** takes you to a matching message using the
current reading look where supported, or Answer List otherwise. **Answer Waiting
Request** in the AI menu takes you to an available waiting question or approval
from the editor; answer it deliberately, or leave it waiting.
The needs-you ordering is a reading convenience, not permission to act.

In a live task window, choose **Minimize Task (Keep Running)** from that
window's View menu: F10, Down Arrow, then M. The same native task, its request and its unsent draft
remain open. Return with the named task command, a same-owner live Sessions
row, or the Windows taskbar. The return does not start a new task or answer
a waiting question. Dismiss a modal dialog or stop active voice capture
before minimizing; an invalid origin or protected Presenting state refuses
the action. Close and Stop still stop the task.

Minimizing is the ordinary native window operation, not a detached task or a
copy of its conversation. The existing task keeps the original draft, model,
queue and waiting approval. The application's return command restores that
same window and its prior reading control if still available; it never
creates a replacement task. The operating system's taskbar is also available
for an ordinary window return.

Atomic conversation/file restoration and Restore Readiness are not
offered in this release. Use the existing supervised change review and
eligible Undo Last Turn with their stated limits.

### Private output and conversation export

A supported conversation export, including the older Ask Quill Chat's
**Export Conversation...**, is tied to the current conversation and owner.
If the conversation or its supported privacy context changes while choosing
a destination, export is refused; a stale Save As dialog cannot write the
earlier transcript. Reopen the conversation and review it privately before
exporting again. An exported file is still yours to protect.

QUILL's own queued braille announcements are discarded when the bound
owner's presentation protection changes, rather than replayed later.
QUILL Lite has an explicit local queue-clearing hook for an owner transition;
it does not assert that the whole application or a physical display has
been cleared. These are local safeguards, not an all-app Presenting switch.
Already delivered speech or braille cannot be recalled, and separate native
screen-reader or device output is not guaranteed to have drained.

### Quick local instructions in Terminal

Type a slash command as the whole instruction and use the usual Send control.
In a compatible idle task, `/plan` or `/plan your instruction` turns on
Plan First and leaves the instruction in the editable main composer, unsent.
Review it, then press Send again explicitly to request the read-only plan.
It does not start work, grant permissions or replace an independently edited
draft. Ordinary prose containing a slash is not a local command.

Where Ask Aside is offered, `/btw` or a single-line `/btw your question` opens
its existing side-question dialog, with the question editable and unsent.
Review it and choose **Ask** separately; closing the dialog does not send
anything. The main draft and selection are preserved. Aside is a read-only
question route, not a task or a way to grant tools. It refuses a busy, waiting,
held or changed conversation, or a protected presentation state.
Use /help to see what the current window actually supports.

### Find and review work without changing it

From the editor, choose **Find Messages in Open Agent Tasks...** or
**Originating Agent Status**. QUILL puts these commands in its top-level
**AI** menu; QUILL Lite puts them in the **AI** submenu of **Tools**
(with AI help enabled). These are editor commands, not menus of the task
window, and have no new global shortcut.

Find Messages in Open Agent Tasks searches the recorded messages of open,
visible tasks in this same application, not saved conversations or the other
editor. Enter a query, select a result and open it to that message if its
current reading look supports navigation. It will not switch looks, replace
a draft or activate a stale, busy, waiting or protected result. The search
is bounded; previews mask recognized sensitive details but private prose can
remain. Use it privately. Originating Agent Status reports only the state and
number of waiting requests for the single task belonging to your exact
current document, if that identity is still valid. It does not activate a
task, read its draft or answer a request.

In a project task's Changes look, select the file whose review is still
waiting and choose **Review pending changes...** if offered. This opens
the existing Review Changes dialog for that exact waiting request, including
all changes in the request. Review them there; Apply, Reject All and Answer
later remain explicit choices in that dialog. Choosing the file or reopening
review does not apply any changes. A recorded, settled or stale review
cannot be reopened as a live decision.

In Guided, choose **What happened?** to read the recorded turn behind
the answer shown, including actual recorded review decisions. It does
not ask the AI again or claim evidence that was not recorded.
**Ask something else** returns to this conversation's composer when idle,
preserving unsent text and selection. These controls do not send, approve
or undo anything. Use the actual task approvals and existing eligible
Undo Last Turn separately. F1 gives the focused control's help; Alt+F1
gives the current look's reading help.

### Read why a recorded step was refused

Select a recorded plan, step, tool call, command, file change or error in
a supported agent reader. In that agent window's own View menu, choose
**Why did it do that? (recorded step)...**. This reads the selected record's
kind, turn and status. A declined tool call can also have a recorded
permission-decision reason, such as a required approval that was not
obtained, but only when that decision was actually recorded by QUILL.
Otherwise the reader says no separate permission-decision reason was
recorded. The AI's stated explanation is not proof of why it chose the
step. Read the original selected record in the ordinary Accessible View
where available. This opens a read-only explanation, not a new AI
request, retry, approval or action.

### Read a local fork context

In Answer List, select a message from a completed turn and press F.
The local **Fork context preview** lets you read the bounded context through
that turn. It is read-only: no conversation is sent to another AI, no new
task or new external fork starts, and no permission, attachment or tool is
carried over. Recognized sensitive details may be masked; private prose
can remain, so read it privately. A comparison between engines, a relay
between AIs and applying a selected winner are not offered in this release.

Reading the local fork context is not permission to act.
A waiting approval still uses the task's actual native review controls.
A stale or replaced question cannot use an old dialog to authorize a
different request. If the same question is held because the presentation
policy changes during review, answer it again explicitly when eligible.
Guided does not permit a grant for the whole task.

### Optional local voice controls

In a supported native agent window, choose **Agent voice controls...** from
that window’s **View** menu.
Voice input and its separate local reply voice start off. Screen-reader
speech continues to work normally; you need not turn on either voice feature.

- Check **Enable local voice input**, then choose **Start listening** or use
  the local Ctrl+F9 dictation key from the composer when available. The
  microphone is used only while explicitly listening. **Stop and review**
  stops recognition; **Cancel voice input** discards it.
- Review what was heard. **Append reviewed text to draft** or **Insert
  reviewed text at original selection** is available when appropriate.
  Editing a draft while recognition runs does not authorize replacing
  or sending it. Local recognition uses installed engines (Nemotron for
  English or Whisper for supported multilingual input); if none is
  installed the control explains the limit. A recognized instruction
  is not an instruction sent to the AI. Review it, then use the ordinary
  keyboard Send control yourself.
- **Recognize local voice commands** is optional, with **My voice commands...**
  for aliases. Commands such as reading the last answer, switching looks
  and Brief me operate locally where supported. Voice never authorizes
  an action, even if you say an approval or read out its displayed ID.
  For a pending approval, use the actual keyboard-accessible review
  and permission controls; choose the appropriate decision there.
  Spoken undo, steering and task commands are not executed automatically.
- Choose **Enable local voice output** and **Find installed voices** to use
  a supported local voice. Separate reply speech is optional, and the
  normal screen-reader output still works. Use **Stop readback** to
  interrupt it. From the agent window's View menu, **Brief me: open
  agent conversations** summarizes actual open conversations belonging
  to this editor, not closed or saved conversation history. **Review this
  conversation recap...** reads the current conversation's recorded recap.

When **Save this recap as local WAV...** is offered, review the text
and choose a new WAV filename. The installed local voice renders it without
an AI request or playback. A changed or closed owner, changed conversation,
reader or settings, or changed presentation privacy state cancels a stale
review rather than publishing that old recap. Select the command again
for a fresh review. An existing file is never overwritten; recognized
secret redaction is not a guarantee that personal prose is private.

**Automatic sending on key release and continuous hands-free AI conversation
are not enabled in this release.** The separate text-only Ask voice
experience requires its own consent and additional Windows microphone,
playback, keyboard and assistive-technology verification. It is not
authorization for task instructions or tool approvals. Ordinary reviewed
local dictation and optional narration are the supported native agent
voice path. No always-on agent microphone is offered.

### Learn a look without touching real work

New profiles have a learning chooser; existing profiles keep their familiar
look. Use **Agent learning presets...** on the agent window’s **View** menu
to change preferences later.
A preset previews its choices; select the settings you want to apply.
**Practice an Agent Look** in View opens a guided sample document, where you
can try reading, review, accepting and rejecting sample changes, and undo
without modifying a real document. The Answer List ideas credit Kelly Ford
and The Chat Place; Terminal and Workbench borrow the keyboard-oriented
habits of Copilot CLI and VS Code.

The shared native readers are not a promise that every optional action is
available in every window. Menu entries and local help indicate what the
current connection and window support. This release does not enable a
global Presenting mode, automatic voice sending or spoken approval, a
detached task or docked instruction composer, conversation/file restoration
across restart, a two-AI task or winner-apply workflow, or automated PR
repair. The existing explicit keyboard change reviews and eligible Undo
Last Turn are distinct from an atomic restore. QUILL's separate GitHub
Workbench offers read-only PR Watch status and failure/log review where
available; this is not a repair or permission to change a repository.

## What you learned, and where to go next

You learned that AI in QUILL is optional and only acts when you ask. You can
use the free AI or your own key, sign in with a ChatGPT subscription, and set
it all up with the wizard and the AI Hub. You met Ask AI, the prompt and skill
libraries, the quick writing actions, Ask Quill Chat, and the AI engines. You
saw the language tools (reading order, spelling, grammar, translation and the
AI thesaurus), AI voices, Document Q&A, and how every change waits for your
review. And you know exactly what each action sends.

To practise, open **Help > Tutorials...** (`Ctrl+Alt+F1`) and try the track
"The assistant, if you want one": "Set up the assistant, or do not", "Ask, and
run a prompt" and "The assistant on one piece of text".

Next, Chapter 11, Accessibility, speech and braille, shows how to tune what
you hear and feel while you work.

---

- Previous: [Chapter 9: Dictation and transcription](quill-guide-09-dictation-and-transcription.html)
- Next: [Chapter 11: Accessibility, speech and braille](quill-guide-11-accessibility-speech-and-braille.html)
- [Contents](../userguide.html)
