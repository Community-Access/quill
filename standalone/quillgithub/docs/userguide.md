# Quill GitHub user guide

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

## Open the Workbench

Choose File > Open GitHub Workbench. Sign in or continue with a guest account
when prompted.

## Move around

Use the Navigator tree, filter box, Items list, Details pane and status bar.
F6 moves through the panes.

Enter opens the selected item, and Alt+Enter opens Properties.

## Editor

Open a GitHub file from the Workbench to read it in the local text editor.
Save As creates a local copy.
