# QuillPress changelog

## Unreleased

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- **Writing to support copies first.** In Help and Learning, Write to support puts the address on the clipboard before it asks your mail program, and says both in one sentence. If no mail program opens, paste it into any email.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QuillPress never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family. About is now a window you can read line by line, with the Licences and Notices button, like the rest of the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QuillPress is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QuillPress. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QuillPress cannot reach it, Notifications says so once, and QuillPress still never starts a second voice over your screen reader.

- F1 in every window QuillPress opens says what the window is for, then what
  the control you are on does. That covers Open from a site, Check Before
  Publishing, Open Document as Page and the shared WordPress and Forms
  windows, which now say the same thing in QuillPress and in QUILL. In Fill It
  In Yourself, F1 on a field says whether it is required and what to enter,
  then the form author's own help.
- In Connect a Site, the Problem field is now Alt+R, so Alt+P reaches the
  application password alone.
- Rebuilt menus give their window IDs back. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

- Open a Word or Rich Text document as a page draft, review its pictures
  and undo the import before editing with Ctrl+Z.
- Search pages and posts from Ctrl+O, filter by status, and move items to
  Trash or restore drafts after confirmation.
- Keep confirmed sends out of the queue if a later send is interrupted.

- Review issues before publishing and confirm the document and site.
  Copy or open the result from the WordPress menu.
- Schedule in plain words and undo a recent publication from Edit.
- Check uncertain saves and pending pictures before retrying.
- Start with browser approval, verify replacement passwords, review waiting
  drafts and open Site-wide Find and Replace or Undo Site Fix by keyboard.

## 1.0.0

- Fixed WordPress image uploads so a completed Paste Image or Picture Maker
  upload updates only the document that started it. Switching documents while
  the upload completes never inserts the picture or changes featured-image
  metadata in another document.
- Fixed Bulk Change Role Undo to restore every original role, including
  multi-role and empty role sets, while preserving entries changed since the
  original action.
- Every letter in the File and Forms menus now chooses one row (2026-12-14).
  Where two rows shared a letter, pressing it only moved between them. File:
  New Page is G, Save Local As is A and Save Draft to Site is D. Forms: New
  Form is N and Check This Form is C. Their shortcut keys are unchanged.
- Workbench Options, in the WordPress Workbench's Tools menu, opens on
  Ctrl+Comma, the key that opens the settings in every QUILL app; it was
  Ctrl+Shift+O (2026-12-14). The Command Palette is Ctrl+Shift+P.
- Added the standalone QuillPress app shell.
- Reached shared WordPress publishing and Workbench code.
- Added form commands, local editing and command palette support.
