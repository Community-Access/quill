# Chapter 10: AI help

AI (artificial intelligence) help can summarize a passage, tidy your wording, answer a question about
your document, translate, and more. It is off when you first install QUILL
Lite. To use it you do two things: switch it on, and accept the privacy
agreement. Doing only one of them is not enough. *Switching on AI help*, in
Chapter 11, explains why there are two steps, and the three places you can
find the agreement.

If you would like the app to walk you through it, the tutorial *Asking a
question about a document* covers turning it on, connecting, asking and
checking what you have left.

Once it is on, you have one window to work in, called the pad. It can do
seventeen things, and two keys open it:

- **AI Assistant** (**Ctrl+Alt+G**) opens the pad where you are.
- **Ask About This Document** (**Ctrl+Alt+Z**) opens the same pad with **Ask a
  question about the document** already chosen, so you can go straight to
  typing your question.
- **Ask AI a Question** (**Ctrl+6**) opens the **AI Conversation** about the
  document you are in. Its first line says which AI you are asking. Each
  message takes your selection, or else the paragraph or section you are in,
  the title and the headings, read fresh every time, and never the whole file.
- **Prompt Library** (**Ctrl+7**) runs one of your saved prompts on the
  selection. See *Your saved prompts*, below.
- **Find in Saved Conversations** in Tools > AI searches the text of every
  saved conversation and opens the one you choose on the message that
  matched. See *Find in saved conversations*, below.

There are also twelve questions you can ask about the word you are on, under
**Tools > Dictionary**. They are explained in *Dictionary*, in Chapter 7.

## How Tools > AI is laid out

**Tools > AI** reads in four groups, in the same order as the AI menu of every
other app in the family, and every command keeps its key wherever it sits:

1. **Ask:** Ask AI a Question (**Ctrl+6**), Ask About This Document
   (**Ctrl+Alt+Z**), Ask About an Image (**Ctrl+F5**), AI Assistant
   (**Ctrl+Alt+G**), Prompt Library (**Ctrl+7**) and Find in Saved
   Conversations (no key).
2. **Work on your document:** Do a Document Task (**Ctrl+3**), Propose Alt Text
   and Tidy Dictated Text (**Ctrl+F3**).
3. **Which AI:** Which AI Am I Using (**Ctrl+8**) and Choose Your AI
   (**Ctrl+4**).
4. **Accounts and Usage**, a submenu of the windows you open now and then: Use
   My Own AI Key (**Alt+F2**), Use My ChatGPT Subscription (**Alt+F5**), Connect
   or Sign Out (**Ctrl+Alt+Shift+F10**), Usage (**Ctrl+Alt+Shift+F9**), Web
   Searches Left (**Ctrl+9**) and the Privacy Agreement (**Ctrl+Alt+Shift+K**).

Your own key can come from OpenAI, Google Gemini, Anthropic Claude, OpenRouter
or Ollama Cloud, from a service of your own, or from Ollama running on this
computer, which is free and sends nothing anywhere.

## Using the AI pad

### What the pad looks like, top to bottom

1. **What will be sent.** A read-only box holding exactly the text that will
   go, and nothing else from your document. It is worth arrowing through it
   before you press anything.
2. **Send this much.** A chooser that appears when there is more than one
   sensible choice: what you selected, the paragraph you are in, or the whole
   section. The box above changes to match as you choose.
3. **What do you want done?** A list of the seventeen things the pad can do.
   Arrow through it, or press a letter to jump:

| Choose | You get |
|---|---|
| **Summarize** | A few plain sentences saying what this passage says |
| **Rewrite** | The same meaning, clearer and shorter |
| **Proofread** | Spelling, grammar and punctuation corrected, wording left alone |
| **Explain** | What this passage means, in plain language |
| **Shorten** | The same passage at about half the length, every important fact kept |
| **Simplify** | Plain, easy-to-read language: short sentences, everyday words, technical terms explained |
| **Make more formal** | The same meaning in a professional tone, for work or official letters |
| **Make friendlier** | The same meaning in a warmer tone, as if to someone you know |
| **Turn into a list** | A bulleted list, or numbered steps when the passage describes a process |
| **Find action items** | Every task, who does it and by when, and every date or deadline, one per line |
| **Suggest headings** | Headings that divide a long passage into sections you can jump between by heading, and where each goes |
| **Continue writing** | A next paragraph in the same voice, for you to keep, change or throw away |
| **Write an email reply** | Select an email you received; get a polite reply to edit, with decisions left in [square brackets] |
| **Translate** | The passage in the language you choose, from twenty, meaning and formatting kept |
| **Ask a question about the document** | You type a question; QUILL Lite finds the parts of the document that answer it and sends only those |
| **Ask a general question** | You type any question; only the question is sent, nothing from your document |
| **Have a conversation** | A window where you talk back and forth; each reply remembers what was said before |

4. **Your question.** This box appears only for the three choices where you
   type something. For **Have a conversation** it is your first message, and
   you can leave it empty: the conversation window then opens ready for you.
   For **Translate**, you get a **Translate into** list instead, with twenty
   languages. Spanish is chosen until you pick another. If the answer comes
   back the same as your text, you hear so rather than getting it as a
   translation: the text may already be in that language, or the AI could
   not tell what language it was in.
5. **Put the answer in.** Where the answer goes when it arrives. See *Where
   the answer goes*, below.
6. **Send.** Nothing leaves your computer until you press it.

A few things worth knowing about the choices:

- A general question is one question and one answer. The next question does
  not remember the last one. If you want it to remember, choose **Have a
  conversation** instead (see *Having a conversation*, below).
- Answers to a general question and conversation replies can be longer than
  the others: about 1,000 tokens, which is roughly 750 words.
- Any of the seventeen can be switched off on QUILL's service from time to
  time. If the one you chose is off, the pad tells you when you press Send,
  and nothing is used.
- QUILL's free service can add a tool without a new version of QUILL Lite. A
  tool it offers that your copy does not have built in appears at the end of
  the list, after **Have a conversation**. Press `F1` on it to hear what it
  does; **Send** runs it like any other choice, and it uses one request. The
  first time you open the pad, a new tool can take a moment to appear. These
  tools are offered only on QUILL's free service, not with your own API (application programming interface) key or
  your ChatGPT plan.

### What comes back, and what you can do with it

The answer arrives in a read-only box of its own. Under it are these buttons:

- **Replace My Selection**
- **Review Changes**, which compares the answer with your selection change by
  change (see below).
- **Insert Below**
- **Copy**
- **Try Again**
- **Follow Up**, which carries on from this answer as a conversation.

The first three only appear when they make sense. For example, if you did not
select anything, there is nothing to replace or review.

Nothing is changed in your document for you. Proofread, for instance, tells
you what it found and leaves every character alone until you press Replace My
Selection. You always get to read it first.

### Reviewing the changes word by word

**Review Changes** opens **Review AI Changes**, the review window QUILL uses
for its AI edits. It lists every change the answer would make to your
selection, one per line. Arrow to one and press **Alt+D** to read it in
**Change details**: what was there, what would replace it, and for a small
change the exact words that differ and the sentence they are in. Every change
starts checked. Press Space to uncheck one you want to keep as it was, then choose
**Apply Checked**, or **Accept All** for every change. It goes in as one edit,
so **Ctrl+Z** takes it all back. **Reject All**, or Escape, changes nothing.

#### Keeping some words of a change and not others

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

### Where the answer goes

The pad's **Put the answer in** list has three choices:

- **The AI Result window.** The starting choice: you read the answer first,
  then choose what to do with it, as above.
- **My document, at the cursor.** The answer goes straight in where the cursor
  is, as one edit **Ctrl+Z** takes back, and QUILL Lite reads it aloud. It
  only ever goes into the document you asked from. If you opened another file
  in the window while the answer was on its way, the answer opens in the AI
  Result window instead, and QUILL Lite says why.
- **The clipboard.** The answer goes on the clipboard and is read aloud. Your
  document does not change.

QUILL Lite remembers your choice until you change it. It applies to every
answer: from the pad, the Chat Key and the Prompt Library.

### How answers are read aloud

AI answers usually come written in Markdown, with `#` before a heading, `**`
around bold words and `-` before each item of a list. When QUILL Lite reads an
answer aloud, it reads the words and leaves those symbols out, so you never
hear "star star" or "hash hash", or a link's whole web address.

That happens wherever an answer is spoken: an answer put **at the cursor** or
**on the clipboard**, and every reply in an **AI Conversation**.

Only what you hear changes. What goes into your document, onto the clipboard,
into the answer window or into the conversation is the answer exactly as it
came, symbols and all.

For example, with **Put the answer in** set to **My document, at the cursor**,
an answer of

```text
## Summary

**Three** points:

- Costs went down.
- See [the report](https://example.com/report).
```

goes into your document as those six lines, and you hear: "Answer inserted at
the cursor. Press Control Z to undo. Summary Three points: Costs went down. See
the report."

A few things are worth knowing. A link is read by its words, never its address.
A picture is read as "image" and its description. A block of code is read as
"code block": the code itself is in your document, where you can read it a
character at a time. The answer window is not read out for you; your screen
reader reads it as text, so you can check the formatting first.

### Your saved prompts

**Prompt Library** (**Ctrl+7**) is QUILL's library of prompts: the ones QUILL
comes with, such as Make Concise and Formal Tone, and any you write with **New
Prompt**. Choose one and press **Run with AI**, or **Enter**. The window
closes, your selection goes where the prompt says `{selection}`, and the
prompt is sent to the AI as a general question, using one request. If the
prompt with your text in it is bigger than the free limit allows, you are told
and nothing is sent. **Import** and **Export** share prompts with QUILL and with
other people as a prompt pack file.

**Your prompts are QUILL's prompts too.** The Prompt Library reads the one list
the whole family shares, `prompts.json` in QUILL's data folder, so a prompt you
save here shows up in QUILL and the other way round. The first time this
version starts, the prompts QUILL Lite kept in its own folder are brought into
that list once, in the background. A prompt both had becomes one; two
different prompts with the same name are both kept, and the second is named
after where it came from, such as "Tighten (from QUILL Lite)". The old file is
left as it was for one release. On a computer without QUILL, nothing is
written to QUILL's folder until you have a prompt to keep.

### What is sent, and when

Text is only sent when you press Send in the pad, or send a message in a
conversation. Then the text you asked about, either the selection or the
document, goes to the AI in use (QUILL's own service, unless you chose another
in Choose Your AI) and the answer comes back. Nothing is
sent while you type, nothing is sent in the background, and closing the pad
without asking sends nothing at all.

## Having a conversation

**Have a conversation** opens the **AI Conversation** window. You talk back and
forth, and each reply knows what was said before it.

There are two ways in:

- Choose **Have a conversation** in the pad.
- Press **Follow Up** in any answer window to carry on from that answer. If
  the answer was about your document, the follow-up keeps sending the same
  passages, so you can keep asking about them.

### What is in the conversation window

From top to bottom:

1. **About this conversation.** What goes with each message, and which service
   answers it.
2. **Conversation.** Everything said so far, newest at the end, as "You:" and
   "AI:" paragraphs. It is read-only. Press Shift+Tab from the message box to
   reach it.
3. **Your message.** This is where you start. Type, then send with
   **Enter**, or **Control+Enter** if you chose that; **Shift+Enter** makes a new line (see *Sending a prompt, and new
   lines*, below). Under it is the check box **Enter makes a new line;
   Control+Enter sends**.
4. The buttons: **Send**, **New Conversation**, **Copy Last Reply**,
   **Messages...**, **Export Conversation...**, **Saved Conversations** and
   **Insert Last Reply Below**; then, on a second row, **Read in QUILL Lite**,
   **Links and Files...** and Close.
5. **Status.** Whether it is working, what answered, or what went wrong.

When a reply arrives, it is added to the conversation. A short reply is read
aloud; a long one is announced by its first sentence and its length (see
**Long answers**, below). You stay in the message box, so you can answer
straight away.

Nothing goes into your document unless you press **Insert Last Reply Below**,
and **Ctrl+Z** takes that back like any other edit.

### Saved conversations

Every conversation is saved on this computer as it goes. Press **Saved
Conversations** (**Alt+V**) in the conversation window to see them, newest
first, each with how it began, how many messages it holds and when it was last
used. Press **Enter** on one to open it and carry on where it left off, or
**Delete** to remove it; QUILL Lite asks first. **New Conversation** starts a
new saved conversation and keeps the old one.

A reply always stays with the conversation it answers. If you press **New
Conversation**, or open a saved one, while a reply is still on its way, the
reply is saved with the earlier conversation and QUILL Lite says so in one
sentence; it is not added to the conversation in front of you. If you close
the window while waiting, the reply is read aloud once and saved, so you can
find it again in **Saved Conversations**.

**When the AI declines.** If the AI refuses a message, answers with nothing,
or its service refuses it under a content or safety policy, the reply is not
treated as an answer or as a fault. It appears in the conversation as "AI,
declined:" followed by the AI's own reason, and QUILL Lite says "Declined" once,
with that reason. The message is not sent again, and no other AI is asked.
Rewording it, or asking for a smaller part, often helps. A declined reply is
saved with the conversation like any other, and is still marked when you open
the conversation again.

### Going back over a conversation

In the conversation window:

- **Alt+1** reads the newest message aloud, **Alt+2** the one before it, and so on
  up to **Alt+0** for the tenth newest. Each is said with its place and its
  speaker, for example "Message 4 of 9, AI: ...", and the newest starts with
  "Newest". Focus stays in **Your message** and your half-typed message stays
  where it is. With fewer messages than the key asks for, you hear how many
  there are, for example "There are only 2 messages so far. Alt+2 reads the
  oldest."
- **Messages...** (**Alt+G**) lists every message, oldest first, one row each. A
  row is the message's place, its speaker and then the whole message, so
  arrowing to a row reads it all; press the arrow again when you have heard
  enough. **Hear First Sentence** (**Alt+F**) says only how the chosen message
  begins and how many more words it has. Press
  **Enter** to open a message in a reading window where its headings and
  tables are real ones (in browse mode, **H** moves by heading and **T** by
  table), or **Read as Text** to see it exactly as it arrived in a plain text
  box. Close it with **Escape** and you are back on the same row; the list opens
  on that row again next time.
- **Export Conversation...** (**Alt+X**) saves the whole conversation as a **Word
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
cheaper". Press **Alt+3** to hear the first plan again, and **Export
Conversation...** to keep both plans in a Word file, each under its own
heading.

These work the same on QUILL's free AI, your own key, your ChatGPT plan and
GitHub Copilot, and every one saves to the same **Saved Conversations**.

### Sending a prompt, and new lines

Every AI prompt box in QUILL Lite works the same way: **Your message** here
and in Ask, **Your side question** in Ask Aside, and **Instruction** in Do a
Document Task and Do a Project Task. Each box holds more than one line.

These are the rules, and there are no others:

- **Enter** sends. **Shift+Enter** makes a new line.
- **Ctrl+Enter** always sends, whichever way you have set the keys.
- While the cursor is inside a code block you opened with three backticks and
  have not closed yet, **Enter** makes a new line instead of sending. Type the
  closing three backticks and **Enter** sends again. Only what is before the
  cursor counts. The first time this happens, QUILL Lite says once: "New line,
  not sent: you are inside a code block."
- **Enter** in an empty box does nothing, and says nothing.
- Pasting never sends, even text with line breaks.
- While a task is running, sending queues your message, and
  **Ctrl+Shift+Enter** steers the task.

If you would rather **Enter** always made a new line, check **Enter makes a
new line; Control+Enter sends**, one **Tab** after the prompt box. Then
**Ctrl+Enter** sends and **Enter** makes a new line. It is the same choice as
**Key that sends an AI prompt** in Preferences: change it in either place and
every AI window follows at once.

### Long answers

A long reply is not read out when it arrives. For a reply of more than about
60 words, QUILL Lite says its first sentence and then how much more there is,
for example "The migration ran cleanly. And 412 more words." If the reply
starts with a heading, you hear the heading and the sentence under it. The
whole reply is in the **Conversation** box exactly as it arrived. There is no
setting for this.

A block of code is never read out as part of a reply. You hear what it is and
how long it is, for example "Code block, Python, 14 lines". The code itself
is in the conversation, where you can read it line by line.

To hear or read the rest:

- **Alt+1** reads the whole newest message aloud.
- **Shift+Tab** goes to the **Conversation** box, where you can read by line,
  word or character.
- **Read in QUILL Lite** (**Alt+R**) opens the whole conversation as a
  document. Each message is under its own level-2 heading, such as "Message 4
  of 9, AI", and a reply's own headings sit beneath it, so heading navigation,
  Find, bookmarks, braille and Read Aloud all work. The cursor starts on the
  newest message. The document is a read-only copy kept in QUILL Lite's own
  data folder, so you cannot change the conversation by typing in it. Press
  **Escape** in that document to go back to the conversation window.

The same rule applies to an answer put **at the cursor** or **on the
clipboard**: a long one is announced by its first sentence and its length.

Example: you ask for a migration plan and the reply is 600 words with three
headings. You hear "Migration plan. Start by backing up the database. And 588
more words." Press **Alt+R**, move by heading to **Rollback**, and press
**Escape** to return and ask your next question.

### Links and files in a reply

AI replies often name a file or a web address. **Links and Files...**
(**Alt+K**) in the conversation window lists every one the AI's replies
have named, newest reply first, so you do not have to retype a path. Each row
says the name, what kind of thing it is and the folder it is in, for example
"notes.md, document, in C:\Work" or "setup.exe, program, in C:\Downloads".

Three buttons act on the chosen row:

- The **Open** button (**Alt+O**, or **Enter** on the row) asks first,
  showing the whole path or address, with **No** as the default answer. A document opens
  in QUILL Lite to read. A folder opens in File Explorer. A web link opens in
  your browser.
- The **Open Folder** button (**Alt+F**) shows the file in File Explorer,
  selected in its folder. It does not open the file.
- The **Copy** button (**Alt+C**) copies the path or the address.

QUILL Lite is careful with these, because a reply can contain any path the AI
was led to write:

- Nothing in a reply opens by itself, and **Open** never runs anything.
- **Programs, scripts and shortcuts are never opened.** For those, **Open**
  says why, and **Open Folder** and **Copy** still work. A script here means
  a file Windows can run, such as a `.bat`, `.cmd`, `.ps1` or `.vbs` file.
- **Python and JavaScript files open as text.** A `.py` or `.js` file is
  source code you read, so **Open** asks first and then opens it in
  QUILL Lite like any document. It is opened in the editor only and is never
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
should run `C:\Work\setup.vbs`. Press **Alt+K**. On "plan.md,
document", press **Enter** and answer **Yes** to read it. On "setup.vbs,
script", **Open** says it is a script and will not be opened; **Open Folder**
shows you where it is.

### Ask Aside: a question that is not recorded

In a long conversation you sometimes want to check something, such as "what
was the second option again?", without that question becoming part of the
conversation. **Ask Aside...** (**Alt+A**) in the conversation window opens a
small window for exactly that.

Type the question and send it with **Enter**, or **Control+Enter** if you chose that. It is sent to the AI with the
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

**Escape** stops a question that is still being answered, and nothing is kept
from it. With no question on its way, **Escape** closes the window.

### Find in saved conversations

When you remember "the answer about the regex" but not which conversation it
was in, **Find in Saved Conversations...** searches the text of every saved
conversation. It is in **Tools > AI**, so you can search
straight from your document, and it is a button in the conversation window
(**Alt+F**).

Type the words you remember and press **Enter**. A message matches when it
contains every word, in any order and in capitals or not. Put words in double
quotes to find them together, for example "look behind". Every conversation
is searched, including earlier branches of a conversation that you went back
and continued differently.

The search runs in the background. You hear how many conversations are being
searched, then how far it has got every ten seconds if it takes that long,
and the number of matches when it ends. **Escape** stops a search that is
running and keeps what it had found.

Each result is one sentence: the conversation, when the message was said, who
said it, and the words around the match, for example "Build, yesterday 10:42,
AI: ...the database migration ran...". **Enter** on a result opens that
conversation in the conversation window with the cursor on that message, so
your screen reader reads it, and your next message carries that conversation
on. When you searched from the menu, a conversation window opens for it.

The results are kept for ten minutes. If you close the window to read
something and come back, the same words and results are there.

Nothing is sent anywhere by a search: saved conversations are on this
computer.

### Second opinion: ask another AI to review an answer

If you have more than one AI set up in Choose Your AI, you can ask a second
one to review what the first one said. **Second Opinion...** (**Alt+O**) in
the conversation window opens a window for the last answer in the
conversation.

1. **Review with** lists the other AIs you have set up. The one that wrote the
   answer is not listed, and Auto is never used here. Choose one.
2. **Before you send** says what will go, how many words, and to which AI.
   **What will be sent** holds the exact text, all of it: one instruction
   asking for a review, your last question, and the AI's last answer.
   Nothing else from the conversation and nothing from your document is sent.
3. **Send for Review** is the next stop with **Tab** after those two, and has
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
QUILL Lite asks you, and it can never approve anything on your behalf.

If the AI you chose does not answer, you hear why, and nothing is tried with
a different AI. **Escape** stops a review that is on its way.

### Long conversations on the free AI

Each message you send is one request, and conversations have their own monthly
share: 40 of your 100 requests.

To stay within the size limit, each message carries as much of the
conversation so far as will fit, newest first. That means a very long
conversation slowly forgets how it began. The first time that happens, the
window tells you: "The beginning of this conversation is no longer sent, to
stay within the free limit." Press **New Conversation** whenever you want a
fresh start.

With your own AI key there is no such limit. The whole conversation goes
with every message and is billed to your provider's account, so a long
conversation costs more per reply. It is only shortened if it grows past what
the model can read at once, and the window tells you if that happens.

## Choose Your AI

**Choose Your AI** is the one window for where your AI comes from: QUILL's free
AI, your ChatGPT plan, your GitHub Copilot, Codex, your own key or the optional
Auto choice. Press **Choose Your AI** (**Ctrl+4**), or
choose **Tools > AI > Choose Your AI...**. Focus lands on the list, on the one
in use. There are five things in the window, in Tab order:

- **Connections**, a list. Each row says its name and then "in use", "signed
  in" or "not set up".
- **About this connection**, one short line: what it can do, who gets your text
  and what it costs.
- **Model**, that connection's own models, the recommended one first. The free
  AI says "QUILL chooses the model". Arrow through the list to hear what is
  there; your choice is saved when you leave the list with **Tab** or close
  the window.
- **One button** that follows the row: **Use This**, **Sign In...** or **Sign
  Out**.
- **Close**, or press **Escape**.

**Enter** on a row does what the button says. **Delete** on a row you are
signed in to asks whether to sign out, with **No** as the default.

A row can also say "signed out by OpenAI" or "signed out by GitHub" (the
company ended the sign-in; **Sign In...** starts it again), "not available yet"
(this copy cannot offer it yet; see below), or "not available for your account"
(your organisation has switched Copilot off for you).

QUILL Lite says nothing when the window opens or as you move along the list,
because your screen reader already reads each row. It speaks only what happened:
"Now using My ChatGPT plan.", "Signed in to My ChatGPT plan. It is now in use.",
or "Signed out. No AI is in use until you choose one." If no AI is in use, the
next AI command opens this window and says "No AI is in use. Choose one."
When you select a specific AI, QUILL Lite never moves you to another one by
itself: not when you sign out, a key goes missing, a sign-in ends or a limit
is reached. Each is said once, nothing is sent, and the choice stays yours.

**Use My Own AI Key** (**Alt+F2**), **Use My ChatGPT Subscription** (**Alt+F5**)
and **Connect or Sign Out** (**Ctrl+Alt+Shift+F10**) keep their keys and open
this window on their own row, with the sign-in ready.

**Signing in to GitHub Copilot.** **Sign In...** on **My GitHub Copilot** opens a
small step with a short code from GitHub. The code is spaced out so your screen
reader reads one character at a time, it is said once, and it is already on the
clipboard. Press **Open the Page**, paste or type the code on GitHub's page and
approve QUILL Lite. The step closes by itself and you hear "Signed in to My
GitHub Copilot. It is now in use." **Cancel** stops waiting at once. GitHub
determines which Copilot models and usage allowance are available to your
account, and bills any usage under that account. QUILL Lite does not provide
free Copilot access. The model list comes from GitHub and may differ by account
or plan.

QUILL Lite includes the Copilot SDK runtime, but that does not include a
Copilot subscription or allowance. If GitHub sign-in is unavailable or the
bundled runtime cannot start, QUILL Lite reports that and leaves your other AI
choices available. Your Copilot sign-in is separate from QUILL and from the
GitHub sign-in QUILL uses for repository features. Once signed in, the pad,
Ask, the Prompt Library and Ask About an Image (on a Copilot model that sees)
go to Copilot on your plan. When Copilot is the specific provider in use, an
error is said once; nothing is retried or switched.

**Copilot options are in AI Hub > Sessions.** Auto priority is Efficiency,
Balanced or Intelligence, and applies only when you choose Copilot Auto; it
changes model priority within Copilot, not which AI provider is in use. This
is separate from the **Auto** row, which you can explicitly choose to route
each action to a ready provider that supports it. Session retention, long-task
context summaries and sharing enabled AI Library skills are off until you opt
in. Long-task summaries require retention and may use additional Copilot
account usage. With retention on, Refresh
lists saved local session IDs and update times. Choose **Use selected session
for the next task**, save the AI Hub settings with **OK**, and the next Copilot
task continues that conversation. Permanent deletion requires an explicit
confirmation check box. Conversation content is not displayed in the list,
and temporary work files are still cleared. You can turn retention off and
start another Copilot task to remove retained session data. Credential-free
system proxy settings are honored; QUILL Lite does not collect proxy credentials.

For multi-step tasks, choosing **My own key** can use the Copilot SDK with
OpenAI-compatible or Gemini providers. Your selected provider's key, terms and
billing apply; this does not use or require GitHub Copilot sign-in.

**Auto is optional and never selected for you.** Choose its row in Choose Your
AI to use a ready provider that supports each action. Before QUILL Lite sends
a request, it says which provider will receive it; for Ollama on this computer,
it says the request stays on your computer. A text request, image request and
document task may use different providers. If none can perform an action,
nothing is sent.

For a connectivity failure during a one-off request, conversation or image
request, QUILL Lite may offer one retry through another eligible provider. The
confirmation says where the same request will go and that it may count toward
that provider's limits or billing. **No** sends no retry. A limit, sign-in
failure or document task is never automatically retried. Selecting a specific
provider instead of Auto means failures never switch you to another provider.

**Codex** runs on your ChatGPT plan with the same sign-in, so once you are
signed in to your plan, **Use This** on **Codex, for tasks** is one key. While
Codex is in use, single requests (the pad, Ask, Ask About an Image) go straight
to your plan, and the Codex program starts only for a document task. Its usage
is your plan's, and it is being verified on real plans. If this copy does not
include the Codex engine, the row says "not available yet". Your ChatGPT plan
also runs tasks on its own row, through QUILL Lite's own loop.

**Plan Options.** While your ChatGPT plan's row, or Codex's, is selected and
signed in, a **Plan Options...** button appears beside the action button. It
has **Allow web search**, a check box saved as soon as you change it, and
**Forget on This Computer**, which forgets the sign-in here without telling
OpenAI. QUILL Lite stays listed under Apps in ChatGPT's settings until you
remove it there.

### Which AI Am I Using

**Which AI Am I Using** (**Ctrl+8**) says in one line which AI is in use, the
model, and one thing about usage. On GitHub Copilot that is GitHub's own count;
the first time it waits a moment for GitHub's answer. On Codex it says "Codex,
on your ChatGPT plan. Single requests go to the plan directly." Press it twice
quickly to open **Choose Your AI**.

The status bar's last cell before the message, **AI**, says the same thing
shorter: "AI: free", "AI: ChatGPT plan", "AI: Copilot, Auto", "AI: Codex",
"AI: own key", or "AI: none" when nothing is in use. Press **F6**, arrow to it
and press **Enter** to open **Choose Your AI**.

### One Usage list

**Usage** (**Ctrl+Alt+Shift+F9**) opens one list with a sentence for each AI you
have set up, each saying whose count it is: QUILL's, your provider's, or a
count kept on this computer. **Manage Usage** opens the selected one's own page.
It is all text, with no meter or chart.

### When the AI in use cannot do something

The command stays in the menu with its key, and its name says what it needs,
such as **Ask About an Image (needs a connection that sees)**. Pressing it sends
nothing and asks whether to switch to one that can, with **Yes** as the default.

## Do a Document Task

**Do a Document Task** (**Ctrl+3**), in **Tools > AI**, hands a job with several
steps to My ChatGPT plan, GitHub Copilot, Codex or a supported provider you
chose in My own key: "Fix the heading levels, then build a table of contents",
or "Turn these notes into actions grouped by owner." On another AI its name
says "(needs an AI that runs tasks)" and pressing it offers to switch.

On My ChatGPT plan, QUILL Lite sends your task and its own document tools to
OpenAI, and every step still asks before it changes anything. Each step counts
toward your plan's usage. If your plan's usage limit is reached, the task
pauses and you hear the limit sound; QUILL Lite cannot tell when the limit
resets, and nothing is sent again until you ask.

The window has these things, in Tab order: **Conversation**, a read-only record
of the task; **Status**, which names the AI doing the task, such as "Using
your ChatGPT plan"; **Instruction**, where focus starts; the check box **Enter makes a
new line; Control+Enter sends**; **Queued messages**, a list that is there only
while a message is waiting; **Messages...**, **Read in QUILL Lite**
(**Alt+R**) and **Ask Aside...**; **Send**; **Steer**; **Stop**; and **Close**.
Type what you want done and send it with **Enter**, or **Control+Enter** if you chose that;
**Shift+Enter** makes a new line
(see *Sending a prompt, and new lines*). **Stop** ends the
task at once, and **Close** stops a task that is still running.

You can change a task's direction without stopping it, and nothing you type is
lost. Send while a task runs (**Enter**, or **Control+Enter** if you chose that) and your message is queued: you hear
"Queued.", and it goes out as the next turn when the current one ends. Press
**Ctrl+Shift+Enter**, or **Alt+E** for **Steer**, and your message is added to
the turn that is running. The step in hand is never interrupted; the AI reads
your note when that step ends, and you hear "Steering taken in." A steered
note never answers **Allow This Step?** for you. If the turn ends before your
note is read, it comes back to **Instruction**, or is queued if you have
typed something else. My ChatGPT plan, Codex, GitHub Copilot, Ollama and an
own-key AI that runs tasks can be steered; an AI that cannot queues your message instead and
says so once.

**Alt+Q** moves to **Queued messages**. On a row, **Enter** sends it now,
**F2** opens **Edit Queued Message**, and **Delete** removes it; the
**Applications** key shows the same three choices. **Stop** sends nothing: a
message still queued stays in the list, and QUILL Lite tells you how many
were not sent.

Nothing changes without you. Before a step that changes something, **Allow This
Step?** says in one sentence what will happen. Choose **Allow once**
(**Alt+O**), **Allow for this task** (**Alt+T**), which stops it asking about
that kind of step until the task ends, or **Don't allow** (**Alt+D**).
**Enter** on the sentence answers nothing, so reading it can never allow a
step by accident. **Escape** is **Answer later**: nothing is allowed or
refused, the task waits, and **Answer Question** (**Alt+N**) in the task
window asks again. Every edit then opens **Review AI
Changes**, so you accept or reject each change, and each one undoes with
**Ctrl+Z**. The next task asks again.

**Allowed for This Task...** (**Alt+K**) lists what you allowed with Allow for
this task, one row to each kind of step with the time you allowed it.
**Remove**, or **Delete** in the list, takes the selected one back, and
**Remove All** takes them all. A removal counts from the next step: a step
that is already running is not stopped. In a project task the same window
lists the project's permission rules that apply, for reading only.

When the task ends you hear its summary, such as "Done. 1 change applied:
Changed the document. Each is one Undo." It is built from what
really happened and says how many changes you declined. The AI's own reply is
said after it: all of a short reply, and the first sentence and its length of a
long one, such as "The headings now run in order. And 230 more words." The
whole reply is in the conversation. With **Spoken progress** set to Quiet the
reply is not said, and a task that failed or paused says only why. Nothing else
is spoken; the conversation fills in quietly, one **Shift+Tab** away.

**Messages...** lists every instruction you gave and every reply, each row the
whole message, with **Hear First Sentence**. **Read in QUILL Lite** (**Alt+R**)
opens the task as a read-only document with a heading for each message and the
cursor on the newest; **Escape** there comes back to the task window. In a
project task, **Transcript** (**Alt+R**) does the same.

**Ask Aside...** asks a side question about the task, such as "what did you
change in the last file?", in the same Ask Aside window as the conversation
window. It goes to the AI doing the task, with the task so far, in a separate
request that may only read the project's files, never change, write or run
anything. Neither the question nor the answer is added to the task. **Escape**
stops a question still being answered. Before any task has run, there is
nothing to ask about, and nothing is sent.

By default, the task uses QUILL Lite's document tools: read the outline,
sections, selection or whole document; check accessibility; propose an edit;
and run a short list of safe QUILL Lite commands. Copilot's own file, shell
and web tools are off until enabled for a project. Each use still asks first,
but a vendor edit writes directly to disk without Review AI Changes, and the
vendor shell runs with your account permissions. MCP and unsupported
permissions are refused. QUILL Lite's own edits remain reviewed. The task
answers in plain text, never charts.

By default, the SDK session and temporary work folder are deleted when the
task ends, when you press **Stop**, and before the next task. If you opt into
session retention in **AI Hub > Sessions**, Copilot history stays in this
app's local data until you delete it; the Hub lets you list, resume and
permanently delete sessions. Temporary task work files are still cleared.
Long-task context summaries are separately opt-in, require retention and may
use additional Copilot account usage. If an engine cannot start, QUILL Lite
says so and leaves your other AI choices available.

## Propose Alt Text

**Tools > AI > Propose Alt Text...** opens the same window with the request
already typed in: give alt text to every picture in this document that has
none. Send it (**Enter**, or **Control+Enter** if you chose that), or change it first. It has no key of its own;
**Ctrl+3** reaches the same window.

The task proposes short alt text for each Markdown or HTML picture that is
missing it, one at a time, and each proposal opens **Review AI Changes** on
that one change, undone with **Ctrl+Z**. When the AI in use can see pictures,
the task may ask to look at one, and **Allow This Step?** names it; the first
picture on each AI also asks whether pictures may go to that company. Only
pictures saved on this computer are sent, never one from a web address. On an
AI that cannot see, the proposals come from the words around each picture.
QUILL has the same command in its AI menu.

## Propose Alt Text

**Tools > AI > Propose Alt Text...** opens the same window as Do a Document
Task with the request already typed in: give alt text to every picture in this
document that has none. Send it as it is (**Enter**, or **Control+Enter** if you chose that), or
change it first. It has no key of its own, because **Ctrl+3** gets you to the same
window; from the menu it is **Alt+T**, **A**, **T**.

The task finds the document's pictures, in Markdown and HTML alike, and
proposes short alt text for each one that is missing it, one picture at a
time. Each proposal opens **Review AI Changes** on just that change, so you
hear exactly what will be written, and each one undoes with **Ctrl+Z**.
Pictures that already have alt text are left alone.

If the AI in use can see pictures, the task may ask to look at one, and
**Allow This Step?** names the picture first. Only pictures saved on this
computer are ever sent; a picture on a web address is never fetched. On an AI
that cannot see pictures, every proposal comes from the words around the
picture, and the summary says so. Like Do a Document Task, it needs a
task-capable AI connection.

## QUILL's free AI

Unless you choose otherwise, AI help runs on QUILL's own free service. There
is no account, no password and no email address to give. You connect each
computer once, and then you have a monthly allowance.

### Connecting this computer

1. Open **Tools > AI > Accounts and Usage > Connect or Sign Out** (**Ctrl+Alt+Shift+F10**). If you
   have just accepted the agreement and this computer is not connected yet,
   you are brought here automatically.
2. The window gets an eight-character code from QUILL and reads it out to
   you. The code is also in a read-only box, where you can arrow through it one
   character at a time. **Say the Code Again** repeats it, and **Copy the
   Code** puts it on the clipboard.
3. Press **Open the Connect Page**. Your browser opens with the code already
   filled in. Press **Confirm** on that page. If you prefer, you can type the
   code into the web address the window names on any other device with a
   browser, such as your phone.
4. Come back to QUILL Lite. The window changes to say you are connected, and
   you will hear that it worked. Your focus stays where it was.

Afterwards, the window says you are connected and tells you this computer's
**support ID**, which is what to give if you ever write to support about AI.
It is also in **Help > About QUILL Lite**. To disconnect this computer, open
**Choose Your AI** (**Ctrl+4**), arrow to **QUILL's free AI** and press
**Delete**, or **Sign Out** when it is the AI in use.

Each computer connects separately. Signing one out does not sign out the
others.

**What is recorded.** When you use AI, the text you asked about goes to QUILL
and on to the model that writes the answer. QUILL records how many requests you
make and how big they were. It does not record what you wrote or what came
back.

### How much you can send at once

One request can be about **3,000 tokens**. That is roughly **2,250 words** or
**12,000 characters**, counting your document text, your question and the
instructions together.

If what you chose is bigger than that, the pad tells you before anything is
sent, in words rather than tokens: "that is about 4,000 words, and the free
limit is about 2,250". Select less and try again. Nothing is sent in the
meantime.

The answer is capped at about 500 tokens, which is a few hundred words. For a
general question it is about 1,000.

A long document still works. **Ask About This Document** does not send the
whole file. It picks the **three passages most likely to answer your
question**, each about 180 words and labeled with the heading it sits under,
and sends those. So you can ask about a hundred-page document; the limit is on
how much goes in one request, not on how long your document is. The pad shows
you which passages it chose before anything is sent.

### Checking what you have left

- **Usage** (**Ctrl+Alt+Shift+F9**) shows what each AI you have set up has
  used, the free AI included. Look here before you run out, rather than finding
  out when a request is turned down.
- **Web Searches Left** (**Ctrl+9**) says how many of this month's web searches
  are left. See *Searching the web on the free AI*, below.
- **Help > About QUILL Lite** shows the same allowance, and this computer's
  **support ID**, under **QUILL's free AI**. The numbers are fetched fresh each
  time, so give it a moment after About opens.
- **Connect or Sign Out** (**Ctrl+Alt+Shift+F10**) connects this computer, or
  disconnects it. Signing out does not take back your agreement. Taking back
  your agreement does sign you out.
- **Privacy Agreement** (**Ctrl+Alt+Shift+K**) always opens, whether AI help
  is switched on or not, and whether you have accepted or not. You can always
  read what you are agreeing to.

All of these keys are listed again in *Every key, in one table*, under
**Tools > AI**.

### Limits, and when they start again

The free AI is shared by everyone who uses it, so it has limits. Here is every
one of them in one place.

#### Your allowance at a glance

These are the service's current settings. They can change without an update
to QUILL Lite, and **Usage** always shows the numbers that apply to you right
now.

| Limit | How many | Starts again |
|---|---|---|
| Requests a month | 100 | The 1st of the month |
| Requests a day | 20 | Every night |
| Requests an hour | 8 | At the top of each hour |
| Any one kind of request a month | 60 | The 1st of the month |
| A new connection's first 48 hours | 15 | Rises to 100 on its own |

"Any one kind" means that Summarize, Rewrite, Proofread, Explain and Ask About
This Document each have a monthly share of 60, so no single one can use up
your whole month. The daily and hourly limits are there to catch something
running away by mistake. Ordinary work stays well inside them.

#### When the counts start again

The service keeps time in **UTC**, not in your own time zone:

- **The hour** starts again on the hour.
- **The day** starts again at **midnight UTC**. That is **8 PM Eastern** or
  **5 PM Pacific** in summer, and an hour earlier in winter. So in North
  America, your new day's requests arrive in the evening.
- **The month** starts again at **midnight UTC on the 1st**. Usage shows the
  exact date.

#### What counts as a request

One request is one press of **Send** that comes back with an answer. **Try
Again** is another request.

A request that does not produce an answer is **not counted**. That includes
one that was too long, one sent with no internet connection, one that hit a
problem on the service, and one sent after a limit was already reached.
Opening Usage or About never uses anything.

#### When the AI service is busy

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

#### When you reach a limit

The AI window tells you **which** limit you reached and **when it starts
again**. Your focus moves to that message, so you can read it again with the
arrow keys. It ends with an error code, `QUILL-AI-GATEWAY-QUOTA`, which is
useful to include if you write to support.

Nothing is used, nothing in your document changes, and the rest of the editor
carries on as normal. Wait until the time it names, or ask for more (see
*Asking for more*, below).

If the message says QUILL's free AI is **paused**, it is not about you. The
service has a spending limit for everyone together, and when that is reached,
the free AI pauses for everyone until the 1st. This is rare, and you are told
when it happens.

#### A new connection starts smaller

For its **first 48 hours**, a newly connected computer gets **15 requests**.
After that, the full allowance applies **on its own**. You do not need to do
anything. This keeps people from connecting over and over to get a fresh
allowance each time, and most people trying it out do not reach 15 on the
first day.

While it applies, **Usage** and **About** say so and tell you exactly when it
ends. Signing out and connecting again starts a new connection, so it never
gets you more.

#### Computers that share an internet connection

A household, a classroom or a library usually shares one internet address.
A few limits apply to that address as a whole: how many computers can be
connected from it at once, how many new connections it can make in an hour,
and a monthly total shared by every computer on it. They are generous for a
home, and the exact numbers are not published. Signing a computer out frees up
its place.

If a class or a computer lab runs into these limits, write to support. This
is exactly the kind of thing they can help with.

#### Asking for more

1. Choose **Get Help from Support** in the Help menu (**Ctrl+Alt+F2**).
2. Say what you need and why: a course, a deadline, a book.
3. Send it. If this computer is connected, its **support ID** is added to the
   message for you, and that is all support needs to find you. There is no
   account name or password to give.

Support can raise your monthly allowance, and can end the smaller
new-connection allowance early. The change applies from your next request. You
do not need to sign out, reconnect or update anything, and Usage shows the new
number the next time you open it.

Your support ID is also in **Help > About QUILL Lite** and in **Usage**, with a **Copy
Support ID** button, if you would rather write from somewhere else.

## Using your own AI key

If you have a key from OpenAI, Google Gemini, Anthropic, OpenRouter, Ollama
Cloud or another OpenAI-compatible service, or Ollama on your own computer,
you can use **your own key** instead of QUILL's free service. Then **every
limit goes away**: no
monthly, daily or hourly allowance, no 2,250-word ceiling, and no smaller first
48 hours. You pay the provider for what you use.

### Setting it up

Open **Tools > AI > Accounts and Usage > Use My Own AI Key** (**Alt+F2**). The window has these
parts, from top to bottom:

1. **Provider.** Choose **OpenAI**, **Google Gemini**, **Anthropic Claude**,
   **OpenRouter**, **Ollama Cloud**, a **Custom OpenAI-compatible service**, or
   **Ollama on this computer**, which needs no key. Everything else in the
   window follows this choice: where your text goes, which key, which models
   and whose prices. AI help uses the key saved for the provider you choose
   here, and never another one. QUILL never guesses the provider from a key or
   a model name.
2. **About this.** A read-only box that says exactly where your text goes.
   Arrow through it once.
3. **API key.** Paste the key for the provider you chose. An OpenAI key comes
   from platform.openai.com, under API keys, and starts with `sk-`. A Gemini
   key comes from Google AI Studio at aistudio.google.com/apikey. The About box
   says where to get a key for each of the others.
4. **Model.** A list of every model your key can use for text, filled in from
   your account once the key is checked. For OpenAI, **Luna 6 comes first,
   then the other GPT-6 models**. For Gemini, **the newest Flash comes first,
   then the newest Pro**. The rest follow by name. Models their maker has shut
   down, or set a date to shut down, are left out. Each row says roughly what it costs, for
   example "gpt-6-luna, about $0.57 per 100 requests (estimate)", so you can
   compare them just by arrowing down. Models that cannot answer in text, such
   as speech, transcription, image and embedding models, are left out.
5. **Cost estimate.** What the chosen model costs per request and per 100
   requests, at the chosen provider's prices. **These are estimates to help you
   compare, not the provider's actual prices.** A typical request is about a
   page of text in and a paragraph back. The real prices are at
   openai.com/api/pricing and ai.google.dev/pricing.
6. **Status.** Whether a key is saved for the chosen provider, what the last
   test said, and whether a key for the other provider is saved too.
7. **Test the Key.** Checks the key with your provider, fills in the model
   list, then sends one tiny request to the chosen model and tells you whether
   it answered. That request costs a fraction of a cent.
8. **Remove the Saved Key.** Forgets the chosen provider's key **straight
   away**. If your own key was the AI in use, no AI is in use until you choose
   one.

Press **OK** to save. QUILL Lite says "AI help uses your own OpenAI key, with no
limits", or "your own Google Gemini key".

**To change the model later**, press **Alt+F2** again. With a key saved, your
models are listed straight away. Pick another and press OK.

**Saving a key is choosing it.** Press OK with a key saved and your own key is
the AI in use. Remove it while it is in use and no AI is in use until you pick
one in **Choose Your AI**; the next AI command says "No AI is in use. Choose
one." Your text never moves to the free AI unless you choose it.

**Ollama on this computer needs no key.** Install Ollama from ollama.com, pull
a model, and choose **Ollama on this computer**. The About box starts with
"Runs on this computer. Nothing is sent.", and that is exactly what happens:
the model runs on your computer, nothing is billed and nothing leaves it. The
key box is off, a **Server address** box says where Ollama listens (usually
`http://localhost:11434`), the Model list is whatever Ollama has, and the test
button reads **Test the Connection**. A custom service has a Server address
too. These providers used to be set up in QUILL's AI Hub; they are the same
providers, with the same saved keys, in this one window in both editors.

**You can save both keys.** The Provider list decides which one is used. If
you choose OpenAI, a saved Gemini key just sits there unused. The status line
tells you it is there, and choosing Google Gemini is how you use it. Your text
only ever goes to the company you chose.

**With a Gemini key, Ask About an Image works too.** Gemini's models can read
pictures, and so can a picture-reading model in Ollama on this computer. The
free service and the other providers here cannot, so with a Gemini key,
**Ctrl+F5** works just as it does with a ChatGPT subscription.

### What changes with your own key

- Your text goes **straight from your computer to the provider you chose**,
  on your account. Nothing passes through QUILL's servers, so QUILL records
  nothing at all, not even the request count it keeps for the free service.
  With Ollama on this computer, nothing leaves the computer.
- **That company bills you** for each request, under its own terms and privacy
  policy. Ollama on this computer bills nothing.
- While an answer is on its way, **Send** becomes **Stop** (`Alt+S`). Stopping
  closes a Gemini stream immediately; for another route it discards that
  request's eventual answer. It never stops a request from another AI window.
- **Usage** (**Ctrl+Alt+Shift+F9**) has a row for your key, and **Manage
  Usage** opens your provider's usage page, such as your OpenAI or Google AI
  Studio account, where your requests and charges are listed. **Help > About QUILL Lite**
  shows the model and that page's address instead of the free allowance.
- You do not need to connect this computer, and you are not asked to accept
  the free service's agreement. That agreement is about QUILL's servers, and
  your text never goes there.
- The pad, its seventeen choices, and what comes back are all the same, down
  to the instructions sent along with your text.
- **There are no limits.** Nothing is turned down for being too long, the
  answer is not capped, and **Ask a question about the document** sends the
  whole document instead of the three best passages, so nothing is missed.
- **You get warnings instead of limits.** The *About to send* line tells you
  how many words are going and roughly what they will cost with the model you
  chose. That is an estimate, not your actual bill, and the answer costs
  extra. It also tells you when the text is more than the free service would
  accept, and, for something very large, that it may be more than the model
  can read at once. In that case, the provider turns the request down and
  charges nothing.

### Where the key is kept

Your key is kept in Windows' own credential store, not in a settings file.
Once saved, it is never shown again: the box stays empty and says a key is
saved. A portable copy of QUILL Lite keeps it in an encrypted file instead.

QUILL and QUILL Lite share the key. A key saved in either one works in both,
and removing it in either removes it from both.

### If a request fails

You hear what went wrong, followed by the error code
`QUILL-AI-OWN-KEY-FAILED`, and the message names the provider. The usual
causes are a mistyped key, a model your account cannot use, an account with no
credit, or the wrong provider chosen for the key you saved. **Test the Key**
tells you which one it is.

### If the AI you use is not available

QUILL Lite never quietly sends your text to a different company from the one
you chose. Every AI command goes to the one AI chosen in **Choose Your AI**. If
that AI cannot take a request, for example because your Gemini key has gone
from Windows' credential store or OpenAI ended your ChatGPT sign-in, nothing is
sent and you hear why, once:

> Your ChatGPT plan sign-in has ended. Nothing was sent. Press Ctrl+4 to sign
> in again or choose another.

If no AI is in use at all, you hear "No AI is in use. Choose one." and Choose
Your AI opens. QUILL Lite does not offer the free AI, or anything else, in
place of a specific provider. Auto is a separate choice you can opt into.

This covers the pad, the Chat Key, the Prompt Library, AI conversations, **Ask
About an Image** and document tasks. Changing the AI yourself is never
questioned: signing in or out, **Use This**, or saving or removing a key all
count as your choice. A request that simply *fails* (no connection, a limit
reached) is said once, with what to do, when you selected a specific provider.
With Auto selected, only a connectivity failure may offer one confirmed retry
through another eligible provider; limits are never retried.

## Using your ChatGPT subscription

If you already pay for ChatGPT (a paid plan such as Plus or Pro), QUILL Lite can
use that plan for its AI commands, and you never handle a key. You sign in
once, in your browser, just as you sign in to ChatGPT itself.

From then on, the pad, its seventeen choices, Ask About This Document and
conversations all run on your plan. There is **no per-request bill**, and
nothing passes through QUILL's servers.

Requests draw on your plan's own usage limits, which are shared with ChatGPT
itself and any other app you have connected. In ChatGPT, **Settings > Usage**
shows how much each app used and lets you set a weekly limit for it. When the
limit is reached, QUILL Lite says so and does not switch to an API key; you can
wait for it to reset, or choose another AI yourself.

You also get two things the free service cannot do: **descriptions of
pictures**, and **web search** when you want an answer about something
current. Both are described later in this chapter. The same sign-in also
unlocks **Codex**, for document tasks.

### Signing in

1. Press **Use My ChatGPT Subscription** (**Alt+F5**), in **Tools > AI**.
   **Choose Your AI** opens on **My ChatGPT plan**, with the sign-in step
   ready. (**Sign In...** on that row does the same.)
2. The step says "To use My ChatGPT plan, approve QUILL Lite on OpenAI's
   page." Press **Open the Page**. Your browser opens on OpenAI's own sign-in
   page. Sign in as you would to ChatGPT. When the page asks whether **QUILL
   Lite** may use your plan, allow it.
3. Come back to QUILL Lite. The step closes by itself and you hear "Signed in
   to My ChatGPT plan. It is now in use." You are done.

You stay signed in until you sign out or remove the app in ChatGPT's
settings; a brief problem on OpenAI's side no longer signs you out.

If the browser did not open, the step shows the address to paste into any
browser on this computer. **Cancel** gives up without changing anything.

### Once you are signed in

Everything about the plan is in **Choose Your AI** (**Ctrl+4**):

1. **Model**, on the plan's row. Every model your plan offers, read from your
   account, the first marked "(recommended)". Whichever you choose is saved at
   once.
2. **Plan Options...**, beside the action button while the plan's row is
   selected. **Allow web search** is off until you check it; when it is on, the
   model may look things up on the web through OpenAI to answer a question.
   **Forget on This Computer** forgets the sign-in here without telling OpenAI,
   for a computer that is offline or a sign-in you already removed in
   ChatGPT's settings.
3. **Sign Out**, the action button while the plan is in use. It asks OpenAI to
   cancel QUILL Lite's sign-in and forgets it on this computer. Afterwards no
   AI is in use until you choose one; QUILL Lite does not move you to the free
   service or to a key by itself.
4. **Usage** (**Ctrl+Alt+Shift+F9**) has your plan's row, and **Manage Usage**
   opens ChatGPT's own usage page, the place to see your plan's limits and
   what you have left.

Being signed in to your plan and having a saved key do not fight: whichever
one you chose is the one in use, and the other waits until you choose it.

### What changes on your plan

- Your text goes **straight from your computer to OpenAI**, on your account,
  under OpenAI's terms and privacy policy. Nothing passes through QUILL's
  servers, and QUILL keeps no copy.
- **What you use counts toward your plan's own usage limits**, which OpenAI
  sets. When you reach one, QUILL Lite tells you in plain words, with the
  error code `QUILL-AI-CHATGPT-LIMIT`. Manage Usage, in the Usage window,
  shows when it resets.
- **Usage** (**Ctrl+Alt+Shift+F9**) has a row for your plan with the requests
  QUILL Lite sent today, counted on this computer, and **Manage Usage** opens
  your plan's own page. **Help > About QUILL Lite** shows the account and the
  model instead of the free allowance.
- You do not need to connect this computer to the free service, and you are
  not asked to accept the free service's agreement, because your text never
  goes to QUILL's servers. **About this connection** in Choose Your AI tells
  you where it does go.
- The pad, its seventeen choices, and what comes back are **exactly the
  same**, down to the instructions sent with your text. There is no size
  limit, so instead of turning anything down, the *About to send* line tells
  you how many words are going and that they count toward your plan.
- **Conversations send the whole conversation** with each message, so a long
  one remembers its beginning for as long as the model can read it.

### Where the sign-in is kept

QUILL Lite keeps only a sign-in token, in Windows' credential store (or an
encrypted file in a portable copy), under QUILL Lite's own name. QUILL Lite
never sees your ChatGPT password.

**Each QUILL app signs in on its own.** QUILL Lite, QUILL and Quill Radio each
appear separately under Apps in ChatGPT's settings, and signing one out leaves
the others as they were.

### If a request fails

You hear what went wrong, followed by an error code:

- `QUILL-AI-CHATGPT-SIGNED-OUT`: OpenAI no longer accepts this computer's
  sign-in. The row says "signed out by OpenAI"; press **Sign In...** on it
  again.
- `QUILL-AI-CHATGPT-LIMIT`: your plan's usage is used up for now.
- `QUILL-AI-CHATGPT-UNAVAILABLE`: OpenAI is not letting other apps use plans
  just now.
- `QUILL-AI-CHATGPT-FAILED`: anything else. The sentence before the code says
  what to check.

## Extras on a subscription or your own key

### Ask About an Image

**Tools > AI > Ask About an Image** (**Ctrl+F5**) tells you what is in a
picture. It could be a screenshot someone sent you, a photo of a letter, a
chart in a report, or a restaurant's menu from its website. Choose the file,
ask a question or ask nothing, and hear what the model sees.

It needs an AI that can see pictures: your ChatGPT plan or Codex, a GitHub
Copilot model that sees, a Google Gemini key, or a picture-reading model in
Ollama on this computer. On any other AI the menu says **Ask About an Image
(needs a connection that sees)...**, and pressing it sends nothing and offers
to switch to one that can, with **Yes** as the default.

This and the four Describe commands are the only things in QUILL Lite that look
at a picture, and each one looks only when you ask. QUILL Lite has no AI that
watches your screen, and none that makes pictures or charts: every answer is
text.

1. Press **Ctrl+F5**. The Ask About an Image window opens, with focus in
   **Image file**.
2. Type or paste the file's full path, or press **Browse** (Alt+B) to pick it.
   JPEG, PNG, WebP and GIF pictures all work.
3. **Your question** (Alt+Q) is optional. Leave it empty to get a plain
   description written for a blind reader: what the picture is, what matters
   most in it, and every word of any text in it, written out exactly. Or ask
   something, such as "what does the sign say", "is anyone smiling" or "what
   is the total on this receipt". You get the answer first, then just the
   description that helps.
4. Press **Enter** for **Ask**. You hear "Working." If the file is not really
   a picture, or is over 20 MB, you are told so here and nothing is sent.
   Otherwise the picture goes to the model.
5. The answer opens in the **Image Description** window, with focus on the
   text so your screen reader reads it. **Insert Below** puts it into your
   document under the paragraph you are in, which is handy for captioning a
   picture in something you are writing. **Copy** puts it on the clipboard,
   and **Ctrl+Z** takes an insert back.

Only the picture and your question are sent. Nothing from your document goes
with them.

### Describe the Screen, a Window, the Focused Item or the Clipboard Picture

**Tools > AI > Describe** asks your AI what is on the screen, the same four
commands as QUILL:

- **Describe the Screen**: everything on every display.
- **Describe the Active Window**: the window in front.
- **Describe the Focused Item**: the control that has focus, found through UI
  Automation, with its name and type sent along to help. A password field is
  never captured.
- **Describe the Clipboard Picture**: a picture you copied, or a copied picture
  file. **Say Clipboard** tells you when the clipboard holds a picture and
  points you here.

You hear a one-sentence summary, and the whole description opens in a window to
read, with **Copy**, **Insert Below** and **Save the Picture...**. Text on the
picture is read on this computer first; when the picture is mostly text, that
text comes first and the AI is told not to repeat or guess at it, only to
describe what the text does not say. The AI's part is labelled as written by AI.
The same picture question as Ask About an Image is asked the first time, with
**No** the default, and nothing is sent on an AI that cannot see.

None of the four has a key in QUILL Lite: every likely key is already taken. In
QUILL each one can be a key that works from any program, chosen in QUILL's
Global Hotkeys list, and Describe the Active Window has one out of the box. QUILL Lite has no
system-wide keys, because two apps claiming one key means one of them silently
loses it.

The captured picture is never kept: it is deleted when the answer comes back,
and **Save the Picture...** is the only way to keep it. Safe Mode turns all four
off.

### Tidy Dictated Text

Speech recognition writes what it heard, and that is not always what you
meant: "their" for "there", a name it has never met, two words run together, a
comma where a period belonged, and every "um" you did not know you said.
**Tools > AI > Tidy Dictated Text** (**Ctrl+F3**) fixes exactly those things
and nothing else.

It works on any AI except the free one: your ChatGPT plan, GitHub Copilot,
Codex or your own key. It is not available on the free service. On the free
AI it tells you so and opens Choose Your AI on your plan's row.

1. Dictate as usual (**Ctrl+F11**, talk, pause). When the paragraph is done,
   leave the cursor in it, or select exactly the part you want tidied.
2. Press **Ctrl+F3**. You hear "Working." The selection, or the whole
   paragraph the cursor is in, goes to the model. It is asked to fix misheard
   words, punctuation and capital letters, and to remove fillers and false
   starts, while keeping your meaning, your wording and your order.
3. The **Tidied Dictation** window opens with focus on the corrected text, so
   you hear it first. **Replace My Selection** puts it where the dictated text
   was. **Copy** puts it on the clipboard. **Escape** keeps what you had. If
   you typed in that paragraph while waiting for the answer, Replace is not
   offered, and the window tells you why.
4. **Ctrl+Z** takes a replacement back in one step.

Nothing changes until you press Replace, and the model is told not to add
anything. A tidied paragraph says what you said, spelled the way you meant it.

### My Dictation Instructions

You can tell Tidy Dictated Text how you like your writing. Open **Dictation
Settings** (**Alt+Shift+F6**), press **More Dictation Settings...**
(**Alt+A**), then **My Dictation Instructions...** (**Alt+I**). A short file
opens in QUILL Lite. Write one instruction per line, in plain words, and save it:

- Write numbers as digits.
- Use British spelling.
- QUILL is always written in capitals.
- Never change legal terms.

From then on, Tidy Dictated Text follows them. They go with the passage you
tidy, and only then: never with every phrase as you talk. The AI is told that
your dictated text is something to correct, never a request to answer, so
"ask Sam to send the report" comes back tidied, not answered.

### Web search

Most of what the AI does works only from what you send it. Sometimes, though,
you need an answer about the world today: whether an event has been announced,
what a word has come to mean this year, what a web page says right now.

With **Allow web search** checked in your plan's **Plan Options**, the model
may search the web through OpenAI when a question needs it, and tell you what
it found. This works for **Ask a general question**, **Ask a question about the
document** and conversations. It is off until you turn it on, because a search
sends your question somewhere else too, and that is your choice to make.

To turn it on:

1. Press **Alt+F5**. Choose Your AI opens on **My ChatGPT plan**.
2. Tab to **Plan Options...** and press it.
3. Press **Alt+W**, or Tab to **Allow web search**, and press **Space**. It is
   saved straight away. Press **Escape** to close the options.

Press Space on the same check box to turn it off again.

### Searching the web on the free AI

QUILL's free service can search the web too, ten times a month for each
computer's account. When the service has search switched on, the pad's list
ends with **Search the web**: type a question, press **Send**, and the answer
comes back with the sites it used, one per line. Each search also uses one
ordinary request.

Press **Ctrl+9** (**Tools > AI > Accounts and Usage > Web Searches Left**) to hear how many searches
are left this month and when they start again. If the service is not offering
web search at the moment, Ctrl+9 says that instead. On your ChatGPT plan, use
**Allow web search** above instead; with your own key there is no web search.

## What Shapes the AI

**What Shapes the AI**, on the menu as **Tools > AI > What Shapes the AI...**, opens one read-only list of everything that changes what the AI does. Use it when the AI did something you did not expect and you want to know why. It changes nothing and sends nothing.

The window has two lists, and they are kept apart on purpose:

- **Set up on this computer** lists what exists: the AI in use and its model, any custom instruction you changed, your writing instructions, your saved prompts, skills and agents, and what QUILL Lite remembers between tasks (nothing). When a project is open it also lists each of the project's agent instruction files, such as `AGENTS.md` or `.github/copilot-instructions.md`, which files each one is for, whether you chose to use them, which engine tools are turned on, and which commands run without asking.
- **Loaded by the current task** lists what the latest turn of the open task was actually sent. If an instruction file is in the first list and not in the second, the task was not sent it. That happens when you chose not to use the project's notes, when you have not been asked yet, or when the notes were too long and the later files did not fit. A file that was cut short says so.

Each row is one sentence. **Details** below the lists has more about the row you last selected, such as the start of an instruction file's text. **Edit in Your Editor** opens that row's file as a document so you can read all of it or change it, and **Show in Folder** shows it in File Explorer. Both are dimmed for a row that is a setting and not a file. Press **Refresh** after you edit a file or send another instruction.

The last rows of the second list say how full the AI's context is and whether a long conversation was condensed, with the time. QUILL Lite only says how full the context is when the AI service reports it. Today the services report how much they read and not how much they can hold, so the row says that it is not known.

In a task window, **Loaded** (**Alt+D**) opens the same window on that task.

## Agent Activity, and answering what is waiting

A long AI task does many small things, and what you want to know is simple: is it working, waiting for you, done, or stopped? Two commands in **Tools > AI** answer that without your having to read the whole conversation.

**Agent Activity**, on the menu as **Tools > AI > Agent Activity...**, opens the current task as two lists. In a task window, the **Activity** button (**Alt+V**) opens the same window.

- **Waiting for you** lists every approval and question the task has asked, oldest first, one sentence each. Press **Enter** on one that is waiting, or choose **Answer**, to open its own question with its own buttons. Nothing is allowed until you choose there. An answered request stays in its place and says "Answered", and a new one joins the end, so the list never moves under you.
- **Activity** is the task as an outline, one sentence a row: what you asked, each plan item, each action, each permission decision, each question, each changed file, the answer and how the turn ended. New rows are added at the end.

The buttons below the lists:

- **Pending Decision** puts the cursor on the oldest request still waiting.
- **Latest Answer** puts the cursor on the task's newest answer.
- **Repeat Status** says in one sentence whether the task is working, waiting for you, finished or stopped.
- **Open as Document** opens the whole outline as a document, with a heading for each turn and for each part of it, so your heading keys move through it.
- **Stop** stops the task. **Redirect** goes to the task's instruction field, where what you type is sent to the task.

**Answer Waiting Request**, on the menu as **Tools > AI > Answer Waiting Request**, works from the document. If an AI task is waiting for you, it opens Agent Activity with the cursor on the oldest request, and your screen reader reads that request. Choose **Go Back** there to return to the exact place you were. If nothing is waiting, QUILL Lite says "Nothing is waiting for you." It never answers a request for you, and it does nothing in Safe Mode.

## Returning to the agent from its originating editor

In a document or project task, open the task window's own **View** menu (not the editor's menu bar), choose **Agent Look...**, and select **Workbench**. When the task is idle and does not need approval, choose **Go to Originating Editor** in that same task window's View menu to return to the exact document from which you opened the task.

Choose **Tools > AI > Return to Agent** (**Alt+T, A, G**) in that originating editor to return to the same task and reading position. This is a menu command, not a global shortcut. The return works once for that trip; it does not switch to an unrelated task or send the unsent instruction. If the originating document or task has closed, changed identity, or now has pending work, QUILL refuses the stale return. No document or prompt text is replaced.

## How much an AI task says aloud

An AI task can take dozens of small steps. You choose how many of them QUILL Lite speaks, with one setting: **Spoken progress of AI tasks**.

- **Outcomes** is the default. QUILL Lite says what each turn came to, once, and each problem once.
- **Steps** also says each finished step as one sentence, and the size of each edit, for example "Changed cli.py: 3 lines added, 1 line removed."
- **Quiet** says only what cannot be left unsaid.

Three things are spoken whichever you choose: a failure, a result that carries a count (such as how many files changed), and a question for you, which opens in its own window. No choice can make a task that failed stay silent. Every step is still written in the conversation and in Agent Activity, so nothing is lost by choosing Quiet.

Change it in the task window with **Spoken progress** (**Alt+G**). The change applies at once, to the turn that is running too, and is remembered. The same choice is in Preferences.

Two commands say things again, only when you ask:

- **Turn Status** (in **Tools > AI**, and a button in a task window) says in one sentence whether the current task is working, waiting for you, finished or stopped, with its last step. It says only what QUILL Lite knows.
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

QUILL Lite never plays these on top of each other. In a busy turn it plays at most one sound every fifth of a second, never the same sound twice within a second, and a sound that needs you goes first. A sound never replaces words: failures and counts are still spoken and shown in braille.

These are sounds from your sound scheme, so your volume and your choices apply. Switching off Question, for example, also switches off the needs-you sound.

## What an AI task used, and budgets

When a turn of an AI task ends, QUILL Lite writes one line under its summary that says what the turn used. For example:

"This turn: 12 steps, 3 commands, counted on this computer. 2 requests, 18,240 tokens sent and 2,310 received, as GitHub Copilot reported them."

Each number says whose it is. Steps and commands are counted on this computer. Requests and tokens are your AI's own figures. When your AI reports none, the line says "did not report its requests or tokens". It never says zero in place of a number it does not have, and it never shows money.

The line is written, not announced: the turn's summary is the one thing spoken. To hear it, choose **Turn Status**, which says where the task stands and then the usage so far.

AI Usage has a row for each AI you have set up, and now says more for two of them:

- **Codex** says what OpenAI reports is left on your plan's limits, for example "62 percent of the 5-hour limit left, by OpenAI's count." Codex sends that figure while it works. Before it has worked in this session the row says there is no count yet, and if your plan sends none the row says "Codex does not report usage for plan sharing."
- **Your own Google Gemini key** says "limits are per project; this app cannot see what is left." Google keeps those limits by project and gives no count to read.

### Budgets for a project task

A project task already stops after every 40 steps and asks whether to go on. You can set your own budgets for one turn instead:

- **Step budget for a project task**: how many steps a turn may take.
- **Request budget for a project task**: how many requests a turn may make to your AI. It counts only requests your AI reports, so with an AI that reports none it never stops the task.

At 80 percent of a budget QUILL Lite tells you once, for example "8 of 10 steps used: 80 percent of this task's step budget." At the limit the task stops between steps and asks once whether to go on. Yes gives it the same amount again. No stops the turn, and what it already changed is still yours to review. Nothing is cut off in the middle of an edit or a command.

Both budgets are 0 at first, which means no budget. Set them in Preferences.
## AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Lite can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open Preferences and choose a level in **Notify me about AI tasks**, just after the notification switches for transcriptions. You can also choose it in **Choose Your AI**, in the AI menu.

What to expect:

- A notification appears only while QUILL Lite is in the background. When QUILL Lite is in front, it tells you the usual way instead.
- QUILL Lite never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.
- If a project task is waiting for you while you are in another program, QUILL Lite says that the project task is waiting once you come back to it.

## Coding: project tasks, in the Developer profile

This part is for people who write code. Everybody else can skip it: none of
it appears unless you choose the **Developer** profile (see [Making QUILL Lite
smaller (or larger)](lite-guide-11-making-quill-lite-yours.html#making-quill-lite-smaller-or-larger) in Chapter 11).

A project task is Do a Document Task grown up. Instead of one document, the
AI works on a whole folder: it reads the files, plans, proposes changes to
several of them, and runs your tests. You stay in charge of every step.
Nothing it proposes is written until you accept it, no command runs until you
allow it, and one command puts every file back.

QUILL has exactly the same thing, from the same code, in the same menus.

### Turning it on

Choose the **Developer** profile in **Tools > Customize Features**
(**Ctrl+Alt+F10**), or check **Coding: project tasks with an AI** there on its
own. Either way the project commands appear in the menus below, and they leave
again when you choose another profile.

Project tasks need a connection that runs tasks: **My ChatGPT plan**,
**My GitHub Copilot**, **Codex** on your ChatGPT plan, or a supported provider selected in **My own
key**, including OpenAI, Gemini, Claude, OpenRouter, Ollama Cloud, custom
OpenAI-compatible services or Ollama on this computer. QUILL's free AI does
not run tasks. Choose with **Choose Your AI** (**Ctrl+4**).

### Where the commands are

They sit where you would look for that kind of command:

| Menu | Commands |
|---|---|
| **File** | **Open Project Folder...**, **Close Project** |
| **Edit > Agent Work** | **Undo Last Agent Turn**, **Stop Agent** |
| **View** | **Agent Task Transcript**, **Agent Command Output** |
| **Tools** | **Commands Allowed in This Project...** |
| **Tools > AI** | **Do a Project Task...**, **Explain Last Turn**, **Engine Tools for This Project...** |

None of them has a key of its own. There was no key free in both editors, and
you rarely need one: **Ctrl+3** opens Do a Project Task whenever a project is
open, and the task window has a key for everything else.

### Opening a project

A project is just a folder. **File > Open Project Folder...** lists the
projects you opened before, newest first, so the usual case is Down Arrow and
Enter. **Browse for a Folder...** picks any other one.

QUILL Lite says "Project", the folder's name, "is open", and the status bar
gains a **Project** part that names it, with its git branch when it has one.
That part is only there while a project is open. Enter on it opens the task.

The first time you run a task in a project that has notes written for AI
agents, such as `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Copilot's instruction
files or Cursor's rules, QUILL Lite asks once whether to use them. **Read Them
First** shows their text in the same window. Nothing in those files can approve
a command or a change. They are the project's words, not yours.

### The task window

Press **Ctrl+3**. The window is the one Do a Document Task uses, with more keys:

| Key | What it does |
|---|---|
| **Alt+I** | the instruction field, where focus starts |
| **Alt+C** | the conversation, read with the arrow keys |
| **Alt+P** | puts the cursor on the latest plan |
| **Alt+H** | puts the cursor on the latest list of changes |
| **Alt+O** | opens the last command's full output |
| **Alt+R** | opens the whole task as a document, one heading per turn |
| **Alt+U** | Undo Last Turn |
| **Alt+X** | Explain Last Turn |
| **Alt+A** | Coach mode |
| **Alt+W** | Commands Allowed in This Project |
| **Alt+L** | Engine Tools for This Project |
| **Alt+T** | Stop |

Type what you want, such as "fix the add function and run the tests", and press
Enter. The conversation fills in silently. QUILL Lite speaks only when something
happens that you would want to know: "The plan is ready", with the number of
steps; a command's result; the turn's closing summary. If you are in another
window of QUILL Lite when the task needs an answer, it says once "The project
task is waiting for your answer, in its own window." and waits.

### Reviewing changes

When the agent has edits, **Review Changes** opens. The list has one row per
file, as a whole sentence: "cli.py, changed, 3 changes, taken". The row says
whether the file is taken, so there is no check box to listen for.

- **Space** on a row takes or leaves the whole file.
- **Enter** moves to its changes. Each one says where it is ("Change 2 of 3,
  lines 40 to 44, in function parse_args"), what changed in a line ("changed
  tokn to token"), and every line with its line number first. Indentation is
  said as a count when it changes.
- **Accept** and **Reject** act on the change shown; **Next Change** and
  **Previous Change** move on and back, into the next file too.
- **Why This Change?** says the reason the agent gave.
- **Apply Accepted Changes** (**Alt+Y**) writes everything you accepted at
  once. **Reject All** (**Alt+J**) writes nothing.
- **Escape** is **Answer later**: nothing is written or rejected, your marks
  are kept, and **Answer Question** (**Alt+N**) in the task window opens the
  review again. Stopping the task rejects them all.

When a file you have open is changed, it reloads in place with your cursor
where it was, and QUILL Lite says so once. A document with unsaved edits, or
in rich text, is left alone and named, so your typing is never overwritten.

### Commands and tests

When the agent wants to run something, **Run This Command?** shows one sentence
on what, where and why, then the exact command, which you can arrow through.
When QUILL Lite sees a risk it adds a warning: "This may reach the internet.",
"This deletes files." or "This runs outside the project."

- **Allow once** (**Alt+O**) runs it.
- **Always allow this command here** runs it and adds it to this project's
  list. It is only offered when there is no warning.
- **Don't allow** (**Alt+D**) does not.
- **Answer later**, or Escape, neither runs nor refuses it. The task waits,
  and **Answer Question** (**Alt+N**) in the task window asks again.

**Enter** in a read-only field answers nothing, so reading a command can never
run it by accident.

Some things are never run for the agent: pushing, publishing a package,
forcing a remote, and changing system settings. The agent is told to ask you
to do those yourself.

Test results come back as one sentence, such as "Tests: 12 passed, 1 failed:
test_verbose_prints_names." The full output is a document: **Alt+O** in the task
window, or **View > Agent Command Output**.

Be clear about one thing. QUILL Lite cannot stop a command you allow from
reaching the internet or doing anything your own account can do. Windows gives
it no way to without administrator features. That is why every command asks.

**Commands Allowed in This Project** is your list of commands that run without
asking. A line allows that exact command, or any command that starts with it
and a space, so `pytest` allows `pytest -q tests`. The list lives in QUILL's
own data, never in the project, so a project you download cannot approve its
own commands. The same window has **Run commands without asking**. It is off
until you check it, it asks you to confirm, and while it is on the task window's
status line says so.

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

### Undo, Stop, and Explain

**Undo Last Agent Turn** (**Edit > Agent Work**) puts back every file the last
turn changed and removes files it made, then says "Undid turn 3" and which
files. Before each turn QUILL Lite keeps a private copy of the project in its
own data, never in your git history. If you have edited one of those files
since, undo refuses rather than lose your work, names the file, and offers to
open it as it was before the turn so you can compare.

**Stop Agent** stops the task and the command it is running, from any window.

**Explain Last Turn** asks the agent what it changed and why, in plain words,
without changing anything. **Coach mode** goes further: the agent does not
change files or run commands at all. It explains, points you to a file and
line, and you make the change yourself. It is a good way to learn.

### Engine tools

By default the AI uses only QUILL's own tools, so every change is reviewed and
every command approved. **Engine Tools for This Project...** lists the engine's
own tools, such as Copilot's shell and editor, as check boxes. They are all off
until you check them, each use still asks you, and their edits go straight to
disk without Review Changes. A turn that has any on says so in its plan.

### Engines

- **My ChatGPT plan** runs tasks on your plan, with only QUILL Lite's own tools
  offered to OpenAI. Each step counts toward your plan's usage.
- **My GitHub Copilot** and **Codex** run tasks on your account.
- **Claude**, on your own Anthropic key, runs through the Claude Agent SDK (software development kit)
  with QUILL's tools and none of Claude Code's own unless you turn them on.
- **Ollama on this computer** is practice mode: "Practice, on this computer.
  Nothing is sent. Slower and less capable." Good for a classroom or for
  learning without signing in to anything.

### Where things are kept

Everything QUILL Lite remembers about a project lives in its own data folder,
not in the project: the recent projects, your answer about the agent notes,
the allowed commands, the engine tools you checked, the checkpoints for undo,
command output, and the task's transcript. **View > Agent Task Transcript**
opens the transcript as a Markdown document; use **Save As** to keep a copy
anywhere. Safe Mode turns project tasks off, like the rest of the AI.

To practise once, slowly, open **Help > Tutorials...** (**Ctrl+Alt+F1**) and
choose *Your first project task*. It appears only in the Developer profile.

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

You now know how to open the AI pad, pick one of its seventeen choices, and
decide whether to use what comes back. You know how to connect to QUILL's
free service and keep an eye on your allowance, and how to switch to your own
key or your ChatGPT subscription when you want no limits, picture
descriptions or web search.

If you would like to practise with the app guiding you, open **Help >
Tutorials...** (**Ctrl+Alt+F1**) and choose *Asking a question about a
document*. For the twelve word questions, see *Dictionary* in Chapter 7, and
to get the most out of Tidy Dictated Text, read Chapter 9, Writing by voice.

Next, Chapter 11, Making QUILL Lite yours, shows you how to shape the app
around you, including where AI help is switched on and off.

---

- Previous: [Chapter 9: Writing by voice](lite-guide-09-writing-by-voice.html)
- Next: [Chapter 11: Making QUILL Lite yours](lite-guide-11-making-quill-lite-yours.html)
- [Contents](../userguide.html)
