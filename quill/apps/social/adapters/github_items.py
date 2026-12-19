"""Social github items."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class GitHubIssue:
    """A GitHub issue (PRD 24.1)."""

    id: str = ""
    repo: str = ""
    number: int = 0
    title: str = ""
    body: str = ""
    state: str = "open"
    labels: list[str] = field(default_factory=list)
    author: str = ""
    url: str = ""
    updated: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "repo": self.repo,
            "number": self.number,
            "title": self.title,
            "body": self.body,
            "state": self.state,
            "labels": list(self.labels),
            "author": self.author,
            "url": self.url,
            "updated": self.updated,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GitHubIssue:
        return cls(
            id=d.get("id", ""),
            repo=d.get("repo", ""),
            number=int(d.get("number", 0) or 0),
            title=d.get("title", ""),
            body=d.get("body", ""),
            state=d.get("state", "open"),
            labels=list(d.get("labels", [])),
            author=d.get("author", ""),
            url=d.get("url", ""),
            updated=int(d.get("updated", 0) or 0),
        )


@dataclass
class GitHubPullRequest:
    """A GitHub pull request (PRD 24.1, 24.4)."""

    id: str = ""
    repo: str = ""
    number: int = 0
    title: str = ""
    body: str = ""
    state: str = "open"  # open | closed | merged
    labels: list[str] = field(default_factory=list)
    author: str = ""
    url: str = ""
    updated: int = 0

    @property
    def merged(self) -> bool:
        return self.state == "merged"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "repo": self.repo,
            "number": self.number,
            "title": self.title,
            "body": self.body,
            "state": self.state,
            "labels": list(self.labels),
            "author": self.author,
            "url": self.url,
            "updated": self.updated,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GitHubPullRequest:
        return cls(
            id=d.get("id", ""),
            repo=d.get("repo", ""),
            number=int(d.get("number", 0) or 0),
            title=d.get("title", ""),
            body=d.get("body", ""),
            state=d.get("state", "open"),
            labels=list(d.get("labels", [])),
            author=d.get("author", ""),
            url=d.get("url", ""),
            updated=int(d.get("updated", 0) or 0),
        )


@dataclass
class GitHubDiscussion:
    """A GitHub discussion thread (PRD 24.1, 24.4)."""

    id: str = ""
    repo: str = ""
    number: int = 0
    title: str = ""
    body: str = ""
    state: str = "open"
    labels: list[str] = field(default_factory=list)
    author: str = ""
    url: str = ""
    updated: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "repo": self.repo,
            "number": self.number,
            "title": self.title,
            "body": self.body,
            "state": self.state,
            "labels": list(self.labels),
            "author": self.author,
            "url": self.url,
            "updated": self.updated,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GitHubDiscussion:
        return cls(
            id=d.get("id", ""),
            repo=d.get("repo", ""),
            number=int(d.get("number", 0) or 0),
            title=d.get("title", ""),
            body=d.get("body", ""),
            state=d.get("state", "open"),
            labels=list(d.get("labels", [])),
            author=d.get("author", ""),
            url=d.get("url", ""),
            updated=int(d.get("updated", 0) or 0),
        )


@dataclass
class GitHubNotification:
    """A GitHub notification (PRD 24.1). ``state`` carries the notify reason."""

    id: str = ""
    repo: str = ""
    number: int = 0
    title: str = ""
    body: str = ""
    state: str = "unread"  # unread | read; reason lives in ``reason``
    labels: list[str] = field(default_factory=list)
    author: str = ""
    url: str = ""
    updated: int = 0
    reason: str = ""  # mention | assign | review_requested | subscribed | ...

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "repo": self.repo,
            "number": self.number,
            "title": self.title,
            "body": self.body,
            "state": self.state,
            "labels": list(self.labels),
            "author": self.author,
            "url": self.url,
            "updated": self.updated,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GitHubNotification:
        return cls(
            id=d.get("id", ""),
            repo=d.get("repo", ""),
            number=int(d.get("number", 0) or 0),
            title=d.get("title", ""),
            body=d.get("body", ""),
            state=d.get("state", "unread"),
            labels=list(d.get("labels", [])),
            author=d.get("author", ""),
            url=d.get("url", ""),
            updated=int(d.get("updated", 0) or 0),
            reason=d.get("reason", ""),
        )


@dataclass
class GitHubRelease:
    """A GitHub release (PRD 24.1, 24.4). ``title`` is the release name/tag."""

    id: str = ""
    repo: str = ""
    number: int = 0
    title: str = ""
    body: str = ""
    state: str = "published"  # draft | published | prerelease
    labels: list[str] = field(default_factory=list)
    author: str = ""
    url: str = ""
    updated: int = 0
    tag: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "repo": self.repo,
            "number": self.number,
            "title": self.title,
            "body": self.body,
            "state": self.state,
            "labels": list(self.labels),
            "author": self.author,
            "url": self.url,
            "updated": self.updated,
            "tag": self.tag,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GitHubRelease:
        return cls(
            id=d.get("id", ""),
            repo=d.get("repo", ""),
            number=int(d.get("number", 0) or 0),
            title=d.get("title", ""),
            body=d.get("body", ""),
            state=d.get("state", "published"),
            labels=list(d.get("labels", [])),
            author=d.get("author", ""),
            url=d.get("url", ""),
            updated=int(d.get("updated", 0) or 0),
            tag=d.get("tag", ""),
        )


# -- response -> model mapping ------------------------------------------------
#
# These consume PyGithub objects (attribute access), so they are testable with
# lightweight fakes (e.g. ``types.SimpleNamespace``) without a live client.


def _to_ms(value: Any) -> int:
    """Normalize a PyGithub timestamp (datetime | ISO string | epoch) to ms."""
    if value is None or isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=UTC)
        return int(dt.timestamp() * 1000)
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return 0
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return 0
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return int(dt.timestamp() * 1000)
    return 0


def _label_names(obj: Any) -> list[str]:
    out: list[str] = []
    for lbl in getattr(obj, "labels", None) or []:
        name = getattr(lbl, "name", None)
        out.append(name if name is not None else str(lbl))
    return out


def _login(obj: Any) -> str:
    user = getattr(obj, "user", None)
    login = getattr(user, "login", None) if user is not None else None
    return f"@{login}" if login else ""
