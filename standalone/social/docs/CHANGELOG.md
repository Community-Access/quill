# QUILL Social changelog

## 0.3.0

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.
  Your accounts, feeds, drafts and saved posts are not in it either.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Alt+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Social never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Social is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Social. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Social cannot reach it, Notifications says so once, and QUILL Social still never starts a second voice over your screen reader.

- **F1 answers for every control** (2026-12-23). All 143 controls have F1
  help of their own, including the speech options, the composer's poll and
  thread check boxes, the feed and smart-folder options, each notification
  rule, plugin Safe mode and Filter enabled. F1 reads the help for the control
  you are on first, then what the window is for.
- **Menus give their window IDs back** (2026-12-24). A rebuilt menu bar now
  releases the old one. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".
- **Command Center is on Ctrl+Shift+P** (2026-12-14), the key that opens the
  Command Palette in every QUILL app; it was Ctrl+Shift+C. Feeds > Feed
  settings..., which had Ctrl+Shift+P, is now Ctrl+Shift+C, C for configure.
- **The timeline and lists say their names** (2026-12-14). The timeline, the
  Command Center's commands, the lists in Manage, and the read-only
  boxes in Help, the text reports and Add Feed's status now give their names
  to your screen reader, where you used to hear only "list" or "edit".
- **The demo timeline says it is a demo** (FUX-09, 2026-11-24). While the
  local demo account is your only account, the title ends with "(demo)" and
  launch says "QUILL Social ready. Demo timeline only. Add Account (Ctrl+Shift+A) connects Mastodon or Bluesky.", on the status bar too. It
  was explained only in F1 help.
- **Next and previous unread** (2026-11-23). Item > Next unread (Alt+.) and
  Item > Previous unread (Alt+,) move to the next or previous unread post
  in the view; past the last one you hear "No more unread."
- **Exports say where the file went** (2026-11-23). Feeds > Export OPML...
  ends with how many feeds went to which file in which folder ("Exported 12
  feeds to quill-social-feeds.opml in Downloads."). Item > Send to QUILL says
  "Saved the thread for QUILL in exports." instead of reading the whole path
  aloud, and says so when the file could not be written, where it used to say
  nothing.
- **Scribe for Documents** (2026-11-21). Item > Convert Linked Document with
  Scribe for Documents... (Alt+Shift+F6) converts a document a post links;
  Tools holds Conversions on This Computer and the other Scribe rows, on Alt+Shift+F7 to
  F11.
- **Help > What's New** (Ctrl+Alt+F1) opens this changelog. The family's
  usual key for it, Ctrl+Shift+F1, is the Keyboard Reference here.
- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Social does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
