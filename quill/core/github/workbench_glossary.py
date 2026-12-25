"""The GitHub Workbench's glossary, tasks, key families and guide chapters.

Pure data behind :mod:`quill.core.github.workbench_help` (split out for
GATE-11): the Words node and Alt+F1 (D6), Do Something (D12), the Keys node
(Part C) and the chapter Ctrl+F1 opens.
"""

from __future__ import annotations

__all__ = ["GLOSSARY", "GUIDE_CHAPTERS", "KEY_FAMILIES", "ROW_TYPE_WORDS", "TASKS", "WHAT_CHANGED"]

#: Term -> its plain explanation, with where you meet it in the Workbench.
GLOSSARY: dict[str, str] = {
    "Repository": (
        "A project's folder on GitHub: its files, their history, and its issues and "
        "pull requests. Under Repositories in the tree."
    ),
    "Issue": (
        "A note about a bug, an idea or a task, with a conversation under it. Under "
        "a repository's Issues."
    ),
    "Pull request": (
        "A proposed change: commits on one branch that somebody asks to merge into "
        "another, with a review. Under a repository's Pull Requests."
    ),
    "Branch": (
        "A line of work: a name that follows the newest commit of one set of "
        "changes. Under Code, Branches."
    ),
    "Commit": "A saved change, with a message saying why. Under Code, Commits.",
    "Tag": "A name for one particular commit, usually a version number. Under Code, Tags.",
    "Release": (
        "A published version, with notes and files to download. Under a repository's Releases."
    ),
    "Fork": (
        "Your own copy of somebody else's repository, from which you can propose "
        "changes back. Under People, Forks."
    ),
    "Upstream": "The repository a fork was copied from. Under Code, Upstream, on a fork.",
    "Merge": (
        "Bringing a pull request's changes into the branch it targets. Item, "
        "Merge, Ctrl+Shift+Enter."
    ),
    "Merge queue": (
        "A line pull requests wait in to merge one after another, each tested with the ones "
        "ahead. Merge Selected... adds a pull request to it when its branch requires one."
    ),
    "Squash": "Merging a pull request as one single commit, instead of all of its commits.",
    "Rebase": (
        "Replaying commits on top of another branch, so the history reads as one straight line."
    ),
    "Review": (
        "Reading a pull request's changes and approving them, asking for changes, "
        "or commenting. Enter on a pull request."
    ),
    "Draft": "A pull request that is not ready for review yet.",
    "Label": "A coloured tag on issues and pull requests, such as bug. Under Labels.",
    "Milestone": "A goal with a due date that issues and pull requests belong to.",
    "Template": (
        "A file that shapes new issues, pull requests or discussions, such as a bug "
        "report form. Under Templates."
    ),
    "Assignee": "The person an issue or pull request is given to.",
    "Mention": "Your login written with an at sign, such as @you, which notifies you.",
    "Notification": (
        "GitHub telling you something happened on a thread you are part of. Under "
        "Needs My Attention."
    ),
    "Annotated tag": (
        "A tag that carries a message, who made it and when. Releases usually use one. "
        "A lightweight tag is only a name for a commit."
    ),
    "Listed setting": (
        "One of a repository's, an organization's or your own settings that GitHub keeps "
        "as a list, such as variables, secrets or members."
    ),
    "Wiki": (
        "A repository's own pages of documentation, kept by GitHub as a git repository "
        "of their own, owner/name.wiki. Edit Wiki Pages... on the Wiki row edits them; "
        "Publish Wiki Changes... sends them."
    ),
    "Prompt file": (
        "A .prompt.yml file GitHub Models reads: a model, messages and test data. Prompt "
        "Files... on a repository reads each as its parts."
    ),
    "Copilot seat": (
        "One person's Copilot Business, paid for by an organization. Copilot Seats on an "
        "organization lists them."
    ),
    "github.dev": (
        "GitHub's free editor in the browser. Open in github.dev on a file or a pull request."
    ),
    "Sponsorship": (
        "Money you pay someone through GitHub Sponsors for their open-source work, each "
        "month or once, at one of the tiers they offer."
    ),
    "Webhook": (
        "An address GitHub sends a message to when something happens in a repository, "
        "such as a push. Continuous integration and chat bots use them."
    ),
    "Deploy key": (
        "An SSH key that reaches one repository only, for a server to clone, pull or push."
    ),
    "Autolink": ("A prefix, such as BUG-, that GitHub turns into a link to another system."),
    "Key": (
        "An SSH key lets git push and pull without a password; a GPG key or SSH signing "
        "key marks your commits Verified. GitHub keeps only the public half."
    ),
    "Security advisory": (
        "A notice that a package has a vulnerability: which versions, how serious, and "
        "where it is fixed. Each has a GHSA id, and often a CVE number too."
    ),
    "Star list": (
        "One of your own named groups of starred repositories, such as Screen readers. "
        "A repository can be on several."
    ),
    "Package": (
        "Something a project publishes besides its code, such as a container image or an "
        "npm package, kept on GitHub Packages in versions."
    ),
    "Runner": (
        "A machine that runs a workflow's jobs. GitHub provides them, or a repository "
        "brings its own, called self-hosted, listed under Actions > Runners."
    ),
    "Invitation": (
        "Someone with admin access asking you to join their repository, with the access "
        "they chose. It waits under Needs My Attention > Invitations and expires after a week."
    ),
    "Inbox": (
        "The Workbench's one list of what needs you, made from notifications, "
        "review requests, assignments and mentions."
    ),
    "Actions": "GitHub's automation: workflows that run on events, such as a push.",
    "Workflow": "One automation, defined in a file in the repository. Under Actions, Workflows.",
    "Run": "One time a workflow ran, with its jobs, steps and logs. Under Actions, Runs.",
    "Job": "One part of a run, on one machine, made of steps.",
    "Artifact": "A file a run produced and kept, to download.",
    "Cache": "Files Actions keeps between runs to make them faster. Under Actions, Caches.",
    "Workflow dispatch": "Starting a workflow by hand, on a branch you choose.",
    "Check": "A test or other run that reports passing or failing on a commit.",
    "Deployment": "Code sent to an environment, such as a website.",
    "Environment": "A named place code is deployed to, with its own rules and secrets.",
    "Attestation": (
        "A signed record GitHub keeps of how a file was built. A release file's "
        "Attestations... lists them by the file's digest."
    ),
    "Immutable release": (
        "A published release whose tag and files can no longer change. Its sheet and "
        "Release Evidence... say whether a release is one."
    ),
    "Release evidence": (
        "What vouches for a release: its commit, the checks that passed, where it "
        "deployed, and its files' attestations. Release Evidence... on a release."
    ),
    "Secret": "A value, such as a password, that workflows use and GitHub never shows.",
    "Variable": "A value workflows use that is not secret.",
    "Branch protection": "Rules that decide who may change a branch and what a change needs.",
    "Ruleset": "A newer, named set of branch and tag rules that can cover many branches.",
    "Collaborator": "Somebody given access to one repository.",
    "Team": "A group of people in an organization, given access together.",
    "Organization": "An account many people share, which owns repositories and teams.",
    "Role": "What somebody may do: read, triage, write, maintain or admin.",
    "Triage": "The role that may label, assign and close issues, but not push code.",
    "Star": "A bookmark on a repository, which also shows you like it.",
    "Watch": "Asking GitHub to tell you about a repository's activity.",
    "Gist": "A small shared file or snippet, with its own history.",
    "Discussion": "A conversation in a repository that is not an issue.",
    "Discussion category": (
        "A kind of discussion, such as Q&A or Ideas. Under Discussions, Categories, "
        "by section where GitHub gives sections; Enter lists its discussions."
    ),
    "Poll": (
        "A question in a discussion with options to vote for. Its details show it as a "
        "table: option, votes, percentage and your vote. Vote... casts yours."
    ),
    "Spotlight": (
        "The discussions pinned at the top of Discussions. Under Discussions, Pinned "
        "(spotlight); read only, because GitHub's API cannot pin one."
    ),
    "Project": "A board or table for planning issues and pull requests.",
    "GitHub Pages": "A website GitHub publishes from a repository, from a branch or by a workflow.",
    "Codespace": "A computer in the cloud with the repository ready to work on. It can cost money.",
    "Security alert": "A warning that code, a dependency or a secret in it is at risk.",
    "Rate limit": (
        "How many requests GitHub allows an account each hour. Account, GitHub API "
        "Rate Limit, Ctrl+Shift+L."
    ),
    "Saved search": "A search kept on this computer, to run again. Under Saved Searches.",
    "Favorite": "An item kept on this computer under Repositories, Favorites.",
    "Pin": "A repository kept on this computer under Repositories, Pinned.",
    "Repository Set": (
        "A named list of repositories kept on this computer, made by hand or by a filter "
        "such as org:name. Across Repositories reads one kind of thing from all of them. "
        "Under Across Repositories, Repository Sets."
    ),
    "Fleet": (
        "Every repository in a Repository Set on one line each: its revision, checks, pull "
        "requests, latest release and alerts. Under Across Repositories, Fleet."
    ),
    "Watch rule": (
        "A rule kept on this computer that tells you when something happens on GitHub: "
        "a run finishes, a review arrives, a release or a comment, or a pull request "
        "becomes able to merge or stops (Watch Readiness on its row). Under Watches. Not "
        "the same as watching a repository on GitHub, which sends notifications."
    ),
    "CODEOWNERS": (
        "A file that names who owns which paths. When a rule wants a code owner's review, "
        "Why Can't I Merge? names the line whose owners have not approved."
    ),
    "Digest": (
        "A fingerprint of a file's bytes (SHA-256). Check Download... on a release file "
        "compares your copy's with GitHub's, so you know it is the same file."
    ),
}

#: Each row type -> the glossary word Alt+F1 explains for it.
ROW_TYPE_WORDS: dict[str, str] = {
    "team": "Team",
    "issue": "Issue",
    "tree_issue": "Issue",
    "pull_request": "Pull request",
    "mixed": "Issue",
    "run": "Run",
    "workflow": "Workflow",
    "release": "Release",
    "release_asset": "Artifact",
    "branch": "Branch",
    "commit": "Commit",
    "tag": "Tag",
    "notification": "Notification",
    "invitation": "Invitation",
    "runner": "Runner",
    "package": "Package",
    "advisory": "Security advisory",
    "key": "Key",
    "webhook": "Webhook",
    "sponsorship": "Sponsorship",
    "wiki": "Wiki",
    "resource": "Listed setting",
    "codespace": "Codespace",
    "environment": "Environment",
    "pages_site": "GitHub Pages",
    "sponsor_tier": "Sponsorship",
    "deploy_key": "Deploy key",
    "autolink": "Autolink",
    "repository": "Repository",
    "person": "Mention",
    "label": "Label",
    "gist": "Gist",
    "discussion": "Discussion",
    "discussion_section": "Discussion category",
    "discussion_category": "Discussion category",
    "security_alert": "Security alert",
    "cache": "Cache",
    "saved_search": "Saved search",
    "file": "Repository",
    "folder": "Repository",
    "milestone": "Milestone",
    "template": "Template",
    "project": "Project",
    "organization": "Organization",
    "favorite": "Favorite",
    "admin_action": "Branch protection",
    "help_topic": "Inbox",
    "result": "Repository",
    "event": "Notification",
    "deployment": "Deployment",
    "code": "Repository",
    "node": "Repository",
    "watch": "Watch rule",
    "across_item": "Repository Set",
    "across_status": "Repository Set",
    "repository_set": "Repository Set",
    "by_name": "Repository Set",
    "fleet": "Fleet",
}

#: (id, title, steps, the node it takes you to as (template, key)).
TASKS: tuple[tuple[str, str, str, tuple[str, str]], ...] = (
    (
        "find_what_needs_me",
        "Find what needs me",
        "Press Ctrl+1 for Inbox. Arrow down the list; Enter opens a row; Delete marks "
        "it done. Notifications, review requests and mentions are the nodes below it.",
        ("", "inbox"),
    ),
    (
        "review_a_pull_request",
        "Review a pull request",
        "Press Ctrl+Shift+2 for this repository's Pull Requests, arrow to one, and "
        "press Enter to open its review. Ctrl+Shift+D lists the changed files.",
        ("repository", "pulls"),
    ),
    (
        "fix_a_failed_run",
        "Fix a failed run",
        "Press Ctrl+Shift+4 for Actions Runs, arrow to the failed run, and press "
        "Ctrl+Shift+W to hear what failed. Ctrl+Shift+F5 runs the failed jobs again.",
        ("repository", "runs"),
    ),
    (
        "file_an_issue",
        "File an issue",
        "Press Ctrl+Shift+1 for Issues, then Ctrl+N. Type a title, press Enter, then "
        "say what it is about.",
        ("repository", "issues"),
    ),
    (
        "comment_on_something",
        "Comment on an issue or pull request",
        "Select it in a list and press Ctrl+Shift+M. Type the comment and press Enter.",
        ("repository", "issues"),
    ),
    (
        "search_github",
        "Search GitHub",
        "Press Ctrl+3 for Search, choose Issues and Pull Requests, press Ctrl+E, type "
        "words or qualifiers such as is:open author:@me, and press Enter.",
        ("", "search_issues"),
    ),
    (
        "keep_a_search",
        "Keep a search to run again",
        "Run the search, then press Ctrl+N. It is under Saved Searches, Ctrl+8.",
        ("", "saved_searches"),
    ),
    (
        "open_another_repository",
        "Open another repository",
        "Press Ctrl+L and type owner/name or paste a GitHub link. It gets a node "
        "under Repositories.",
        ("", "repositories"),
    ),
    (
        "change_a_repository_setting",
        "Change a repository setting",
        "Press Ctrl+Shift+9 for Settings, then General or Branch Protection, and "
        "press Enter on the setting. Repository Actions, Ctrl+Shift+G, lists the rest.",
        ("repository", "settings"),
    ),
    (
        "choose_how_notifications_work",
        "Choose how notifications are checked",
        "Press Ctrl+Comma for Workbench Options and go to Notifications and Inbox.",
        ("", "notifications"),
    ),
)

KEY_FAMILIES: tuple[tuple[str, str], ...] = (
    (
        "Moving",
        "F6 and Shift+F6 move between the panes; Alt+Up goes to the parent node; "
        "Backspace or Alt+Left goes back, Alt+Right forward.",
    ),
    (
        "Places",
        "Ctrl+1 to Ctrl+0 go to the big places; Ctrl+Shift+1 to Ctrl+Shift+0 to "
        "the parts of the repository you are in.",
    ),
    (
        "Hearing",
        "Alt+1 to Alt+9 say something and move nothing: where you are, the "
        "selection, the item, the counts, your access, the rate limit, the "
        "filter, loading and your account. F9 says the last result again; "
        "Shift+F9 explains it.",
    ),
    (
        "Doing",
        "Enter does the obvious thing, Alt+Enter shows Properties, the "
        "Applications key lists the rest, Shift+F1 lists everything with its "
        "key, Delete removes safely and Ctrl+N makes something new here.",
    ),
    (
        "Finding",
        "Ctrl+E is the filter box, Ctrl+L opens a GitHub address, Ctrl+G goes "
        "to a number, and typing in the tree or a list jumps to a name.",
    ),
    (
        "Help",
        "F1 says what the focused thing is, Shift+F1 what you can do, Alt+F1 "
        "what a GitHub word means, Ctrl+F1 opens the guide here, and "
        "Ctrl+Shift+F1 searches all of help.",
    ),
)

#: (chapter number, title) of the GitHub Guide, in order.
GUIDE_CHAPTERS: tuple[tuple[str, str], ...] = (
    ("01", "Getting started"),
    ("02", "A tour of the GitHub Workbench"),
    ("03", "Your inbox and your work"),
    ("04", "Issues"),
    ("05", "Pull requests and review"),
    ("06", "Actions and checks"),
    ("07", "Code and repositories"),
    ("08", "Discussions and security"),
    ("09", "Codespaces and the GitHub CLI"),
    ("10", "Troubleshooting, privacy and help"),
    ("11", "Keyboard reference"),
    ("12", "The GitHub Workbench, place by place"),
    ("13", "Properties, filters and permissions"),
    ("14", "QUILL Lite has no GitHub features"),
)

_CHAPTER_FOR: dict[str, str] = {
    ":start": "12",
    ":attention": "03",
    ":inbox": "03",
    ":notifications": "03",
    ":review_requests": "05",
    ":search": "02",
    ":help": "12",
    "repository:issues": "04",
    "repository:issues_and_pulls": "04",
    "repository:labels": "04",
    "repository:milestones": "04",
    "repository:pulls": "05",
    "repository:actions": "06",
    "repository:runs": "06",
    "repository:workflows": "06",
    "repository:caches": "06",
    "repository:discussions": "08",
    "repository:discussions_pinned": "08",
    "repository:discussion_categories": "08",
    "repository:security": "08",
    "repository:alerts": "08",
    "repository:alerts_closed": "08",
}

WHAT_CHANGED: tuple[tuple[str, str], ...] = (
    (
        "One window for GitHub",
        "GitHub Items and Explore GitHub are one window, the GitHub Workbench, with "
        "a tree of places. The old dialogs are retired; every editor door opens here.",
    ),
    (
        "Menus with their keys",
        "Every row of the Workbench's menus shows its key, and a row that does not "
        "apply says why on its help line.",
    ),
    (
        "Keys you can guess",
        "Ctrl+number goes to a place, Ctrl+Shift+number to a part of the repository, "
        "and Alt+number says something without moving you.",
    ),
    (
        "Help everywhere",
        "F1, Shift+F1, Alt+F1, Ctrl+F1 and Ctrl+Shift+F1, and this Help and Learning "
        "branch of the tree.",
    ),
    (
        "Workbench Options",
        "GitHub's preferences moved out of the main Options into the Workbench's own "
        "Tools menu, Ctrl+Comma, and your choices came with them.",
    ),
)
