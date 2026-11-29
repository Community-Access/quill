"""Classic branch protection, read and written whole (GitHub PRD 18.3.1, GH-R-064).

GitHub replaces a branch's protection whole on a PUT, so a save that sent
only the settings on the sheet would quietly drop everything else: who may
push, who may dismiss reviews, who may skip the pull request. :func:`values`
reads every setting GitHub returns; :func:`body` writes back exactly what was
there, with the sheet's edits applied, and :func:`requests` adds the one
setting GitHub keeps on its own endpoint (signed commits).

wx-free and strict-typed.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.github.rest_transport import GitHubRestError
from quill.core.github.workbench_api import GitHubApi

__all__ = [
    "FLAGS",
    "ProtectionRefused",
    "body",
    "protect_branch",
    "read_protection",
    "remove_protection",
    "requests",
    "starter_body",
    "values",
    "who_words",
]


class ProtectionRefused(CodedError):
    code = "QUILL-GITHUB-PROTECTION-REFUSED"


#: The on-or-off settings: the sheet's key, GitHub's key, and the words.
FLAGS: tuple[tuple[str, str, str], ...] = (
    ("enforce_admins", "enforce_admins", "Include administrators"),
    ("linear_history", "required_linear_history", "Require linear history"),
    ("allow_force_pushes", "allow_force_pushes", "Allow force pushes"),
    ("allow_deletions", "allow_deletions", "Allow deletion"),
    ("resolve_threads", "required_conversation_resolution", "Require conversations resolved"),
    ("block_creations", "block_creations", "Block creating matching branches"),
    ("lock_branch", "lock_branch", "Lock the branch (read-only)"),
    ("allow_fork_syncing", "allow_fork_syncing", "Let forks sync a locked branch"),
)
#: Pull request settings: the sheet's key and GitHub's key.
_REVIEWS = (
    ("dismiss_stale", "dismiss_stale_reviews"),
    ("code_owners", "require_code_owner_reviews"),
    ("last_push", "require_last_push_approval"),
)


def _on(data: Mapping[str, Any], key: str) -> bool:
    found = data.get(key)
    return bool(found.get("enabled")) if isinstance(found, Mapping) else bool(found)


def _names(group: object) -> dict[str, list[str]]:
    """GitHub's {users: [{login}], teams: [{slug}], apps: [{slug}]} as names, for a PUT."""
    found: dict[str, list[str]] = {"users": [], "teams": [], "apps": []}
    if isinstance(group, Mapping):
        for kind, key in (("users", "login"), ("teams", "slug"), ("apps", "slug")):
            items = group.get(kind) or ()
            found[kind] = [str(item.get(key) or "") for item in items if isinstance(item, Mapping)]
    return found


def who_words(group: object, nobody: str) -> str:
    """ "people kelly; teams docs; apps dependabot", or *nobody*."""
    names = _names(group)
    parts = [f"{kind} {', '.join(found)}" for kind, found in names.items() if found]
    return "; ".join(parts) if parts else nobody


def values(data: Mapping[str, Any]) -> dict[str, object]:
    """Every setting of a branch's protection, as the sheet shows it."""
    reviews = data.get("required_pull_request_reviews")
    checks = data.get("required_status_checks")
    pr: Mapping[str, Any] = reviews if isinstance(reviews, Mapping) else {}
    found: dict[str, object] = {
        "approvals": int(pr.get("required_approving_review_count") or 0),
        "require_pr": isinstance(reviews, Mapping),
        "status_checks": tuple(str(c) for c in (checks or {}).get("contexts") or ())
        if isinstance(checks, Mapping)
        else (),
        "strict": bool(checks.get("strict")) if isinstance(checks, Mapping) else False,
        "signatures": _on(data, "required_signatures"),
        "push_restrictions": who_words(data.get("restrictions"), "Anyone with write access."),
        "dismissers": who_words(pr.get("dismissal_restrictions"), "Anyone who may approve."),
        "pr_bypass": who_words(pr.get("bypass_pull_request_allowances"), "Nobody."),
        "raw_json": json.dumps(dict(data)),
    }
    for key, api in _REVIEWS:
        found[key] = bool(pr.get(api))
    for key, api, _words in FLAGS:
        found[key] = _on(data, api)
    return found


def body(protection: Mapping[str, Any], edits: Mapping[str, object]) -> dict[str, object]:
    """The whole PUT body: what GitHub sent, every list of names kept, the edits applied."""
    reviews = protection.get("required_pull_request_reviews")
    checks = protection.get("required_status_checks")
    restrictions = protection.get("restrictions")
    pr: dict[str, Any] | None = None
    if isinstance(reviews, Mapping):
        pr = {
            "required_approving_review_count": reviews.get("required_approving_review_count", 1),
            "dismissal_restrictions": _names(reviews.get("dismissal_restrictions")),
            "bypass_pull_request_allowances": _names(reviews.get("bypass_pull_request_allowances")),
        }
        for _key, api in _REVIEWS:
            pr[api] = bool(reviews.get(api))
    found: dict[str, Any] = {
        "required_status_checks": (
            {"strict": bool(checks.get("strict")), "contexts": list(checks.get("contexts") or ())}
            if isinstance(checks, Mapping)
            else None
        ),
        "required_pull_request_reviews": pr,
        "restrictions": _names(restrictions) if isinstance(restrictions, Mapping) else None,
    }
    for key, api, _words in FLAGS:
        found[api] = bool(edits[key]) if key in edits else _on(protection, api)
    if "approvals" in edits:
        count = int(str(edits["approvals"] or 0))
        found["required_pull_request_reviews"] = (
            {**(pr or {}), "required_approving_review_count": count} if count else None
        )
    if found["required_pull_request_reviews"] is not None:
        for key, api in _REVIEWS:
            if key in edits:
                found["required_pull_request_reviews"][api] = bool(edits[key])
    elif any(key in edits for key, _api in _REVIEWS):
        found["required_pull_request_reviews"] = {
            "required_approving_review_count": 1,
            **{api: bool(edits.get(key, False)) for key, api in _REVIEWS},
        }
    if "status_checks" in edits and isinstance(edits["status_checks"], tuple):
        contexts = list(edits["status_checks"])
        strict = bool(edits.get("strict", (checks or {}).get("strict", False)))
        found["required_status_checks"] = (
            {"strict": strict, "contexts": contexts} if contexts else None
        )
    elif "strict" in edits and found["required_status_checks"] is not None:
        found["required_status_checks"]["strict"] = bool(edits["strict"])
    return found


def requests(
    repo: str, branch: str, protection: Mapping[str, Any], edits: Mapping[str, object]
) -> list[tuple[str, str, dict[str, object]]]:
    """The PUT of the whole protection, and signed commits on their own endpoint."""
    path = f"/repos/{repo}/branches/{branch}/protection"
    whole = {key: value for key, value in edits.items() if key != "signatures"}
    found: list[tuple[str, str, dict[str, object]]] = []
    if whole or "signatures" not in edits:
        found.append(("PUT", path, body(protection, whole)))
    if "signatures" in edits:
        method = "POST" if edits["signatures"] else "DELETE"
        found.append((method, f"{path}/required_signatures", {}))
    return found


# ---------------------------------------------------------------------------
# Create and remove
# ---------------------------------------------------------------------------

_MAX_APPROVALS = 10


def starter_body(approvals: int = 1, *, block_force_pushes: bool = True) -> dict[str, object]:
    """The PUT that makes a branch's first protection: a pull request, nothing else.

    GitHub wants all four top-level settings named, so the rest are sent as off. Every
    other setting is on the branch's protection sheet afterwards (Alt+Enter).
    """
    if not 0 <= approvals <= _MAX_APPROVALS:
        raise ProtectionRefused(f"Approvals are from 0 to {_MAX_APPROVALS}, not {approvals}.")
    return {
        "required_status_checks": None,
        "enforce_admins": False,
        "required_pull_request_reviews": (
            {"required_approving_review_count": approvals} if approvals else None
        ),
        "restrictions": None,
        "allow_force_pushes": not block_force_pushes,
        "allow_deletions": False,
    }


def _path(repo: str, branch: str) -> str:
    return f"/repos/{repo}/branches/{branch}/protection"


def read_protection(api: GitHubApi, repo: str, branch: str) -> dict[str, Any] | None:
    """The branch's protection as GitHub has it now; None when it has none (GitHub's 404)."""
    try:
        found = api.rest("GET", _path(repo, branch)).data
    except GitHubRestError as exc:
        if exc.status == 404 and "not protected" in str(exc).casefold():
            return None
        raise ProtectionRefused(f"the protection of {branch} could not be read ({exc})") from exc
    return dict(found) if isinstance(found, Mapping) else {}


def _refused(exc: GitHubRestError, doing: str) -> ProtectionRefused:
    if exc.status in (401, 403):
        return ProtectionRefused(
            f"GitHub refused it; {doing} needs admin access to the repository."
        )
    return ProtectionRefused(str(exc))


def protect_branch(api: GitHubApi, repo: str, branch: str, *, approvals: int = 1) -> str:
    """Protect *branch* for the first time; the sentence is said from GitHub's answer."""
    from quill.core.github.rulesets import classic_as_rules, summary

    if read_protection(api, repo, branch) is not None:
        raise ProtectionRefused(
            f"{branch} in {repo} is already protected. Open its protection sheet to change it."
        )
    sent = starter_body(approvals)
    try:
        made = api.rest("PUT", _path(repo, branch), body=sent).data
    except GitHubRestError as exc:
        raise _refused(exc, "protecting a branch") from exc
    # The answer is the protection as it now stands; an empty one says nothing, so read it.
    answer = (
        made if isinstance(made, Mapping) and "url" in made else read_protection(api, repo, branch)
    )
    if answer is None:
        raise ProtectionRefused(f"GitHub accepted the request but {branch} shows no protection.")
    return f"Protected {branch} in {repo}: {summary(classic_as_rules(answer, branch))}"


def remove_protection(api: GitHubApi, repo: str, branch: str, *, seen: Mapping[str, Any]) -> str:
    """Remove all classic protection from *branch*, if it is still as the person saw it.

    *seen* is what was read when the question was asked; if GitHub's protection is no
    longer that, somebody changed it, and nothing is removed.
    """
    now = read_protection(api, repo, branch)
    if now is None:
        return f"{branch} in {repo} has no protection; there was nothing to remove."
    if _comparable(now) != _comparable(seen):
        raise ProtectionRefused(
            f"The protection of {branch} changed on GitHub since you looked at it. "
            "Nothing was removed; open it again."
        )
    try:
        api.rest("DELETE", _path(repo, branch))
    except GitHubRestError as exc:
        raise _refused(exc, "removing protection") from exc
    if read_protection(api, repo, branch) is not None:
        raise ProtectionRefused(f"GitHub accepted the request but {branch} is still protected.")
    return f"Removed all protection from {branch} in {repo}. GitHub shows it unprotected."


def _comparable(data: Mapping[str, Any]) -> str:
    return json.dumps(dict(data), sort_keys=True, default=str)
