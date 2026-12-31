"""Typed GitHub names checked before they become part of an API path (#4689 row 6).

A login, team slug or ``owner/name`` typed into a box (Add, Invite, a
CODEOWNERS owner) is put into a REST path such as
``/orgs/{org}/teams/{name}/repos/{repo}``. Without a check, ``docs/../x`` or
``kelly?role=admin`` would aim the request at something other than the named
account or team. Each function here answers "" for a name GitHub could have,
or the sentence that says why not; :func:`checked_name` raises instead.

wx-free and strict-typed.
"""

from __future__ import annotations

import re

from quill.core.error_codes import CodedError

__all__ = ["GitHubNameError", "checked_name", "name_problem"]

#: A login, organization or team slug: letters, digits, ``-``, ``_`` and ``.``,
#: starting with a letter or digit (the shape ``org_admin`` already accepts).
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,98}$")
_REPO_NAME = re.compile(r"^[A-Za-z0-9._-]{1,100}$")

_WHAT = {"person": "account name", "team": "team slug", "repository": "repository"}


class GitHubNameError(CodedError, ValueError):
    """A typed name that cannot be a GitHub account, team or repository."""

    code = "QUILL-GITHUB-NAME-INVALID"


def name_problem(name: str, kind: str = "person") -> str:
    """ "" when *name* can be a GitHub *kind* (person, team or repository); else why not."""
    what = _WHAT.get(kind, "account name")
    if kind == "repository":
        owner, slash, repo = name.partition("/")
        ok = bool(slash) and bool(_NAME.fullmatch(owner)) and bool(_REPO_NAME.fullmatch(repo))
        ok = ok and repo not in {".", ".."}
        if ok:
            return ""
        return f"{name!r} is not a repository. Type it as owner/name."
    if _NAME.fullmatch(name):
        return ""
    if "@" in name:
        return f"{name!r} is an email address; type the person's GitHub account name instead."
    return f"{name!r} is not a GitHub {what}: use letters, digits and hyphens only."


def checked_name(who: str, kind: str = "person") -> str:
    """*who* without spaces or a leading ``@``, or :class:`GitHubNameError` saying why not."""
    name = who.strip().lstrip("@")
    problem = name_problem(name, kind)
    if problem:
        raise GitHubNameError(problem)
    return name
