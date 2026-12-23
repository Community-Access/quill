"""What a family message may say about itself: its kind, who it is for, and when.

``qv.md`` "Talking to the town": every item in ``news.json`` (and in the signed
catalogue it is published in) is one of four kinds.

* **news** -- listed, never shown unasked. The default, so every item written before
  kinds existed is still valid and still news.
* **tip** -- a way to use the apps better. Listed like news and marked "Tip",
  but never counted as new, never shown unasked, and needing no end date
  (:data:`QUIET_KINDS`).
* **notice** -- something to act on. Shown once, in a window, the next
  time somebody opens a family app it applies to.
* **urgent** -- safety or data. A notice that also raises one Windows
  notification.

A kind this module does not know -- one added after this copy was built -- is
not an error: :func:`known_entries` drops that one item, with a log line, so a
new kind can never cost an older copy the whole catalogue.

A message may say who it is for (``target``) and when (``starts``, ``ends``)::

    {"id": "2026-12-22-weather-alerts", "kind": "notice",
     "date": "2026-12-22", "starts": "2026-12-22", "ends": "2027-01-31",
     "title": "...", "summary": "...",
     "body": "The first paragraph.\\n\\nThe second paragraph.",
     "more_url": "https://...",
     "target": {"apps": ["weather"], "version_below": "3.1.1",
                "channels": ["stable"], "editions": ["installed"]}}

**The whole message** is ``body``: plain text, at most
:data:`MAX_BODY_LENGTH` characters, its paragraphs separated by a blank line
(``"\\n\\n"`` in JSON; a single ``"\\n"`` inside a paragraph is read as a
space). No HTML and no markup: ``<`` and ``&`` are refused, because the text
is shown as written in a read-only box and printed into a web page. Without a
body the summary is the whole message. ``summary`` stays required either way,
because copies built before ``body`` existed show only the summary.

**Every message has a page of its own** on the QUILL website,
:func:`page_url` -- ``news/<id>.html``, written by
``scripts/build_quillville_catalog.py`` from the same title, date and body --
and that page is its ``url``. ``more_url`` is an optional second link (an
app's page, a download) shown as More Information; ``more_label`` says in
a few words what is there, and is that link's text on the page.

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

import logging
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

__all__ = [
    "CHANNELS",
    "EDITIONS",
    "INTERRUPTING_KINDS",
    "KINDS",
    "LEGACY_SHOW_IN",
    "MAX_BODY_LENGTH",
    "MAX_SUMMARY_LENGTH",
    "MAX_TITLE_LENGTH",
    "NEWS_PAGE_ROOT",
    "QUIET_KINDS",
    "body_paragraphs",
    "known_entries",
    "page_url",
    "MessageFields",
    "MessageTarget",
    "SURFACES",
    "parse_message_fields",
    "news_item_to_json",
    "show_in_to_json",
    "target_to_json",
]

KINDS: tuple[str, ...] = ("news", "tip", "notice", "urgent")
#: The kinds that are shown once, unasked, and so must end.
INTERRUPTING_KINDS: frozenset[str] = frozenset({"notice", "urgent"})
#: The kinds that are only ever listed: never counted as new, never shown
#: unasked, never written to the Notifications list.
QUIET_KINDS: frozenset[str] = frozenset({"tip"})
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
#: The whole message: room for several paragraphs, not for a manual.
MAX_BODY_LENGTH = 4000
#: What a "More information" link leads to, such as "the QUILL Scan page".
MAX_MORE_LABEL_LENGTH = 60

#: Where every message's own page lives: ``<root>/<id>.html``.
NEWS_PAGE_ROOT = "https://community-access.github.io/quill/news"

_log = logging.getLogger(__name__)
#: Characters that would make a body markup rather than text.
_MARKUP_RE = re.compile(r"[<&]")
_BODY_CONTROL_RE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f]")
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
    body: str = ""
    more_label: str = ""


def page_url(news_id: str) -> str:
    """The address of *news_id*'s own page on the QUILL website."""
    return f"{NEWS_PAGE_ROOT}/{news_id}.html"


def body_paragraphs(text: str) -> tuple[str, ...]:
    """*text*'s paragraphs: split at blank lines, each one's lines joined by a space."""
    paragraphs = re.split(r"\n[ \t]*\n", text.replace("\r\n", "\n").strip())
    joined = (" ".join(line.strip() for line in part.split("\n")).strip() for part in paragraphs)
    return tuple(part for part in joined if part)


def _body(value: object) -> str:
    if value in (None, ""):
        return ""
    if not isinstance(value, str):
        raise ValueError("body must be text.")
    text = value.replace("\r\n", "\n").strip()
    if _BODY_CONTROL_RE.search(text):
        raise ValueError("body contains a control character; paragraphs are split by \\n\\n.")
    if _MARKUP_RE.search(text):
        raise ValueError("body is plain text: it may not contain < or &.")
    if len(text) > MAX_BODY_LENGTH:
        raise ValueError(f"body is longer than {MAX_BODY_LENGTH} characters.")
    return "\n\n".join(body_paragraphs(text))


def _more_label(value: object) -> str:
    """What ``more_url`` leads to, in a few words: that link's text on the page."""
    if value in (None, ""):
        return ""
    if not isinstance(value, str) or _BODY_CONTROL_RE.search(value) or "\n" in value:
        raise ValueError("more_label must be one line of text.")
    if _MARKUP_RE.search(value) or len(value.strip()) > MAX_MORE_LABEL_LENGTH:
        raise ValueError(f"more_label is plain text of at most {MAX_MORE_LABEL_LENGTH} characters.")
    return value.strip()


def known_entries(raw: Iterable[object]) -> list[object]:
    """*raw* without the items of a kind this copy does not know, each logged.

    A kind added after this copy was built would otherwise make the whole
    catalogue unreadable here; one message going unshown is the lesser loss.
    """
    kept: list[object] = []
    for entry in raw:
        if isinstance(entry, Mapping):
            kind = entry.get("kind", "news")
            if isinstance(kind, str) and kind.strip() and kind.strip().lower() not in KINDS:
                _log.info("Skipping family message %r: unknown kind %r.", entry.get("id"), kind)
                continue
        kept.append(entry)
    return kept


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
        body=_body(entry.get("body")),
        more_label=_more_label(entry.get("more_label")),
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
    if getattr(item, "body", ""):
        out["body"] = item.body
    if getattr(item, "more_url", ""):
        out["more_url"] = item.more_url
    if getattr(item, "more_label", ""):
        out["more_label"] = item.more_label
    return out
