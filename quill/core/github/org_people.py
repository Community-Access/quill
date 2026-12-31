"""An organization's people: roles, two-factor, and the checks that stop a lockout (PRD 18.4).

Every command that removes someone from an organization, makes a member an
outside collaborator, or takes a team's admin role away from a repository
asks here first, just before it sends anything, so it is refused when it
would leave you, or the organization, with nobody to manage it:

* :func:`member_problem`: removing a member who is the last owner, or
  yourself while you are an owner;
* :func:`convert_problem`: making yourself an outside collaborator (GitHub
  converts only members, so an owner is explained, not attempted);
* :func:`team_repo_problem`: taking admin from a team you are on, when that
  team is how you administer the repository.

:func:`member_rows` is the Members list with each person's role and
two-factor state, for the organization's Members node. wx-free and
strict-typed.
"""

from __future__ import annotations

from quill.core.github.access import AccessRow, lockout_problem
from quill.core.github.explore_models import ExploreRow
from quill.core.github.rest_transport import GitHubRestError
from quill.core.github.workbench_api import GitHubApi

__all__ = [
    "convert_problem",
    "member_problem",
    "member_rows",
    "owner_logins",
    "team_repo_problem",
    "two_factor_off",
    "viewer_login",
]


def viewer_login(api: GitHubApi) -> str:
    """The signed-in account's login."""
    data = api.rest("GET", "/user").data
    return str(data.get("login") or "") if isinstance(data, dict) else ""


_PAGES = 10
"""Pages of 100 read for one list: a thousand people."""


def _logins_read(api: GitHubApi, path: str, **query: str) -> tuple[list[str], bool]:
    """Every login on *path*, page by page, and whether the whole list was read.

    One page of 100 used to stand for the whole list: a member past it was
    shown "two-factor on" because they were not on the first page of the
    two-factor-off list (#4689 row 26).
    """
    found: list[str] = []
    for page in range(1, _PAGES + 1):
        data = api.rest("GET", path, query={**query, "per_page": "100", "page": str(page)}).data
        rows = [str(r.get("login") or "") for r in data or () if isinstance(r, dict)]
        found.extend(rows)
        if len(rows) < 100:
            return found, True
    return found, False


def _logins(api: GitHubApi, path: str, **query: str) -> list[str]:
    return _logins_read(api, path, **query)[0]


def owner_logins(api: GitHubApi, org: str) -> list[str]:
    """Every owner of *org*."""
    return _logins(api, f"/orgs/{org}/members", role="admin")


def two_factor_off(api: GitHubApi, org: str) -> list[str] | None:
    """Members without two-factor sign-in, or ``None`` when it is not known for everyone.

    ``None`` when GitHub shows it only to owners, and when the list is longer
    than QUILL reads: someone missing from a cut list is not known to have it on.
    """
    try:
        found, complete = _logins_read(api, f"/orgs/{org}/members", filter="2fa_disabled")
    except GitHubRestError as exc:
        if exc.status in (403, 404, 422):
            return None
        raise
    return found if complete else None


def _same(a: str, b: str) -> bool:
    return a.strip().lstrip("@").casefold() == b.strip().lstrip("@").casefold()


def member_problem(api: GitHubApi, org: str, login: str) -> str:
    """Why removing *login* from *org* is refused, or "" when it is safe."""
    me = viewer_login(api)
    owners = owner_logins(api, org)
    rows = [AccessRow(name, "person", "owner") for name in owners]
    role = "owner" if any(_same(login, o) for o in owners) else "member"
    target = AccessRow(next((o for o in owners if _same(o, login)), login), "person", role)
    return lockout_problem(rows, target, me)


def convert_problem(api: GitHubApi, org: str, login: str) -> str:
    """Why making *login* an outside collaborator of *org* is refused, or ""."""
    if _same(login, viewer_login(api)):
        return (
            "That takes you out of the organization and its teams. Another owner can do it "
            "if it is what you want."
        )
    if any(_same(login, owner) for owner in owner_logins(api, org)):
        return (
            f"{login} is an owner of {org}; GitHub makes only members outside collaborators. "
            "Change them to a member first."
        )
    return ""


def team_repo_problem(api: GitHubApi, org: str, team: str, repo: str) -> str:
    """Why taking admin on *repo* from *team* is refused: it is how you administer it."""
    me = viewer_login(api)
    if any(_same(me, owner) for owner in owner_logins(api, org)):
        return ""  # an owner administers every repository whatever the teams say
    try:
        api.rest("GET", f"/orgs/{org}/teams/{team}/memberships/{me}")
    except GitHubRestError as exc:
        if exc.status == 404:
            return ""  # you are not on the team
        raise
    direct = api.rest(
        "GET", f"/repos/{repo}/collaborators", query={"affiliation": "direct", "per_page": "100"}
    ).data
    for row in direct or ():
        if isinstance(row, dict) and _same(str(row.get("login") or ""), me):
            if (row.get("permissions") or {}).get("admin"):
                return ""  # you are an admin of it directly too
    return (
        f"That takes away your own admin access to {repo}: you have it through the team "
        f"{team}. Ask another admin of {repo}, or an owner of {org}, to do it if it is what "
        "you want."
    )


def member_rows(api: GitHubApi, org: str, warnings: list[str]) -> list[ExploreRow]:
    """The organization's members, each with their role and two-factor state, as sentences."""
    members, complete = _logins_read(api, f"/orgs/{org}/members")
    owners = {o.casefold() for o in owner_logins(api, org)}
    try:
        off_read = _logins_read(api, f"/orgs/{org}/members", filter="2fa_disabled")
    except GitHubRestError as exc:
        if exc.status not in (403, 404, 422):
            raise
        off_read = None
    off: set[str] | None = None
    unknown: set[str] = set()
    if off_read is None:
        warnings.append("Two-factor sign-in is shown only to the organization's owners.")
    elif not off_read[1]:
        warnings.append(
            "More members have two-factor sign-in off than QUILL reads, so it says "
            "two-factor not known for anyone it could not confirm."
        )
        unknown = {login.casefold() for login in off_read[0]}
    else:
        off = {login.casefold() for login in off_read[0]}
    page = f"https://github.com/orgs/{org}/people"
    rows = []
    for login in members:
        role = "owner" if login.casefold() in owners else "member"
        if off is not None:
            factor = ", two-factor off" if login.casefold() in off else ", two-factor on"
        elif off_read is not None and not off_read[1]:
            factor = ", two-factor off" if login.casefold() in unknown else ", two-factor not known"
        else:
            factor = ""
        label = f"{login}, {role}{factor}."
        rows.append(
            ExploreRow(label, f"{label}\n{page}", page, org, "resource", f"org_members:{login}")
        )
    if not complete:
        warnings.append(
            f"Showing the first {len(members)} members; GitHub's people page lists the rest."
        )
    return rows
