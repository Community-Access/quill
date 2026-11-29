"""F1's words for the Across Repositories nodes (PRD 22.11, GX16).

Split from :mod:`quill.core.github.workbench_help_text` (GATE-11), whose
``NODE_HELP`` merges :data:`ACROSS_NODE_HELP`, so the help gate and the F1
reference read these like every other node.

wx-free.
"""

from __future__ import annotations

__all__ = ["ACROSS_NODE_HELP"]

ACROSS_NODE_HELP: dict[str, str] = {
    ":across": (
        "Across Repositories: the Repository Set in use, and under it its named sets, "
        "one kind of thing from every repository in the set, each name across the set "
        "grouped as Planning, Code, Actions, Files and Settings, and the Fleet. Ctrl+N here "
        "edits the set's repositories."
    ),
    ":across_sets": (
        "Repository Sets: your named lists of repositories, each chosen from a checklist, "
        "made by a filter such as org:name topic:x, or every repository you can reach. "
        "Enter uses one; Ctrl+N makes one; Delete forgets one after asking. They stay on "
        "this computer."
    ),
    ":across_issues": (
        "Issues and Pull Requests, open, from every repository in the set, each row "
        "starting with its repository. Enter opens one in its repository; ] and [ move "
        "between repositories; type: and field: filters use issue types and fields."
    ),
    ":across_releases": (
        "Releases from every repository in the set: the latest release of each, or every "
        "release from the row's menu."
    ),
    ":across_runs": "Workflow Runs from every repository in the set, newest first.",
    ":across_commits": "Commits on the default branch of every repository in the set.",
    ":across_tags": "Tags from every repository in the set.",
    ":across_milestones": "Milestones from every repository in the set.",
    ":across_discussions": "Discussions from every repository in the set that has them on.",
    ":across_alerts": (
        "Security alerts from every repository in the set you may read them in. Dismiss "
        "Everywhere on a Dependabot or code scanning alert dismisses every open copy of it "
        "in the set, with one reason."
    ),
    ":across_by_labels": (
        "Labels by Name: each label name across the set, where its colour and description "
        "differ and where it is missing. Make the copies the same, add it where missing, "
        "rename, merge or delete it everywhere, each with a preview and a result per "
        "repository."
    ),
    ":across_by_milestones": (
        "Milestones by Name: each milestone title across the set, its due dates, "
        "descriptions and progress. Make them the same, close, rename or delete them "
        "everywhere, move their open work to another milestone or add the missing ones, each "
        "with a preview and a result per repository."
    ),
    ":across_by_topics": (
        "Topics by Name: each topic across the set and the repositories that lack it. "
        "Add it to the missing or remove it everywhere, with a preview and a result per "
        "repository; each repository's other topics are kept."
    ),
    ":across_by_rules": (
        "Rules and Branch Protection: each ruleset by name, and each default branch's "
        "protection, compared across the set. Make them the same as the winner, add a "
        "ruleset where it is missing, or promote one to an organization ruleset; each needs "
        "admin access and shows a preview first."
    ),
    ":across_planning": (
        "Planning by Name: labels, milestones and topics, each by name across the set."
    ),
    ":across_code": (
        "Code by Name: tags, branches, rules and branch protection, and packages, each by name "
        "across the set."
    ),
    ":across_actions": (
        "Actions by Name: environments, secrets, variables and workflows, each by name across "
        "the set. Reading environments, secrets and variables needs admin access in each "
        "repository."
    ),
    ":across_files": (
        "Files by Name: templates and community files, Dependabot and CODEOWNERS, each by "
        "file name across the set; workflows are under Actions by Name. A file is changed "
        "only by a pull request in each repository, never pushed."
    ),
    ":across_settings": (
        "Settings by Name: webhooks, deploy keys, autolinks, repository settings and people, "
        "each by name across the set. Webhooks, deploy keys and autolinks need admin access "
        "to read."
    ),
    ":across_by_tags": (
        "Tags by Name: each tag across the set and the commit it is on in each repository. "
        "Release Train makes it, or it and a release, where it is missing, and never moves "
        "an existing tag; Draft Releases Together makes one draft release of it in each "
        "repository from notes written once; Delete Everywhere keeps a tag a release is "
        "built on."
    ),
    ":across_by_branches": (
        "Branches by Name: each branch across the set, where it is the default and where it "
        "is protected. Rename Everywhere uses GitHub's rename; its preview says where the "
        "default changes, where protection moves and how many open pull requests are "
        "retargeted. Delete Where Merged deletes it only where everything on it is in the "
        "default branch."
    ),
    ":across_by_environments": (
        "Environments by Name: wait timer, reviewers, self-review and which branches may "
        "deploy, compared across the set. Make them the same as the winner, add it where "
        "missing, or delete one everywhere. GitHub has no organization environments."
    ),
    ":across_by_secrets": (
        "Secrets by Name: each Actions secret across the set, by name only, because GitHub "
        "never shows a secret's value. Set Secret Everywhere takes one new value, typed once "
        "and sealed for each repository; Promote to Organization makes one organization "
        "secret for those repositories."
    ),
    ":across_by_variables": (
        "Variables by Name: each Actions variable and its values across the set. Make them "
        "the same, add the missing, delete everywhere, or promote to one organization "
        "variable for those repositories."
    ),
    ":across_by_webhooks": (
        "Webhooks by Name: each webhook by its address, with its events, on or off and "
        "content type. Make them the same, add the missing, turn them on or off, delete, or "
        "promote to one organization webhook, which GitHub sends for every repository in "
        "the organization. A webhook's secret is never readable."
    ),
    ":across_by_deploy_keys": (
        "Deploy Keys by Name: each deploy key by title, with its fingerprint and access. "
        "Delete Everywhere removes it; GitHub accepts a deploy key in one repository only, "
        "so one cannot be added to more."
    ),
    ":across_by_autolinks": (
        "Autolinks by Name: each autolink by its prefix, with its address. Add the missing "
        "or delete everywhere; GitHub cannot change an autolink in place."
    ),
    ":across_by_workflows": (
        "Workflows by Name: each workflow file across the set and its versions. Compare "
        "Configuration shows two copies' differences; Make Them the Same and Add to Missing "
        "propose the winning version as one pull request in each repository. Nothing is "
        "pushed. The full source and target blob ids are checked again before a proposal; "
        "a changed or unreadable file is named and left alone."
    ),
    ":across_by_templates": (
        "Templates by Name: issue and pull request templates, discussion forms and community "
        "files such as CONTRIBUTING, each by file name with its versions. Compare, make them "
        "the same or add the missing ones, each as a pull request to review. The selected "
        "source and each target are checked again before the proposal is made."
    ),
    ":across_by_dependabot": (
        "Dependabot by Name: each repository's dependabot.yml, its versions and its update "
        "entries. Compare, make them the same or add it where missing, each as a pull "
        "request to review. A changed source or target is left alone rather than proposed "
        "with unexpected contents."
    ),
    ":across_by_codeowners": (
        "CODEOWNERS by Name: the CODEOWNERS file GitHub uses in each repository, its versions, "
        "rules and owners. Compare, make them the same or add it where missing, each as a "
        "pull request to review. The source and target are checked again by their full blob "
        "ids before the proposal is made."
    ),
    ":across_by_people": (
        "People by Name: each person with access across the set, their role in each "
        "repository and where it comes from, and where they have none. Read only; Bulk "
        "Access Changes changes access in many repositories. Every collaborator page is "
        "read; no access is kept separate from a repository that could not be read."
    ),
    ":across_by_settings": (
        "Repository Settings by Name: each switch on the Repository sheet's Features and "
        "Merging pages, on in how many repositories and off in how many. Make Them the Same "
        "sets the winning value everywhere after the preview; it needs admin access in each "
        "repository. A setting GitHub did not show is not counted as off, and Change History "
        "can put a changed setting back."
    ),
    ":across_by_packages": (
        "Packages by Name: each package published from the set, its type, visibility and "
        "repository. Read only, because GitHub does not let apps change a package's "
        "visibility or access. Each owner is read once and every package page is included."
    ),
    ":across_by_pages": (
        "Pages by Name: each GitHub Pages setting of the sites in the set (Build, Branch and "
        "folder, Custom domain, Enforce HTTPS, Status), with how many sites have each value. "
        "A repository with no site is listed as having none. Make Them the Same sets the "
        "winning build, branch and folder or HTTPS in each site, and Add to Missing turns "
        "Pages on in the repositories you choose, built the way most of the set's sites are; "
        "both need admin access in each. A custom domain belongs to one site, and Status is "
        "only read."
    ),
    ":across_by_lists": (
        "Your Lists by Name: for each repository in the set, whether you starred it, how "
        "you watch it, and whether it is a favorite on this computer. Make Them the Same "
        "stars or unstars every repository, gives them all one watch level, or makes them "
        "all favorites, after the preview. A star is public and shows on your GitHub "
        "profile; a favorite never leaves this computer. GitHub's API cannot set Releases "
        "only. A saved reply belongs to no repository and GitHub's API cannot write one, "
        "so it is not here."
    ),
    ":across_fleet": (
        "Fleet: one line per repository in the set: the exact revision of its default "
        "branch, checks, open pull requests, latest release and alerts, and when it was "
        "read. A repository that could not be read keeps its line, with the reason."
    ),
}
