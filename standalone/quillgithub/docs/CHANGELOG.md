# Quill GitHub changelog

## Unreleased

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- **Writing to support copies first.** In Help and Learning, Write to support and Report a Help Problem put the address, the subject and the message on the clipboard before they ask your mail program, and say both in one sentence. If no mail program opens, paste them into any email.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and Quill GitHub never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family. About is now a window you can read line by line, with the Licences and Notices button, like the rest of the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while Quill GitHub is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart Quill GitHub. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and Quill GitHub cannot reach it, Notifications says so once, and Quill GitHub still never starts a second voice over your screen reader.

- F1 answers for every control in the GitHub Workbench, including the Compare
  Branches page tabs and the two branch-protection check boxes. F1 reads the
  help for the control you are on first, then what the window is for.
- Rebuilt menus give their window IDs back. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

- Browse issue plans with Right and Left in View > Show > As Tree.
  Switch back to As List for columns and edits.

- Choose a workflow starter, add a pinned action or edit Dependabot rules.
- Verify a downloaded file with GitHub CLI and review the steps to lock a release.

- Use Navigation Tools to find an action, revisit a list, restore a named view, inspect a local checkout or copy a reviewed GitHub link.

- Check titles for duplicates, reuse local replies and review changes with
  a checklist, a patch preview and line references.

## 1.0.0

- Workbench Options, in the GitHub Workbench's Tools menu, opens on Ctrl+Comma,
  the key that opens the settings in every QUILL app; it was Ctrl+Shift+O
  (2026-12-14). The Command Palette is Ctrl+Shift+P.
- Added the standalone Quill GitHub app shell.
- Reached the shared GitHub Workbench.
- Added account management, local file editing and command palette support.
