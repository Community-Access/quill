# What's new in QUILL Transcribe 1.0

You are writing an email. You press Alt+Shift+Backslash, say what you mean, and pause. The words appear in the message, and a moment later you are speaking the next sentence. That is QUILL Transcribe: dictation into the program you are already using, and a careful listener for your recordings. If you used Dictate Anywhere in Quill Inkwell, Transcribe copies your model, microphone and key the first time it starts.

## Dictate into any field

Each phrase is typed when you pause. If you move to another field, dictation pauses and holds your words until you choose **Resume** (Ctrl+R) or **Discard Held Words** (Ctrl+Shift+D). Transcribe never types into a password field or a program running as administrator.

To change the key, open **File > Start and Stop Key** (Ctrl+Alt+Shift+D). **Dictation Settings** (Ctrl+,) can also let you hold the key to talk, or wait for a wake phrase. Spoken commands start with the word QUILL: "QUILL scratch that" takes back your last phrase, while a plain "scratch that" is typed as words. **Review Dictation** (Shift+F4) and **Recent Phrases** (Shift+F11) help when something went wrong.

## Choose where the listening happens

The built-in Moonshine and Whisper models run on your computer, and **Model Library** (Ctrl+L) offers more. If the model you chose cannot run, Transcribe tells you and waits, rather than quietly switching. **Use the Built-in Model This Time** (Ctrl+B) is there when you want it.

## Transcribe a recording

Choose **Transcribe a Recording** (Shift+F5) and pick an audio or video file. **Try the First Minute** (Alt+I) gives you a quick sample using a local model, so you can judge the result before you wait for an hour-long recording. **Output and Sections** (Alt+U) sets the format, Word to begin with, plus speaker labels and timestamps.

Check **Find speakers** (Alt+F) and Transcribe works out who is talking before it writes the words, so a new speaker starts at the right word, even mid-sentence. It needs an optional speaker model of about 121 MB from Speech Models. If you know how many people are talking, tell it in **How many speakers** (Alt+H).

A local model is always the default. You can add Google Gemini, OpenAI or Microsoft Azure with your own key through **Add a Cloud Service** (Alt+V). Those services receive your audio, so Transcribe shows the cost and privacy details and asks before each recording is sent. Safe Mode blocks cloud transcription.

## Read by speaker or section

**Progress** (Ctrl+Shift+PageUp) shows every job in the background. Select a finished one and choose **Read Transcript** (Alt+A). In the reader, S jumps to the next change of speaker, Alt+S follows one person, H moves by section, and W tells you where you are. F2 renames a speaker everywhere, Ctrl+Shift+F lists who talked and for how long, and **Navigate** (Alt+N) lists every key.

**Speakers, Sections and Summary** (Ctrl+F3) asks an AI to suggest speaker names, headings and a summary. It needs an AI that runs tasks, such as your ChatGPT plan, GitHub Copilot or Codex; pick one in **Choose Your AI** (Ctrl+Shift+F8). It reads the words, never the audio, and you see everything before you choose Apply.

## Use the key you want

If your dictation key already belongs to another QUILL app, Transcribe tells you which app and command, and you can choose **Use This Shortcut Anyway**.

## Move to a new computer

File > **Back Up Family Settings** (Ctrl+Shift+F10) saves the settings of every QUILL app in one file. On the new computer, File > **Restore Family Settings** (Ctrl+Shift+F12) reads it back. Passwords are never in it, so you sign in again.

For more, open **Help > User Guide** (Ctrl+F1), or read the [QUILL Transcribe release notes](https://www.quillforall.org/docs/transcribe-release-notes.html) and the [QUILL Transcribe user guide](https://www.quillforall.org/docs/transcribe-userguide.html).
