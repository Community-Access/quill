"""GitHub Pages and your personal lists, across the repositories of a set (slice H, BN).

Two by-name places that GitHub keeps one repository (or one person) at a time:

- **Pages**: each repository has at most one site, so the rows are the site's
  settings by their sheet names (Build, Branch and folder, Custom domain,
  Enforce HTTPS, Status), each with how many sites have each value. A
  repository with no site is "no Pages site in", never counted as off.
  **Make Them the Same** sets the winning build, branch and folder, or HTTPS in
  each site, as the Repository sheet's Pages page does in one (admin access in
  each); a custom domain belongs to one site and Status is read from GitHub, so
  those two are refused with the reason. **Add to Missing** turns Pages on, as
  :func:`quill.core.github.pages_tools.turn_on` does in one, in the repositories
  you choose, built the way most of the sites in the set are built.
- **Your lists**: whether *you* star each repository, and how you watch it.
  These are yours, not a repository's, but over a set they are one question
  ("I starred 6 of these 20; which?"). **Make Them the Same** stars or unstars,
  or sets the watch level, across the set. A star is public; the preview says
  so. Saved replies belong to no repository, and favorites live on this computer,
  so neither is part of an across-repositories view.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import quote

from quill.core.github.across_by_name import ByNameRow, Copy, Survey
from quill.core.github.across_changes import LogEntry, Outcome, Plan, Result, Step, blocked_for
from quill.core.github.rest_transport import GitHubRestError

__all__ = [
    "KINDS_HERE",
    "LIST_ROWS",
    "PAGES_ROWS",
    "apply_lists",
    "apply_pages",
    "plan_lists_same",
    "plan_pages_add",
    "plan_pages_same",
    "read_copies",
    "sentence",
]

#: The by-name kinds this module reads and changes.
KINDS_HERE = frozenset({"pages", "lists"})

BUILD = "Build"
SOURCE = "Branch and folder"
DOMAIN = "Custom domain"
HTTPS = "Enforce HTTPS"
STATUS = "Status"
PAGES_ROWS = (BUILD, SOURCE, DOMAIN, HTTPS, STATUS)

STARRED = "Starred"
WATCH = "Watch level"
FAVORITE = "Favorite"
FAVORITE_WORD = "a favorite"
NOT_FAVORITE_WORD = "not a favorite"
LIST_ROWS = (STARRED, WATCH, FAVORITE)

_WORKFLOW_SOURCE = "none, a workflow builds it"
_NO_DOMAIN = "none"
#: What each Pages row is called to the sheet's engine (Change History's Undo).
_SHEET_KEY = {BUILD: "pages_build_type", SOURCE: "pages_source", HTTPS: "pages_https"}
_BUILD_WORDS = {"legacy": "from a branch", "workflow": "by a workflow"}
_BUILD_API = {words: api for api, words in _BUILD_WORDS.items()}


def _on(flag: object) -> str:
    return "on" if flag else "off"


# -- reading ------------------------------------------------------------------------


def _pages_values(data: Mapping[str, Any]) -> dict[str, str]:
    build = _BUILD_WORDS.get(str(data.get("build_type") or ""), str(data.get("build_type") or ""))
    source = data.get("source")
    branch = str(source.get("branch") or "") if isinstance(source, Mapping) else ""
    folder = str(source.get("path") or "/") if isinstance(source, Mapping) else "/"
    return {
        BUILD: build,
        SOURCE: f"{branch} {folder}".strip() if branch else _WORKFLOW_SOURCE,
        DOMAIN: str(data.get("cname") or _NO_DOMAIN),
        HTTPS: _on(data.get("https_enforced")),
        STATUS: str(data.get("status") or "not built yet"),
    }


def _pages(api: Any, repo: str) -> list[Copy]:
    try:
        data = api.rest("GET", f"/repos/{repo}/pages").data
    except GitHubRestError as exc:
        if exc.status == 404:
            return []  # no site: the repository is "missing", not unread
        raise
    values = _pages_values(data if isinstance(data, Mapping) else {})
    return [
        Copy(repo, name, (("value", values[name]),), _SHEET_KEY.get(name, name))
        for name in PAGES_ROWS
    ]


def _watch_level(api: Any, repo: str) -> str:
    try:
        data = api.rest("GET", f"/repos/{repo}/subscription").data
    except GitHubRestError as exc:
        if exc.status == 404:
            return "not watching"
        raise
    data = data if isinstance(data, Mapping) else {}
    if data.get("ignored"):
        return "ignoring"
    return "watching" if data.get("subscribed") else "not watching"


def _is_starred(api: Any, repo: str) -> bool:
    try:
        return bool(api.rest("GET", f"/user/starred/{quote(repo, safe='/')}").status == 204)
    except GitHubRestError as exc:
        if exc.status == 404:
            return False
        raise


def _lists(api: Any, repo: str, local: Mapping[str, Any]) -> list[Copy]:
    star = "starred" if _is_starred(api, repo) else "not starred"
    found = [
        Copy(repo, STARRED, (("value", star),), "star"),
        Copy(repo, WATCH, (("value", _watch_level(api, repo)),), "watch"),
    ]
    favorites = local.get("favorites")
    if favorites is not None:  # this computer's list; absent when the caller has no store
        word = FAVORITE_WORD if repo.casefold() in favorites else NOT_FAVORITE_WORD
        found.append(Copy(repo, FAVORITE, (("value", word),), "favorite"))
    return found


def read_copies(
    api: Any, kind: str, repo: str, local: Mapping[str, Any] | None = None
) -> list[Copy]:
    """*kind*'s copies in *repo*. Raises on a refusal, which the survey says per repository."""
    if kind == "pages":
        return _pages(api, repo)
    if kind == "lists":
        return _lists(api, repo, local or {})
    raise ValueError(f"Unknown kind {kind!r}.")


def _counted(row: ByNameRow) -> str:
    counts: dict[str, int] = {}
    for copy in row.copies:
        counts[copy.prop("value")] = counts.get(copy.prop("value"), 0) + 1
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return ", ".join(f"{value} in {count}" for value, count in ordered)


def sentence(row: ByNameRow) -> str:
    """A Pages or Your Lists row in one sentence; "" for the other kinds."""
    if row.kind not in KINDS_HERE:
        return ""
    parts = [f"{row.name}: {_counted(row)}"]
    if row.missing:
        parts.append(f"no Pages site in {len(row.missing)}")
    if row.unread:
        parts.append(f"{len(row.unread)} could not be read")
    return ", ".join(parts)


# -- Make Them the Same --------------------------------------------------------------


def _refusal(row_name: str) -> str:
    if row_name == DOMAIN:
        return "a custom domain belongs to one site: GitHub will not give one name to two"
    if row_name == STATUS:
        return "the status is what GitHub reports about the site; it is not a setting"
    return ""


def plan_pages_same(survey: Survey, row: ByNameRow, winner: Sequence[tuple[str, str]]) -> Plan:
    """Every Pages site takes the winning value of one setting; admin access in each."""
    value = dict(winner).get("value", "")
    refused = _refusal(row.name)
    steps = []
    for copy in row.copies:
        if copy.prop("value") == value:
            steps.append(Step(copy.repository, "skip", after=f"already {value}", copy=copy))
            continue
        blocked = refused or blocked_for(survey, copy.repository, admin=True)
        if not blocked and row.name == SOURCE:
            blocked = _source_refusal(survey, copy.repository, value)
        steps.append(
            Step(copy.repository, "update", copy.prop("value"), value, blocked, copy, tuple(winner))
        )
    return Plan(survey.kind, row.name, "Make the same", tuple(steps))


def _source_refusal(survey: Survey, repo: str, value: str) -> str:
    if value == _WORKFLOW_SOURCE:
        return "a workflow builds that site, so it has no branch to copy"
    here = survey.has(repo, BUILD)
    if here is not None and here.prop("value") == _BUILD_WORDS["workflow"]:
        return "a workflow builds this site and ignores a branch; change Build first"
    return ""


def _pages_body(row: str, value: str) -> dict[str, object]:
    if row == BUILD:
        return {"build_type": _BUILD_API[value]}
    if row == HTTPS:
        return {"https_enforced": value == "on"}
    from quill.core.github.sheets_repo_more import pages_source

    return {"source": pages_source(value)}


def _now(api: Any, repo: str, row: str) -> str:
    return next((c.prop("value") for c in _pages(api, repo) if c.name == row), "")


def _pages_changed(api: Any, plan: Plan, step: Step) -> str:
    if plan.operation == "Turn on":
        return "" if not _pages(api, step.repository) else "Pages is already on there"
    copy = step.copy
    if copy is not None and _now(api, step.repository, plan.name) != copy.prop("value"):
        return "it was changed on GitHub since you looked"
    return ""


def _pages_run(api: Any, plan: Plan, step: Step) -> Outcome:
    if plan.operation == "Turn on":
        return _turn_on(api, plan, step)
    copy = step.copy
    if copy is None or step.action != "update":
        raise ValueError(f"Pages cannot {step.action}.")
    value = dict(step.body).get("value", "")
    api.rest("PUT", f"/repos/{step.repository}/pages", body=_pages_body(plan.name, value))
    proven = _now(api, step.repository, plan.name) == value
    said = f"set to {value}"
    key = _SHEET_KEY[plan.name]
    before: object = copy.prop("value")
    after: object = value
    if plan.name == HTTPS:  # the sheet's field is a check box
        before, after = before == "on", value == "on"
    target = f"{step.repository} Pages {plan.name}"
    ident = (("repo", step.repository),)
    return said, LogEntry(
        "repository", ident, target, said, ((key, plan.name, before, after),), True, proven
    )


def apply_pages(api: Any, plan: Plan) -> list[Result]:
    """Run a Pages plan, one result per repository. Runs off the UI thread."""
    from quill.core.github.across_changes import apply

    return apply(api, plan, runner=_pages_run, check=_pages_changed)


# -- Add to Missing: turn Pages on ----------------------------------------------------


def _commonest(row: ByNameRow | None, skip: str = "") -> str:
    counts: dict[str, int] = {}
    for copy in row.copies if row is not None else ():
        value = copy.prop("value")
        if value and value != skip:
            counts[value] = counts.get(value, 0) + 1
    return min(counts.items(), key=lambda pair: (-pair[1], pair[0]))[0] if counts else ""


def pages_recipe(survey: Survey) -> tuple[bool, str, str, str]:
    """(by a workflow, branch, folder, why not) as most sites in the set are built."""
    build = _commonest(survey.row(BUILD))
    if not build:
        return False, "", "/", "no site in the set to copy"
    if build == _BUILD_WORDS["workflow"]:
        return True, "", "/", ""
    source = _commonest(survey.row(SOURCE), _WORKFLOW_SOURCE)
    branch, _space, folder = source.partition(" ")
    if not branch:
        return False, "", "/", "no site in the set publishes from a branch to copy"
    return False, branch, folder or "/", ""


def plan_pages_add(survey: Survey, row: ByNameRow, targets: Sequence[str]) -> Plan:
    """Turn Pages on in *targets*, built the way most of the set's sites are."""
    workflow, branch, folder, why = pages_recipe(survey)
    how = "by a workflow" if workflow else f"from {branch}{'' if folder == '/' else folder}"
    steps = []
    for repo in targets:
        blocked = why or blocked_for(survey, repo, admin=True)
        body = (("workflow", "yes" if workflow else "no"), ("branch", branch), ("folder", folder))
        steps.append(Step(repo, "turn Pages on", "", how, blocked, None, body))
    return Plan(survey.kind, row.name, "Turn on", tuple(steps))


def _turn_on(api: Any, plan: Plan, step: Step) -> Outcome:
    from quill.core.github.pages_tools import turn_on

    body = dict(step.body)
    said = turn_on(
        api,
        step.repository,
        workflow=body.get("workflow") == "yes",
        branch=body.get("branch", ""),
        folder=body.get("folder", "/"),
    )
    target = f"{step.repository} Pages"
    ident = (("repo", step.repository),)
    return said, LogEntry("repository", ident, target, said, (), False, True)


# -- Your lists ---------------------------------------------------------------------


def plan_lists_same(survey: Survey, row: ByNameRow, winner: Sequence[tuple[str, str]]) -> Plan:
    """Every repository takes the winning star or watch level; no repository access needed."""
    value = dict(winner).get("value", "")
    steps = []
    for copy in row.copies:
        if copy.prop("value") == value:
            steps.append(Step(copy.repository, "skip", after=f"already {value}", copy=copy))
            continue
        note = " (a star is public: it shows on your profile)" if value == "starred" else ""
        if row.name == FAVORITE:
            note = " (a shortcut on this computer; GitHub is not told)"
        steps.append(
            Step(
                copy.repository,
                "update",
                copy.prop("value"),
                value + note,
                "",
                copy,
                tuple(winner),
            )
        )
    return Plan(survey.kind, row.name, "Make the same", tuple(steps))


def _list_now(api: Any, repo: str, row: str, store: Any = None) -> str:
    if row == FAVORITE:
        return FAVORITE_WORD if store.is_favorite_repository(repo) else NOT_FAVORITE_WORD
    if row == STARRED:
        return "starred" if _is_starred(api, repo) else "not starred"
    return _watch_level(api, repo)


def _lists_run(api: Any, plan: Plan, step: Step) -> Outcome:
    copy = step.copy
    if copy is None or step.action != "update":
        raise ValueError(f"Your lists cannot {step.action}.")
    value = dict(step.body).get("value", "")
    repo = step.repository
    if plan.name == STARRED:
        path = f"/user/starred/{quote(repo, safe='/')}"
        api.rest("PUT" if value == "starred" else "DELETE", path)
    elif value == "not watching":
        api.rest("DELETE", f"/repos/{repo}/subscription")
    else:
        body = {"subscribed": True} if value == "watching" else {"ignored": True}
        api.rest("PUT", f"/repos/{repo}/subscription", body=body)
    proven = _list_now(api, repo, plan.name) == value
    said = (
        value
        if proven
        else f"GitHub accepted it, but still reports {_list_now(api, repo, plan.name)}"
    )
    target = f"{repo} {plan.name}"
    ident = (("repo", repo),)
    if plan.name == STARRED:  # the Repository sheet's Starred field undoes it
        change = (("starred", "Starred", copy.prop("value") == "starred", value == "starred"),)
        return said, LogEntry("repository", ident, target, said, change, True, proven)
    return said, LogEntry("repository", ident, target, said, (), False, proven)


def apply_lists(api: Any, plan: Plan, store: Any = None) -> list[Result]:
    """Run a lists plan, one result per repository. Runs off the UI thread.

    *store* is this computer's TrackedAccounts, which the Favorite row reads and
    changes; GitHub is never told about a favorite.
    """
    from quill.core.github.across_changes import apply

    def changed(_api: Any, plan: Plan, step: Step) -> str:
        copy = step.copy
        now = _list_now(api, step.repository, plan.name, store)
        if copy is not None and now != copy.prop("value"):
            where = "" if plan.name == FAVORITE else " on GitHub"
            return f"it was changed{where} since you looked"
        return ""

    def run(_api: Any, plan: Plan, step: Step) -> Outcome:
        copy = step.copy
        if copy is None or step.action != "update":
            raise ValueError(f"Your lists cannot {step.action}.")
        value = dict(step.body).get("value", "")
        repo = step.repository
        if plan.name == FAVORITE:
            said = store.set_favorite_repository(repo, value == FAVORITE_WORD)
            ident = (("repo", repo),)
            return said, LogEntry("repository", ident, f"{repo} favorite", said, (), False, True)
        return _lists_run(api, plan, step)

    return apply(api, plan, runner=run, check=changed)
