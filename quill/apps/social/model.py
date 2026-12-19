"""Core domain entities for QUILL Social (PRD section 30).

Pure dataclasses with ``to_row``/``from_row`` helpers. Nested structures
(media lists, poll options, per-network variants, smart-folder rules) are
stored as JSON text in single columns so the SQLite schema stays flat and the
model stays easy to test. This module is wx-free and has no I/O; it is the
shared contract between the persistence layer, the adapters, the services, and
the UI.

Design notes:
- Timestamps are integer milliseconds since the Unix epoch (UTC), matching
  ``quill_beacon.model``. Helpers live here so every layer agrees.
- Identity is durable: Mastodon accounts carry an instance domain, Bluesky
  accounts carry a DID (PRD 11.3). A ``SocialItem`` keeps the network's own
  remote id so local records survive handle changes.
- Nothing here decides *capability*; that lives in ``capabilities.py``. The
  model only records data.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# -- shared helpers -----------------------------------------------------------
# The networks the P0 slice understands. "mock" is a fully local, deterministic
# network used so the whole app runs and is testable without credentials.
from quill.apps.social.item_models import NETWORKS as NETWORKS
from quill.apps.social.item_models import PLAN_STATES as PLAN_STATES
from quill.apps.social.item_models import VISIBILITIES as VISIBILITIES
from quill.apps.social.item_models import Account as Account
from quill.apps.social.item_models import Media as Media
from quill.apps.social.item_models import Poll as Poll
from quill.apps.social.item_models import PollOption as PollOption
from quill.apps.social.item_models import SocialItem as SocialItem
from quill.apps.social.item_models import Workspace as Workspace
from quill.apps.social.item_models import _dumps as _dumps
from quill.apps.social.item_models import _loads as _loads
from quill.apps.social.item_models import new_id as new_id
from quill.apps.social.item_models import now_ms as now_ms


@dataclass
class Draft:
    """A composed post before it is published or scheduled (PRD 15, 16).

    ``targets`` is the list of account ids this draft will publish from.
    ``variants`` maps a network name to override text for cross-network
    composition (PRD 15.6). ``thread_mode`` marks a draft that should be split
    and published as an ordered thread.
    """

    draft_id: str = field(default_factory=lambda: new_id("draft"))
    text: str = ""
    targets: list[str] = field(default_factory=list)
    visibility: str = "public"
    content_warning: str = ""
    lang: str = ""
    in_reply_to: str = ""
    quote_of: str = ""
    thread_mode: bool = False
    media: list[Media] = field(default_factory=list)
    poll: Poll | None = None
    variants: dict[str, str] = field(default_factory=dict)
    campaign_id: str = ""
    name: str = ""
    local_only: bool = False
    created: int = field(default_factory=now_ms)
    updated: int = field(default_factory=now_ms)
    version: int = 1

    def to_row(self) -> dict:
        return {
            "draft_id": self.draft_id,
            "text": self.text,
            "targets": _dumps(self.targets),
            "visibility": self.visibility,
            "content_warning": self.content_warning,
            "lang": self.lang,
            "in_reply_to": self.in_reply_to,
            "quote_of": self.quote_of,
            "thread_mode": int(self.thread_mode),
            "media": _dumps([m.to_dict() for m in self.media]),
            "poll": _dumps(self.poll.to_dict()) if self.poll else "",
            "variants": _dumps(self.variants),
            "campaign_id": self.campaign_id,
            "name": self.name,
            "local_only": int(self.local_only),
            "created": self.created,
            "updated": self.updated,
            "version": self.version,
        }

    @classmethod
    def from_row(cls, r: dict) -> Draft:
        poll_text = r["poll"]
        return cls(
            draft_id=r["draft_id"],
            text=r["text"],
            targets=_loads(r["targets"], []),
            visibility=r["visibility"],
            content_warning=r["content_warning"],
            lang=r["lang"],
            in_reply_to=r["in_reply_to"],
            quote_of=r["quote_of"],
            thread_mode=bool(r["thread_mode"]),
            media=[Media.from_dict(m) for m in _loads(r["media"], [])],
            poll=Poll.from_dict(_loads(poll_text, {})) if poll_text else None,
            variants=_loads(r["variants"], {}),
            campaign_id=r["campaign_id"],
            name=r["name"],
            local_only=bool(r["local_only"]),
            created=r["created"],
            updated=r["updated"],
            version=r["version"],
        )


# -- folders (manual + smart) -------------------------------------------------


@dataclass
class Folder:
    """A manual or smart folder in the Social Library (PRD 13).

    Smart folders carry a ``rule`` dict evaluated by ``services.smartfolder``;
    manual folders carry an explicit member set stored separately.
    """

    folder_id: str = field(default_factory=lambda: new_id("folder"))
    name: str = ""
    parent_id: str = ""
    kind: str = "manual"  # manual | smart
    rule: dict = field(default_factory=dict)
    position: int = 0
    created: int = field(default_factory=now_ms)

    def to_row(self) -> dict:
        return {
            "folder_id": self.folder_id,
            "name": self.name,
            "parent_id": self.parent_id,
            "kind": self.kind,
            "rule": _dumps(self.rule),
            "position": self.position,
            "created": self.created,
        }

    @classmethod
    def from_row(cls, r: dict) -> Folder:
        return cls(
            folder_id=r["folder_id"],
            name=r["name"],
            parent_id=r["parent_id"],
            kind=r["kind"],
            rule=_loads(r["rule"], {}),
            position=r["position"],
            created=r["created"],
        )


# -- private notes ------------------------------------------------------------


@dataclass
class Note:
    """A private, local-only note attached to a person, post, or feed (PRD 13.4).

    Private notes must never be posted and must be excluded from AI unless
    explicitly selected; this model records the ``confidential`` flag the higher
    layers enforce.
    """

    note_id: str = field(default_factory=lambda: new_id("note"))
    target_type: str = "profile"  # profile | post | thread | feed | github | campaign
    target_id: str = ""
    text: str = ""
    alias: str = ""
    follow_up_at: int | None = None
    tags: list[str] = field(default_factory=list)
    confidential: bool = False
    created: int = field(default_factory=now_ms)
    updated: int = field(default_factory=now_ms)

    def to_row(self) -> dict:
        return {
            "note_id": self.note_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "text": self.text,
            "alias": self.alias,
            "follow_up_at": self.follow_up_at,
            "tags": _dumps(self.tags),
            "confidential": int(self.confidential),
            "created": self.created,
            "updated": self.updated,
        }

    @classmethod
    def from_row(cls, r: dict) -> Note:
        return cls(
            note_id=r["note_id"],
            target_type=r["target_type"],
            target_id=r["target_id"],
            text=r["text"],
            alias=r["alias"],
            follow_up_at=r["follow_up_at"],
            tags=_loads(r["tags"], []),
            confidential=bool(r["confidential"]),
            created=r["created"],
            updated=r["updated"],
        )


# -- campaigns ----------------------------------------------------------------


@dataclass
class Campaign:
    """A named publishing campaign (PRD 18.6)."""

    campaign_id: str = field(default_factory=lambda: new_id("camp"))
    name: str = ""
    description: str = ""
    start_at: int | None = None
    end_at: int | None = None
    account_ids: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)
    created: int = field(default_factory=now_ms)

    def to_row(self) -> dict:
        return {
            "campaign_id": self.campaign_id,
            "name": self.name,
            "description": self.description,
            "start_at": self.start_at,
            "end_at": self.end_at,
            "account_ids": _dumps(self.account_ids),
            "hashtags": _dumps(self.hashtags),
            "created": self.created,
        }

    @classmethod
    def from_row(cls, r: dict) -> Campaign:
        return cls(
            campaign_id=r["campaign_id"],
            name=r["name"],
            description=r["description"],
            start_at=r["start_at"],
            end_at=r["end_at"],
            account_ids=_loads(r["account_ids"], []),
            hashtags=_loads(r["hashtags"], []),
            created=r["created"],
        )


# -- publication plans + delivery attempts ------------------------------------


@dataclass
class DeliveryAttempt:
    """One attempt to publish a plan to a network (PRD 18.12)."""

    attempted_at: int = field(default_factory=now_ms)
    ok: bool = False
    published_id: str = ""
    error_kind: str = ""  # transient | validation | permission | privacy | unknown
    error_message: str = ""

    def to_dict(self) -> dict:
        return {
            "attempted_at": self.attempted_at,
            "ok": self.ok,
            "published_id": self.published_id,
            "error_kind": self.error_kind,
            "error_message": self.error_message,
        }

    @classmethod
    def from_dict(cls, d: dict) -> DeliveryAttempt:
        return cls(
            attempted_at=int(d.get("attempted_at", 0) or 0),
            ok=bool(d.get("ok", False)),
            published_id=d.get("published_id", ""),
            error_kind=d.get("error_kind", ""),
            error_message=d.get("error_message", ""),
        )


@dataclass
class PublicationPlan:
    """A single account's scheduled/queued delivery of a draft (PRD 18.8).

    A cross-network draft produces one plan per target account, so a failure on
    one destination never blocks or duplicates the others (PRD 39.3).
    """

    plan_id: str = field(default_factory=lambda: new_id("plan"))
    draft_id: str = ""
    account_id: str = ""
    network: str = "mock"
    tier: str = "local"  # native | local | cloud
    scheduled_for: int | None = None
    state: str = "queued"
    remote_id: str = ""
    campaign_id: str = ""
    attempts: list[DeliveryAttempt] = field(default_factory=list)
    next_retry_at: int | None = None
    created: int = field(default_factory=now_ms)
    updated: int = field(default_factory=now_ms)

    @property
    def retry_count(self) -> int:
        return sum(1 for a in self.attempts if not a.ok)

    def to_row(self) -> dict:
        return {
            "plan_id": self.plan_id,
            "draft_id": self.draft_id,
            "account_id": self.account_id,
            "network": self.network,
            "tier": self.tier,
            "scheduled_for": self.scheduled_for,
            "state": self.state,
            "remote_id": self.remote_id,
            "campaign_id": self.campaign_id,
            "attempts": _dumps([a.to_dict() for a in self.attempts]),
            "next_retry_at": self.next_retry_at,
            "created": self.created,
            "updated": self.updated,
        }

    @classmethod
    def from_row(cls, r: dict) -> PublicationPlan:
        return cls(
            plan_id=r["plan_id"],
            draft_id=r["draft_id"],
            account_id=r["account_id"],
            network=r["network"],
            tier=r["tier"],
            scheduled_for=r["scheduled_for"],
            state=r["state"],
            remote_id=r["remote_id"],
            campaign_id=r["campaign_id"],
            attempts=[DeliveryAttempt.from_dict(a) for a in _loads(r["attempts"], [])],
            next_retry_at=r["next_retry_at"],
            created=r["created"],
            updated=r["updated"],
        )


# -- saved searches + reading positions ---------------------------------------


@dataclass
class SavedSearch:
    """A saved query that can become a feed, folder, or digest (PRD 26.3)."""

    search_id: str = field(default_factory=lambda: new_id("search"))
    name: str = ""
    query: str = ""
    scope: str = "local"  # local | network | cross
    created: int = field(default_factory=now_ms)

    def to_row(self) -> dict:
        return {
            "search_id": self.search_id,
            "name": self.name,
            "query": self.query,
            "scope": self.scope,
            "created": self.created,
        }

    @classmethod
    def from_row(cls, r: dict) -> SavedSearch:
        return cls(
            search_id=r["search_id"],
            name=r["name"],
            query=r["query"],
            scope=r["scope"],
            created=r["created"],
        )


@dataclass
class ReadingPosition:
    """The last-read item for one account + feed (PRD 12.5)."""

    account_id: str = ""
    feed: str = ""
    item_id: str = ""
    updated: int = field(default_factory=now_ms)

    def to_row(self) -> dict:
        return {
            "account_id": self.account_id,
            "feed": self.feed,
            "item_id": self.item_id,
            "updated": self.updated,
        }

    @classmethod
    def from_row(cls, r: dict) -> ReadingPosition:
        return cls(
            account_id=r["account_id"],
            feed=r["feed"],
            item_id=r["item_id"],
            updated=r["updated"],
        )
