# Quill GitHub 1.0

Quill GitHub is for working with GitHub from the keyboard and a screen reader. This
is its first release. It is free, and you need only a GitHub account.

## The GitHub Workbench

Choose **File > Open GitHub Workbench** (Ctrl+Shift+G). One window holds everything:
a tree of places on the left, a list of what is in each place, and the details of the
row you are on. F6 moves between them.

You can read public repositories without an account. To sign in, choose **File >
Manage GitHub Accounts** and approve Quill GitHub on GitHub's own page. You can keep
several accounts.

- **Inbox and your work.** Notifications, and the issues and pull requests waiting
  for you.
- **Issues.** Browse as a list or a tree, filter, group and sort, check for
  duplicates before you post, and triage several at once.
- **Pull requests.** Read changes line by line, comment, keep a reviewer checklist,
  preview and apply a suggested change, and merge.
- **Builds.** Find out what failed (Ctrl+Shift+W), run jobs again, start a workflow
  from a ready-made one, and edit Dependabot rules.
- **Releases.** Read release evidence, and check where a downloaded file came from.
  This check needs GitHub CLI.
- **Repositories and people.** Files, branches, discussions, gists, projects,
  security alerts, settings and who has access.

## Changing things safely

Small changes, such as a label, are saved at once, and Ctrl+Z takes them back where
GitHub allows it. Changes to access and settings show a preview first. Anything hard
to reverse, such as a merge, has you type its name or number. **Dry Run**
(Ctrl+Alt+D) lets you practice without sending changes.

## Finding commands

- **Shift+F1** lists everything you can do with the selected row, and says why
  something is unavailable.
- **Navigation Tools** (Ctrl+Alt+Shift+N) finds an action by name, returns to recent
  places and restores saved views.
- **Say or Type a Command** (F11) takes a command in plain words.
- **Help > Quill GitHub Guide** (Ctrl+F1) opens the full manual in your browser.

## AI, if you want it

**AI > Ask About This Document** (Ctrl+Alt+Z) asks about the file you have open. It
sends nothing until you ask. **Choose Your AI** (Ctrl+4) picks where the AI comes
from, and can send a Windows notification when an AI task needs you or finishes.
Notifications are off at first.

## Good to know

- The main window shows one file at a time, as plain text. Save As saves a copy on
  your computer. It does not send anything to GitHub.
- Quill GitHub does not include Git. For a repository on your own computer, use
  QUILL's Local Git.

## Help

Press F1 anywhere. To reach a person, write to **support@community-access.org**.
