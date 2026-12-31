# What you can say in each app

This page is made from the command catalogue, the one list every QUILL family app reads to understand what you type or say to it. Do not edit it by hand; run `python -m quill.tools.build_command_catalogue_reference --write`.

Each command has a name, its key when it has one, what it does, and some of the ways you might ask for it. The Command Palette (Ctrl+Shift+P) finds a command by these words as well as by its name. Commands that change or lose something ask first.

## QUILL

59 commands can be asked for in a sentence here.

### QUILL: AI

- **Set Up Cloud Transcription.** Open the window for adding or removing a transcription service. It asks before it does it.
  Say: "set up cloud transcription"; "open transcription services"; "show cloud transcription settings".

### QUILL: Edit

- **Find (Ctrl+F).** Find words in the document.
  Say: "find a word"; "search the document"; "look for something".
- **Find Next (F3).** Find the next match of what you last searched for.
  Say: "find the next one"; "next match please"; "search again".
- **Redo (Ctrl+Y).** Put back the change you just undid.
  Say: "redo that change"; "put the change back"; "redo what I undid".
- **Say Selection (Ctrl+Shift+Y).** Read out what is selected.
  Say: "what have I selected"; "read me the selected text"; "say the selection".
- **Select All.** Select the whole document.
  Say: "select the whole document"; "select everything"; "highlight all the text".
- **Undo (Ctrl+Z).** Take back the last change.
  Say: "undo the last change"; "oops take that back"; "revert my last edit".

### QUILL: File

- **Close Document (Ctrl+W).** Close this document. It asks before it does it.
  Say: "close this document"; "I'm done with this file"; "close it".
- **New Document (Ctrl+N).** Start a new blank document.
  Say: "start a new document"; "give me a blank page"; "new file please".
- **Open (Ctrl+O).** Open a document from a folder.
  Say: "open a document"; "open a file from my folders"; "load a file".
- **Print (Ctrl+P).** Print this document.
  Say: "print this"; "print the document"; "send it to the printer".
- **Recent Documents (Alt+Shift+0).** Open a document you had open recently.
  Say: "open my last document"; "show my recent files"; "what was I working on".
- **Save (Ctrl+S).** Save this document.
  Say: "save this"; "save my document"; "keep my changes".
- **Save All.** Save every open document.
  Say: "save all my documents"; "save every file"; "save everything that is open".
- **Save As (Ctrl+Shift+S).** Save a copy of this document under a new name or in another place.
  Say: "save this under a new name"; "save a copy"; "save it somewhere else".

### QUILL: Format

- **Bigger Text (Ctrl+Shift+.).** Make the selected text's font bigger in the document itself.
  Say: "make the text bigger"; "bigger font"; "increase the font size".
- **Bold (Ctrl+B).** Make the selected text bold (rich documents only).
  Say: "make this bold"; "bold the selection"; "put it in bold".
- **Bulleted List.** Start a bulleted list.
  Say: "start a bulleted list"; "make a list with bullets"; "add bullet points".
- **Italic (Ctrl+I).** Make the selected text italic (rich documents only).
  Say: "make this italic"; "put it in italics"; "italicise the selection".
- **Lower Case (Ctrl+Shift+K).** Change the selection to small letters.
  Say: "make this lower case"; "no capitals in this bit"; "change it to small letters".
- **Numbered List.** Start a numbered list.
  Say: "start a numbered list"; "make a list with numbers"; "number these lines".
- **Sentence Case (Ctrl+Alt+Shift+U).** Capitalise only the first word of each sentence.
  Say: "make this sentence case"; "fix the capitals like a sentence"; "sentence case please".
- **Smaller Text (Ctrl+Shift+,).** Make the selected text's font smaller in the document itself.
  Say: "make the text smaller"; "smaller font"; "decrease the font size".
- **Title Case (Ctrl+Shift+T).** Capitalise each main word of the selection.
  Say: "make this title case"; "capitalise each word"; "turn it into a title".
- **Upper Case (Ctrl+Shift+U).** Change the selection to capital letters.
  Say: "make this all capitals"; "change it to upper case"; "shout this part".

### QUILL: Help

- **Changelog (Ctrl+Shift+Grave, Shift+E).** Open QUILL's changelog, every version's changes, in your browser.
  Say: "open the changelog"; "show the change log"; "what changed in each version".
- **Command Palette (Ctrl+Shift+P).** Show every command, to search them.
  Say: "show me every command"; "open the command palette"; "list all the commands".
- **Family News (Ctrl+Alt+PageDown).** Read the QUILL family's news and notices for this app.
  Say: "show the family news"; "are there any notices"; "what's new in the family".
- **Say Progress (Ctrl+Shift+PageDown).** Say how far the background work has got: transcriptions and model downloads.
  Say: "how far has the transcription got"; "is the download finished"; "what is running in the background".
- **What Can I Say Here (Ctrl+Alt+Shift+F1).** List what you can say or do in this window.
  Say: "what can I do in this window"; "list what I can say here"; "what are my options".

### QUILL: Local Git

- **Who Changed This Line?.** Say who last changed this line, when, and why.
  Say: "who changed this line"; "who last edited this line and when"; "blame this line".

### QUILL: Navigate

- **Clear Bookmarks (Ctrl+Alt+B).** Remove every bookmark in this document. It asks before it does it.
  Say: "clear all my bookmarks"; "remove every bookmark"; "get rid of the bookmarks".
- **Go to Anything (Ctrl+Alt+Shift+A).** Move to a heading, bookmark or line by name.
  Say: "go to anything"; "jump to a heading by name"; "take me somewhere".
- **Go to Line (Ctrl+G).** Move to a line by its number.
  Say: "go to line 120"; "jump to line 5"; "take me to line 40".
- **Headings List (Ctrl+Shift+O).** Show the headings, to move to one.
  Say: "show me the headings"; "list the headings"; "open the outline".
- **Next Bookmark (F2).** Move to the next bookmark.
  Say: "go to the next bookmark"; "jump to my next bookmark"; "next bookmark please".
- **Next Heading (Ctrl+Alt+H).** Move to the next heading.
  Say: "go to the next heading"; "jump to the next section"; "next heading please".
- **Parameter Hints.** Say which argument of the call at the cursor you are on, and its signature.
  Say: "which parameter am I on"; "what arguments does this take"; "say the signature".
- **Previous Heading (Ctrl+Alt+Shift+H).** Move to the previous heading.
  Say: "go back a heading"; "jump to the previous section"; "previous heading please".
- **Say Time and Date (Alt+Shift+Space).** Say the time and the date.
  Say: "what time is it"; "what is today's date"; "tell me the time".
- **Set Bookmark (Ctrl+Shift+B).** Bookmark this spot.
  Say: "bookmark this spot"; "put a bookmark here"; "remember this place".
- **Where Am I (Ctrl+Shift+Grave, Q).** Say where you are and the state of the document.
  Say: "where am I"; "what is the state of this document"; "tell me where I am".

### QUILL: Tools

- **Next Misspelling (Ctrl+F7).** Move to the next misspelled word.
  Say: "go to the next spelling mistake"; "find the next typo"; "next misspelled word".
- **Progress (Ctrl+Shift+PageUp).** Open the Progress window: transcriptions and model downloads in the background.
  Say: "show the transcription queue"; "what recordings are being transcribed"; "open the progress window".
- **Read Aloud (Ctrl+Shift+Grave, R).** Read the document aloud, or pause reading.
  Say: "read this to me"; "read the document out loud"; "pause the reading".
- **Read Transcript.** Choose a local transcript to read by speaker, section or time.
  Say: "read transcript"; "open a transcript"; "read a caption file".
- **Sounds On or Off (Alt+Shift+M).** Turn QUILL's sounds on or off.
  Say: "turn the sounds off"; "stop the beeps"; "sounds back on".
- **Spelling (F7).** Check the spelling of the document.
  Say: "check my spelling"; "run the spell checker"; "are there any spelling mistakes".
- **Stop Reading Aloud (Ctrl+Shift+Grave, Shift+R).** Stop reading the document aloud.
  Say: "stop reading to me"; "stop reading aloud"; "that is enough reading".
- **Word Count (Ctrl+Shift+G).** Say how many words the document has.
  Say: "how many words is this"; "how long is this document"; "count the words".
- **Word Summary (Ctrl+Alt+Shift+[).** The full statistics: words, sentences, paragraphs and more.
  Say: "give me the word summary"; "how many sentences are there"; "document statistics".

### QUILL: View

- **Check Spelling As I Type (Ctrl+Alt+F7).** Check spelling while you type, or stop.
  Say: "check my spelling as I type"; "stop checking spelling while I type"; "live spelling on".
- **Meeting Mode (Ctrl+Shift+Grave, Shift+M).** Stay quiet while you are in a meeting.
  Say: "I'm in a meeting"; "turn meeting mode on"; "meeting mode off".
- **Normal Zoom (Ctrl+0).** Show the text at its normal size on screen.
  Say: "reset the zoom"; "back to normal size"; "normal zoom please".
- **Quiet Mode (Ctrl+Shift+Grave, Shift+Q).** Make QUILL say less as you work, or talk as usual again.
  Say: "talk less"; "be less chatty"; "turn quiet mode on".
- **Say Headings As I Move (Ctrl+Alt+F3).** Say each heading you move onto, or stop.
  Say: "tell me the headings as I move"; "stop announcing headings"; "announce headings".
- **Word Wrap (Alt+Z).** Wrap long lines to the window, or stop wrapping.
  Say: "turn word wrap on"; "stop wrapping lines"; "wrap the long lines".
- **Zoom In (Ctrl+=).** Magnify the view on screen, without changing the document.
  Say: "zoom in"; "make it larger on screen"; "magnify the text".
- **Zoom Out (Ctrl+-).** Make the view on screen smaller, without changing the document.
  Say: "zoom out"; "make it smaller on screen"; "less magnified".

### QUILL: only from its menu or key

These are never done from a sentence, because they send, delete, sign in, change settings or leave the app. Each is still on its menu and its key.

- About Scribe for Documents: Tools, Scribe for Documents.
- Add a User to a Mastodon List: Tools, Share, Add a User to a Mastodon List.
- Agent Activity: AI, Agent Activity.
- AI Hub: AI, AI Hub.
- Answer Waiting Request: AI, Answer Waiting Request.
- Back Up Family Settings: File, Back Up Family Settings.
- Check for Updates: Help, Check for Updates.
- Check What QUILL Says: Command Palette.
- Compare Braille Surfaces: Help, Troubleshooting.
- Conversions on This Computer: Tools, Scribe for Documents.
- Conversions on This Computer (Window): Window.
- Convert a File with Scribe: Tools, Scribe for Documents.
- Convert from a Link with Scribe: Tools, Scribe for Documents.
- Convert This Document with Scribe: Tools, Scribe for Documents.
- Copy a Diagnostic Summary: Help, Troubleshooting.
- Copy to the Next Tray Slot: Edit, Copy Tray.
- Dark Mode: View, Dark Mode.
- Document Provenance: File, Document Provenance.
- Documents in My Scribe Account: Tools, Scribe for Documents.
- Documents in My Scribe Account (File): File.
- Exit: File, Exit.
- Export as KNOBE: File, Export, KNOBE File.
- Export with Scribe: File, Export.
- Find in Saved Conversations: AI, Find in Saved Conversations.
- Find Messages in Open Agent Tasks: AI, Find Messages in Open Agent Tasks.
- Import with Scribe: File, Import.
- Language Servers: Navigate, Code, Language Servers.
- Mastodon Accounts: Tools, Share, Mastodon Accounts.
- Open a Web Address: File, Open a Web Address.
- Open My Scribe Account: Tools, Scribe for Documents.
- Originating Agent Status: AI, Originating Agent Status.
- Preferences Hub: Tools, Preferences Hub.
- Publish to Ghost: Tools, Share, Publish to Ghost.
- Publish to Micro.blog or Micropub: Tools, Share, Publish to Micro.blog or Micropub.
- Publish to WriteFreely: Tools, Share, Publish to WriteFreely.
- Repeat Last Scribe Message: Tools, Scribe for Documents.
- Replace All: Edit, Replace.
- Replace with Finished Document: Tools, Scribe for Documents.
- Report the Editor Surface: Help, Troubleshooting.
- Restore a Backup: File, Restore a Backup.
- Restore Family Settings: File, Restore Family Settings.
- Return to Agent: AI, Return to Agent.
- Save as KNOBE Adaptation: File, Export, KNOBE Adaptation.
- Save to Remote: File, Save to Remote.
- Say or Type a Command: F11.
- Scribe Options: Tools, Scribe for Documents.
- Scribe Status: Tools, Scribe for Documents.
- Send to Tray: View, Send to Tray.
- Settings: Tools, Settings.
- Sign In to Scribe: Tools, Scribe for Documents.
- Sign Out of Ghost: Tools, Share, Sign Out of Ghost.
- Sign Out of Micro.blog or Micropub: Tools, Share, Sign Out of Micro.blog or Micropub.
- Sign Out of Scribe: Tools, Scribe for Documents.
- Sign Out of WriteFreely: Tools, Share, Sign Out of WriteFreely.
- Speech and Braille Self-Test: Help, Troubleshooting.
- Translate with Scribe: Tools, Braille.
- Turn Status: AI, Turn Status.
- View Mastodon Profile: Tools, Share, View Mastodon Profile.
- What Shapes the AI: AI, What Shapes the AI.
- Where Am I, in Detail: Navigate, Where Am I.

## QUILL Lite

49 commands can be asked for in a sentence here.

### QUILL Lite: AI

- **Set Up Cloud Transcription.** Open the window for adding or removing a transcription service. It asks before it does it.
  Say: "set up cloud transcription"; "open transcription services"; "show cloud transcription settings".

### QUILL Lite: Edit

- **Find (Ctrl+F).** Find words in the document.
  Say: "find a word"; "search the document"; "look for something".
- **Find Next (F3).** Find the next match of what you last searched for.
  Say: "find the next one"; "next match please"; "search again".
- **Redo (Ctrl+Y).** Put back the change you just undid.
  Say: "redo that change"; "put the change back"; "redo what I undid".
- **Say Selection (Ctrl+Shift+Y).** Read out what is selected.
  Say: "what have I selected"; "read me the selected text"; "say the selection".
- **Undo (Ctrl+Z).** Take back the last change.
  Say: "undo the last change"; "oops take that back"; "revert my last edit".

### QUILL Lite: File

- **Close Document (Ctrl+W).** Close this document. It asks before it does it.
  Say: "close this document"; "I'm done with this file"; "close it".
- **New Document (Ctrl+N).** Start a new blank document.
  Say: "start a new document"; "give me a blank page"; "new file please".
- **Open (Ctrl+O).** Open a document from a folder.
  Say: "open a document"; "open a file from my folders"; "load a file".
- **Print (Ctrl+P).** Print this document.
  Say: "print this"; "print the document"; "send it to the printer".
- **Recent Documents (Alt+Shift+0).** Open a document you had open recently.
  Say: "open my last document"; "show my recent files"; "what was I working on".
- **Save (Ctrl+S).** Save this document.
  Say: "save this"; "save my document"; "keep my changes".
- **Save As (Ctrl+Shift+S).** Save a copy of this document under a new name or in another place.
  Say: "save this under a new name"; "save a copy"; "save it somewhere else".

### QUILL Lite: Format

- **Bigger Text (Ctrl+Shift+.).** Make the selected text's font bigger in the document itself.
  Say: "make the text bigger"; "bigger font"; "increase the font size".
- **Bold (Ctrl+B).** Make the selected text bold (rich documents only).
  Say: "make this bold"; "bold the selection"; "put it in bold".
- **Italic (Ctrl+I).** Make the selected text italic (rich documents only).
  Say: "make this italic"; "put it in italics"; "italicise the selection".
- **Lower Case (Ctrl+Shift+K).** Change the selection to small letters.
  Say: "make this lower case"; "no capitals in this bit"; "change it to small letters".
- **Sentence Case (Ctrl+Alt+Shift+U).** Capitalise only the first word of each sentence.
  Say: "make this sentence case"; "fix the capitals like a sentence"; "sentence case please".
- **Smaller Text (Ctrl+Shift+,).** Make the selected text's font smaller in the document itself.
  Say: "make the text smaller"; "smaller font"; "decrease the font size".
- **Title Case (Ctrl+Shift+T).** Capitalise each main word of the selection.
  Say: "make this title case"; "capitalise each word"; "turn it into a title".
- **Upper Case (Ctrl+Shift+U).** Change the selection to capital letters.
  Say: "make this all capitals"; "change it to upper case"; "shout this part".

### QUILL Lite: Help

- **Changelog.** Open QUILL's changelog, every version's changes, in your browser.
  Say: "open the changelog"; "show the change log"; "what changed in each version".
- **Command Palette (Ctrl+Shift+P).** Show every command, to search them.
  Say: "show me every command"; "open the command palette"; "list all the commands".
- **Family News (Ctrl+Alt+PageDown).** Read the QUILL family's news and notices for this app.
  Say: "show the family news"; "are there any notices"; "what's new in the family".
- **Say Progress (Ctrl+Shift+PageDown).** Say how far the background work has got: transcriptions and model downloads.
  Say: "how far has the transcription got"; "is the download finished"; "what is running in the background".
- **What Can I Say Here (Ctrl+Alt+Shift+F1).** List what you can say or do in this window.
  Say: "what can I do in this window"; "list what I can say here"; "what are my options".

### QUILL Lite: Navigate

- **Clear Bookmarks (Ctrl+Alt+B).** Remove every bookmark in this document. It asks before it does it.
  Say: "clear all my bookmarks"; "remove every bookmark"; "get rid of the bookmarks".
- **Go to Anything (Ctrl+Alt+Shift+A).** Move to a heading, bookmark or line by name.
  Say: "go to anything"; "jump to a heading by name"; "take me somewhere".
- **Go to Line (Ctrl+G).** Move to a line by its number.
  Say: "go to line 120"; "jump to line 5"; "take me to line 40".
- **Headings List (Ctrl+Alt+L).** Show the headings, to move to one.
  Say: "show me the headings"; "list the headings"; "open the outline".
- **Next Bookmark (F2).** Move to the next bookmark.
  Say: "go to the next bookmark"; "jump to my next bookmark"; "next bookmark please".
- **Next Heading (Ctrl+Alt+H).** Move to the next heading.
  Say: "go to the next heading"; "jump to the next section"; "next heading please".
- **Parameter Hints.** Say which argument of the call at the cursor you are on, and its signature.
  Say: "which parameter am I on"; "what arguments does this take"; "say the signature".
- **Previous Heading (Ctrl+Alt+Shift+H).** Move to the previous heading.
  Say: "go back a heading"; "jump to the previous section"; "previous heading please".
- **Say Time and Date (Alt+Shift+Space).** Say the time and the date.
  Say: "what time is it"; "what is today's date"; "tell me the time".
- **Set Bookmark (Ctrl+Shift+B).** Bookmark this spot.
  Say: "bookmark this spot"; "put a bookmark here"; "remember this place".

### QUILL Lite: Tools

- **Next Misspelling (Ctrl+F7).** Move to the next misspelled word.
  Say: "go to the next spelling mistake"; "find the next typo"; "next misspelled word".
- **Progress (Ctrl+Shift+PageUp).** Open the Progress window: transcriptions and model downloads in the background.
  Say: "show the transcription queue"; "what recordings are being transcribed"; "open the progress window".
- **Read Transcript.** Choose a local transcript to read by speaker, section or time.
  Say: "read transcript"; "open a transcript"; "read a caption file".
- **Sounds On or Off (Alt+Shift+M).** Turn QUILL's sounds on or off.
  Say: "turn the sounds off"; "stop the beeps"; "sounds back on".
- **Spelling (F7).** Check the spelling of the document.
  Say: "check my spelling"; "run the spell checker"; "are there any spelling mistakes".
- **Word Count (Ctrl+Shift+G).** Say how many words the document has.
  Say: "how many words is this"; "how long is this document"; "count the words".
- **Word Summary (Ctrl+Alt+Shift+[).** The full statistics: words, sentences, paragraphs and more.
  Say: "give me the word summary"; "how many sentences are there"; "document statistics".

### QUILL Lite: View

- **Check Spelling As I Type (Ctrl+Alt+F7).** Check spelling while you type, or stop.
  Say: "check my spelling as I type"; "stop checking spelling while I type"; "live spelling on".
- **Normal Zoom (Ctrl+0).** Show the text at its normal size on screen.
  Say: "reset the zoom"; "back to normal size"; "normal zoom please".
- **Say Headings As I Move (Ctrl+Alt+F3).** Say each heading you move onto, or stop.
  Say: "tell me the headings as I move"; "stop announcing headings"; "announce headings".
- **Word Wrap (Alt+Z).** Wrap long lines to the window, or stop wrapping.
  Say: "turn word wrap on"; "stop wrapping lines"; "wrap the long lines".
- **Zoom In (Ctrl+=).** Magnify the view on screen, without changing the document.
  Say: "zoom in"; "make it larger on screen"; "magnify the text".
- **Zoom Out (Ctrl+-).** Make the view on screen smaller, without changing the document.
  Say: "zoom out"; "make it smaller on screen"; "less magnified".

### QUILL Lite: only from its menu or key

These are never done from a sentence, because they send, delete, sign in, change settings or leave the app. Each is still on its menu and its key.

- About Scribe for Documents: Tools, Scribe for Documents.
- Add a User to a Mastodon List: Tools, Share, Add a User to a Mastodon List.
- Agent Activity: AI, Agent Activity.
- AI Hub: AI, AI Hub.
- Answer Waiting Request: AI, Answer Waiting Request.
- Back Up Family Settings: File, Back Up Family Settings.
- Check for Updates: Help, Check for Updates.
- Conversions on This Computer: Tools, Scribe for Documents.
- Conversions on This Computer (Window): Window.
- Convert a File with Scribe: Tools, Scribe for Documents.
- Convert from a Link with Scribe: Tools, Scribe for Documents.
- Convert This Document with Scribe: Tools, Scribe for Documents.
- Copy to the Next Tray Slot: Edit, Copy Tray.
- Dark Mode: View, Dark Mode.
- Document Provenance: File, Document Provenance.
- Documents in My Scribe Account: Tools, Scribe for Documents.
- Exit: File, Exit.
- Export with Scribe: File, Export.
- Find in Saved Conversations: AI, Find in Saved Conversations.
- Find Messages in Open Agent Tasks: AI, Find Messages in Open Agent Tasks.
- Language Servers: Navigate, Code, Language Servers.
- Mastodon Accounts: Tools, Share, Mastodon Accounts.
- Open a Web Address: File, Open a Web Address.
- Open My Scribe Account: Tools, Scribe for Documents.
- Originating Agent Status: AI, Originating Agent Status.
- Publish to Ghost: Tools, Share, Publish to Ghost.
- Publish to Micro.blog or Micropub: Tools, Share, Publish to Micro.blog or Micropub.
- Publish to WriteFreely: Tools, Share, Publish to WriteFreely.
- Repeat Last Scribe Message: Tools, Scribe for Documents.
- Restore Family Settings: File, Restore Family Settings.
- Return to Agent: AI, Return to Agent.
- Say or Type a Command: F11.
- Scribe Options: Tools, Scribe for Documents.
- Scribe Status: Tools, Scribe for Documents.
- Settings: Tools, Settings.
- Sign In to Scribe: Tools, Scribe for Documents.
- Sign Out of Ghost: Tools, Share, Sign Out of Ghost.
- Sign Out of Micro.blog or Micropub: Tools, Share, Sign Out of Micro.blog or Micropub.
- Sign Out of Scribe: Tools, Scribe for Documents.
- Sign Out of WriteFreely: Tools, Share, Sign Out of WriteFreely.
- Turn Status: AI, Turn Status.
- View Mastodon Profile: Tools, Share, View Mastodon Profile.
- What Shapes the AI: AI, What Shapes the AI.

## Quill Radio

36 commands can be asked for in a sentence here.

### Quill Radio: Edit

- **Undo (Ctrl+Z).** Undo the last thing you did.
  Say: "undo the last thing"; "put it back how it was"; "take that back".

### Quill Radio: Favourites

- **Favourite This Station (Ctrl+Shift+F).** Save the station on air to your favourites list, or take it off.
  Say: "add this station to my favourites"; "make this a favourite"; "take this off my favourites".
- **Play a Favourite (Alt+Shift+F).** Play one of your favourite stations, by number or by name.
  Say: "play favourite 3"; "play my first favourite"; "put on a favourite station".
- **Play a Random Favourite (Alt+Shift+R).** Play a random one of your favourite stations.
  Say: "play a random favourite"; "pick one of my favourites for me"; "shuffle my favourites".

### Quill Radio: Help

- **Say Progress (Ctrl+Shift+PageDown).** Say how far the background work has got: transcriptions and model downloads.
  Say: "how far has the transcription got"; "is the download finished"; "what is running in the background".

### Quill Radio: Playback

- **Fast Forward (Ctrl+Shift+Right).** Go forward in what is playing.
  Say: "skip ahead 30 seconds"; "go forward a bit"; "fast forward".
- **Faster (Ctrl+Shift+Up).** Play faster.
  Say: "play it faster"; "speed it up a bit"; "a lot faster".
- **Jump to Live (Ctrl+Shift+L).** Go back to the live broadcast.
  Say: "go back to live"; "jump to the live broadcast"; "catch up to live".
- **Normal Speed (Ctrl+Shift+0).** Play at normal speed again.
  Say: "back to normal speed"; "reset the speed"; "play at normal speed".
- **Play a Random Station (Alt+Shift+O).** Play a random station from the list in front of you, or from your favourites.
  Say: "play a random station"; "surprise me with a station"; "put on something random".
- **Play or Pause (Ctrl+P).** Start the radio, or pause it.
  Say: "play the radio"; "pause it"; "carry on playing".
- **Play the Last Station (Ctrl+L).** Play the station you listened to last.
  Say: "play the last station"; "go back to the station I had on"; "play what I was listening to".
- **Rewind (Ctrl+Shift+Left).** Go back in what is playing.
  Say: "skip back 30 seconds"; "go back a bit"; "rewind".
- **Set Speed (Ctrl+Alt+Shift+Up).** Type a speed, or a change to the speed.
  Say: "set the speed to 2.5"; "play at exactly 1.3"; "double the speed".
- **Slower (Ctrl+Shift+Down).** Play slower.
  Say: "play it slower"; "slow it down a bit"; "a lot slower".
- **Stop (Ctrl+.).** Stop the radio.
  Say: "stop the radio"; "turn the radio off"; "stop playing".
- **Where Is the Sound? (Alt+Shift+A).** Say what is playing or recording, and which sound card it is on.
  Say: "where is the sound going"; "which speakers is it playing on"; "why can't I hear the radio".

### Quill Radio: Recording

- **Record a Station (Ctrl+Alt+R).** Set up a recording of a station you pick from a list. It asks before it does it.
  Say: "record a station"; "record the jazz station"; "set up a recording".
- **Record or Stop Recording (Ctrl+R).** Record what is playing now, or stop recording it. It asks before it does it.
  Say: "record this"; "start recording"; "stop the recording".
- **Recordings (Ctrl+Shift+R).** Show your recordings.
  Say: "show my recordings"; "open the recordings"; "where are my recordings".
- **Stop Every Recording (Ctrl+Alt+X).** Stop every recording that is running. It asks before it does it.
  Say: "stop all the recordings"; "stop every recording"; "end all recordings".

### Quill Radio: Song

- **Identify Song (Ctrl+K).** Find out what song this is.
  Say: "what song is this"; "identify this song"; "who sings this".
- **Lyrics (Ctrl+Alt+B).** Show the words of the song playing.
  Say: "show me the lyrics"; "what are the words to this"; "lyrics please".
- **Say Song Titles (Ctrl+Alt+T).** Say each song's title when it starts, or stop.
  Say: "tell me each song title"; "stop announcing the songs"; "announce titles".
- **Song History (Ctrl+Shift+H).** List the songs that played earlier.
  Say: "what played earlier"; "show the song history"; "what was the last song".
- **What's Playing (Ctrl+T).** Say the song and station playing right now.
  Say: "what's playing"; "what station is this"; "tell me what is on".

### Quill Radio: Stations

- **Browse Stations (Ctrl+B).** Look through the stations to find one.
  Say: "browse the stations"; "find me a station"; "show me the stations".
- **Find Streams on a Website (Ctrl+Alt+S).** Find the radio streams on a web page.
  Say: "find the streams on a website"; "get a station from a web page"; "look for streams on a site".
- **On Now (Ctrl+Alt+H).** Show the programme schedule: the shows on the stations now and later.
  Say: "what's on right now"; "show what is on now"; "what programmes are on".

### Quill Radio: Timers

- **Sleep Timer (Ctrl+Shift+Z).** Stop the radio after a set time, such as in half an hour.
  Say: "sleep in 20 minutes"; "stop playing in an hour"; "set a sleep timer".
- **Wake Timer (Ctrl+Alt+Z).** Start the radio at a time you choose.
  Say: "wake me at 7"; "set a wake timer"; "start the radio in the morning".

### Quill Radio: Tools

- **Progress (Ctrl+Shift+PageUp).** Open the Progress window: transcriptions and model downloads in the background.
  Say: "show the transcription queue"; "what recordings are being transcribed"; "open the progress window".

### Quill Radio: Volume

- **Mute (Ctrl+M).** Mute the radio, or unmute it.
  Say: "mute the radio"; "unmute it"; "silence it for a moment".
- **Volume Boost (Ctrl+Shift+B).** Make a quiet station louder than full volume allows, or stop boosting.
  Say: "boost this quiet station"; "turn the boost on"; "stop boosting the volume".
- **Volume Down (Ctrl+Down).** Make the radio quieter.
  Say: "turn it down a bit"; "much quieter"; "it's too loud".
- **Volume Up (Ctrl+Up).** Make the radio louder.
  Say: "turn it up a bit"; "much louder"; "I can't hear it".

### Quill Radio: only from its menu or key

These are never done from a sentence, because they send, delete, sign in, change settings or leave the app. Each is still on its menu and its key.

- Add an Audiobook Collection: the Community menu.
- Arrange Stations: the Browse menu in Browse Stations.
- Audiobookshelf Servers: the Station menu.
- ChatGPT Account: the AI menu, Accounts and Usage.
- Connect YouTube Account: the Station menu.
- Disconnect YouTube Account: the Station menu.
- Download Preferences: the Stations menu.
- Export for Victor Reader Stream: the Station menu.
- Export Setup: the File menu.
- Find This Station on Other Receivers: the Station menu, Receiver Dial.
- Forget Station Volumes: the Volume menu.
- Import Setup: the File menu.
- Key Card: the Help menu, Alt+Shift+/.
- Manage Quillins: the Quillins menu.
- Mark Live Moment: the Station menu.
- Next Receiver Band: the Station menu, Receiver Dial.
- Next Receiver Mode: the Station menu, Receiver Dial.
- Next Receiver Preset: the Station menu, Receiver Dial.
- Pinned Listening: the Station menu.
- Post What's Playing to Mastodon: the Playback menu.
- Previous Receiver Band: the Station menu, Receiver Dial.
- Previous Receiver Mode: the Station menu, Receiver Dial.
- Previous Receiver Preset: the Station menu, Receiver Dial.
- Process with Auphonic in Quill Converter: the Recordings window.
- Radio Receivers: the Station menu.
- Refresh the Audiobook List: the Stations menu.
- Reset the Favorites View: the View menu.
- Save the Favorites View: the View menu.
- Say or Type a Command: the Help menu, Alt+F11.
- Scan the Current Receiver Band: the Station menu, Receiver Dial.
- Scan the Receiver's Presets: the Station menu, Receiver Dial.
- Set a Favorite Station's Display Name: the View menu.
- Show or Hide Hidden Favorite Stations: the View menu.
- Stop Scanning or Searching Receivers: the Station menu, Receiver Dial.
- Suggest a Station: the AI menu.
- Switch the Receiver AM Step Between 9 and 10 kHz: the Station menu, Receiver Dial.
- Switch to a Saved Favorites View: the View menu.
- Tune Receiver Down: the Station menu, Receiver Dial.
- Tune Receiver Down by a Big Step: the Station menu, Receiver Dial.
- Tune Receiver to a Frequency: the Station menu, Receiver Dial.
- Tune Receiver to the Highest Frequency: the Station menu, Receiver Dial.
- Tune Receiver to the Lowest Frequency: the Station menu, Receiver Dial.
- Tune Receiver Up: the Station menu, Receiver Dial.
- Tune Receiver Up by a Big Step: the Station menu, Receiver Dial.
- Update the Station Catalogue: the Stations menu.

## The GitHub Workbench (Quill GitHub)

21 commands can be asked for in a sentence here.

### The GitHub Workbench (Quill GitHub): Account

- **Change History (Ctrl+Shift+H).** See every change I made from the Workbench.
  Say: "show change history"; "what did i change"; "list my changes".
- **GitHub API Rate Limit (Ctrl+Shift+L).** Hear how many GitHub requests I have left.
  Say: "how much rate limit is left"; "say the rate limit"; "am i near the api limit".
- **GitHub Permissions (Ctrl+Shift+P).** See what my GitHub sign-in may do.
  Say: "what permissions do i have"; "show my token scopes"; "github permissions".

### The GitHub Workbench (Quill GitHub): File

- **New Here (Ctrl+N).** Make something new where I am, such as an issue in Issues; nothing is sent until I press OK.
  Say: "new issue"; "file a bug"; "make something new here".

### The GitHub Workbench (Quill GitHub): Go

- **Actions Runs (Ctrl+Shift+4).** List this repository's workflow runs.
  Say: "show the workflow runs"; "list the actions runs"; "go to runs".
- **Current Repository (Ctrl+2).** Go to the repository I am working in.
  Say: "go to the repository"; "back to this repository"; "show the repository".
- **Inbox (Ctrl+1).** See everything waiting on me across GitHub.
  Say: "show my inbox"; "what needs my attention"; "what is waiting for me".
- **Issues (Ctrl+Shift+1).** List this repository's issues.
  Say: "show the issues"; "list the open issues"; "go to issues".
- **Projects (Ctrl+6).** List my project boards.
  Say: "show my projects"; "go to projects"; "list my project boards".
- **Pull Requests (Ctrl+Shift+2).** List this repository's pull requests.
  Say: "show the pull requests"; "list pull requests"; "go to pull requests".
- **Search (Ctrl+3).** Search all of GitHub.
  Say: "search github"; "go to search"; "look for something on github".

### The GitHub Workbench (Quill GitHub): Help

- **Tutorials (Ctrl+F2).** Learn GitHub with a short lesson.
  Say: "open the tutorials"; "show me the lessons"; "teach me github".

### The GitHub Workbench (Quill GitHub): Item

- **What Failed (Ctrl+Shift+W).** Read why the selected run failed.
  Say: "what failed"; "why did the run fail"; "show me the failure".

### The GitHub Workbench (Quill GitHub): Tools

- **Dry Run (Ctrl+Alt+D).** Practise a change without sending it to GitHub.
  Say: "turn dry run on or off"; "practice without sending"; "toggle dry run".
- **GitHub API Console (Ctrl+Shift+J).** Ask GitHub anything it has an API for.
  Say: "open the api console"; "make an api request"; "github api console".
- **List Speech Templates (Ctrl+Alt+Shift+V).** Choose which fields a list row says, and in what order.
  Say: "edit list speech templates"; "change how rows are read"; "set what a row says".
- **Plain-Language Batch (Ctrl+Shift+S).** Change many issues or pull requests by saying it in words, checked before it is sent.
  Say: "plain language batch"; "change many issues in words"; "do a batch change by sentence".

### The GitHub Workbench (Quill GitHub): View

- **Refresh (F5).** Get the latest from GitHub for this list.
  Say: "refresh"; "reload this list"; "get the latest".
- **Say Counts (Alt+4).** Hear how many rows this list has.
  Say: "how many are there"; "say the counts"; "count the rows".
- **Where Am I (Alt+1).** Hear where I am in the Workbench.
  Say: "where am i"; "say where i am"; "what place is this".

### The GitHub Workbench (Quill GitHub): Window

- **Switch to Editor (Ctrl+Shift+E).** Go back to my document.
  Say: "back to the editor"; "switch to my document"; "go to the editor".

## The WordPress Workbench (QuillPress)

14 commands can be asked for in a sentence here.

### The WordPress Workbench (QuillPress): Edit

- **Change History (Ctrl+Shift+H).** See every change I made from the Workbench.
  Say: "show change history"; "what did i change"; "list my changes".

### The WordPress Workbench (QuillPress): Go

- **Comments (Ctrl+Shift+4).** List this site's comments.
  Say: "show the comments"; "list comments"; "go to comments".
- **Current Site (Ctrl+2).** Go to the site I am working on.
  Say: "go to the site"; "back to this site"; "show the site".
- **Media (Ctrl+Shift+3).** List this site's pictures and files.
  Say: "show the media"; "list the pictures"; "go to media".
- **Needs My Attention (Ctrl+1).** See what waits on every connected site.
  Say: "what needs my attention"; "show what is waiting"; "go to needs my attention".
- **Pages (Ctrl+Shift+2).** List this site's pages.
  Say: "show the pages"; "list pages"; "go to pages".
- **Posts (Ctrl+Shift+1).** List this site's posts.
  Say: "show the posts"; "list posts"; "go to posts".
- **Site Health (Ctrl+Shift+9).** See what is wrong with this site.
  Say: "show site health"; "is the site healthy"; "go to site health".

### The WordPress Workbench (QuillPress): Tools

- **List Speech Templates (Ctrl+Alt+Shift+V).** Choose which fields a list row says, and in what order.
  Say: "edit list speech templates"; "change how rows are read"; "set what a row says".
- **Plain-Language Batch (Ctrl+Alt+B).** Change many posts or comments by saying it in words, checked before it is sent.
  Say: "plain language batch"; "change many posts in words"; "do a batch change by sentence".
- **REST Console (Ctrl+Shift+T).** Ask the site anything its REST API answers.
  Say: "open the rest console"; "make a rest request"; "wordpress rest console".

### The WordPress Workbench (QuillPress): View

- **Refresh (F5).** Get the latest from the site for this list.
  Say: "refresh"; "reload this list"; "get the latest".
- **Where Am I (Alt+1).** Hear where I am in the Workbench.
  Say: "where am i"; "say where i am"; "what place is this".

### The WordPress Workbench (QuillPress): Window

- **Switch to Editor (Ctrl+Shift+E).** Go back to my document.
  Say: "back to the editor"; "switch to my document"; "go to the editor".
