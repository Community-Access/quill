# Chapter 9: Codespaces and the GitHub CLI

## What this chapter covers

A codespace is a computer GitHub runs for you in the cloud, already set up
with a repository and its tools. You might want one to try a pull request
without setting anything up on your own computer, or to work on a machine
bigger than yours.

In this chapter you list, make, start, stop and delete codespaces in the
GitHub Workbench, and meet the GitHub CLI, GitHub's command-line tool, whose
sign-in Quill GitHub can use.

By the end you will know where your codespaces are, what each command does
before you run it, and how to keep one from running, and charging, when you
are not using it.

Codespaces can cost money. GitHub gives each account some free hours a month
and charges for more, for as long as a codespace runs. Everything here needs a
signed-in account.

## Your codespaces in the Workbench

Two places in the tree list codespaces:

- **Repositories > My Codespaces** lists every codespace of yours, in any
  repository.
- A repository's **Code > Codespaces** lists your codespaces for that one
  repository.

Each row is one sentence: the codespace's name, its repository and branch,
its state as GitHub words it (such as Available or Shutdown), its machine, and
when it was last used. Its context menu has:

- **Show Details**: the same, with its address on GitHub.
- **Start** and **Stop**. Start asks first, and says who GitHub bills: you,
  or the organization that pays for the repository's codespaces. No is the
  default, so Enter starts nothing. You hear "Starting" and its name, or
  "Stopping" and its name, and that its files are kept. A stopped codespace
  does not charge for computing time.
- **Change Machine...** lists the machines GitHub offers for it and uses the
  one you choose from its next start. When there is no other, Quill GitHub says so.
- **Export to a Branch** puts the codespace's changes on a branch of their
  own, and says when that is done.
- **Publish to a New Repository...**, for a codespace made from a template:
  give the new repository a name, or leave it empty for GitHub's, and choose
  private or public.
- **Delete...**, under More, asks first: changes you have not pushed or
  exported are lost.
- **Open on GitHub** and **Copy Link**.

## Making a codespace

There are three ways:

- **In a repository's Code > Codespaces**, press `Ctrl+N`. Quill GitHub asks which
  branch, starting with `main`, then reads what a codespace for that
  repository can use and asks which machine, and which dev container when
  the repository has more than one. Then it asks whether to make it, and
  says who GitHub bills. You hear "Making the codespace" and its name, and
  that it takes a minute or two to start.
- **On an open pull request**, **Open in a Codespace** asks the same
  question, then makes one on the pull request's branch. Use it to try a
  change for real before you review it.
- **Open in Codespaces...**, on the context menu of a repository, branch or
  pull request, asks first, reminds you that starting a codespace can cost
  money, and then opens GitHub's own Codespaces page in your browser. It
  makes nothing itself and does not send your token. You make your choices
  on GitHub's page.

**Start**, **Ctrl+N** and **Open in a Codespace** each ask before GitHub
starts charging, for example "Make a codespace for pull request #42? It costs
money for every hour it runs, and for its storage until you delete it.
GitHub bills the organization acme." No is the default button. When GitHub
does not say who pays, Quill GitHub says it is you unless the repository's
organization pays for Codespaces. **Stop** it when you are done.

If a repository's dev container asks for permissions you have not accepted,
Quill GitHub says so and makes nothing. Open the repository's Codespaces on GitHub
once to accept them, then try again.

Values your codespaces read, such as a key for a private package registry,
are kept as secrets: **People > My Codespaces Secrets** for yours,
**Settings > Codespaces Secrets** for one repository's, and an organization's
own. Chapter 8 covers secrets.

## The GitHub CLI

GitHub's command-line tool is called `gh`. Everything in the Workbench talks
to GitHub directly and does not need it. You get it from `cli.github.com`.

### Using gh's sign-in in Quill GitHub

`gh` signs in to GitHub on its own, separately from Quill GitHub. If `gh` is already
signed in, you do not have to sign in to Quill GitHub again. In **File > Manage
GitHub Accounts...**, choose **Use GitHub CLI Sign-In...**. Quill GitHub asks which
server's sign-in to use, `github.com` or your GitHub Enterprise Server's
name, asks `gh` for it, checks with GitHub which account it is, and asks you
before it keeps it. Quill GitHub then keeps its own copy, so signing out of `gh`
later does not sign Quill GitHub out. Chapter 1 covers accounts in full.

## Safe Mode

The Workbench does not open in Safe Mode, so nothing in this chapter can make
or start a codespace there.

## A walk-through: a codespace for the practice pull request, and back

This one costs a few minutes of GitHub's free codespace hours. Make the
practice repository first with **Help > Practice on GitHub...**
(`Ctrl+Alt+P`) if you have not.

1. In the Workbench, press `Ctrl+L`, type `quill-practice` and press Enter.
2. Press `Ctrl+Shift+2` for its Pull Requests, and F6 to the list.
3. On the pull request that fixes the greeting, press `Shift+F10`, open More,
   and choose **Open in a Codespace**. You hear "Making the codespace" and its
   name.
4. Go to **Repositories > My Codespaces** and press `F5` after a minute or
   two. Its row says Available when it is running.
5. Press `Shift+F10` on it and choose **Stop**. You hear "Stopping" and its
   name, and that its files are kept.
6. When you no longer need it, choose **Delete...** from the same menu and
   answer Yes.

---

- Previous: [Chapter 8: Discussions and security](github-guide-08-discussions-and-security.html)
- Next: [Chapter 10: Troubleshooting, privacy and help](github-guide-10-troubleshooting.html)
- [Contents](github-guide.html)
