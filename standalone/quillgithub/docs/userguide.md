# Quill GitHub user guide

Quill GitHub is for working with GitHub from the keyboard and a screen reader. This
guide gets you started and covers a few tasks in detail. For everything else, choose
**Help > Quill GitHub Guide** (Ctrl+F1), which opens the full manual in your browser.

## Sign in

You can read public repositories without an account. To sign in:

1. Choose **File > Manage GitHub Accounts...**.
2. Choose **Sign In with GitHub...**. A code is copied for you, and GitHub's page
   opens in your browser.
3. Paste the code, choose **Continue**, then **Authorize**.
4. Go back to Quill GitHub. You should hear that your account was added.

The first time you use a GitHub command, Quill GitHub asks whether it may connect.
Choose **Continue**.

## Open the Workbench

Choose **File > Open GitHub Workbench...** (Ctrl+Shift+G). Everything you do on GitHub
happens in this window. If you are signed in, it opens on your Inbox.

To go straight to one repository, choose **File > Open by URL...** (Ctrl+Alt+O) and
paste its address.

## Move around

The Workbench has a tree of places, a filter box, a list, the details of the selected
row, and a status bar. F6 moves between them.

| Key | What it does |
|---|---|
| Ctrl+1 | Inbox |
| Ctrl+2 | Current repository |
| Ctrl+Shift+1 | Issues |
| Ctrl+Shift+2 | Pull requests |
| Enter | Opens the selected row |
| Alt+Enter | Properties: everything about the row |
| Shift+Enter | Opens the row on GitHub |
| Shift+F1 | Everything you can do with the row |
| Ctrl+E | Filter box |
| Ctrl+Z | Takes back your last change, where GitHub allows it |
| F1 | Help for where you are |

## Read a file

Open a file from the Workbench to read it in Quill GitHub's main window. **File > Save
As...** (Ctrl+Shift+S) saves a copy on your computer. It does not change the file on
GitHub.

## Browse an issue plan

In the Workbench, go to Issues and choose View > Show > As Tree. To return to the columns, choose
View > Show > As List. A repository with child issues can open as a tree.
Press Right to expand a parent and Right again to move to its first child.
Left collapses the branch or moves to its parent. Enter opens the details.
Use Shift+F10 for commands. Choose Open Sub-issues Only to hide closed
children without changing the parent's progress count.

A search keeps each match at the top level. A child from another repository
starts with its repository name. When more children are available, select
Load more sub-issues and press Enter. If a load fails, press Enter on the
error to retry. The other branches stay available.

This view is for reading. Switch to the issue's repository list to make
changes. Signed-out readers can open a level without progress counts.

## Verify a downloaded file

Select a release and press Shift+F10. Choose Verify Downloaded File under More.
Choose a local file in the Open dialog. Escape cancels. F1 gives help.
GitHub CLI checks the file against build provenance for the selected repository.
It looks up the digest online and keeps the file on this computer.

- Verified means GitHub CLI confirmed the build provenance. Check the publisher
  separately. This check does not establish that a program is safe to run.
- Verification failed means the evidence did not match or was invalid.
  Check the file and repository with the publisher.
- Not verified means the result is unknown. Check CLI access and your connection
  or ask the publisher for evidence. No sign-in starts automatically.

Use Release Evidence to browse records even without GitHub CLI. For immutable
releases, check the repository properties first. Enable immutable releases
before publishing. Prepare all files in a draft. Publishing locks the tag and
files. Verification does not publish, sign or change anything.

## Workflow starters and Dependabot

In New Workflow choose a local starter. Basic checkout, Python and Node use
read-only contents access. In the editor select a job and choose Find Action.
Search for checkout, setup-python or setup-node. Review the labelled input.
Leave Pin checked for a fixed commit or clear it to follow v7. The step is
appended. Review step order and job permissions before saving. Saving an
edited workflow collects YAML comments at the top. Use source editing when
comment position matters.

In Dependabot Configuration, edit an entry. List reviewers and existing
registry names separated by commas. Never enter passwords. Groups and cooldown
take JSON objects. Ignore takes an array of rules. Use F1 for examples.
Review the changes before confirming a save.

## Navigation tools

In the Workbench, press Ctrl+Alt+Shift+N or choose Navigation Tools on the Edit menu. Choose Find an Action and type part of a command name. Select a result and press Enter to run it. Recent Locations lists places on the Back and Forward paths. The Workbench remembers up to 50 steps in each direction per account, for locations still available when you reopen it.

Use Save View on a list to name its columns, sort and filter. Choose Open View on the same list and repository to restore it. Names and filters stay on this computer. Use a new name for each view.

Choose Local Checkout and enter the full path to a trusted checkout for this repository. Under Code, Local Checkout lists named GitHub remotes, changed files, branches, worktrees and the distance from the local tracking reference. There is no fetch, so counts may be out of date. Git needs a tracking branch for those counts. Choose the path again after restarting.

On a row with a link in this repository, choose Copy Handoff. Review the exact link, any revision and any github.dev link before confirming. Paste only into a destination you trust. Copying starts no workspace.

## Triage and review

New Issue can check for duplicates before the final preview. It asks
before searching GitHub with words from the title. Cancel the final
preview to keep the draft. To triage several issues from one repository,
select them and press Alt+Enter. Choose Organize, review labels, assignees
and milestone, then check the batch preview before saving.

In the comment composer, Alt+L saves the current text under a new name on
this computer. Alt+O inserts a local reply for this account. Check the text
before posting. Saved replies remain on this device.

In Review, press Shift+F10 on the summary and choose Reviewer Checklist.
Enter toggles a step. Closing Review clears the list. A new revision starts
with fresh steps. For a current suggestion on the right side of a review
thread, use Shift+F10 and choose Preview and Apply Suggestion. Check every
line, the repository and branch before you confirm a commit. A fork, the
default branch, stale content or a missing permission stops the change.

Explain Selected Change and the optional draft tools link to changed lines
when GitHub supplies them. A shortened prompt says so. Thread summaries
receive comment numbers. Check the evidence before using a draft.

## Ask the AI about a file

**AI > Ask About This Document...** (Ctrl+Alt+Z) asks a question about the file in the
main window. Nothing is sent until you ask. **AI > Choose Your AI...** (Ctrl+4) picks
where the AI comes from.

## AI task notifications

When you start an AI task or ask the AI something and then go to another program, Quill GitHub can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while Quill GitHub is in the background. When Quill GitHub is in front, it tells you the usual way instead.
- Quill GitHub never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## What's new and the changelog

**Help > What's New** (Ctrl+Shift+F1) opens the notes for the version of Quill GitHub you have. If your copy has no page for that version, Quill GitHub asks whether to open the full changelog instead; Yes is the default. **Help > Changelog** (Alt+Shift+F12) opens every version's changes, from your copy or, when it has none, from quillforall.org.
