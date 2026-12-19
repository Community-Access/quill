"""Alerts grouped by what they are about: "lodash, high: 7 alerts in 5 repositories" (GX11e).

A repository's or an organization's alert lists read one alert at a time, so the
same weak package in five repositories is five rows to open one by one. This
reads every page of the lists (stoppable, like the Security Overview) and says
the groups, worst first:

* **Dependabot** alerts group by package, and say how many advisories are behind it;
* **code scanning** alerts group by rule and tool;
* **secret scanning** alerts group by the kind of secret, and only count: each
  leaked secret is its own, and its value is never asked for (``hide_secret``).

This only reads and counts. It never dismisses anything: dismissing the copies of
one alert is Dismiss Everywhere's job, which asks for a reason first.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from quill.core.github.every_page import Paging, read_every_page
from quill.core.github.quick_actions import fill, refusal
from quill.core.github.rest_transport import GitHubRestError

__all__ = ["AlertGroup", "alert_groups", "group_alerts", "say_groups"]

_SEVERITIES = ("critical", "high", "medium", "moderate", "low", "warning", "note", "error")
_KINDS = (
    ("dependabot", "Dependabot"),
    ("code-scanning", "code scanning"),
    ("secret-scanning", "secret scanning"),
)
_PAGE = 100


@dataclass
class AlertGroup:
    """One thing several alerts are about."""

    kind: str  # the label: Dependabot, code scanning, secret scanning
    name: str
    severity: str = ""
    alerts: int = 0
    repositories: set[str] = field(default_factory=set)
    advisories: set[str] = field(default_factory=set)


def _map(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _rank(severity: str) -> int:
    return _SEVERITIES.index(severity) if severity in _SEVERITIES else len(_SEVERITIES)


def _about(key: str, alert: Mapping[str, Any]) -> tuple[str, str, str]:
    """(name, severity, advisory) of one alert from GitHub's answer."""
    if key == "dependabot":
        advisory = _map(alert.get("security_advisory"))
        package = _map(_map(alert.get("dependency")).get("package"))
        name = _text(package.get("name")) or "an unnamed package"
        severity = _text(advisory.get("severity")).lower()
        return name, severity, _text(advisory.get("ghsa_id"))
    if key == "code-scanning":
        rule = _map(alert.get("rule"))
        tool = _text(_map(alert.get("tool")).get("name"))
        name = _text(rule.get("id") or rule.get("name") or rule.get("description")) or "a rule"
        severity = _text(rule.get("security_severity_level") or rule.get("severity")).lower()
        return (f"{name} ({tool})" if tool else name), severity, ""
    kind = _text(alert.get("secret_type_display_name") or alert.get("secret_type"))
    return kind or "an unnamed kind of secret", "", ""


def group_alerts(
    found: Mapping[str, list[Mapping[str, Any]]], repository: str = ""
) -> list[AlertGroup]:
    """Groups of the alerts in *found* (REST key to rows), worst first, then widest.

    *repository* names the one repository a repository's list is read from; an
    organization's rows name their own.
    """
    groups: dict[tuple[str, str], AlertGroup] = {}
    labels = dict(_KINDS)
    for key, alerts in found.items():
        for alert in alerts:
            name, severity, advisory = _about(key, alert)
            where = _text(_map(alert.get("repository")).get("full_name")) or repository
            group = groups.setdefault((key, name), AlertGroup(labels[key], name))
            group.alerts += 1
            if where:
                group.repositories.add(where)
            if advisory:
                group.advisories.add(advisory)
            if _rank(severity) < _rank(group.severity) or not group.severity:
                group.severity = severity or group.severity
    return sorted(
        groups.values(),
        key=lambda g: (_rank(g.severity), -len(g.repositories), -g.alerts, g.kind, g.name.lower()),
    )


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _line(group: AlertGroup, whole: bool) -> str:
    head = f"{group.name}, {group.severity}" if group.severity else group.name
    said = _count(group.alerts, "alert", "alerts")
    if whole:
        said += " in " + _count(len(group.repositories), "repository", "repositories")
    if len(group.advisories) > 1:
        said += f", {len(group.advisories)} advisories"
    return f"{head}: {said} ({group.kind})."


def say_groups(
    groups: list[AlertGroup], scope: str, *, whole: bool, read: str, refused: list[str]
) -> str:
    """The groups as lines, then how much was read, then any kind GitHub would not show."""
    if not groups and not refused:
        return f"No open security alerts in {scope}. {read}"
    lines = [f"Open security alerts in {scope}, grouped by what they are about, worst first."]
    lines += [_line(group, whole) for group in groups]
    lines.append(read)
    return "\n".join(lines + refused)


def alert_groups(
    api: Any, ctx: dict[str, str], paging: Paging | None = None, *, whole: bool
) -> str:
    """Every open alert of a repository or an organization, grouped and said.

    Every page is read (*paging* stops it: :class:`PagingStopped`). A kind GitHub
    will not show is said in words, never counted as none.
    """
    state = paging if paging is not None else Paging()
    base, scope = ("/orgs/{org}", ctx.get("org", "")) if whole else ("/repos/{repo}", ctx["repo"])
    found: dict[str, list[Mapping[str, Any]]] = {}
    refused: list[str] = []
    for key, label in _KINDS:
        query = {"state": "open", "per_page": str(_PAGE)}
        if key == "secret-scanning":
            query["hide_secret"] = "true"
        try:
            rows = read_every_page(api, fill(f"{base}/{key}/alerts", ctx), query, state)
        except GitHubRestError as exc:
            refused.append(
                f"{label.capitalize()}: GitHub would not show these to you, so this is not a "
                f"zero. {refusal(exc)}"
            )
            continue
        found[key] = [row for row in rows if isinstance(row, Mapping)]
    alerts = f"{state.rows} {'alert' if state.rows == 1 else 'alerts'}"
    pages = f"{state.pages} {'page' if state.pages == 1 else 'pages'}"
    return say_groups(
        group_alerts(found, "" if whole else ctx["repo"]),
        scope,
        whole=whole,
        read=(
            f"Read {alerts} in {pages}. {state.partial}"
            if state.partial
            else f"Read every page: {alerts} in {pages}."
        ),
        refused=refused,
    )
