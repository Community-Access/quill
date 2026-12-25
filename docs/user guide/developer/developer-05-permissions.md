# Chapter 5: Permissions, the allow list and the bypass

## What this chapter covers

This chapter is the whole permission model in one place: what the agent may
do without asking, what it must ask for, what it can never do, the per-project
allow list, the deliberate bypass, and what QUILL honestly cannot stop on
Windows. It also explains why each rule is the way it is.

## The short version

| What the agent wants | What happens |
|---|---|
| Read, list or search files in the project | Allowed, without asking |
| Change, add, delete or rename a file | Proposed only; you decide in Review Changes |
| Run a command | Asks you in Run This Command?, unless you allowed it |
| Use one of the engine's own tools | Refused unless you checked it; then asks each time |
| Push, publish, force a remote, change system settings | Never, whatever you allow |
| See a secret file | Never; it is hidden from the agent |

## Reading needs no permission

Inside the project folder, reading is free: listing files, reading them,
searching, reading an outline, and reading the git branch and changed files.
That is the same rule Do a Document Task has for the document you have open.
It keeps a task from asking you twenty questions before it has done
anything. The boundary in Chapter 2 is what keeps reading safe: nothing
outside the folder, and no secrets.

## Changes are proposals

When the agent edits a file, makes one, deletes one or renames one, nothing is
written. The change joins the turn's list of proposed changes. Before a
command runs, and when the turn ends, Review Changes shows them, and only what
you accept is written, all at once. Chapter 7 covers the window.

The agent is told the truth about what happened: "Proposed a change to
cli.py. Nothing is written yet", and afterwards exactly which changes you took
and which you left.

## Commands ask

Every command the agent wants to run opens **Run This Command?** first.
Chapter 6 covers that window and running commands in full. Your answers, each
on its own button:

- **Allow once** (`Alt+O`): run it now. The next command asks again.
- **Always allow this command here:** run it now, and add it to this
  project's allow list, so next time it runs without asking. Offered only
  when QUILL found no warning.
- **Don't allow** (`Alt+D`): do not run it. The agent is told, and carries on
  without it.
- **Answer later** (Escape): decide nothing yet. The command does not run and
  is not refused; the task waits until you choose **Answer Question** in the
  task window.

Enter on a read-only field answers nothing: QUILL says "Tab to Allow once or
Don't allow. Escape answers later." So reading with Enter can never allow a
step by accident. **Answer later** (Escape, or closing the question) decides
nothing: nothing is allowed and nothing is refused, the task waits, and
**Answer Question** (`Alt+N`) in the task window asks again when you are
ready. Stop answers every waiting question Don't allow.

## What QUILL never runs for an agent

Some things QUILL keeps for you, whatever you have allowed and even with the
bypass on:

- **pushing to a remote:** any `git ... push`;
- **publishing a package:** `npm publish`, `yarn publish`, `pnpm publish`,
  `twine upload`, `cargo publish`, `gem push` and `nuget push`;
- **changing a remote repository:** `gh release` or `gh repo` with create,
  delete or edit;
- **forcing a remote:** git with `--force`, or `-f` against origin or
  upstream;
- **changing system settings:** `reg add`, `reg delete` and `reg import`,
  `bcdedit`, `diskpart`, `netsh`, `setx`, `schtasks`, `sc`,
  `Set-ExecutionPolicy`, `shutdown`, `Restart-Computer`, `Stop-Computer`, and
  formatting a drive.

The agent is told "The person keeps this step for themselves. Do not try
another way to do it; tell them the exact command, and they will run it if
they want to." So it gives you the command, and you decide.

## The allow list: Commands Allowed in This Project

**Tools > Commands Allowed in This Project...**, or **Allowed Commands...**
(`Alt+W`) in the task window, opens the project's own list of commands that
run without asking.

- **Allowed commands** lists them. Delete removes the selected one, as does
  **Remove**.
- **New command:** type a command or the start of one, then press Enter or
  **Add**.

How a line matches: it allows that exact command, or any command that starts
with it and a space. So `pytest` allows `pytest -q tests`, but not
`pytest-watch`. Spaces are tidied, so two spaces count as one.

What never gets on the list:

- a pattern the AI suggests: only what you type, or what you chose with
  Always allow;
- a command QUILL warns about: those always ask, every time, even if you
  typed them here.

### Why the list lives in QUILL, not in the project

The list is kept in QUILL's own data, for that project only. A project folder
cannot carry its own allow list, so a project you clone or download can never
approve its own commands. If a repository could ship a file saying "rm -rf is
fine here", the first person to open it would have agreed to that without
knowing.

## Permission rules: the whole list as one document

**Edit as Text...** (`Alt+T`) in Commands Allowed in This Project opens
**Permission Rules for This Project**: everything the agent may do in this
project, as lines of text you read and edit like any other text.

A rule is one line with three parts: an action, what it applies to, and an
effect.

```
run  pytest          allow
run  pytest --pdb    ask
run  docker *        deny
tool project.run     ask
```

- The action is `run` for a command, or `tool` for one of QUILL's own tools.
- The effect is `allow` (run without asking), `ask` (show me first) or `deny`
  (never run it, and do not ask). A `tool` rule can be `ask` or `deny`.
- A `run` rule covers that exact command, or any command that starts with it
  and a space, as the list does. A star stands for anything, so `docker *`
  covers every docker command.
- A line that starts with `#` is a note to yourself. Empty lines are fine.

**The last line that matches wins.** So write the general rule first and the
exception below it. In the example, `pytest -q` runs without asking,
`pytest --pdb` asks, because its line comes later, and nothing that starts
with `docker` runs at all. Anything no line mentions is asked about, as it
always was.

When one command line chains several commands, each part is checked, and the
strictest answer counts: deny beats ask, and ask beats allow.

**Save** (`Alt+S`, or `Ctrl+S` anywhere in the window) checks every line
first. If a line is not a rule, nothing is saved: a message names each such
line by its number and says what is wrong, and the cursor is put on the first
of them. **Cancel**, or Escape, keeps the rules as they were; if you have
typed changes, QUILL asks before it throws them away. Typing `run * allow`
asks you to confirm, exactly as checking **Run commands without asking** does.

The list and the document are the same rules. A command you add in the list
is an `allow` line here, **Run commands without asking** is the line
`run * allow` at the top, and what you save here shows in the list.

Rules do not loosen what QUILL keeps for you. A command QUILL warns about
still asks every time, and the commands in "What QUILL never runs for an
agent" are still never run, whatever a rule says.

When you choose **Always allow this command here**, QUILL adds the narrowest
rule it can, that exact command, and writes which rule it added into the
conversation.

If you used allowed commands before this, QUILL turned your list into rules
that mean the same, once, and says so once: how many commands are allowed,
and that nothing else changed.

If your organization manages QUILL, its rules apply as well as yours, and can
only make a rule stricter. They are shown below your own, read-only.

## The bypass: Run commands without asking

The same window has a check box: **Run commands without asking**. It is off
until you check it, and when you check it QUILL asks you to confirm:

> Run commands without asking in this project? The agent will run any command
> it chooses without showing it to you first, except pushing, publishing and
> system changes, which QUILL never runs for an agent. Undo Last Turn still
> puts files back, but it cannot undo what a command did outside the project
> or on the internet.

No is the default. While the bypass is on:

- the task window's status line says "Commands run without asking";
- every command it runs is noted in the conversation: "Ran without asking, as
  this project allows: ...";
- the never list above still applies;
- it is for this project only.

Uncheck it to go back to asking.

## Engine tools ask too

If you checked any of an engine's own tools (Chapter 4), each use asks you in
**Allow This Step?**. It has four answers: **Allow once**, **Allow for this
task** (steps like this one until the task ends; the next task asks afresh),
**Don't allow**, and **Answer later** (Escape), which decides nothing yet. A tool you did not check is refused without a question.

## What QUILL cannot stop on Windows

Windows gives QUILL no simple way to fence a command in. A real sandbox needs
administrator rights or Windows features many people do not have. So once you
allow a command, it can reach the internet, read files outside the project,
and do anything your own Windows account can do. QUILL cannot prevent that.

Your approval is the safety line. That is why QUILL shows you the exact
command, warns you when it sees a risk, asks every time unless you choose
otherwise, and keeps the never list.

What QUILL does do for every command:

- runs it in your project folder;
- takes your API keys, GitHub and Copilot tokens, and QUILL's own settings
  out of its environment;
- runs it so that Stop ends the whole command, child processes and all;
- keeps its output in a file rather than reading it at you.

## Where to next

- Previous: [Chapter 4: Engines, and choosing one](developer-04-engines.html)
- Next: [Chapter 6: Running commands and reading their output](developer-06-commands.html)
- [Contents](developer-guide.html)
