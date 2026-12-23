"""What a family message may say about itself: its kind, who it is for, and when.

``qv.md`` "Talking to the town": every item in ``news.json`` (and in the signed
catalogue it is published in) is one of three kinds.

* **news** -- listed, never shown unasked. The default, so every item written before
  kinds existed is still valid and still news.
* **notice** -- something to act on. Shown once, as a short dialog, the next
  time somebody opens a family app it applies to.
* **urgent** -- safety or data. A notice that also raises one Windows
  notification.

and may say who it is for (``target``) and when (``starts``, ``ends``)::

    {"id": "2026-12-22-weather-alerts", "kind": "notice",
     "date": "2026-12-22", "starts": "2026-12-22", "ends": "2027-01-31",
     "title": "...", "summary": "...", "url": "https://...",
     "target": {"apps": ["weather"], "version_below": "3.1.1",
                "channels": ["stable"], "editions": ["installed"]}}

Where a message may be shown is said by ``show_in``, a list of surfaces:

* **quillville** -- QuillVille's Notifications page, its once-only dialog and
  its one toast, and the count in its title;
* **family_news** -- each app's Help > Family News.

An item without ``show_in`` was written before the field existed: it is
**legacy**, shown in Family News as it always was and never in QuillVille
(:data:`LEGACY_SHOW_IN`). So nothing reaches QuillVille's Notifications page
unless somebody tagged it for QuillVille on purpose. Older apps read
``news.json`` and the signed catalogue with parsers that ignore fields they do
not know, so the field costs them nothing; a QuillVille-only item may still
appear in an older app's Family News, which is harmless.

Every target field is optional and an empty one means "everyone". A notice or
an urgent message **must** carry an end date, so nothing that interrupts
anybody can outlive the reason for it. ``version_from`` is inclusive and
``version_below`` exclusive, so "Weather earlier than 3.1.1" is exactly
``{"version_below": "3.1.1"}``.

Raises :class:`ValueError` with a sentence; :mod:`.catalog` turns that into its
own coded error, so this module needs nothing from it. wx-free, strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

__all__ = [
    "CHANNELS",
    "EDITIONS",
    "INTERRUPTING_KINDS",
    "KINDS",
    "LEGACY_SHOW_IN",
    "MAX_SUMMARY_LENGTH",
    "MAX_TITLE_LENGTH",
    "MessageFields",
    "MessageTarget",
    "SURFACES",
    "parse_message_fields",
    "news_item_to_json",
    "show_in_to_json",
    "target_to_json",
]

KINDS: tuple[str, ...] = ("news", "notice", "urgent")
#: The kinds that are shown once, unasked, and so must end.
INTERRUPTING_KINDS: frozenset[str] = frozenset({"notice", "urgent"})
CHANNELS: tuple[str, ...] = ("stable", "beta", "dev")
EDITIONS: tuple[str, ...] = ("installed", "portable")
#: Where a message may be shown: QuillVille's Notifications page, and each
#: app's Help > Family News.
SURFACES: tuple[str, ...] = ("quillville", "family_news")
#: The surfaces of an item that does not say (one written before ``show_in``).
LEGACY_SHOW_IN: tuple[str, ...] = ("family_news",)

#: "Plain words, short" (rule 4): a title of about 60 characters and a summary
#: of two sentences. The catalogue refuses longer; the authoring gate holds
#: ``news.json`` to the same numbers.
MAX_TITLE_LENGTH = 80
MAX_SUMMARY_LENGTH = 300

_KEY_RE = re.compile(r"^[a-z0-9]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}([-+.][0-9A-Za-z.+-]{1,40})?$")
_MAX_TARGET_APPS = 40
_TARGET_FIELDS = frozenset({"apps", "version_from", "version_below", "channels", "editions"})


@dataclass(frozen=True, slots=True)
class MessageTarget:
    """Who a message is for. Every empty field means everyone."""

    apps: tuple[str, ...] = ()
    version_from: str = ""
    version_below: str = ""
    channels: tuple[str, ...] = ()
    editions: tuple[str, ...] = ()

    @property
    def is_everyone(self) -> bool:
        return not (
            self.apps or self.version_from or self.version_below or self.channels or self.editions
        )


@dataclass(frozen=True, slots=True)
class MessageFields:
    """The fields of a news item that say what kind it is, for whom and when."""

    kind: str = "news"
    target: MessageTarget = MessageTarget()
    starts: str = ""
    ends: str = ""
    show_in: tuple[str, ...] = LEGACY_SHOW_IN


def _show_in(value: object) -> tuple[str, ...]:
    if value is None:
        return LEGACY_SHOW_IN
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError("show_in must be a list of surfaces.")
    out: list[str] = []
    for item in value:
        word = item.strip().lower()
        if word not in SURFACES:
            raise ValueError(f"show_in {item!r} is not one of {', '.join(SURFACES)}.")
        if word not in out:
            out.append(word)
    if not out:
        # An empty list would be a message shown nowhere: almost certainly a slip.
        raise ValueError("show_in must name at least one surface.")
    return tuple(out)


def _date(name: str, value: object) -> str:
    if value in (None, ""):
        return ""
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value.strip()):
        raise ValueError(f"{name} must be YYYY-MM-DD.")
    text = value.strip()
    try:
        date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"{name} is not a real date: {text}.") from exc
    return text


def _choices(name: str, value: object, allowed: tuple[str, ...]) -> tuple[str, ...]:
    if value in (None, ""):
        return ()
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"target {name} must be a list of words.")
    out: list[str] = []
    for item in value:
        word = item.strip().lower()
        if word not in allowed:
            raise ValueError(f"target {name} {item!r} is not one of {', '.join(allowed)}.")
        if word not in out:
            out.append(word)
    return tuple(out)


def _apps(value: object) -> tuple[str, ...]:
    if value in (None, ""):
        return ()
    if not isinstance(value, list) or len(value) > _MAX_TARGET_APPS:
        raise ValueError("target apps must be a list of app keys.")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not _KEY_RE.fullmatch(item.strip()):
            raise ValueError(f"target app {item!r} is not an app key.")
        if item.strip() not in out:
            out.append(item.strip())
    return tuple(out)


def _version(name: str, value: object) -> str:
    if value in (None, ""):
        return ""
    if not isinstance(value, str) or not _VERSION_RE.fullmatch(value.strip()):
        raise ValueError(f"target {name} must be a version such as 3.1.1.")
    return value.strip()


def _target(raw: object) -> MessageTarget:
    if raw in (None, ""):
        return MessageTarget()
    if not isinstance(raw, Mapping):
        raise ValueError("target must be an object.")
    unknown = sorted(str(key) for key in raw if key not in _TARGET_FIELDS)
    if unknown:
        # Refused rather than ignored: a misspelt "app" would otherwise send a
        # message meant for one app's users to everybody.
        raise ValueError("target has unknown fields: " + ", ".join(unknown) + ".")
    target = MessageTarget(
        apps=_apps(raw.get("apps")),
        version_from=_version("version_from", raw.get("version_from")),
        version_below=_version("version_below", raw.get("version_below")),
        channels=_choices("channels", raw.get("channels"), CHANNELS),
        editions=_choices("editions", raw.get("editions"), EDITIONS),
    )
    if target.version_from and target.version_below:
        from quill.core.versioning import sort_key

        if sort_key(target.version_from) >= sort_key(target.version_below):
            raise ValueError("target version_from must be lower than version_below.")
    return target


def parse_message_fields(entry: Mapping[str, Any]) -> MessageFields:
    """The kind, target and dates of one news item. Raises :class:`ValueError`."""
    kind_raw = entry.get("kind", "news")
    kind = kind_raw.strip().lower() if isinstance(kind_raw, str) else ""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}.")
    starts = _date("starts", entry.get("starts"))
    ends = _date("ends", entry.get("ends"))
    if kind in INTERRUPTING_KINDS and not ends:
        raise ValueError(f"a {kind} must have an end date (ends).")
    if starts and ends and ends < starts:
        raise ValueError("ends is before starts.")
    return MessageFields(
        kind=kind,
        target=_target(entry.get("target")),
        starts=starts,
        ends=ends,
        show_in=_show_in(entry.get("show_in")),
    )


def show_in_to_json(show_in: tuple[str, ...]) -> list[str] | None:
    """The published ``show_in``, or None for a legacy item (left out, as written)."""
    return None if tuple(show_in) == LEGACY_SHOW_IN else list(show_in)


def target_to_json(target: MessageTarget) -> dict[str, Any]:
    """The published shape of *target*, with the empty fields left out."""
    out: dict[str, Any] = {}
    if target.apps:
        out["apps"] = list(target.apps)
    if target.version_from:
        out["version_from"] = target.version_from
    if target.version_below:
        out["version_below"] = target.version_below
    if target.channels:
        out["channels"] = list(target.channels)
    if target.editions:
        out["editions"] = list(target.editions)
    return out


def news_item_to_json(item: Any) -> dict[str, Any]:
    """One news item (:class:`.catalog.NewsItem`) as published.

    ``kind`` always; the rest only when set, so a legacy item publishes as written.
    """
    out: dict[str, Any] = {
        "id": item.id,
        "kind": item.kind,
        "date": item.date,
        "title": item.title,
        "summary": item.summary,
        "url": item.url,
    }
    if item.starts:
        out["starts"] = item.starts
    if item.ends:
        out["ends"] = item.ends
    target = target_to_json(item.target)
    if target:
        out["target"] = target
    show_in = show_in_to_json(item.show_in)
    if show_in is not None:
        out["show_in"] = show_in
    return out
