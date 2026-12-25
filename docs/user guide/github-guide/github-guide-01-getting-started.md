# Chapter 1: Getting started

## What this chapter covers

You are here because you want to do GitHub work from the keyboard, without
fighting the website: read issues, review pull requests, find out why a build
failed, and answer what needs you. Quill GitHub does all of that in one
window, the GitHub Workbench. Quill GitHub is an app of its own in the
QuillVille family. QUILL, the editor, has no GitHub features.

In this chapter you open the Workbench, answer the one question Quill GitHub
asks before it connects, sign in, and add a second account if you have
one. You also choose how much the Workbench may change for each account, and
learn what Safe Mode does.

By the end you will be signed in, with the Workbench open on your Inbox, and
you will know how to get back to it from Quill GitHub's main window.

## What the GitHub Workbench is

The GitHub Workbench is one window for everything GitHub: what needs you,
your repositories, searches, people, gists and projects. It works like
Windows Explorer or Outlook:

- **The tree**, on the left, says where you are: Inbox, a repository's Issues,
  its Actions runs, Search, People.
- **The list** shows what is in the place you chose: one row per issue, pull
  request, run or person.
- **The details** say more about the row you are on.

You do not need Git, the GitHub website or any other program. Quill GitHub talks to
GitHub directly. A few jobs open a window of their own in front of the
Workbench, such as a pull request review, the log of a failed job, or a
discussion thread. They block only the Workbench, never Quill GitHub's main
window.

## Three promises

- **Reading never changes anything.** Moving through a list, opening a
  place, reading a pull request or a log sends nothing to GitHub and marks
  nothing read. Where opening something does mark it read, the chapter says
  so.
- **The bigger the change, the more Quill GitHub asks.** Small organizing changes,
  such as adding a label, are saved at once, and `Ctrl+Z` takes them back.
  Changes other people will see are saved at once too. Changes to access and
  settings show a preview in words first. Anything destructive or hard to
  reverse, such as a merge or deleting a branch, shows a preview and then has
  you type its name or number.
- **Quill GitHub says what GitHub did, not what it hoped.** The sentence you hear
  after a change is built from GitHub's reply. If GitHub accepted a request
  but has not finished it, Quill GitHub says that instead of claiming it is done.

## Opening the Workbench

Start Quill GitHub. Its main window has a menu bar and one text field,
**Document**. A file you open from the Workbench is shown there.

- **File > Open GitHub Workbench...** (`Ctrl+Shift+G`) opens the Workbench.
- **File > Open by URL...** (`Ctrl+Alt+O`) asks for a GitHub link and opens
  the Workbench with that repository in the tree.
- **File > Manage GitHub Accounts...** is where you sign in.

If the Workbench is already open, these bring it forward instead of opening a
second one. **View > Command Palette...** (`Ctrl+Shift+P`) lists the same
commands by name.

Local Git, the commands for a repository on your own computer, is not part of
Quill GitHub. It is in QUILL, under **Tools > Local Git**, in the Developer
profile.

### Where you land

Until you have signed in, the Workbench opens on **Start Here**, which says
what the window is and the five keys to learn first. Once you are signed in,
it opens on **Inbox**: everything waiting on you. You can choose Start Here,
or wherever you were last time, in **Tools > Workbench Options...**
(`Ctrl+Shift+O`), on the General page.

If you came in through Open by URL, that repository becomes the Workbench's
current repository, and `Ctrl+2` goes straight to it. The window remembers, for each account, its
size, the branches of the tree you had open, and the repositories you
visited.

## The first time: permission to connect

The first time you use any GitHub command, a window titled **GitHub Access**
asks whether Quill GitHub may connect to GitHub. Nothing is downloaded until you
choose it. Press **Continue** to go on, or **Cancel** to stop. You are asked
once, and Quill GitHub remembers your answer.

## Signing in

You do not need an account to read public repositories. Without one, the
Workbench is a guest: you can read the issues, pull requests, files, runs and
logs of any public repository, and anything that would change GitHub says it
needs a signed-in account. GitHub also allows a guest far fewer requests an
hour, so a busy session runs out sooner.

Signing in adds private repositories, your Inbox and notifications, your own
work, and every command that changes GitHub. The easy way is **Sign In with
GitHub**: Quill GitHub gets a short code from GitHub, you enter it on GitHub's own
page, and you approve Quill GitHub there. Quill GitHub never sees your GitHub password.

### Signing in with GitHub

1. In Quill GitHub's main window, choose **File > Manage GitHub
   Accounts...**.
2. Choose **Sign In with GitHub...**, the first button. Until you have an
   account it is also the default button, so Enter does it.
3. A small window titled **Sign In with GitHub** opens. A moment later Quill GitHub
   has a code from GitHub, something like WDJB-MJHT. It puts the code on the
   clipboard, opens github.com/login/device in your browser, and moves you to
   the **Code** field, which spells the code out a character at a time. You
   hear "The code is on the clipboard. GitHub's page is opening in your
   browser."
4. In the browser, sign in to GitHub if it asks, paste the code and choose
   **Continue**.
5. GitHub shows what is being asked for, under the name QUILL. Choose
   **Authorize**.
6. Come back to Quill GitHub. The window closes by itself, Quill GitHub checks
   with GitHub whose account it is, and you hear "Added and switched to GitHub account"
   and your username.

If you closed the browser tab, or it opened behind something, press **Open
the Page Again**; it is the default button, so Enter works. If the browser
does not open at all, the **What to do** field gives you the address to type.
**Cancel** stops the sign-in and saves nothing.

A code lasts about fifteen minutes. If it runs out, or you choose Cancel on
GitHub's page, the **What to do** field says so in one sentence and nothing is
saved. Choose **Sign In with GitHub...** again for a fresh code.

To add a second account this way, sign in to that account in your browser
first. GitHub approves whichever account the browser is signed in to.

### What Quill GitHub asks GitHub to allow

One sign-in covers every command in the Workbench. Quill GitHub asks for these, and
**Account > GitHub Permissions...** (`Ctrl+Shift+P`) in the Workbench lists
the same, with what each one unlocks and whether you have it:

- `repo`: private repositories, and everything that writes: issues, comments,
  reviews, merges, releases, discussions, workflow runs and saving files. It
  covers your notifications too.
- `workflow`: saving changes to files under .github/workflows.
- `gist`: your gists.
- `read:org`: the organizations you belong to.
- `project`: Projects.
- `security_events`: code scanning and Dependabot alerts.
- `user`: your status, following people, and your billing figures.
- `read:packages` and `delete:packages`: your packages, and deleting one,
  which asks first.
- `admin:public_key`, `admin:gpg_key` and `admin:ssh_signing_key`: your SSH,
  GPG and signing keys.
- `admin:org_hook`: an organization's webhooks, for its owners.
- `delete_repo`: deleting a repository. It still makes you type the full name
  before it deletes anything.

If your organization uses single sign-on, GitHub may ask you to sign in
through the organization while you approve Quill GitHub. If your organization
restricts which apps can see its repositories, see Chapter 10.

Manage GitHub Accounts also has **Add Token (Advanced)...**. You do not need
it to sign in. It is for a few special cases, such as an organization that
blocks sign-in apps, or a GitHub Enterprise Server, and Chapter 10 explains it
under "Advanced: using a token".

### Where your sign-in is kept

When you sign in, GitHub gives Quill GitHub a long code that stands for your
approval. Quill GitHub keeps it in your operating system's secure store: Windows
Credential Manager, or the Keychain on a Mac. A portable copy keeps it in its
own encrypted file. It is never written into a settings file or a log, and it
is sent to GitHub's own servers and nowhere else. When GitHub hands a download
to another address, such as a log or an artifact, Quill GitHub fetches that without
it.

The Workbench's sign-in is separate from My GitHub Copilot's, even though
both go through GitHub's page under the same name. Signing out of one leaves
the other alone.

## More than one account

If you have a personal account and a work account, keep both. **Manage GitHub
Accounts...** shows the active account at the top, such as "Active account:
your-name on github.com", and a list of every account you have added. From
there:

- **Use Selected Account** makes the chosen account the active one. You hear
  "Switched to GitHub account" and its name.
- **Remove Selected Account** deletes that account's sign-in from this
  computer. It does not cancel the approval on GitHub. To do that, open your
  GitHub settings, then **Applications**, then **Authorized OAuth Apps**, and
  revoke QUILL there. GitHub lists Quill GitHub under the name QUILL.
- **Sign In with GitHub...** adds another account. **Add Token
  (Advanced)...** is the advanced road, in Chapter 10.
- **Use GitHub CLI Sign-In...** adds the account GitHub's command-line tool,
  `gh`, is already signed in to, without signing in again. Quill GitHub asks which
  server (github.com unless you change it), asks `gh` for its sign-in, checks
  with GitHub whose it is, and asks "Add your-name on github.com to QUILL with
  that sign-in?" before it keeps anything. Quill GitHub then keeps its own copy:
  signing out of `gh` later does not sign Quill GitHub out, and removing the account
  in Quill GitHub does not touch `gh`. If `gh` is not installed or not signed in to
  that server, Quill GitHub says so and nothing changes.
- **Done** closes the window. Escape does too.

Each account keeps its own place. The Workbench remembers where you were, your
pinned repositories, your saved searches, your repository sets and your local
drafts separately for each account, so switching never mixes them up.

Two of your accounts can also work together. **Account > Roles and Access >
Compare Accounts...** shows what each can do on a repository, side by side,
and **Act As Another Account...** sends one action as another of your
accounts, such as approving your own pull request with your second account.
Chapter 13 covers both.

### A GitHub Enterprise Server

An account can be on your company's own GitHub Enterprise Server as well as on
github.com. Add it with **Add Token (Advanced)...**: make a token on that
server, paste it, and type the server's name, such as github.example.com, in
**GitHub server**. Or, if `gh` is signed in to that server, use **Use GitHub
CLI Sign-In...** and type the server's name. Sign In with GitHub is for
github.com only. The account shows as "your-name (github.example.com)", and
the same name on github.com is a separate account.

Quill GitHub sends that account's token to its own server and nowhere else, and
never sends a github.com token to the server. An older Enterprise Server lacks
some things github.com has. When it does, Quill GitHub says "This server's GitHub
does not have" that thing, and names the server and its version.

## How much the Workbench may change

Each account has a **Workbench level**, which limits what the Workbench may
change with it, whatever GitHub itself would allow. Set it in the Workbench
with **Account > Roles and Access > Workbench Level for This Account...**.

- **Read Only:** nothing is sent. Every command that would change GitHub says
  why it cannot.
- **Organize:** organizing changes, such as labels, assignees and comments,
  and changes other people will see. Nothing about access, settings or
  deleting.
- **Full:** everything GitHub lets the account do. This is where every
  account starts.

Read Only is a good choice for an account you only want to read with, such
as an administrator account you keep for emergencies. The level is checked
once, on every change, before anything is sent. Chapter 13 says more, and
**Least Privilege Advice...** on the same submenu suggests the smallest level
and permissions that cover what you actually do.

## The GitHub CLI and your account

`gh` is GitHub's command-line tool. It signs in on its own, separately from
Quill GitHub. If it is already signed in, **Use GitHub CLI Sign-In...** in
Manage GitHub Accounts adds that account without signing in again. Chapter 9
covers this.

## Safe Mode

When Quill GitHub starts in Safe Mode, the Workbench stays closed.
Opening it says "GitHub item browsing is disabled in Safe Mode. Restart QUILL
normally to browse a repository." Every account counts as Read Only. Start Quill GitHub normally to use them
again.

## A two-minute tour

This tour reads a public repository, so you can do it before you sign in.

1. Open the Workbench: **File > Open GitHub Workbench...**
   (`Ctrl+Shift+G`).
2. If this is the first time, press **Continue** in the GitHub Access window.
   You land on Start Here, with its details in the details pane.
3. Press `Ctrl+L`, type a repository you know, such as
   `community-access/quill`, and press Enter. It gets a place of its own in
   the tree, and you are on it.
4. Press `Ctrl+Shift+1` for its Issues. The list loads. Press `F6` to move to
   the list, then arrow down. Each row is an issue: its number, title and
   state.
5. Press `F6` again to reach the details. Read them like any text field, then
   press `Shift+F6` to go back to the list.
6. Press `Shift+F1`. You hear everything you can do with the selected issue,
   with each key, and why anything greyed is greyed. Press Escape.
7. Press `Alt+1`. Quill GitHub says where you are and the filter in effect, without
   moving you.
8. Press `Alt+F4` to close the Workbench. Quill GitHub's main window is
   where you left it.

Next time you open it, it comes back to the places you visited.

## Learn it with a guided lesson

**Help > Tutorials** (`Ctrl+F2`) in the Workbench has the GitHub lessons.
"Make a repository to practise on" makes `quill-practice`, a
private repository of your own with issues, a pull request and a failing run
to learn on, and walks you round it. Each step says what to press and what
you should hear. Chapter 12 says more about the practice repository.

---

- Next: [Chapter 2: A tour of the GitHub Workbench](github-guide-02-getting-around.html)
- [Contents](github-guide.html)
