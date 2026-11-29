"""Linked fixes for a security alert: the pull request or commit GitHub points to (GX11d).

The Security Alert sheet's Fix page says what GitHub's data shows, in words, and
never more than it shows:

* **Dependabot**: the pull request that updates the package. Dependabot's own
  pull requests are searched for the package's name; one whose text names the
  alert's advisory (the GHSA id) is said to be *for this advisory*, the others
  *about the same package*.
* **Code scanning**: GitHub names no fixing change, so the page gives the
  commit the alert was last seen at and the pull requests that carry it, and
  says that is where it was last seen, not that it fixed anything.
* **Secret scanning**: the commit the secret was found in, and its pull
  requests, said the same way. A secret's value is never read.

A lookup GitHub refuses is said in words (``could not be read``), never as "no
fix": missing access is not the same as nothing to find. This only reads.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from quill.core.github.sheet_engine import Ident
from quill.core.workbench.properties import Value

__all__ = ["FixLinks", "fix_links", "fix_values"]

_SHORT = 7


class FixLinks:
    """What the Fix page says, and the one address worth opening first."""

    __slots__ = ("link", "words")

    def __init__(self, words: str, link: str = "") -> None:
        self.words = words
        self.link = link


def _map(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _why(exc: Exception) -> str:
    return _text(exc).strip() or exc.__class__.__name__


def _dependabot(api: Any, repo: str, alert: Mapping[str, Any]) -> FixLinks:
    package = _text(_map(_map(alert.get("dependency")).get("package")).get("name"))
    ghsa = _text(_map(alert.get("security_advisory")).get("ghsa_id"))
    if not package:
        return FixLinks("GitHub did not name this alert's package, so no pull request is matched.")
    query = f'repo:{repo} is:pr author:app/dependabot "{package}" in:title'
    try:
        found = api.rest("GET", "/search/issues", query={"q": query, "per_page": "30"}).data
    except Exception as exc:  # noqa: BLE001 - a refusal is said, never "no fix"
        return FixLinks(f"The pull requests could not be read ({_why(exc)}); this is not a none.")
    items = [i for i in _map(found).get("items") or () if isinstance(i, Mapping)]
    pulls = [i for i in items if i.get("pull_request")]

    def names_advisory(item: Mapping[str, Any]) -> bool:
        return bool(ghsa) and ghsa.lower() in _text(item.get("body")).lower()

    def order(item: Mapping[str, Any]) -> tuple[int, int, int]:
        return (
            not names_advisory(item),
            _text(item.get("state")) != "open",
            -int(item.get("number") or 0),
        )

    pulls.sort(key=order)
    if not pulls:
        return FixLinks(
            f"No Dependabot pull request for {package} was found. Dependabot opens a "
            "security update when a patched version exists; Open on GitHub to create one."
        )
    lines = []
    for item in pulls[:5]:
        merged = bool(_map(item.get("pull_request")).get("merged_at"))
        state = "merged" if merged else _text(item.get("state")) or "open"
        match = "for this advisory" if names_advisory(item) else f"about {package}"
        lines.append(
            f"Pull request #{item.get('number')}, {state}, {match}: {_text(item.get('title'))}"
        )
    first = pulls[0]
    return FixLinks("\n".join(lines), _text(first.get("html_url")))


def _pulls_of(api: Any, repo: str, sha: str) -> list[str]:
    data = api.rest("GET", f"/repos/{repo}/commits/{sha}/pulls", query={"per_page": "10"}).data
    return [
        f"#{p.get('number')}"
        for p in (data if isinstance(data, list) else ())
        if isinstance(p, Mapping)
    ]


def _commit_words(api: Any, repo: str, sha: str, said: str) -> FixLinks:
    link = f"https://github.com/{repo}/commit/{sha}"
    try:
        pulls = _pulls_of(api, repo, sha)
    except Exception as exc:  # noqa: BLE001 - the commit is still worth saying
        return FixLinks(
            f"{said} commit {sha[:_SHORT]}; its pull requests could not be read ({_why(exc)}).",
            link,
        )
    carried = (
        f", in pull request{'s' if len(pulls) > 1 else ''} {', '.join(pulls)}"
        if pulls
        else ", in no pull request"
    )
    return FixLinks(f"{said} commit {sha[:_SHORT]}{carried}.", link)


def _code_scanning(api: Any, repo: str, alert: Mapping[str, Any]) -> FixLinks:
    sha = _text(_map(alert.get("most_recent_instance")).get("commit_sha"))
    fixed = _text(alert.get("fixed_at"))[:10]
    head = f"Fixed {fixed}. " if fixed else ""
    if not sha:
        return FixLinks(
            head + "GitHub names no commit for this alert, and none is said to have fixed it."
        )
    found = _commit_words(api, repo, sha, "GitHub last saw this alert at")
    return FixLinks(
        head + found.words + " GitHub does not name the change that fixed a code scanning alert.",
        found.link,
    )


def _secret(api: Any, repo: str, number: int) -> FixLinks:
    try:
        data = api.rest("GET", f"/repos/{repo}/secret-scanning/alerts/{number}/locations").data
    except Exception as exc:  # noqa: BLE001 - a refusal is said, never "no fix"
        return FixLinks(f"Where the secret was found could not be read ({_why(exc)}).")
    commits = [
        _text(_map(loc.get("details")).get("commit_sha"))
        for loc in (data if isinstance(data, list) else ())
        if isinstance(loc, Mapping) and loc.get("type") == "commit"
    ]
    commits = [c for c in dict.fromkeys(commits) if c]
    if not commits:
        return FixLinks(
            "GitHub names no commit for this secret. Revoke it where it was issued: "
            "closing the alert does not make it safe."
        )
    found = _commit_words(api, repo, commits[0], "The secret was found in")
    more = f" It is in {len(commits)} commits." if len(commits) > 1 else ""
    return FixLinks(
        found.words + more + " Revoke it where it was issued: removing it from history does "
        "not make it safe.",
        found.link,
    )


def fix_links(api: Any, repo: str, alert_path: str, number: int) -> FixLinks:
    """The fix evidence for one alert, by its kind; reads only."""
    kind = alert_path.split("/", 1)[0]
    if kind == "secret-scanning":
        return _secret(api, repo, number)
    try:
        alert = _map(api.rest("GET", f"/repos/{repo}/{alert_path}/{number}").data)
    except Exception as exc:  # noqa: BLE001
        return FixLinks(f"The alert could not be read again ({_why(exc)}).")
    if kind == "dependabot":
        return _dependabot(api, repo, alert)
    return _code_scanning(api, repo, alert)


def fix_values(api: Any, ident: Ident) -> dict[str, Value]:
    """The Fix page's two fields, for the sheet engine."""
    try:
        number = int(ident.get("number") or 0)
        found = fix_links(api, ident["repo"], ident.get("alert_path", ""), number)
    except Exception as exc:  # noqa: BLE001 - the sheet still opens
        found = FixLinks(f"The fix could not be looked up ({_why(exc)}).")
    return {"fix_note": found.words, "fix_link": found.link}
