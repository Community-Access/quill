"""Preview one current review suggestion and commit only that exact change."""

from __future__ import annotations

import base64
import difflib
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from quill.core.github.dry_run import stop_if_dry
from quill.core.github.permissions import (
    AccessStore,
    ViewerContext,
    check,
    effective_level,
    repo_role,
)
from quill.core.github.workbench_api import GitHubApi
from quill.core.github.write_requirements import EDITOR_REQUIREMENTS

_STALE = "Refresh Review and choose a current suggestion on this repository's branch."
_COMMIT = """mutation ApplySuggestion($input:CreateCommitOnBranchInput!) {
createCommitOnBranch(input:$input){commit{oid}}}"""


@dataclass(frozen=True)
class Plan:
    head: str
    branch: str
    path: str
    before: bytes
    after: bytes
    preview: str

    def current(self, head: str, branch: str, content: bytes) -> bool:
        return (self.head, self.branch, self.before) == (head, branch, content)


def prepare(comment: Any, head: str, branch: str, content: bytes) -> Plan:
    chunks = re.findall(
        r"^```suggestion[ \t]*\n(.*?)^```[ \t]*$", comment.body.replace("\r\n", "\n"), re.M | re.S
    )
    if (
        not head
        or not branch
        or comment.outdated
        or comment.side != "RIGHT"
        or comment.commit_id != head
        or len(chunks) != 1
        or not comment.path
        or b"\0" in content
        or len(content) > 1_000_000
    ):
        raise ValueError(_STALE)
    lines = content.decode("utf-8").splitlines(keepends=True)
    start = comment.start_line or comment.line
    if not 1 <= start <= comment.line <= len(lines):
        raise ValueError(_STALE)
    last = lines[comment.line - 1]
    ending = "\r\n" if last.endswith("\r\n") else "\n"
    replacement = chunks[0].removesuffix("\n").replace("\n", ending)
    if chunks[0] and last.endswith("\n"):
        replacement += ending
    changed = "".join(lines[: start - 1]) + replacement + "".join(lines[comment.line :])
    after = changed.encode("utf-8")
    patch = "".join(
        difflib.unified_diff(lines, changed.splitlines(keepends=True), comment.path, comment.path)
    )
    if not patch or len(patch) > 6000:
        raise ValueError(
            "Review this change manually because a complete short preview is unavailable."
        )
    return Plan(head, branch, comment.path, content, after, patch)


def read(api: GitHubApi, repo: str, number: int, path: str) -> tuple[str, str, bytes]:
    from quill.core.github.accounts import active_github_account

    account = active_github_account()
    viewer = api.rest("GET", "/user").data.get("login")
    if not viewer or (account and account.login.casefold() != viewer.casefold()):
        raise ValueError("Check the active account before applying this suggestion.")
    level = effective_level(AccessStore.load().level(account.level_key if account else viewer))
    metadata = api.rest("GET", f"/repos/{repo}").data
    requirement, tier = EDITOR_REQUIREMENTS["github.commit_multiple_files"]
    role = repo_role(metadata.get("permissions"))
    if not role or check(requirement, ViewerContext(repo_role=role, level=level), tier):
        raise ValueError("Check repository write permission and the Workbench access level.")
    pull = api.rest("GET", f"/repos/{repo}/pulls/{number}").data
    head = pull["head"]
    branch, sha = str(head["ref"]), str(head["sha"])
    if (
        pull.get("state") != "open"
        or head["repo"]["full_name"] != repo
        or branch in (pull["base"]["ref"], metadata.get("default_branch"))
        or any(part in {"", ".", ".."} for part in path.split("/"))
    ):
        raise ValueError(_STALE)
    row = api.rest(
        "GET", f"/repos/{repo}/contents/{quote(path, safe='/')}", query={"ref": sha}
    ).data
    if row.get("type") != "file" or row.get("encoding") != "base64" or row.get("path") != path:
        raise ValueError(_STALE)
    return sha, branch, base64.b64decode(row["content"])


def commit(api: GitHubApi, repo: str, number: int, plan: Plan) -> None:
    stop_if_dry("apply a suggestion")
    if not plan.current(*read(api, repo, number, plan.path)):
        raise ValueError(_STALE)
    result = api.graphql(
        _COMMIT,
        {
            "input": {
                "branch": {"repositoryNameWithOwner": repo, "branchName": plan.branch},
                "expectedHeadOid": plan.head,
                "message": {"headline": f"Apply review suggestion for #{number}"},
                "fileChanges": {
                    "additions": [
                        {
                            "path": plan.path,
                            "contents": base64.b64encode(plan.after).decode("ascii"),
                        }
                    ]
                },
            }
        },
    )
    if not result.get("createCommitOnBranch", {}).get("commit", {}).get("oid"):
        raise ValueError("Check the branch before trying again.")
