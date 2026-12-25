# Tutorial 8: Local Git in QUILL

**Goal:** learn what QUILL can do with Git on your own computer: see what you
have changed, switch branches, put work aside, sort out a merge conflict and
reorder commits, without opening a terminal.

**Tools > Local Git** needs no account and does not go online. It works on
any Git repository on your computer. The menu shows only in the Developer
profile. If it is not there, press `Alt+Shift+P` and choose **Developer**.

It is here because two everyday Git jobs, sorting out a merge conflict and
reordering commits with an interactive rebase, are very hard with a screen
reader in most other tools.

GitHub itself is not part of QUILL. Issues, pull requests and repositories
are in Quill GitHub, a separate app in the QuillVille family. [The GitHub
Guide](../user%20guide/github-guide/github-guide.md) is its book.

## 1. Everyday commands

Try this with a real or a throwaway repository:

1. **Uncommitted Changes...** lists everything you have changed since your
   last commit, staged and unstaged. Select a file to hear what changed in it;
   **Stage** or **Unstage** it, or **Stage All**.
2. **Switch Branch...** picks a local branch from a list. If you have
   uncommitted changes, QUILL asks whether to switch anyway and bring them
   with you. It never throws them away.
3. **Stash Changes...** and **Manage Stashes...** put work aside with a name,
   then list, apply or drop it later.
4. **Who Changed This Line?** says who last touched the line your cursor is
   on, when, and the commit's summary.
5. **Start Bisect...** takes a known bad and a known good commit, checks out
   the midpoint and asks "Is this version good or bad?" Answer, and it narrows
   down to the commit that brought the problem in. **End Bisect** when you are
   done.

## 2. Resolving a merge conflict without decoding markers

Create a conflict, or find one, and run **Resolve Conflicts...**. Instead of
`<<<<<<<`, `=======` and `>>>>>>>` markers, you hear "Conflict 1 of 3 in
`file.py`": your version, their version, and a choice of **your version**,
**their version**, **both** or **edit manually**. Work through every
conflict in every file; QUILL writes the result back and stages it. The same
walker opens by itself when a rebase stops on a conflict.

## 3. Interactive rebase, as a real dialog

**Interactive Rebase...** asks which commit to rebase onto, then shows every
commit since then as a list, instead of a text file you edit by hand. Choose
an action for each row (pick, squash, reword or drop) and reorder with **Move
Up** and **Move Down**. Press **Start Rebase**. If a step conflicts, the
conflict walker opens; resolve it and the rebase carries on. **Abort Rebase**
puts your branch back exactly as it was.

The Local Git commands have no keys out of the box. All of them are in the
Command Palette and the **Tools > Local Git** menu, and you
can give them keys in the Keymap Editor.

## In short

**Tools > Local Git** covers the Git work on your own computer: what you have
changed, branches, stashes, who changed a line, bisect, merge conflicts and
interactive rebase. All of it is spoken as plain steps.
