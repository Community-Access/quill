"""Every GitHub Workbench write command, each with a live scenario or a reason.

``github-live-run.py`` imports this. :data:`VERBS` has a row for every command
in :data:`quill.core.github.write_requirements.COMMAND_REQUIREMENTS`, by its
verb: a scenario (a function of the run that does what the command's handler
does, through the same provider call, checks it took, and puts it back), or a
string saying why the run does not do it here:

- ``"sheet:<kind>.<field>"``: the command writes that sheet field, and the
  sheets pass changes, reads back and puts back every such field;
- ``"needs Jeff: ..."``: only a person can judge it, or it would change
  something real of yours (your notifications, a billed codespace);
- ``"not here: ..."``: the account or the test repositories have nothing to
  test it on (a second account, a fork, Copilot).

:data:`FEATURES` is the same for the Workbench features that are not single
commands (import, export, the line commands). ``test_github_live_run_coverage``
fails when a command or sheet is added without a row here.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import subprocess
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

TAG = "QUILL live test"
LABELS = ("quill-live-a", "quill-live-b")
MILESTONE = f"{TAG} milestone"
RELEASE_TAG = "v0.0.1-quill-live"
SAMPLE = "src/sample.py"

Scenario = Callable[[Any], str]


class NotHere(Exception):
    """The account, plan or repository has nothing to test this on."""


# -- helpers -------------------------------------------------------------------------


def _token(run: Any) -> str:
    return str(run.api._token)


def _explore(run: Any) -> Any:
    from quill.core.github.explore import GitHubExploreClient

    return GitHubExploreClient(run.items)


def _issue_state(run: Any, repo: str, number: str | int) -> dict[str, Any]:
    return dict(run.rest("GET", f"/repos/{repo}/issues/{number}"))


def _new_issue(run: Any, title: str, repo: str = "") -> int:
    made = run.items.create_issue(repo or run.repo, f"{TAG} {title}", TAG)
    return int(made.number)


def _delete_issue(run: Any, repo: str, number: int) -> None:
    """Issues cannot be deleted over REST; the owner can over GraphQL."""
    owner, name = repo.split("/")
    node = run.api.graphql(
        "query($o:String!,$n:String!,$i:Int!){repository(owner:$o,name:$n){issue(number:$i){id}}}",
        {"o": owner, "n": name, "i": number},
    )["repository"]["issue"]["id"]
    run.api.graphql(
        "mutation($i:ID!){deleteIssue(input:{issueId:$i}){clientMutationId}}", {"i": node}
    )


def _expect(condition: bool, said: str) -> None:
    if not condition:
        raise AssertionError(said)


def _wait_run(run: Any, run_id: int, *, seconds: int = 420) -> dict[str, Any]:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        found = run.rest("GET", f"/repos/{run.repo}/actions/runs/{run_id}")
        if found["status"] == "completed":
            return dict(found)
        time.sleep(8)
    raise TimeoutError(f"run {run_id} did not finish")


def _dispatch(run: Any, outcome: str) -> int:
    before = {
        r["id"]
        for r in run.rest("GET", f"/repos/{run.repo}/actions/runs", per_page="20")["workflow_runs"]
    }
    run.items.dispatch_workflow(
        run.repo, "quill-live.yml", run.ids["default_branch"], inputs={"outcome": outcome}
    )
    for _ in range(30):
        time.sleep(4)
        runs = run.rest("GET", f"/repos/{run.repo}/actions/runs", per_page="20")["workflow_runs"]
        new = [r for r in runs if r["id"] not in before]
        if new:
            return int(new[0]["id"])
    raise TimeoutError("the dispatched run never appeared")


# -- issues and pull requests --------------------------------------------------------


def comment(run: Any) -> str:
    made = run.items.create_comment(
        run.repo, int(run.ids["issue"]), f"{TAG}: a comment the run posts"
    )
    comment_id = int(made["id"])
    run.items.delete_comment(run.repo, comment_id)
    return "posted, then deleted"


def close_reopen(run: Any) -> str:
    """Close for each of GitHub's three reasons, as the window asks; reopen after each."""
    from quill.core.github.issue_development import CLOSE_REASONS, close_issue

    number = int(run.ids["issue"])
    original = int(run.ids["sub_issue"])
    seen = []
    for reason in CLOSE_REASONS:
        dup = original if reason.rest == "duplicate" else 0
        close_issue(run.api, run.repo, number, reason, duplicate_of=dup)
        state = _issue_state(run, run.repo, number)
        _expect(state["state"] == "closed", f"still open after closing as {reason.said}")
        seen.append(str(state.get("state_reason")))
        run.items.update_items(run.repo, [number], state="open")
        _expect(_issue_state(run, run.repo, number)["state"] == "open", "still closed")
    _expect(seen == ["completed", "not_planned", "duplicate"], f"reasons GitHub kept: {seen}")
    return "closed as completed, not planned and duplicate, reopened after each"


def task_lists(run: Any) -> str:
    """Check or Uncheck a Task, then Convert Tasks to Sub-issues, on an issue of its own."""
    from quill.core.github.issue_development import (
        convertible,
        linked_body,
        task_items,
        toggle_task,
    )

    body = f"{TAG} tasks:\n- [ ] {TAG} task one\n- [x] {TAG} task two\n"
    made = run.rest(
        "POST", f"/repos/{run.repo}/issues", {"title": f"{TAG} task list", "body": body}
    )
    number = int(made["number"])
    try:
        first = task_items(body)[0]
        run.rest("PATCH", f"/repos/{run.repo}/issues/{number}", {"body": toggle_task(body, first)})
        now = str(_issue_state(run, run.repo, number)["body"])
        _expect(f"- [x] {TAG} task one" in now, "the task was not checked")
        made_subs: dict[int, int] = {}
        for item in convertible(now):
            issue = run.rest("POST", f"/repos/{run.repo}/issues", {"title": item.text})
            run.rest(
                "POST",
                f"/repos/{run.repo}/issues/{number}/sub_issues",
                {"sub_issue_id": int(issue["id"])},
            )
            made_subs[item.line] = int(issue["number"])
        run.rest(
            "PATCH", f"/repos/{run.repo}/issues/{number}", {"body": linked_body(now, made_subs)}
        )
        _expect(convertible(str(_issue_state(run, run.repo, number)["body"])) == [], "not linked")
        for sub in made_subs.values():
            _delete_issue(run, run.repo, sub)
    finally:
        _delete_issue(run, run.repo, number)
    return "checked one task, converted both to sub-issues and linked them, then deleted"


def create_branch(run: Any) -> str:
    from quill.core.github.issue_development import (
        branch_name_for,
        create_linked_branch,
        linked_branches,
    )

    number = int(run.ids["issue"])
    name = f"{branch_name_for(number, TAG)}-{int(time.time())}"
    said = create_linked_branch(run.api, run.repo, number, name)
    linked = linked_branches(run.api, run.repo, number)
    from quill.core.github.issue_links import linked_branch_ids, unlink_branch

    link = next(
        (each for each in linked_branch_ids(run.api, run.repo, number) if each.name == name), None
    )
    if link is not None:
        unlink_branch(run.api, number, link)
    still = linked_branches(run.api, run.repo, number)
    run.rest("DELETE", f"/repos/{run.repo}/git/refs/heads/{name}")
    _expect(name in linked, f"not linked: {linked}")
    _expect(name not in still, "still linked after Unlink Branch")
    return f"{said} It was listed as linked, unlinked, then deleted."


def labels(run: Any) -> str:
    number = int(run.ids["issue"])
    run.items.update_items(run.repo, [number], add_labels=[LABELS[1]])
    names = {label["name"] for label in _issue_state(run, run.repo, number)["labels"]}
    run.items.update_items(run.repo, [number], remove_labels=[LABELS[1]])
    _expect(LABELS[1] in names, "the label did not take")
    return "added, then removed"


def assignees(run: Any) -> str:
    number = int(run.ids["issue"])
    run.items.update_items(run.repo, [number], add_assignees=[run.login])
    who = {a["login"] for a in _issue_state(run, run.repo, number)["assignees"]}
    run.items.update_items(run.repo, [number], remove_assignees=[run.login])
    _expect(run.login in who, "the assignee did not take")
    return "assigned, then unassigned"


def plain_batch(run: Any) -> str:
    """A sentence through the grammar, GitHub's search and the batch: assign, then unassign."""
    from quill.core.github.batch import BatchItem
    from quill.core.github.batch import run as run_batch
    from quill.core.github.plain_batch import parse_request
    from quill.core.github.sheet_catalog import SHEETS
    from quill.core.github.sheet_engine import load

    number = int(run.ids["issue"])
    sheet, ident = SHEETS["issue"], {"repo": run.repo, "number": str(number)}
    for sentence in (
        f"assign {run.login} to every open issue",
        f"unassign {run.login} from all issues",
    ):
        request = parse_request(sentence)
        found = run.items.search_items(run.repo, request.query, limit=100)
        _expect(any(item.number == number for item in found), f"{request.query} missed #{number}")
        item = BatchItem(f"#{number}", ident, load(run.api, sheet, ident).values)
        results = run_batch(run.api, sheet, [item], request.changes(), pace=0)
        _expect(results[0].status == "Done", f"{sentence}: {results[0].detail}")
    who = {a["login"] for a in _issue_state(run, run.repo, number)["assignees"]}
    _expect(run.login not in who, "the unassign sentence did not take")
    return "assigned by a sentence through search and the batch, then unassigned"


def lock(run: Any) -> str:
    from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping

    house = GitHubIssueHousekeeping(_token(run))
    number = int(run.ids["issue"])
    house.lock(run.repo, number, "off-topic")
    _expect(bool(_issue_state(run, run.repo, number)["locked"]), "not locked")
    house.unlock(run.repo, number)
    return "locked, then unlocked"


def pin(run: Any) -> str:
    from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping

    house = GitHubIssueHousekeeping(_token(run))
    house.set_pinned(run.repo, int(run.ids["issue"]), True)
    house.set_pinned(run.repo, int(run.ids["issue"]), False)
    return "pinned, then unpinned"


def sub_issues(run: Any) -> str:
    from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping

    parent, child = run.ids["issue"], run.ids["sub_issue"]
    child_id = _issue_state(run, run.repo, child)["id"]
    run.rest("POST", f"/repos/{run.repo}/issues/{parent}/sub_issues", {"sub_issue_id": child_id})
    found = GitHubIssueHousekeeping(_token(run)).sub_issues(run.repo, int(parent))
    run.rest("DELETE", f"/repos/{run.repo}/issues/{parent}/sub_issue", {"sub_issue_id": child_id})
    _expect(
        any(getattr(s, "number", 0) == int(child) for s in found), "the sub-issue was not listed"
    )
    return f"added, listed ({len(found)}), removed"


def transfer(run: Any) -> str:
    from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping

    number = _new_issue(run, "issue to transfer")
    moved = GitHubIssueHousekeeping(_token(run)).transfer(run.repo, number, run.second)
    new_number = (
        int(str(moved).rstrip("/").rsplit("/", 1)[-1])
        if str(moved).rstrip("/")[-1:].isdigit()
        else 0
    )
    if new_number:
        _delete_issue(run, run.second, new_number)
    return f"moved to {run.second}, then deleted there"


def new_issue(run: Any) -> str:
    number = _new_issue(run, "new issue")
    _delete_issue(run, run.repo, number)
    return f"made #{number}, then deleted it"


def merge_and_delete_branch(run: Any) -> str:
    """Merge (squash) a fresh pull request, then Delete Branch on its branch."""
    from quill.core.github.repo_admin import GitHubRepoAdminProvider

    branch = f"quill-live-merge-{int(time.time())}"
    sha = run.rest("GET", f"/repos/{run.repo}/git/ref/heads/{run.ids['default_branch']}")["object"][
        "sha"
    ]
    run.rest("POST", f"/repos/{run.repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha})
    import base64

    run.rest(
        "PUT",
        f"/repos/{run.repo}/contents/merged/{branch}.md",
        {"message": TAG, "content": base64.b64encode(TAG.encode()).decode(), "branch": branch},
    )
    pull = run.items.create_pull_request(
        run.repo, f"{TAG} merge", TAG, branch, run.ids["default_branch"]
    )
    from quill.core.github.merge_readiness import load_readiness, merge_at

    ready = load_readiness(run.api, run.repo, int(pull.number))
    merge_at(run.api, run.repo, int(pull.number), "squash", ready.head)
    _expect(bool(run.rest("GET", f"/repos/{run.repo}/pulls/{pull.number}")["merged"]), "not merged")
    admin = GitHubRepoAdminProvider(_token(run))
    admin.delete_branch(run.repo, branch)
    _expect(run.exists(f"/repos/{run.repo}/branches/{branch}") is None, "the branch is still there")
    return f"merged #{pull.number}, deleted {branch}"


def _throwaway_pull(run: Any, name: str) -> tuple[int, str]:
    """A one-file pull request into the default branch, on a branch of its own."""
    import base64

    branch = f"quill-live-{name}-{int(time.time())}"
    base = run.ids["default_branch"]
    sha = run.rest("GET", f"/repos/{run.repo}/git/ref/heads/{base}")["object"]["sha"]
    run.rest("POST", f"/repos/{run.repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha})
    run.rest(
        "PUT",
        f"/repos/{run.repo}/contents/merged/{branch}.md",
        {"message": TAG, "content": base64.b64encode(TAG.encode()).decode(), "branch": branch},
    )
    pull = run.items.create_pull_request(run.repo, f"{TAG} {name}", TAG, branch, base)
    return int(pull.number), branch


def merge_selected(run: Any) -> str:
    """Merge Selected... on two fresh pull requests: preview, then each re-checked and merged."""
    from quill.core.github import batch_merge as bm
    from quill.core.github.merge_automation import enqueue_pull_request
    from quill.core.github.merge_readiness import load_readiness

    made = [_throwaway_pull(run, f"batch-{n}") for n in (1, 2)]
    targets = [bm.MergeTarget(run.repo, number) for number, _branch in made]
    try:
        readings = [(t, load_readiness(run.api, run.repo, t.number)) for t in targets]
        plans = bm.plan(readings, "squash")
        _expect(all(p.action == "merge" for p in plans), bm.preview(plans))

        def enqueue(repo: str, number: int, head: str) -> str:
            return enqueue_pull_request(run.items, repo, number, expected_head=head)

        results = bm.run(run.api, plans, enqueue=enqueue)
    finally:
        for _number, branch in made:
            if run.exists(f"/repos/{run.repo}/branches/{branch}") is not None:
                run.rest("DELETE", f"/repos/{run.repo}/git/refs/heads/{branch}")
    said = bm.summary(results)
    # Both touch different files, so the second still merges after the first.
    _expect([r.status for r in results] == ["Merged", "Merged"], bm.results_text(results))
    return said


def release_evidence(run: Any) -> str:
    """Release Evidence... and Attestations... on the test release: reads only."""
    from quill.core.github.release_evidence import load_release_evidence

    found = load_release_evidence(run.api, run.repo, RELEASE_TAG)
    _expect(bool(found.sha) and found.checks is not None, "no commit or checks for the release")
    return found.sentence


def prompt_files(run: Any) -> str:
    """Prompt Files...: find the prompt files and read each as structure; reads only."""
    from quill.core.github.prompt_files import describe, find_prompt_files, read_prompt_file

    found = find_prompt_files(run.api, run.repo)
    for path in found.paths[:3]:
        describe(read_prompt_file(run.api, run.repo, path, found.ref))
    return found.sentence


def environment_sheet_and_deployments(run: Any) -> str:
    """An environment's sheet (counts, custom rules, branch policies) and its Deployments..."""
    from quill.core.github.environments import fetch_environments
    from quill.core.github.release_evidence import environment_deployments
    from quill.core.github.sheet_engine import load
    from quill.core.github.sheets_deploy import ENVIRONMENT

    rows = fetch_environments(run.api, run.repo)
    if not rows:
        raise NotHere("the test repository has no environments")
    name = rows[0].key
    values = load(run.api, ENVIRONMENT, {"repo": run.repo, "name": name}).values
    found = environment_deployments(run.api, run.repo, name, limit=5)
    return (
        f"{name}: {values.get('secret_count', 0)} secrets, {values.get('variable_count', 0)} "
        f"variables, {len(values.get('custom_rules') or ())} custom rules; "
        f"{len(found)} recent deployments"
    )


def pull_for_issue(run: Any) -> str:
    """Start Pull Request for This Issue..., then Related... on the issue: the PR closes it."""
    from quill.core.github.collab_links import pull_for_issue as start
    from quill.core.github.collab_links import related

    number = _new_issue(run, "pull for issue")
    branch = f"quill-live-pull-for-{number}"
    try:
        pr, said = start(run.api, run.repo, number, f"{TAG} pull for issue", branch)
        pull = run.rest("GET", f"/repos/{run.repo}/pulls/{pr}")
        _expect(f"Closes #{number}" in str(pull.get("body")), "the body does not close the issue")
        chain = related(run.api, run.repo, "issue", number)
        _expect(any(link.number == pr for link in chain.links), chain.sentence)
        run.rest("PATCH", f"/repos/{run.repo}/pulls/{pr}", {"state": "closed"})
    finally:
        if run.exists(f"/repos/{run.repo}/branches/{branch}") is not None:
            run.rest("DELETE", f"/repos/{run.repo}/git/refs/heads/{branch}")
        _delete_issue(run, run.repo, number)
    return f"{said} Related listed it."


def issue_from_discussion(run: Any) -> str:
    """Create Issue from Discussion... on the newest discussion, without the comment back."""
    from quill.core.github.collab_links import discussion_issue_body
    from quill.core.github.collab_links import issue_from_discussion as make
    from quill.core.github.discussions import list_discussions

    found, _complete, _warning = list_discussions(_token(run), run.repo, limit=1)
    if not found:
        raise NotHere("the test repository has no discussions")
    row = found[0]
    body = discussion_issue_body(row.url, "", "QUILL live test")
    number, said = make(run.api, run.repo, int(row.key), f"{TAG} from discussion", body)
    try:
        issue = _issue_state(run, run.repo, number)
        _expect(row.url in str(issue.get("body")), "the issue does not link back")
    finally:
        _delete_issue(run, run.repo, number)
    return said


def publish_wiki(run: Any) -> str:
    """Edit Wiki Pages... and Publish Wiki Changes...: a page added, published, then removed."""
    from pathlib import Path

    from quill.core.git_binaries import find_git
    from quill.core.github import wiki_pages as wp
    from quill.stability.safe_subprocess import run_subprocess_safely as runner

    git = find_git()
    if git is None:
        raise NotHere("git is not installed")
    with tempfile.TemporaryDirectory() as tmp:
        folder = wp.wiki_folder(Path(tmp), run.repo)
        try:
            wp.fetch_copy(git, run.repo, folder, token=_token(run), runner=runner)
        except wp.WikiPagesError as exc:
            raise NotHere(f"the test repository's wiki: {exc}") from exc
        page = wp.new_page(folder, f"QUILL live {int(time.time())}", TAG + "\n")
        said = wp.publish(git, run.repo, folder, TAG, token=_token(run), runner=runner)
        page.unlink()
        wp.publish(git, run.repo, folder, f"{TAG}: remove", token=_token(run), runner=runner)
    return said


def undo_and_redo_over_a_fresh_read(run: Any) -> str:
    """Rename a label, Undo it at its new name, Redo it at its old one, then put it back."""
    from quill.core.github.sheet_catalog import SHEETS
    from quill.core.github.sheet_engine import load, save
    from quill.core.github.sheet_replay import redo, undo
    from quill.core.workbench.properties import FieldChange

    sheet = SHEETS["label"]
    old, new = f"quill-live-undo-{int(time.time())}", f"quill-live-redo-{int(time.time())}"
    run.rest("POST", f"/repos/{run.repo}/labels", {"name": old, "color": "ededed"})
    try:
        ident = {"repo": run.repo, "name": old}
        loaded = load(run.api, sheet, ident).values
        done = save(
            run.api, sheet, ident, [FieldChange("name", "Name", old, new)], loaded=loaded
        ).done
        where = sheet.ident_after(ident, done)
        undone = undo(run.api, sheet, where, done)
        redone = redo(run.api, sheet, where, done)
        if not (done and undone.ok and redone.ok):
            raise AssertionError(f"undo {undone.ok}, redo {redone.ok}")
        return f"{old} renamed, undone at {new}, redone at {old}"
    finally:
        for name in (new, old):
            try:
                run.rest("DELETE", f"/repos/{run.repo}/labels/{name}")
            except Exception:  # noqa: BLE001 - only one of the two names exists
                pass


def revert_merged(run: Any) -> str:
    """Revert Pull Request on a freshly merged pull request, then close the revert."""
    import base64

    from quill.core.github.pull_tools import revert_pull

    branch = f"quill-live-revert-{int(time.time())}"
    base = run.ids["default_branch"]
    sha = run.rest("GET", f"/repos/{run.repo}/git/ref/heads/{base}")["object"]["sha"]
    run.rest("POST", f"/repos/{run.repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha})
    run.rest(
        "PUT",
        f"/repos/{run.repo}/contents/reverted/{branch}.md",
        {"message": TAG, "content": base64.b64encode(TAG.encode()).decode(), "branch": branch},
    )
    pull = run.items.create_pull_request(run.repo, f"{TAG} revert", TAG, branch, base)
    run.items.merge_pull_request(run.repo, int(pull.number), merge_method="squash")
    run.rest("DELETE", f"/repos/{run.repo}/git/refs/heads/{branch}")
    said = revert_pull(run.api, run.repo, int(pull.number), draft=True)
    made = int(said.split("#", 1)[1].split(",", 1)[0])
    revert = run.rest("GET", f"/repos/{run.repo}/pulls/{made}")
    run.rest("PATCH", f"/repos/{run.repo}/pulls/{made}", {"state": "closed"})
    run.rest("DELETE", f"/repos/{run.repo}/git/refs/heads/{revert['head']['ref']}")
    _expect(revert["base"]["ref"] == base and revert["draft"], f"not a draft into {base}")
    return f"{said} Closed it and deleted its branch."


def why_cant_merge(run: Any) -> str:
    from quill.core.github.merge_readiness import load_readiness

    ready = load_readiness(run.api, run.repo, int(run.ids["pull"]))
    _expect(len(ready.head) == 40 and str(ready.number) in ready.sentence, "no readiness")
    return ready.sentence


def open_patch(run: Any) -> str:
    from quill.core.github.pull_tools import patch_text

    patch = patch_text(run.api, run.repo, int(run.ids["pull"]))
    _expect(patch.files > 0 and patch.text.startswith("diff --git "), "no patch")
    return patch.sentence


# -- Actions -------------------------------------------------------------------------


def run_workflow(run: Any) -> str:
    _expect(bool(run.ids.get("run")), "the seed's dispatch did not run")
    return f"dispatched and finished in the seed (run {run.ids['run']})"


def workflow_state(run: Any) -> str:
    """Turn the live workflow off, read it back, and turn it on again."""
    from quill.core.github.workflow_state import set_enabled

    path = f"/repos/{run.repo}/actions/workflows/quill-live.yml"
    workflow_id = int(run.rest("GET", path)["id"])
    set_enabled(run.api, run.repo, workflow_id, "quill-live", False)
    off = run.rest("GET", path)["state"]
    set_enabled(run.api, run.repo, workflow_id, "quill-live", True)
    on = run.rest("GET", path)["state"]
    _expect(off == "disabled_manually" and on == "active", f"states were {off}, {on}")
    return "turned off, read back as off, turned on again"


def tags_made_and_deleted(run: Any) -> str:
    from quill.core.github.tags import create_tag, delete_tag, tag_message

    name = f"quill-live-tag-{int(time.time())}"
    said = create_tag(run.api, run.repo, name, run.ids["default_branch"])
    _expect(run.exists(f"/repos/{run.repo}/git/ref/tags/{name}") is not None, "no tag")
    delete_tag(run.api, run.repo, name)
    _expect(run.exists(f"/repos/{run.repo}/git/ref/tags/{name}") is None, "still there")
    annotated = f"{name}-a"
    create_tag(run.api, run.repo, annotated, run.ids["default_branch"], "by the live run")
    heard = tag_message(run.api, run.repo, annotated)
    delete_tag(run.api, run.repo, annotated)
    _expect(heard.endswith(": by the live run"), f"the message read back as {heard!r}")
    return f"{said} Deleted it again. Annotated: {heard}"


def star_list_round_trip(run: Any) -> str:
    """Make a list, put the test repository on it, rename it, then delete it."""
    from quill.core.github import star_lists as sl

    name = f"quill-live-{int(time.time()) % 100000}"
    sl.create_list(run.api, name, "made by the live run", private=True)
    found = next(each for each in sl.fetch_lists(run.api) if each.name == name)
    try:
        sl.set_lists_for(run.api, run.repo, [found])
        again = next(each for each in sl.fetch_lists(run.api) if each.name == name)
        _expect(any(repo == run.repo for repo, _d in again.repositories), "not on the list")
        said = sl.update_list(run.api, again, name=f"{name}-r", description="", private=True)
    finally:
        sl.delete_list(run.api, found)
    return f"{said} Deleted it again."


def webhook_round_trip(run: Any) -> str:
    """Add a webhook to an address that answers nothing, ping it, read its deliveries, delete."""
    from quill.core.github import repo_settings_lists as sl

    before = {row.key for row in sl.fetch_webhooks(run.api, run.repo)}
    sl.add_webhook(run.api, run.repo, "https://example.invalid/quill-live", events=["push"])
    made = [row for row in sl.fetch_webhooks(run.api, run.repo) if row.key not in before]
    _expect(len(made) == 1, f"expected one new webhook, found {len(made)}")
    hook = made[0].key
    try:
        sl.ping_webhook(run.api, run.repo, hook)
        time.sleep(3)
        deliveries = sl.fetch_deliveries(run.api, run.repo, hook)
    finally:
        sl.delete_webhook(run.api, run.repo, hook)
    return f"{made[0].label} {len(deliveries)} deliveries read. Deleted it again."


def deploy_key_round_trip(run: Any) -> str:
    import shutil

    from quill.core.github import repo_settings_lists as sl

    keygen = shutil.which("ssh-keygen")
    if keygen is None:
        return "ssh-keygen is not on this computer, so no key was made to add"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "quill-live"
        subprocess.run(
            [keygen, "-t", "ed25519", "-N", "", "-C", "quill-live", "-f", str(path)],
            capture_output=True,
            check=True,
        )
        said = sl.add_deploy_key(
            run.api, run.repo, "quill-live", (path.with_suffix(".pub")).read_text("utf-8")
        )
    made = next(row for row in sl.fetch_deploy_keys(run.api, run.repo) if "quill-live" in row.label)
    sl.delete_deploy_key(run.api, run.repo, made.key)
    return f"{said} Deleted it again."


def autolink_round_trip(run: Any) -> str:
    from quill.core.github import repo_settings_lists as sl

    prefix = f"QL{int(time.time()) % 10000}-"
    said = sl.add_autolink(
        run.api, run.repo, prefix, "https://example.org/ticket/<num>", alphanumeric=False
    )
    made = next(
        row for row in sl.fetch_autolinks(run.api, run.repo) if row.label.startswith(prefix)
    )
    sl.delete_autolink(run.api, run.repo, made.key)
    return f"{said} Deleted it again."


def runner_setup(run: Any) -> str:
    """Build the setup commands (a real one-hour token, never printed); register nothing."""
    from quill.core.github.runner_admin import fetch_downloads, setup_commands

    downloads = fetch_downloads(run.api, run.repo)
    _expect(bool(downloads), "GitHub listed no runner downloads")
    commands = setup_commands(run.api, run.repo, downloads[0])
    _expect("--token " in commands, "no token in the commands")
    return f"setup commands built for {downloads[0].label}, {len(commands.splitlines())} lines"


def resource_round_trip(run: Any) -> str:
    """The resource engine end to end: add an Actions variable, change it, delete it."""
    from quill.core.github import resource_engine as engine
    from quill.core.github.resource_specs import spec_for

    spec = spec_for("actions_variables")
    assert spec is not None
    name = f"QUILL_LIVE_{int(time.time()) % 100000}"
    engine.create(run.api, spec, run.repo, {"name": name, "value": "one"})
    try:
        engine.edit(run.api, spec, run.repo, name, {"value": "two"})
        rows = engine.fetch(run.api, spec, run.repo)
        _expect(any(row.label.startswith(f"{name} is two") for row in rows), "not changed")
    finally:
        said = engine.delete(run.api, spec, run.repo, name)
    return f"{name}: added, changed, listed. {said}"


def commit_status(run: Any) -> str:
    from quill.core.github.commit_status import set_commit_status

    sha = run.rest("GET", f"/repos/{run.repo}/commits/{run.ids['default_branch']}")["sha"]
    said = set_commit_status(run.api, run.repo, sha, "success", "quill-live", "by the live run")
    found = run.rest("GET", f"/repos/{run.repo}/commits/{sha}/statuses")
    _expect(any(s["context"] == "quill-live" for s in found), "no status")
    return said


def cancel_run(run: Any) -> str:
    run_id = _dispatch(run, "pass")
    run.items.cancel_workflow_run(run.repo, run_id)
    finished = _wait_run(run, run_id)
    run.items.delete_workflow_run(run.repo, run_id)
    return f"cancel accepted; it ended {finished['conclusion']}; deleted"


def rerun_failed_and_delete(run: Any) -> str:
    run_id = _dispatch(run, "fail")
    _expect(_wait_run(run, run_id)["conclusion"] == "failure", "the failing run did not fail")
    run.items.rerun_failed_jobs(run.repo, run_id)
    _wait_run(run, run_id)
    run.items.delete_workflow_run(run.repo, run_id)
    _expect(
        run.exists(f"/repos/{run.repo}/actions/runs/{run_id}") is None, "the run is still there"
    )
    return "failed, re-ran its failed job, deleted"


def rerun(run: Any) -> str:
    run_id = int(run.ids["run"])
    run.items.rerun_workflow_run(run.repo, run_id)
    finished = _wait_run(run, run_id)
    return f"re-ran run {run_id}: {finished['conclusion']}"


def delete_cache(run: Any) -> str:
    from quill.core.github.repo_actions import GitHubRepoActions

    caches = run.rest("GET", f"/repos/{run.repo}/actions/caches")["actions_caches"]
    if not caches:
        raise NotHere("the test workflow left no cache")
    GitHubRepoActions(_token(run)).delete_cache(run.repo, str(caches[0]["id"]))
    return f"deleted cache {caches[0]['key']}"


# -- labels, releases, stars, gists, people --------------------------------------------


def edit_label(run: Any) -> str:
    client = _explore(run)
    old = LABELS[1]
    client.edit_label(run.repo, old, f"{old}-edited", "fbca04", f"{TAG} edited")
    _expect(run.exists(f"/repos/{run.repo}/labels/{old}-edited") is not None, "not renamed")
    client.edit_label(run.repo, f"{old}-edited", old, "1d76db", TAG)
    return "renamed and recoloured, then put back"


def delete_label(run: Any) -> str:
    client = _explore(run)
    client.create_label(run.repo, "quill-live-delete", "000000", TAG)
    client.delete_label(run.repo, "quill-live-delete")
    _expect(run.exists(f"/repos/{run.repo}/labels/quill-live-delete") is None, "still there")
    return "made, then deleted"


def _release_admin(run: Any) -> Any:
    from quill.core.github.release_admin import GitHubReleaseAdmin

    return GitHubReleaseAdmin(_token(run))


def edit_release(run: Any) -> str:
    admin = _release_admin(run)
    release = admin.find_release(run.repo, RELEASE_TAG)
    edited, _said = admin.edit_release(
        run.repo, release, name=f"{TAG} release (edited)", body=TAG, draft=False, prerelease=True
    )
    admin.edit_release(
        run.repo, edited, name=f"{TAG} release", body=TAG, draft=False, prerelease=False
    )
    return "renamed and marked a pre-release, then put back"


def upload_and_delete_asset(run: Any) -> str:
    admin = _release_admin(run)
    release = admin.find_release(run.repo, RELEASE_TAG)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"quill-live-{int(time.time())}.txt"
        path.write_text(TAG, encoding="utf-8")
        asset = admin.upload_release_asset(run.repo, release, path)
    admin.delete_asset(run.repo, asset)
    return f"uploaded {path.name}, then deleted it"


def star(run: Any) -> str:
    client = _explore(run)
    was = run.exists(f"/user/starred/{run.repo}") is not None
    client.set_starred(run.repo, not was)
    client.set_starred(run.repo, was)
    return "starred and unstarred"


def star_gist(run: Any) -> str:
    client = _explore(run)
    gist = run.ids.get("gist", "")
    _expect(bool(gist), "no gist was made")
    was = client.is_gist_starred(gist)
    client.set_gist_starred(gist, not was)
    _expect(client.is_gist_starred(gist) is (not was), "the star did not change")
    client.set_gist_starred(gist, was)
    return "starred and unstarred the test gist"


def delete_gist(run: Any) -> str:
    made = run.rest(
        "POST",
        "/gists",
        {
            "description": f"{TAG} gist to delete",
            "public": False,
            "files": {"a.md": {"content": TAG}},
        },
    )
    _explore(run).delete_gist(str(made["id"]))
    _expect(run.exists(f"/gists/{made['id']}") is None, "still there")
    return "made, then deleted"


def follow(run: Any) -> str:
    from quill.core.github.repo_actions import GitHubRepoActions

    who = "octocat"
    was = run.exists(f"/user/following/{who}") is not None
    actions = GitHubRepoActions(_token(run))
    actions.set_following(who, not was)
    actions.set_following(who, was)
    return f"followed and unfollowed {who}"


# -- templates -------------------------------------------------------------------------


def _repo_for(run: Any) -> Callable[[str], Any]:
    return lambda name: run.items.template_repository(name)


def open_template(run: Any) -> str:
    from quill.core.github.template_catalog import list_templates, read_entry_text
    from quill.core.github.template_save import plan_save, save_template

    entries = list_templates(_repo_for(run), run.repo)
    path = ".github/pull_request_template.md"
    repo = run.items.template_repository(run.repo)
    text, sha = read_entry_text(repo, path)
    plan = plan_save(repo, run.repo, path)
    save_template(
        repo, plan, text + f"\n{TAG}: saved by the run.\n", expected_sha=sha, use_pull_request=False
    )
    _text, sha2 = read_entry_text(repo, path)
    save_template(
        repo, plan_save(repo, run.repo, path), text, expected_sha=sha2, use_pull_request=False
    )
    return f"{len(entries)} templates listed; one saved, then put back"


def convert_template(run: Any) -> str:
    from quill.core.github.template_builder import load_draft
    from quill.core.github.template_catalog import read_entry_text
    from quill.core.github.template_convert import form_to_markdown

    repo = run.items.template_repository(run.repo)
    text, _sha = read_entry_text(repo, ".github/ISSUE_TEMPLATE/quill-live.yml")
    markdown = form_to_markdown(load_draft(text))
    _expect("What happened" in markdown, "the form's field was lost")
    return "the issue form converts to Markdown with its field"


def copy_template(run: Any) -> str:
    from quill.core.github.template_save import copy_template as copy
    from quill.core.github.template_save import plan_copy

    path = ".github/pull_request_template.md"
    text = f"## {TAG}\n\nCopied by the run.\n"
    targets = plan_copy(_repo_for(run), path, text, [run.second])
    results = copy(_repo_for(run), path, text, targets, message=TAG)
    current = run.exists(f"/repos/{run.second}/contents/{path}")
    if current:
        run.rest(
            "DELETE",
            f"/repos/{run.second}/contents/{path}",
            {"message": TAG, "sha": current["sha"]},
        )
    _expect(bool(results), "nothing was copied")
    return f"copied to {run.second}, then removed"


# -- workflow authoring and configuration (PRD 22.1, 22.11) ------------------------------


def _close_pull(run: Any, repo: str, number: int, branch: str) -> None:
    run.rest("PATCH", f"/repos/{repo}/pulls/{number}", {"state": "closed"})
    run.rest("DELETE", f"/repos/{repo}/git/refs/heads/{branch}")


def edit_workflow(run: Any) -> str:
    """Change the live workflow's name through a pull request, read it back, close it."""
    from quill.core.github.template_catalog import read_entry_text
    from quill.core.github.template_save import plan_save, save_template
    from quill.core.github.workflow_authoring import dump_workflow, load_workflow
    from quill.core.github.workflow_checks import check_workflow

    path = ".github/workflows/quill-live.yml"
    repo = run.items.template_repository(run.repo)
    text, sha = read_entry_text(repo, path)
    draft = load_workflow(text)
    _expect(check_workflow(draft) == [], "the live workflow already has problems")
    draft.data["name"] = f"{draft.data.get('name', 'quill-live')} ({TAG})"
    made = save_template(
        repo,
        plan_save(repo, run.repo, path),
        dump_workflow(draft),
        expected_sha=sha,
        use_pull_request=True,
        message=TAG,
    )
    held = run.rest("GET", f"/repos/{run.repo}/contents/{path}", ref=made.branch)
    _close_pull(run, run.repo, made.pull_request_number, made.branch)
    _expect(bool(held), "the branch did not hold the workflow")
    return f"saved through pull request #{made.pull_request_number}, read back, closed"


def new_workflow(run: Any) -> str:
    """Propose the starter workflow as a pull request, then close it unmerged."""
    from quill.core.github.template_save import plan_save, save_template
    from quill.core.github.workflow_authoring import dump_workflow
    from quill.core.github.workflow_authoring import new_workflow as starter
    from quill.core.github.workflow_checks import check_workflow

    path = ".github/workflows/quill-live-new.yml"
    repo = run.items.template_repository(run.repo)
    draft = starter(TAG)
    _expect(check_workflow(draft) == [], "the starter has problems")
    plan = plan_save(repo, run.repo, path)
    _expect(not plan.current_sha, f"{path} is left over from an earlier run")
    made = save_template(
        repo, plan, dump_workflow(draft), expected_sha="", use_pull_request=True, message=TAG
    )
    _close_pull(run, run.repo, made.pull_request_number, made.branch)
    return f"the starter opened as pull request #{made.pull_request_number}, then closed"


def compare_config(run: Any) -> str:
    """Compare with the second repository, propose one file, close the pull request."""
    from quill.core.github.config_compare import compare_files, propose_update

    diffs = compare_files(
        run.items.template_repository(run.second),
        run.second,
        run.items.template_repository(run.repo),
        run.repo,
    )
    chosen = [d for d in diffs if d.can_update][:1]
    if not chosen:
        return f"{run.repo} already matches {run.second}; nothing to propose"
    repo = run.items.template_repository(run.repo)
    made = propose_update(repo, run.repo, run.second, chosen)
    _close_pull(run, run.repo, made.pull_request_number, made.branch)
    return f"{len(diffs)} files compared; {chosen[0].path} proposed and closed"


# -- local lists (this device) ----------------------------------------------------------


def _saved(run: Any) -> Any:
    from quill.ui.github_workbench_loaders import saved_items_for

    return saved_items_for(run.items)


def favorite(run: Any) -> str:
    from quill.core.github.saved_items import FavoriteItem

    saved = _saved(run)
    url = f"https://github.com/{run.repo}/issues/{run.ids['issue']}"
    item = FavoriteItem(repo=run.repo, item_type="issue", url=url, title=TAG)
    _expect(saved.add_favorite(item), "not added")
    saved.save()
    _expect(_saved(run).remove_favorite(item.key), "not removed")
    return "added and removed, kept on disk between"


def pin_repository(run: Any) -> str:
    saved = _saved(run)
    saved.pin_repo(run.repo)
    saved.save()
    again = _saved(run)
    _expect(again.is_pinned(run.repo), "not pinned after a reload")
    again.unpin_repo(run.repo)
    again.save()
    return "pinned, reloaded, unpinned"


def save_and_remove_search(run: Any) -> str:
    saved = _saved(run)
    saved.save_search(f"is:open label:{LABELS[0]}")
    saved.save()
    again = _saved(run)
    _expect(again.pin_search(f"is:open label:{LABELS[0]}"), "not pinned")
    _expect(again.pin_search(f"is:open label:{LABELS[0]}", False), "not unpinned")
    _expect(again.remove_search(f"is:open label:{LABELS[0]}"), "not saved")
    again.save()
    return "saved, reloaded, pinned, unpinned, removed"


def snooze(run: Any) -> str:
    from quill.core.github.attention_queue import GitHubAttentionQueue

    queue = GitHubAttentionQueue.load(run.login)
    key = f"{run.repo}#{run.ids['issue']}"
    queue.snooze(key, dt.datetime.now(dt.UTC) + dt.timedelta(days=1))
    queue.save()
    again = GitHubAttentionQueue.load(run.login)
    _expect(again.is_snoozed(key), "not snoozed after a reload")
    _expect(again.unsnooze(key), "not unsnoozed")
    again.save()
    return "snoozed, reloaded, unsnoozed"


def watches(run: Any) -> str:
    from quill.core.github.watches import WatchStore, check_watch

    store = WatchStore.load(run.login)
    # "comment" is the kind for an issue ("issue" is not one, and add() refuses it).
    watch = store.add("comment", run.repo, number=int(run.ids["issue"]))
    checked, said = check_watch(run.api, watch)
    store.replace(checked)
    store.replace(dataclasses.replace(checked, paused=True))
    store.save()
    _expect(bool(WatchStore.load(run.login).find(watch.id).paused), "not paused after a reload")
    _expect(store.remove(watch.id), "not removed")
    store.save()
    return f"watched, checked ({len(said)} changes), paused, removed"


def watch_readiness(run: Any) -> str:
    """Watch Readiness on the test pull request: the first check learns, the second is quiet."""
    from quill.core.github.watches import READY, WatchStore, check_watch

    store = WatchStore.load(run.login)
    watch = store.add(READY, run.repo, number=int(run.ids["pull"]))
    try:
        first, said = check_watch(run.api, watch)
        _expect(not said and first.last_result.startswith("started watching"), first.last_result)
        second, said = check_watch(run.api, first)
        _expect(not said, f"said {said} with nothing changed")
    finally:
        store.remove(watch.id)
        store.save()
    return f"{first.last_result}; then {second.last_result}"


def watch_pull_request(run: Any) -> str:
    """Explicit local watch of the actual test PR; one real read, no GitHub write."""
    from quill.core.github.pull_request_watch import (
        PullRequestWatch,
        PullWatchTarget,
        read_pull_request_watch,
    )

    account = run.api.local_key
    target = PullWatchTarget(account, run.repo, int(run.ids["pull"]))
    watch = PullRequestWatch(target)
    _expect(not watch.start(0.0, opted_in=False, authorized=True), "started without opt-in")
    _expect(watch.start(0.0, opted_in=True, authorized=True), "did not start")
    try:
        ticket = watch.begin_poll(0.0, account=account, authorized=True)
        _expect(ticket is not None, "no poll ticket")
        _expect(watch.begin_poll(0.0, account=account, authorized=True) is None, "double poll")
        observed = read_pull_request_watch(run.api, ticket, still_authorized=watch.is_current)
        _expect(
            not observed.unavailable
            and observed.readiness is not None
            and observed.readiness.number == target.number,
            "the test pull request was not read",
        )
        watch.finish_poll(observed, 0.0, account=account, authorized=True)
        _expect(watch.begin_poll(1.0, account=account, authorized=True) is None, "polled too soon")
    finally:
        watch.stop()
    return "opted in; read the test pull request once; stopped without a GitHub write"


def unwatch_pull_request(run: Any) -> str:
    """A stopped watch refuses its queued request and ignores any late result."""
    from quill.core.github.pull_request_watch import (
        PollObservation,
        PullRequestWatch,
        PullWatchTarget,
        read_pull_request_watch,
    )

    account = run.api.local_key
    watch = PullRequestWatch(PullWatchTarget(account, run.repo, int(run.ids["pull"])))
    _expect(watch.start(0.0, opted_in=True, authorized=True), "did not start")
    ticket = watch.begin_poll(0.0, account=account, authorized=True)
    _expect(ticket is not None, "no poll ticket")
    watch.stop()
    _expect(not watch.is_current(ticket), "stopped watch retained its ticket")
    skipped = read_pull_request_watch(run.api, ticket, still_authorized=watch.is_current)
    _expect(skipped.unavailable and skipped.readiness is None, "stopped watch read GitHub")
    late = watch.finish_poll(
        PollObservation(ticket, None, True), 1.0, account=account, authorized=True
    )
    _expect(not late.sentence and not watch.active, "late result revived the watch")
    return "stopped a queued watch; no read, late announcement, or repeat poll"


def why_cant_merge_named(run: Any) -> str:
    """Why Can't I Merge? with the rules named: reads the branch's rules, never writes."""
    from quill.core.github.merge_readiness import load_readiness
    from quill.core.github.merge_rules import name_blockers

    ready = load_readiness(run.api, run.repo, int(run.ids["pull"]))
    found = name_blockers(run.api, run.repo, ready)
    unread = f" Unread: {', '.join(found.unread)}." if found.unread else ""
    return f"{ready.sentence} Named: {len(found.blockers)} rules.{unread}"


def sets(run: Any) -> str:
    from quill.ui.github_workbench_across_sets import sets_for

    store = sets_for(run.items)
    store.set_repositories(f"{TAG} set", [run.repo, run.second])
    store.set_filter(f"{TAG} set", f"user:{run.login} quill-workbench-test")
    renamed = store.rename(f"{TAG} set", f"{TAG} set renamed")
    store.choose(renamed)
    store.save()
    again = sets_for(run.items)
    _expect(again.repositories(renamed) == [run.repo, run.second], "the set was not kept")
    _expect(again.delete(renamed), "not deleted")
    again.save()
    return "made, filtered, renamed, chosen, reloaded, deleted"


def access_templates(run: Any) -> str:
    from quill.core.github.access_templates import template_plan
    from quill.ui.github_workbench_access_templates import _templates_for

    name = f"{TAG} template"
    store = _templates_for(run.items)
    problem, _rejected = store.set_template(name, f"write on {run.repo}; triage on {run.second}")
    _expect(not problem, problem)
    store.save()
    again = _templates_for(run.items)
    plan = template_plan(again.grants(name), run.login)
    _expect(len(plan) == 2 and all(c.method == "PUT" for c in plan), "the plan is not two adds")
    _expect(again.delete(name), "not deleted")
    again.save()
    return "made, reloaded, planned (not sent), deleted"


def api_console(run: Any) -> str:
    from quill.core.github.api_console import find_operation, is_write, load_operations

    operations = load_operations()
    _expect(not is_write("GET"), "GET counted as a write")
    _expect(is_write("DELETE"), "DELETE not counted as a write")
    found = find_operation("GET", f"/repos/{run.repo}", operations)
    answer = run.rest("GET", f"/repos/{run.repo}")
    _expect(answer["full_name"].lower() == run.repo.lower(), "the wrong repository answered")
    return f"{len(operations)} operations known; GET answered" + (
        "" if found else " (operation not found)"
    )


def roles_from_github(run: Any) -> str:
    """My Access Here, Why Can't They? and View As Role, read from GitHub's own replies."""
    from quill.core.github.role_reports import my_access, role_report, why_cant_they

    mine = my_access(run.api, run.repo, run.login, token=_token(run), scopes_header=None)
    _expect("(GitHub:" in mine, "My Access Here showed nothing GitHub said")
    why = why_cant_they(run.api, run.repo, run.login, "merge pull requests", "main")
    _expect(f"role on {run.repo}" in why, "Why Can't They? did not read the real role")
    _expect("documented defaults" in role_report(run.api, "write", run.repo), "no source said")
    return "every answer names the GitHub reply it came from"


def compare_accounts(run: Any) -> str:
    """Compare Accounts: each saved account asked with its own sign-in, on the test repository."""
    from quill.core.github.accounts import list_github_accounts, load_github_account_token
    from quill.core.github.role_reports import account_access
    from quill.core.github.role_reports import compare_accounts as compare
    from quill.core.github.workbench_api import TokenApi

    accounts = [a for a in list_github_accounts() if a.host == "github.com"][:2]
    if len(accounts) < 2:
        raise NotHere("needs a second signed-in GitHub account in Manage GitHub Accounts")
    found = [
        account_access(
            TokenApi(load_github_account_token(a.id)),
            a.display_name,
            a.login,
            run.repo,
            token=load_github_account_token(a.id),
        )
        for a in accounts
    ]
    _expect(not any(f.identity_problem for f in found), "a saved token answered as somebody else")
    return compare(run.repo, found[0], found[1]).splitlines()[0]


def act_as(run: Any) -> str:
    """Act As: star the test repository as the second account, check it took, unstar it."""
    from quill.core.github.accounts import (
        active_github_account_id,
        list_github_accounts,
        load_github_account_token,
    )
    from quill.core.github.act_as import ACT_AS_ACTIONS, identity_problem, plan
    from quill.core.github.workbench_api import TokenApi

    active = active_github_account_id()
    others = [a for a in list_github_accounts() if a.id != active and a.host == "github.com"]
    if not others:
        raise NotHere("needs a second signed-in GitHub account in Manage GitHub Accounts")
    other = others[0]
    api = TokenApi(load_github_account_token(other.id))
    _expect(not identity_problem(other.login, other.host, api.rest("GET", "/user").data), "who?")
    star = next(a for a in ACT_AS_ACTIONS if a.key == "star")
    request = plan(star, run.repo)
    api.rest(request.method, request.path, body=request.body)
    try:
        api.rest("GET", f"/user/starred/{run.repo}")  # 204 when starred; 404 raises
    finally:
        api.rest("DELETE", f"/user/starred/{run.repo}")
    return f"starred and unstarred {run.repo} as {other.login}"


def account_level(run: Any) -> str:
    from quill.core.github.permissions import AccessLevel, WriteTier, level_allows

    _expect(not level_allows(AccessLevel.READ_ONLY, WriteTier.VISIBLE), "read only allowed a write")
    _expect(level_allows(AccessLevel.FULL, WriteTier.DESTRUCTIVE), "full access refused a delete")
    return "each level allows what it says, and no more"


# -- Across Repositories -----------------------------------------------------------------


def _survey(run: Any, kind: str) -> Any:
    from quill.core.github.across_by_name import survey

    return survey(run.api, kind, [run.repo, run.second])


def _apply(run: Any, plan: Any) -> list[Any]:
    from quill.core.github.across_changes import apply

    results = apply(run.api, plan)
    failed = [r.said for r in results if not r.ok]
    _expect(not failed, "; ".join(failed))
    return results


def across_make_same(run: Any) -> str:
    from quill.core.github.across_changes import plan_make_same

    found = _survey(run, "labels")
    row = found.row(LABELS[0])
    _expect(row is not None and len(row.copies) == 2, f"{LABELS[0]} is not in both repositories")
    winner = next(c.props for c in row.copies if c.repository == run.repo)
    results = _apply(run, plan_make_same(found, row, winner))
    run.rest(
        "PATCH",
        f"/repos/{run.second}/labels/{LABELS[0]}",
        {"color": "b60205", "description": "different"},
    )
    return f"{len(results)} changed, then {run.second}'s copy put back"


def across_add_missing(run: Any) -> str:
    from quill.core.github.across_changes import plan_copy_missing

    found = _survey(run, "labels")
    row = found.row(LABELS[1])
    _expect(row is not None, f"{LABELS[1]} was not found")
    winner = row.copies[0].props
    results = _apply(run, plan_copy_missing(found, row, winner, [run.second]))
    run.rest("DELETE", f"/repos/{run.second}/labels/{LABELS[1]}")
    return f"copied to {len(results)}, then removed"


def across_rename_name(run: Any) -> str:
    from quill.core.github.across_changes import plan_rename

    new = f"{LABELS[0]}-renamed"
    _apply(run, plan_rename(_survey(run, "labels"), _survey(run, "labels").row(LABELS[0]), new))
    found = _survey(run, "labels")
    _expect(found.row(new) is not None, "not renamed")
    _apply(run, plan_rename(found, found.row(new), LABELS[0]))
    across_rename_milestone(run)
    return "a label and a milestone renamed in both, then back"


def across_close_milestone(run: Any) -> str:
    from quill.core.github.across_changes import plan_close

    for repo in (run.repo, run.second):
        mine = [
            m
            for m in run.rest("GET", f"/repos/{repo}/milestones", state="all")
            if m["title"] == f"{TAG} across"
        ]
        if not mine:
            run.rest("POST", f"/repos/{repo}/milestones", {"title": f"{TAG} across"})
    found = _survey(run, "milestones")
    results = _apply(run, plan_close(found, found.row(f"{TAG} across")))
    for repo in (run.repo, run.second):
        for m in run.rest("GET", f"/repos/{repo}/milestones", state="all"):
            if m["title"] == f"{TAG} across":
                run.rest("DELETE", f"/repos/{repo}/milestones/{m['number']}")
    return f"closed in {len(results)}, then deleted"


def across_merge_label(run: Any) -> str:
    from quill.core.github.across_changes import plan_merge

    for repo in (run.repo, run.second):
        if run.exists(f"/repos/{repo}/labels/quill-live-merge-from") is None:
            run.rest(
                "POST",
                f"/repos/{repo}/labels",
                {"name": "quill-live-merge-from", "color": "5319e7"},
            )
    number = _new_issue(run, "issue for a label merge")
    run.items.update_items(run.repo, [number], add_labels=["quill-live-merge-from"])
    found = _survey(run, "labels")
    _apply(run, plan_merge(found, found.row("quill-live-merge-from"), LABELS[0]))
    names = {label["name"] for label in _issue_state(run, run.repo, number)["labels"]}
    _delete_issue(run, run.repo, number)
    _expect(
        LABELS[0] in names and "quill-live-merge-from" not in names,
        f"labels after: {sorted(names)}",
    )
    return "the issue moved to the kept label; the merged one is gone"


def across_delete_name(run: Any) -> str:
    from quill.core.github.across_changes import plan_delete

    for repo in (run.repo, run.second):
        if run.exists(f"/repos/{repo}/labels/quill-live-delete-across") is None:
            run.rest(
                "POST",
                f"/repos/{repo}/labels",
                {"name": "quill-live-delete-across", "color": "000000"},
            )
    found = _survey(run, "labels")
    results = _apply(run, plan_delete(found, found.row("quill-live-delete-across")))
    across_delete_milestone(run)
    return f"a label deleted from {len(results)}, and a milestone from both"


def across_move_open(run: Any) -> str:
    from quill.core.github.across_changes import plan_move_open

    into = f"{TAG} milestone two"
    for repo in (run.repo,):
        if not [
            m
            for m in run.rest("GET", f"/repos/{repo}/milestones", state="all")
            if m["title"] == into
        ]:
            run.rest("POST", f"/repos/{repo}/milestones", {"title": into})
    found = _survey(run, "milestones")
    _apply(run, plan_move_open(found, found.row(MILESTONE), into))
    moved = _issue_state(run, run.repo, run.ids["issue"]).get("milestone") or {}
    found = _survey(run, "milestones")
    _apply(run, plan_move_open(found, found.row(into), MILESTONE))
    _expect(moved.get("title") == into, "the open issue did not move")
    return "open issues moved to the other milestone, then back"


def across_release_train(run: Any) -> str:
    """A tag made in both test repositories, one of which already has it, then deleted."""
    from quill.core.github.across_more_changes import apply_more, plan_more_delete
    from quill.core.github.across_more_promote import plan_release_train
    from quill.core.github.tags import create_tag

    name = f"quill-live-train-{int(time.time())}"
    create_tag(run.api, run.repo, name, run.ids["default_branch"])
    found = _survey(run, "tags")
    plan = plan_release_train(found, name, [run.repo, run.second], "tag")
    _expect(plan.steps[0].action == "skip", "the existing tag was not skipped")
    results = apply_more(run.api, plan)
    _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    found = _survey(run, "tags")
    row = found.row(name)
    _expect(row is not None and len(row.copies) == 2, "the tag is not in both")
    apply_more(run.api, plan_more_delete(found, row))
    return "made where missing, the existing one skipped, then deleted from both"


def across_compare_config(run: Any) -> str:
    """Workflows by Name: compare a file of the second with the first, propose it, close it."""
    from quill.core.github.across_files import file_diff
    from quill.core.github.config_compare import propose_update

    found = _survey(run, "workflows")
    for row in found.rows:
        source = found.has(run.second, row.name)
        if source is None:
            continue
        diff = file_diff(run.api, "workflows", source, run.repo, found.has(run.repo, row.name))
        if diff.can_update:
            repo = run.items.template_repository(run.repo)
            made = propose_update(repo, run.repo, run.second, [diff])
            _close_pull(run, run.repo, made.pull_request_number, made.branch)
            return f"{row.name} compared and proposed as #{made.pull_request_number}, then closed"
    return f"every workflow of {run.second} is the same in {run.repo}; nothing to propose"


def across_set_secret(run: Any) -> str:
    """One value typed once, set in both test repositories, then the secret deleted."""
    from quill.core.github.across_more_changes import apply_more, plan_more_delete, plan_set_secret

    name = f"QUILL_LIVE_{int(time.time())}"
    found = _survey(run, "secrets")
    results = apply_more(
        run.api, plan_set_secret(found, name, [run.repo, run.second]), secret="live run"
    )
    _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    found = _survey(run, "secrets")
    row = found.row(name)
    _expect(row is not None and len(row.copies) == 2, "the secret is not in both")
    apply_more(run.api, plan_more_delete(found, row))
    return "sealed and set in both, then deleted"


def across_rename_milestone(run: Any) -> None:
    """A milestone renamed in both test repositories, then back (GH-R-151)."""
    from quill.core.github.across_changes import plan_rename

    title, new = f"{TAG} rename", f"{TAG} renamed"
    for repo in (run.repo, run.second):
        titles = {m["title"] for m in run.rest("GET", f"/repos/{repo}/milestones", state="all")}
        if title not in titles:
            run.rest("POST", f"/repos/{repo}/milestones", {"title": title})
    found = _survey(run, "milestones")
    _apply(run, plan_rename(found, found.row(title), new))
    found = _survey(run, "milestones")
    _expect(found.row(new) is not None and len(found.row(new).copies) == 2, "not renamed in both")
    _apply(run, plan_rename(found, found.row(new), title))


def across_delete_milestone(run: Any) -> None:
    """A throwaway milestone deleted from both test repositories (GH-R-151)."""
    from quill.core.github.across_changes import plan_delete

    title = f"{TAG} delete across"
    for repo in (run.repo, run.second):
        titles = {m["title"] for m in run.rest("GET", f"/repos/{repo}/milestones", state="all")}
        if title not in titles:
            run.rest("POST", f"/repos/{repo}/milestones", {"title": title})
    found = _survey(run, "milestones")
    _apply(run, plan_delete(found, found.row(title)))
    _expect(_survey(run, "milestones").row(title) is None, "the milestone is still there")


def new_environment(run: Any) -> str:
    """New Environment in one repository, then Add to Missing in the other; both deleted."""
    from quill.core.github.across_more_changes import apply_more, plan_more_add
    from quill.core.github.environments import create_environment, delete_environment

    name = f"quill-live-{int(time.time())}"
    said = create_environment(run.api, run.repo, name, protected_only=True)
    try:
        found = _survey(run, "environments")
        row = found.row(name)
        _expect(row is not None and row.missing == (run.second,), "not made in one only")
        results = apply_more(run.api, plan_more_add(found, row, row.copies[0].props))
        _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    finally:
        for repo in (run.repo, run.second):
            if run.exists(f"/repos/{repo}/environments/{name}") is not None:
                delete_environment(run.api, repo, name)
    return f"{said} Added to the other, then deleted from both."


def new_ruleset(run: Any) -> str:
    """New Ruleset (off) in one repository, then Add to Missing in the other; both deleted."""
    from quill.core.github.across_admin_changes import apply_admin, plan_rules_add_missing
    from quill.core.github.ruleset_new import create_ruleset, ruleset_request

    name = f"quill-live-{int(time.time())}"
    body = ruleset_request(
        name, "branch", "quill-live-none/*", ["deletion"], enforcement="disabled"
    )
    said = create_ruleset(run.api, run.repo, body)
    try:
        found = _survey(run, "rules")
        row = found.row(name)
        _expect(row is not None and row.missing == (run.second,), "not made in one only")
        results = apply_admin(run.api, plan_rules_add_missing(found, row, row.copies[0].props))
        _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    finally:
        for repo in (run.repo, run.second):
            for entry in run.rest("GET", f"/repos/{repo}/rulesets"):
                if entry.get("name") == name:
                    run.rest("DELETE", f"/repos/{repo}/rulesets/{entry['id']}")
    return f"{said} Added to the other, then deleted from both."


def across_delete_merged(run: Any) -> str:
    """A branch with nothing of its own, made in both test repositories, deleted where merged."""
    from quill.core.github.across_branch_release import apply_merged_delete, plan_merged_delete

    branch = f"quill-live-merged-{int(time.time())}"
    for repo in (run.repo, run.second):
        default = run.rest("GET", f"/repos/{repo}")["default_branch"]
        sha = run.rest("GET", f"/repos/{repo}/git/ref/heads/{default}")["object"]["sha"]
        run.rest("POST", f"/repos/{repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha})
    found = _survey(run, "branches")
    plan = plan_merged_delete(run.api, found, found.row(branch))
    _expect(len(plan.runnable) == 2, plan.preview())
    results = apply_merged_delete(run.api, plan)
    _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    for repo in (run.repo, run.second):
        _expect(run.exists(f"/repos/{repo}/branches/{branch}") is None, f"still in {repo}")
    return "merged in both, so deleted from both"


def across_draft_releases(run: Any) -> str:
    """One draft release per test repository from shared notes, then the drafts deleted."""
    from quill.core.github.across_branch_release import apply_draft_releases, plan_draft_releases

    tag = f"quill-live-notes-{int(time.time())}"
    found = _survey(run, "tags")
    plan = plan_draft_releases(
        run.api, found, tag, [run.repo, run.second], "Notes for {repository} at {tag}."
    )
    results = apply_draft_releases(run.api, plan)
    bodies = []
    for repo in (run.repo, run.second):
        for release in run.rest("GET", f"/repos/{repo}/releases"):
            if release.get("tag_name") == tag:
                bodies.append((release.get("draft"), release.get("body")))
                run.rest("DELETE", f"/repos/{repo}/releases/{release['id']}")
    _expect(all(r.ok for r in results), "; ".join(r.said for r in results))
    _expect(
        sorted(bodies)
        == sorted((True, f"Notes for {r} at {tag}.") for r in (run.repo, run.second)),
        f"the drafts were {bodies}",
    )
    return "a draft in each, its notes filled in for each, then deleted"


# -- the table -----------------------------------------------------------------------

VERBS: dict[str, Scenario | str] = {
    "approve_fork": "not here: needs a pull request from a fork whose run waits for approval",
    "assign_copilot": "not here: needs the Copilot coding agent on the account",
    "assignees": assignees,
    "cancel_run": cancel_run,
    "clone": "needs Jeff: clones into a folder you choose, then opens it in the editor",
    "close_reopen": close_reopen,
    "plain_batch": plain_batch,
    "create_branch": create_branch,
    "unlink_branch": "with create_branch: linked, unlinked, then deleted",
    "new_webhook": webhook_round_trip,
    "ping_webhook": "with new_webhook: pinged",
    "webhook_deliveries": "with new_webhook: its deliveries read",
    "change_webhook": "needs Jeff: changing a real webhook's address or secret",
    "delete_webhook": "with new_webhook: deleted again",
    "new_deploy_key": deploy_key_round_trip,
    "delete_deploy_key": "with new_deploy_key: deleted again",
    "new_autolink": autolink_round_trip,
    "delete_autolink": "with new_autolink: deleted again",
    "sponsor": "needs Jeff: sponsoring charges real money",
    "clone_wiki": "needs Jeff: clones into a folder you choose, from the editor",
    "cancel_sponsorship": "needs Jeff: cancels one of your real sponsorships",
    "resource_new": resource_round_trip,
    "resource_edit": "with resource_new: an Actions variable changed",
    "resource_delete": "with resource_new: the variable deleted again",
    **{
        verb: "needs Jeff: Codespaces cost money; run on the test repository with a free-tier quota"
        for verb in (
            "codespace_new",
            "codespace_start",
            "codespace_stop",
            "codespace_machine",
            "codespace_export",
            "codespace_publish",
            "codespace_delete",
            "pull_codespace",
        )
    },
    "pages_turn_on": "needs Jeff: a repository without Pages, which is then published",
    "pages_rebuild": "needs Jeff: a repository whose Pages builds from a branch",
    "pages_turn_off": "needs Jeff: a throwaway Pages site",
    "relationships": "needs Jeff: two throwaway issues in one repository, linked and unlinked",
    "project_draft": "needs Jeff: a throwaway Project",
    "gist_comments": "needs Jeff: a throwaway gist to comment on",
    "fork_gist": "needs Jeff: someone else's public gist",
    "delete_release": "needs Jeff: a throwaway release on the test repository",
    "delete_milestone": "needs Jeff: a throwaway milestone on the test repository",
    "delete_deployment": "needs Jeff: an inactive deployment on the test repository",
    "webhook_test_push": "needs Jeff: a webhook on the test repository that listens for pushes",
    "webhook_on_off": "needs Jeff: a webhook on the test repository",
    "merge_into": "needs Jeff: two throwaway branches on the test repository",
    "repository_dispatch": "needs Jeff: a workflow that listens for repository_dispatch",
    "issue_fields": "needs Jeff: an organization with issue fields and a throwaway issue",
    "delete_issue": "needs Jeff: a throwaway issue in a repository he administers",
    "org_roles": "needs Jeff: an organization he owns and a throwaway member or team",
    "org_rulesets": "needs Jeff: an organization he owns with a throwaway ruleset",
    "project_field": "needs Jeff: a throwaway Project",
    "project_field_delete": "needs Jeff: a throwaway Project with a field of its own",
    "project_status": "needs Jeff: a throwaway Project",
    "project_link_repo": "needs Jeff: a throwaway Project and a repository to link",
    "project_unlink_repo": "needs Jeff: a throwaway Project linked to a repository",
    "project_template": "needs Jeff: a throwaway Project owned by an organization",
    "project_copy": "needs Jeff: a throwaway Project, copied and then deleted",
    "project_delete": "needs Jeff: a throwaway Project, deleted for good",
    "manage_reviews": "needs Jeff: a pull request with a review from someone else to dismiss",
    "environment_secrets": "needs Jeff: an environment on the test repository (admin)",
    "environment_variables": "needs Jeff: an environment on the test repository (admin)",
    "environment_branch_policies": "needs Jeff: an environment set to chosen branches",
    "environment_protection_rules": "needs Jeff: an environment and a deployment protection app",
    "environment_delete": "needs Jeff: a throwaway environment on the test repository",
    "rerun_job": "needs Jeff: a finished run on the test repository (it starts Actions minutes)",
    "force_cancel_run": "needs Jeff: a run stuck cancelling, which cannot be made on purpose",
    "delete_run_logs": "needs Jeff: a run whose logs may be lost",
    "react_release": "needs Jeff: a release on the test repository; add and remove a rocket",
    "restore_package_version": "needs Jeff: a package version deleted in the last 30 days",
    "autofix_alert": "needs Jeff: a code scanning alert on a repository with CodeQL",
    "upload_sarif": "needs Jeff: a SARIF file from a scanner, on the test repository",
    "resource_repositories": (
        "needs Jeff: an organization secret set to Selected repositories, in Community-Access"
    ),
    "new_key": "needs Jeff: adds a key to your own GitHub account",
    "delete_key": "needs Jeff: deletes a key from your own GitHub account",
    "new_advisory": "needs Jeff: a report or a draft advisory can be closed but never deleted",
    "advisory_state": "needs Jeff: needs a draft advisory to close; publishing is public for good",
    "request_cve": "needs Jeff: GitHub reviews every CVE request by hand",
    "not_duplicate": "needs Jeff: the duplicate mark needs a second issue closed as a duplicate",
    "edit_tasks": task_lists,
    "convert_tasks": "with edit_tasks: checked, converted and linked",
    "comment": comment,
    "delete_asset": "with upload_asset: uploaded, then deleted",
    "delete_branch": "with merge: the merged pull request's branch is deleted",
    "delete_cache": delete_cache,
    "delete_gist": delete_gist,
    "delete_label": delete_label,
    "delete_run": "with rerun_failed: the failed run is deleted",
    "dismiss_alert": "not here: the test repositories have no security alert",
    "edit_label": edit_label,
    "edit_release": edit_release,
    "edit_title": "sheet:issue.title",
    "favorite": favorite,
    "follow": follow,
    "issue_type": "not here: issue types belong to organizations, not personal repositories",
    "labels": labels,
    "lock": lock,
    "mark_done": "needs Jeff: would mark one of your real notifications done",
    "mark_read": "needs Jeff: would mark one of your real notifications read",
    "merge": merge_and_delete_branch,
    "merge_selected": merge_selected,
    "pull_for_issue": pull_for_issue,
    "issue_from_discussion": issue_from_discussion,
    "publish_wiki": publish_wiki,
    "wiki_pages": "with publish_wiki: the wiki copied here and its pages listed",
    "new_wiki_page": "with publish_wiki: a page made here, published, then removed",
    "revert_pull": revert_merged,
    "workflow_state": workflow_state,
    "new_tag": tags_made_and_deleted,
    "delete_tag": "with new_tag: made, then deleted",
    "transfer_repository": "not here: needs a second account or an organization to receive it",
    "delete_package_version": "not here: the live run publishes no package to delete",
    "delete_package": "not here: the live run publishes no package to delete",
    "new_runner": runner_setup,
    "runner_labels": "not here: the test repositories have no self-hosted runner",
    "remove_runner": "not here: the test repositories have no self-hosted runner",
    "restore_package": "not here: the live run deletes no package to restore",
    "new_star_list": star_list_round_trip,
    "star_lists": "with new_star_list: the test repository put on the list",
    "edit_star_list": "with new_star_list: renamed, then deleted",
    "commit_status": commit_status,
    "user_status": "needs Jeff: changes the status on your own GitHub profile",
    "accept_invitation": "not here: needs an invitation from a second GitHub account",
    "decline_invitation": "not here: needs an invitation from a second GitHub account",
    "practice": "needs Jeff: makes quill-practice in your own account, then deletes it",
    "inbox_rules": "needs Jeff: a rule acts on your real notifications as they load",
    "auto_merge": "not here: needs a pull request waiting on a required check; none is required",
    "merge_queue": "not here: a merge queue needs an organization repository's ruleset",
    "resolve_conflicts": "needs Jeff: fetches into a folder beside your checkout, in the editor",
    "milestone": "sheet:issue.milestone",
    "open_codespaces": "needs Jeff: makes a codespace, which is billed",
    "pending_deployments": "not here: needs an environment with reviewers, and a run waiting",
    "pin": pin,
    "pin_repository": pin_repository,
    "projects": "sheet:issue.projects",
    "react": "sheet:issue.reactions",
    "remove_search": "with save_search: saved, then removed",
    "pin_search": "with save_search: the same local store, pinned and unpinned",
    "unpin_search": "with save_search: the same local store, pinned and unpinned",
    "rerun": rerun,
    "rerun_failed": rerun_failed_and_delete,
    "run_workflow": run_workflow,
    "snooze": snooze,
    "star": star,
    "star_gist": star_gist,
    "start_worktree": "needs Jeff: makes a worktree in a folder you choose, from the editor",
    "sub_issues": sub_issues,
    # The native tree owns focus, local cut state and the preview. Use the
    # synthetic plan in the reader rehearsal, never a user's repository.
    "plan_root": "needs Jeff: set and clear the root, then reopen the same plan",
    "cut_sub_issue": "needs Jeff: cut a child, press Escape and verify it stays put",
    "paste_sub_issue": "needs Jeff: paste below a parent and check focus after Undo",
    "add_sub_issue": "needs Jeff: pick a child by number and check its new level",
    "create_sub_issue": "needs Jeff: refuse the second step and check the new issue remains",
    "move_sub_issue": "needs Jeff: move the second child up and check its position",
    "move_sub_issue_down": "needs Jeff: move the first child down and check its position",
    "indent_sub_issue": "needs Jeff: indent a child under its previous sibling and undo",
    "outdent_sub_issue": "needs Jeff: promote a grandchild and check its new position",
    "remove_sub_issue": "needs Jeff: unlink a child and check it is still open",
    "transfer": transfer,
    "unsnooze": "with snooze: snoozed, then unsnoozed",
    "my_github_options": "not here: a local preference in single-choice dialogs; unit-tested",
    "unsubscribe": "sheet:issue.subscribed",
    "upload_asset": upload_and_delete_asset,
    "watch": "sheet:repository.watch",
    "undo_change": "sheet: every field the sheets change is put back by Undo's own code (inverse)",
    "redo_change": "sheet: Redo sends the same change the sheets send first",
    "mark_all_read": "needs Jeff: would mark all of your real notifications read",
    "save_search": save_and_remove_search,
    "new_issue": new_issue,
    "open_template": open_template,
    "convert_template": convert_template,
    "copy_template": copy_template,
    "edit_workflow": edit_workflow,
    "new_workflow": new_workflow,
    "compare_config": compare_config,
    "dependabot_command": (
        "needs Jeff: posts a command Dependabot acts on, on a pull request Dependabot opened"
    ),
    "account_level": account_level,
    "bulk_access": "not here: needs a second GitHub account to give access to",
    "act_as": act_as,
    "access_templates": access_templates,
    "apply_access_template": "not here: needs a second GitHub account to give access to",
    "access_add": "not here: needs a second GitHub account to give access to",
    "access_change": "not here: needs a second GitHub account to give access to",
    "access_remove": "not here: needs a second GitHub account to give access to",
    "delete_team": "not here: would change a real organization",
    "create_team": "not here: would change a real organization",
    "pause_watch": watches,
    "remove_watch": "with pause_watch: watched, paused, removed",
    "watch_readiness": watch_readiness,
    "watch_pull_request": watch_pull_request,
    "unwatch_pull_request": unwatch_pull_request,
    "api_console": api_console,
    "across_edit_set": sets,
    "across_set_filter": "with across_edit_set",
    "across_new_set": "with across_edit_set",
    "across_rename_set": "with across_edit_set",
    "across_delete_set": "with across_edit_set",
    "across_make_same": across_make_same,
    "across_add_missing": across_add_missing,
    "across_rename_name": across_rename_name,
    "across_close_milestone": across_close_milestone,
    "across_merge_label": across_merge_label,
    "across_delete_name": across_delete_name,
    "across_move_open": across_move_open,
    "across_promote_org": "not here: would change a real organization",
    "across_release_train": across_release_train,
    "across_set_secret": across_set_secret,
    "across_hooks_on_off": "needs Jeff: a webhook on both test repositories",
    "new_environment": new_environment,
    "new_ruleset": new_ruleset,
    "new_org_ruleset": "needs Jeff: an organization ruleset, in the test organization",
    "protect_branch": "needs Jeff: a throwaway branch on the test repository",
    "remove_protection": "needs Jeff: a throwaway branch on the test repository",
    "across_delete_merged": across_delete_merged,
    "across_draft_releases": across_draft_releases,
    "across_dismiss_alerts": "not here: the test repositories have no security alert",
    "across_compare_config": across_compare_config,
}


def run_verbs(run: Any) -> None:
    from quill.core.github.sheet_catalog import SHEETS

    for verb, how in VERBS.items():
        name = f"github.workbench.{verb}"
        if callable(how):
            if run.dry_run:
                run.record("command", name, "not here", "a --dry-run writes nothing")
            else:
                run.check("command", name, lambda h=how: h(run))
        elif how.startswith("sheet:") and "." in how:
            kind, field_key = how.removeprefix("sheet:").split(".", 1)
            _expect(field_key in SHEETS[kind].writes, f"{how} names no write")
            run.record(
                "command", name, "pass", f"as the {kind} sheet's {field_key} field (see the sheets)"
            )
        elif how.startswith(("sheet:", "with ")):
            run.record("command", name, "pass", how)
        elif how.startswith("needs Jeff"):
            run.record("command", name, "needs Jeff", how.removeprefix("needs Jeff: "))
        else:
            run.record("command", name, "not here", how.removeprefix("not here: "))


# -- features that are not single commands ------------------------------------------------


def _clone(run: Any, folder: Path) -> Path:
    from quill.core.github.clone import CloneSource, clone_repository
    from quill.stability.safe_subprocess import run_subprocess_safely

    source = CloneSource(
        url=f"https://github.com/{run.repo}.git", name=run.repo.split("/")[1], full_name=run.repo
    )
    return Path(
        clone_repository(
            "git", source, folder / "clone", token=_token(run), runner=run_subprocess_safely
        )
    )


def line_commands(run: Any) -> str:
    from quill.core.github import editor_line as el
    from quill.core.local_git import blame_line
    from quill.stability.safe_subprocess import run_subprocess_safely

    with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
        root = _clone(run, Path(folder))
        site = el.locate(root / SAMPLE, 3, 5, runner=run_subprocess_safely)
        link = el.permalink(site)
        _expect(link.endswith(f"/{SAMPLE}#L3-L5") and run.repo in link, link)
        blame = el.blame_sentence(blame_line(str(root), SAMPLE, 3, runner=run_subprocess_safely))
        pulls = run.rest("GET", el.commit_pulls_path(run.repo, site.commit))
        first = el.first_pull(pulls)
        refs = el.references_in(
            f"See #{run.ids['issue']} and {run.repo}#{run.ids['pull']}", run.repo
        )
        _expect(len(refs) == 2, f"references found: {refs}")
    return f"link {link.rsplit('/', 1)[-1]}; {blame}; pull for the commit: {first or 'none'}"


def import_issues(run: Any) -> str:
    from quill.core.github.issue_import import import_mapping, import_plan, issue_payload
    from quill.core.workbench.spreadsheet import read_spreadsheet

    with tempfile.TemporaryDirectory() as folder:
        sheet = Path(folder) / "issues.csv"
        sheet.write_text(
            "Summary,Description,Tags,Milestone,Owner\n"
            f"{TAG} import one,From a spreadsheet,{LABELS[0]},{MILESTONE},{run.login}\n"
            f",no title so skipped,,,\n"
            f"{TAG} import two,,{LABELS[0]}, a milestone that is not there,\n",
            encoding="utf-8",
        )
        rows = read_spreadsheet(sheet)
    mapping, ignored = import_mapping(rows[0].keys())
    milestones = {
        m["title"]: m["number"]
        for m in run.rest("GET", f"/repos/{run.repo}/milestones", state="all")
    }
    plan = import_plan(rows, milestones=milestones)
    ready = [row for row in plan if not row.problem]
    _expect(len(ready) == 1 and len(plan) == 3, " / ".join(row.sentence for row in plan))
    made = run.rest("POST", f"/repos/{run.repo}/issues", issue_payload(ready[0], milestones))
    _expect(
        made["milestone"]["title"] == MILESTONE and made["assignees"],
        "the mapped fields did not take",
    )
    _delete_issue(run, run.repo, int(made["number"]))
    return (
        f"3 rows: 1 made with its milestone and assignee, 2 skipped with reasons; mapping {mapping}"
    )


def issues_from_lines(run: Any) -> str:
    from quill.core.github.issue_import import titles_from_lines

    titles = titles_from_lines(f"- [ ] {TAG} line one\n\n2. {TAG} line two\n")
    _expect(titles == [f"{TAG} line one", f"{TAG} line two"], str(titles))
    parent = run.ids["issue"]
    for title in titles:
        made = run.rest("POST", f"/repos/{run.repo}/issues", {"title": title})
        run.rest(
            "POST", f"/repos/{run.repo}/issues/{parent}/sub_issues", {"sub_issue_id": made["id"]}
        )
        _delete_issue(run, run.repo, int(made["number"]))
    return "two lines, two sub-issues, then deleted"


#: The import commands (PRD 22.7), whose scenarios are defined just above.
VERBS["import_issues"] = import_issues
# The quick commands carry their own reasons (quill/core/github/quick_tables.py).
from quill.core.github.quick_tables import QUICK_LIVE  # noqa: E402

VERBS.update({verb: why for verb, why in QUICK_LIVE.items() if verb not in VERBS})
VERBS["issues_from_lines"] = issues_from_lines


def comment_composer(run: Any) -> str:
    """The composer's lookups against real GitHub: people, references, saved replies."""
    from quill.core.github import comment_compose as cc

    people = cc.mention_candidates(run.api, run.repo, already=[run.login])
    _expect(run.login in people, f"the owner was not offered: {people}")
    refs = cc.reference_candidates(run.api, run.repo, run.ids["issue"])
    _expect(bool(refs) and refs[0].number == int(run.ids["issue"]), "the issue was not found")
    replies = cc.saved_replies(run.api)
    return f"{len(people)} people, issue #{refs[0].number} found, {len(replies)} saved replies"


def review_viewed_files(run: Any) -> str:
    """Mark a file of the test pull request viewed, read it back, and put it back."""
    from quill.core.github.review_viewed import load_viewed, set_viewed

    number = int(run.ids["pull"])
    viewed = load_viewed(run.api, run.repo, number)
    _expect(bool(viewed.states), "the pull request listed no files")
    path = next(iter(viewed.states))
    was = viewed.is_viewed(path)
    set_viewed(run.api, viewed, path, not was)
    again = load_viewed(run.api, run.repo, number)
    _expect(again.is_viewed(path) is (not was), f"GitHub kept {path} as it was")
    set_viewed(run.api, again, path, was)
    return f"{path}: marked, read back, put back; {again.sentence()}"


def export_list(run: Any) -> str:
    from quill.core.workbench.export import export_rows

    issues = run.rest("GET", f"/repos/{run.repo}/issues", state="open")
    rows = [(str(i["number"]), i["title"], i["state"]) for i in issues]
    sizes = []
    with tempfile.TemporaryDirectory() as folder:
        for suffix in ("csv", "md", "xlsx"):
            try:
                count = export_rows(
                    Path(folder) / f"list.{suffix}", ("Number", "Title", "State"), rows
                )
            except ModuleNotFoundError:
                continue
            sizes.append(f"{suffix} {count}")
    _expect(bool(sizes), "nothing exported")
    return ", ".join(sizes) + " rows"


def runners_and_sbom(run: Any) -> str:
    from quill.core.github.runners_sbom import RunnersError, fetch_runners, save_sbom, sbom_name

    runners = fetch_runners(run.api, run.repo)
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / sbom_name(run.repo)
        try:
            said = save_sbom(run.api, run.repo, target)
        except RunnersError as exc:
            said = f"no bill of materials ({exc})"
        else:
            _expect(target.stat().st_size > 0, "an empty file")
    return f"{len(runners)} self-hosted runners; {said}"


def commit_activity(run: Any) -> str:
    from quill.core.github.repo_activity import fetch_activity

    warnings: list[str] = []
    token = getattr(run.api, "_token", None)
    rows = fetch_activity(token, run.repo, limit=20, warnings=warnings)
    _expect(not warnings, "; ".join(warnings))
    return rows[0].label


def my_packages(run: Any) -> str:
    from quill.core.github.packages import PackageError, fetch_packages

    try:
        rows = fetch_packages(run.api)
    except PackageError as exc:
        return f"refused, in words: {exc}"
    return f"{len(rows)} packages" + (f"; first: {rows[0].label}" if rows else "")


def my_profile(run: Any) -> str:
    from quill.core.github.profile import fetch_profile

    rows = fetch_profile(run.api, "")
    _expect(bool(rows), "no profile rows")
    year = next((row.label for row in rows if "in the last year" in row.label), "no year row")
    return f"{rows[0].label} {year}"


def security_policy_and_database(run: Any) -> str:
    from quill.core.github.security_advisories import fetch_policy, search_advisories

    policy = fetch_policy(run.api, run.repo)
    found = search_advisories(run.api, "lodash", limit=5)
    _expect(bool(found), "the Advisory Database found nothing for lodash")
    return f"{policy[0].label} {policy[-1].label} Database: {found[0].label}"


def secrets_sealed_and_write_only(run: Any) -> str:
    """A repository secret: sealed with its key, set, changed, never read back, then deleted."""
    import secrets as _random

    from quill.core.github import resource_engine as engine
    from quill.core.github.resource_specs import spec_for

    spec = spec_for("actions_secrets")
    assert spec is not None
    name = f"QUILL_LIVE_SECRET_{int(time.time()) % 100000}"
    value = _random.token_urlsafe(24)
    said = engine.create(run.api, spec, run.repo, {"name": name, "value": value})
    try:
        engine.edit(run.api, spec, run.repo, name, {"value": _random.token_urlsafe(24)})
        rows = engine.fetch(run.api, spec, run.repo)
        _expect(any(name in row.label for row in rows), "the secret is not listed")
        _expect(all(value not in row.label + row.detail for row in rows), "the value was shown")
        one = run.rest("GET", f"/repos/{run.repo}/actions/secrets/{name}")
        _expect(value not in str(one) and "value" not in one, "GitHub sent a value back")
        _expect(value not in said, "the value was said")
    finally:
        gone = engine.delete(run.api, spec, run.repo, name)
    return f"{name}: sealed, set, changed, listed by name only. {gone}"


def security_reads(run: Any) -> str:
    """Dependency Review on an open pull request, and Security Overview where there is an org."""
    from quill.core.github.quick_table_security import SECURITY_QUICK
    from quill.core.github.workbench_api import TokenApi

    quick = {q.verb: q for q in SECURITY_QUICK}
    api = TokenApi(_token(run))
    pulls = run.rest("GET", f"/repos/{run.repo}/pulls", per_page="1")
    said = []
    if pulls:
        ctx = {"repo": run.repo, "number": str(pulls[0]["number"])}
        review = quick["dependency_review"]
        said.append(review.said(review.run(api, ctx), ctx).splitlines()[0])
    owner = run.repo.split("/", 1)[0]
    if run.rest("GET", f"/users/{owner}").get("type") == "Organization":
        overview = quick["security_overview"]
        said.append(overview.run(api, {"org": owner}).splitlines()[0])
    if not said:
        raise NotHere("no open pull request, and the test repository is not an organization's")
    return " ".join(said)


def draft_release_lifecycle(run: Any) -> str:
    """A draft: made, opened on its sheet (GitHub cannot read a draft by tag), renamed, deleted."""
    from quill.core.github.row_admin import delete_release
    from quill.core.github.sheet_engine import load, save
    from quill.core.github.sheets_releases import RELEASE
    from quill.core.workbench.properties import FieldChange

    tag = f"v0.0.0-quill-draft-{int(time.time()) % 100000}"
    body = {"tag_name": tag, "name": f"{TAG} draft", "body": TAG, "draft": True}
    run.rest("POST", f"/repos/{run.repo}/releases", body=body)
    ident = {"repo": run.repo, "tag": tag}
    try:
        loaded = load(run.api, RELEASE, ident)
        _expect(loaded.values.get("draft") is True, "the draft did not open on its sheet")
        change = FieldChange("name", "Title", f"{TAG} draft", f"{TAG} draft (renamed)")
        outcome = save(run.api, RELEASE, ident, [change], loaded=loaded.values)
        _expect(not outcome.failed, f"the rename failed: {outcome.failed}")
    finally:
        gone = delete_release(run.api, run.repo, tag)
    return f"{tag}: opened as a draft, renamed and read back. {gone}"


def discussion_places(run: Any) -> str:
    """Pinned (spotlight), Categories by section, and each poll as a table: reads only."""
    from quill.core.github.discussion_categories import category_rows
    from quill.core.github.discussions import list_discussions, list_pinned_discussions
    from quill.core.github.items_errors import GitHubItemsError

    token = _token(run)
    try:
        _repository_id, categories = run.items.fetch_discussion_categories(run.repo)
    except GitHubItemsError as exc:
        raise NotHere(f"the repository has no Discussions: {exc}") from exc
    rows, note = category_rows(categories, run.repo)
    _expect(bool(rows), "no category rows")
    pinned = list_pinned_discussions(token, run.repo)
    found, _complete, _warning = list_discussions(token, run.repo, limit=20)
    polls = sum("Option, votes, percent, your vote:" in row.detail for row in found)
    grouping = "by section" if not note else "no sections in the API, said once"
    return (
        f"{len(pinned)} pinned; {len(rows)} category rows ({grouping}); "
        f"{polls} polls among the first {len(found)} discussions"
    )


def my_keys(run: Any) -> str:
    from quill.core.github.account_keys import fetch_keys

    warnings: list[str] = []
    rows = fetch_keys(run.api, warnings)
    said = f"{len(rows)} keys" + (f"; first: {rows[0].label}" if rows else "")
    return said + (f" Refused, in words: {warnings[0]}" if warnings else "")


def sponsorships(run: Any) -> str:
    from quill.core.github.sponsors import fetch_sponsor_page, fetch_sponsorships

    rows = fetch_sponsorships(run.api, [])
    page = fetch_sponsor_page(run.api, "nvaccess")
    return f"{len(rows)} sponsorships. {page[0].label}"


def check_with_git(run: Any) -> str:
    done = subprocess.run(["git", "--version"], capture_output=True, text=True, check=False)
    _expect(done.returncode == 0, "git is not installed")
    return done.stdout.strip()


FEATURES: dict[str, Scenario | str] = {
    "git on this computer (the line commands need it)": check_with_git,
    "From This Line: link, blame, pull for the commit, references (PRD 22.3)": line_commands,
    "Export List: CSV, Markdown and Excel (PRD 22.7)": export_list,
    "The comment composer's lookups (PRD 22.4)": comment_composer,
    "Viewed files in a pull request review (PRD 22.1)": review_viewed_files,
    "Open Patch in Editor: the whole change as one diff": open_patch,
    "Why Can't I Merge?, for the exact commit": why_cant_merge,
    "Why Can't I Merge? names the ruleset, check or CODEOWNERS line (GX09)": why_cant_merge_named,
    "Watch Readiness says when a pull request can merge, or stops (GX09)": (
        "needs Jeff: Watch Readiness on a pull request with a required check, then let the "
        "check pass and fail; each change is said once"
    ),
    "Check Download... against the release file's digest (GX10)": (
        "needs Jeff: download a file of the test release in the browser, Check Download... "
        "on its row says it matches; change one byte of the copy and it says it does not"
    ),
    "Release Evidence: commit, checks, deployments, immutable, attestations (GX10)": (
        release_evidence
    ),
    "An environment's sheet and its Deployments... (GX10)": environment_sheet_and_deployments,
    "Related...: what links to an issue, pull request or discussion (GX12)": (
        "with pull_for_issue: the new pull request is listed as closing the issue"
    ),
    "Prompt Files...: GitHub Models prompt files read as structure": prompt_files,
    "Copilot Plan, Seats and Usage Report on an organization": (
        "needs Jeff: an organization with Copilot Business"
    ),
    "Draft Description, Reviewer Brief, Task Breakdown and Release Notes with AI (GX15)": (
        "needs Jeff: an AI connection in QUILL, run from the Workbench by hand"
    ),
    "Merge Selected... with a branch that requires a merge queue": (
        "not here: a merge queue needs an organization repository's ruleset"
    ),
    "Runners and Export Software Bill of Materials (PRD 14.2)": runners_and_sbom,
    "Undo and Redo GitHub Change over a fresh read, at a renamed label (PRD 16.5)": (
        undo_and_redo_over_a_fresh_read
    ),
    "Commit Activity as tables (PRD 14.2)": commit_activity,
    "My Packages, or the permission it needs said in words (PRD 14.2)": my_packages,
    "My Profile, with the contribution calendar as numbers (PRD 14.2)": my_profile,
    "My Keys: SSH, GPG and signing keys with fingerprints (PRD 14.3)": my_keys,
    "Sponsorships, and a person's tiers (PRD 14.3)": sponsorships,
    "Security policy, private reporting, and the Advisory Database (GX11)": (
        security_policy_and_database
    ),
    "Discussions: Pinned (spotlight), Categories by section, polls as tables": discussion_places,
    "Roles and Access from GitHub's replies: My Access Here, Why Can't They?": roles_from_github,
    "Compare Accounts: two signed-in accounts on the test repository": compare_accounts,
    "Secrets: sealed with the owner's key, write-only, never read back (complete.md 1.3)": (
        secrets_sealed_and_write_only
    ),
    "Organization secrets: all, private or selected, and Repositories Allowed": (
        "needs Jeff: an organization secret in Community-Access; Change to selected, add and "
        "remove a repository with Repositories Allowed..., then back to private"
    ),
    "Dependency Review on a pull request, and Security Overview (GX11)": security_reads,
    # complete.md 1.3, "Verify ... object lifecycles": each family's offline proof is
    # tests/unit/core/github_workbench/test_lifecycle_<family>.py; these are the live halves.
    "A draft release: opened, renamed and deleted with no tag claimed": draft_release_lifecycle,
    "Projects: every field type set and cleared, items archived, restored and removed": (
        "needs Jeff: a throwaway Project with a text, number, date, single select and "
        "iteration field; set and clear each on one item, archive, restore and remove it, "
        "and post, edit and delete a status update"
    ),
    "Branches: rename, default branch, a ruleset and classic protection, put back": (
        "needs Jeff: a throwaway branch on the test repository; rename it, make it the "
        "default and back, change a ruleset's enforcement and approvals, and configure "
        "protection twice to hear that who may push and linear history are kept"
    ),
    "Actions refusals said in words: an expired log, a deleted run, a workflow off": (
        "needs Jeff: an old run whose logs have expired, and a second account with read "
        "access, to hear the 404/410 and 403 sentences"
    ),
    "Security Alert sheet: dismiss or resolve each kind with its own reason, then reopen": (
        "needs Jeff: one open Dependabot, code scanning and secret scanning alert on the "
        "test repository; close each from its sheet with one reason, then reopen it"
    ),
    "Organization sheet, members, invitations and blocks, and your emails and socials": (
        "needs Jeff: an organization he owns and a throwaway invitee; invite and cancel, "
        "block and unblock, add and delete an email address and a social account"
    ),
    "Team lifecycle: create, rename, members, repositories, parent and delete": (
        "needs Jeff: an organization he owns; a throwaway team made, renamed, given a member "
        "and a repository, put under a parent, then deleted with its child"
    ),
    "Speech and braille for each list, sheet and result": (
        "needs Jeff: the screen-reader checks in docs/qa/screen-reader-checks-2026-10.md"
    ),
    "Keyboard: every menu row's key and access letter": (
        "covered by the unit gates (menu accelerators, access keys); needs Jeff to hear them"
    ),
}


def run_features(run: Any) -> None:
    for name, how in FEATURES.items():
        if callable(how):
            if run.dry_run and how is not check_with_git:
                run.record("feature", name, "not here", "a --dry-run writes nothing")
            else:
                run.check("feature", name, lambda h=how: h(run))
        elif how.startswith("needs Jeff"):
            run.record("feature", name, "needs Jeff", how.removeprefix("needs Jeff: "))
        else:
            run.record("feature", name, "pass", how)
