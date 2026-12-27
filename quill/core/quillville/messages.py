"""Family messages for the app that is running: which ones, and which are new.

``qv.md`` "Talking to the town", with Jeff's answers of 2026-12-22:

* **One source, signed or silent.** Messages come from the catalogue QuillVille
  shows -- the built-in copy, or the remote one, but only the remote one that
  passed signature verification (:func:`quill.core.quillville.fetch.load_catalogue`
  reads the verified cache and verifies it again). Nothing here goes online:
  QuillVille refreshes the cache; every other app reads it.
* **Each app hears its own.** :class:`Audience` says who is listening -- the
  app, the versions and channels of the apps it speaks for, and whether this
  copy is installed or portable -- and :func:`for_audience` keeps the messages
  aimed at it whose dates are current.
* **Seen in one place is seen everywhere.** One small file in the family
  folder (:func:`quill.core.updater.channels.family_dir`, where QUILL Lite can
  reach it too) remembers which messages were *shown* (the once-only dialog),
  *toasted* (the one Windows notification an urgent message raises),
  *deferred* (Remind Me Later was chosen once: the next showing is the last,
  so nothing is shown more than twice) and *recorded* (written to the
  Notifications list), so no app repeats what
  another already said. It also remembers which were *cleared* -- taken off
  the list by the person who read them (QuillVille's Notifications page, Clear
  This Notification) -- and a cleared message is cleared in every app: it is
  left out of Family News, never counted new, never toasted and never shown
  in the once-only dialog, until it is restored. Written with
  :func:`quill.core.storage.write_json_atomic`, re-read before every write so
  two apps marking at once both stick.
* **Every message that arrives is recorded** in :mod:`quill.core.notifications`,
  once, with a target the family's Notifications window knows how to open.
  News older than :data:`RECORD_NEWS_WITHIN_DAYS` is not recorded on a first
  run: a new install should not open to a list of last year's announcements.

wx-free and strict-typed. Every reader here returns something sensible rather
than raising: a message is never worth a crash.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from quill.core.quillville.catalog import NewsItem
from quill.core.quillville.news_schema import INTERRUPTING_KINDS, QUIET_KINDS

__all__ = [
    "KIND_LABELS",
    "RECORD_NEWS_WITHIN_DAYS",
    "STATE_FILE",
    "TARGET_PREFIX",
    "Arrivals",
    "Audience",
    "MessageState",
    "audience_for_app",
    "for_audience",
    "is_message_target",
    "load_messages",
    "load_state",
    "mark",
    "message_by_id",
    "message_id_from_target",
    "plan_arrivals",
    "record_arrivals",
    "state_path",
    "target_for",
    "remind_later",
    "restore",
    "today",
    "unseen",
]

STATE_FILE = "quillville-messages.json"
_SCHEMA_VERSION = 1
#: Each remembered list keeps this many ids, newest last. Ids are never reused,
#: and a message long past its end date is never shown again anyway.
_MAX_IDS = 500
RECORD_NEWS_WITHIN_DAYS = 30
#: The Notifications record's target for a family message.
TARGET_PREFIX = "quillville-news:"
#: The word a list row leads with, so the kind is heard first. News says
#: nothing: it is the ordinary case, and a word on every row is noise.
KIND_LABELS: Mapping[str, str] = {"news": "", "tip": "Tip", "notice": "Notice", "urgent": "Urgent"}


def today() -> date:
    """Today's date, UTC, the clock every date in a message is read against."""
    return datetime.now(UTC).date()


# -- who is listening ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Audience:
    """Who a message must be aimed at to be shown here.

    ``versions`` maps each app this window speaks for to its version: one app
    in an app, every installed app in QuillVille. ``channels`` maps the same
    keys to stable, beta or dev; a missing key is Stable.
    """

    app_key: str
    versions: Mapping[str, str] = field(default_factory=dict)
    channels: Mapping[str, str] = field(default_factory=dict)
    edition: str = "installed"


def _app_matches(item: NewsItem, key: str, audience: Audience) -> bool:
    from quill.core.versioning import sort_key

    target = item.target
    version = audience.versions.get(key, "")
    if target.version_from or target.version_below:
        if not version:
            return False
        if target.version_from and sort_key(version) < sort_key(target.version_from):
            return False
        if target.version_below and sort_key(version) >= sort_key(target.version_below):
            return False
    if target.channels and audience.channels.get(key, "stable") not in target.channels:
        return False
    return True


def _is_current(item: NewsItem, on: date) -> bool:
    day = on.isoformat()
    if item.starts and day < item.starts:
        return False
    return not (item.ends and day > item.ends)


def for_audience(
    items: Iterable[NewsItem],
    audience: Audience,
    *,
    on: date | None = None,
    surface: str | None = None,
) -> list[NewsItem]:
    """The messages for *audience* whose dates include *on* (default today).

    With *surface* (``"quillville"`` or ``"family_news"``), only the messages
    tagged to be shown there (``NewsItem.show_in``): an untagged, legacy item
    is Family News only.

    A message naming apps reaches a window that speaks for one of them; one
    naming none reaches every window. Its version and channel are judged
    against the app it named (or, naming none, the app that is running), and
    its edition against this copy.
    """
    day = on or today()
    out: list[NewsItem] = []
    for item in items:
        if surface is not None and not item.shown_in(surface):
            continue
        if not _is_current(item, day):
            continue
        target = item.target
        if target.editions and audience.edition not in target.editions:
            continue
        keys = [key for key in target.apps if key in audience.versions or key == audience.app_key]
        if target.apps and not keys:
            continue
        if not any(_app_matches(item, key, audience) for key in keys or [audience.app_key]):
            continue
        out.append(item)
    return out


def _edition() -> str:
    try:
        from quill.core import paths

        return "portable" if paths.portable_bundle_root() is not None else "installed"
    except Exception:  # noqa: BLE001 - an unknown edition is the common one
        return "installed"


def _channel(app_key: str) -> str:
    try:
        from quill.core.updater.channels import state_for

        return str(state_for(app_key).channel)
    except Exception:  # noqa: BLE001 - an unreadable channel file reads as Stable
        return "stable"


def _version(app_key: str) -> str:
    try:
        from quill.core.release_catalog import installed_version

        return str(installed_version(app_key))
    except Exception:  # noqa: BLE001 - an app the release catalogue does not know
        return ""


def audience_for_app(app_key: str, *, installed: Mapping[str, str] | None = None) -> Audience:
    """The running app's audience: its own version and channel, or *installed*'s.

    *installed* (QuillVille's view of the computer: key to version) replaces
    the one-app view, so QuillVille hears the messages for every installed app.
    """
    versions = dict(installed) if installed is not None else {}
    if app_key not in versions:
        versions[app_key] = _version(app_key)
    channels = {key: _channel(key) for key in versions}
    return Audience(app_key=app_key, versions=versions, channels=channels, edition=_edition())


# -- where the messages come from ------------------------------------------------


def load_messages(data_dir: Path | None = None) -> tuple[NewsItem, ...]:
    """The built-in messages, or the verified catalogue's. Never raises.

    The cache is verified again on every read, so a file somebody edited is
    ignored and the built-in copy is used instead (signed or silent).
    """
    try:
        from quill.core.quillville.fetch import load_catalogue

        if data_dir is None:
            from quill.core.paths import app_data_dir

            data_dir = app_data_dir()
        return tuple(load_catalogue(data_dir).catalogue.news)
    except Exception:  # noqa: BLE001 - no messages is an answer
        try:
            from quill.core.quillville.builtin import load_news

            return load_news()
        except Exception:  # noqa: BLE001
            return ()


def message_by_id(items: Iterable[NewsItem], message_id: str) -> NewsItem | None:
    return next((item for item in items if item.id == message_id), None)


def target_for(item: NewsItem) -> str:
    """The Notifications record's target for *item*."""
    return TARGET_PREFIX + item.id


def is_message_target(target: str) -> bool:
    return str(target or "").startswith(TARGET_PREFIX)


def message_id_from_target(target: str) -> str:
    text = str(target or "")
    return text[len(TARGET_PREFIX) :] if text.startswith(TARGET_PREFIX) else ""


# -- what has been said --------------------------------------------------------


@dataclass(slots=True)
class MessageState:
    """Which messages were shown, toasted, put off and recorded, in any family app."""

    seen: list[str] = field(default_factory=list)
    toasted: list[str] = field(default_factory=list)
    recorded: list[str] = field(default_factory=list)
    #: Remind Me Later was chosen for these once; the next showing is the last.
    deferred: list[str] = field(default_factory=list)
    #: Taken off the list by the person (Clear This Notification): left out
    #: everywhere until restored.
    cleared: list[str] = field(default_factory=list)


def state_path() -> Path:
    """The one shared file, in the family folder every app (Lite too) can reach."""
    from quill.core.updater.channels import family_dir

    return family_dir() / STATE_FILE


def _ids(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        if isinstance(item, str) and item and len(item) <= 80 and item not in out:
            out.append(item)
    return out[-_MAX_IDS:]


def load_state(path: Path | None = None) -> MessageState:
    """The remembered ids. A missing or damaged file is a fresh start."""
    from quill.core.storage import read_json

    try:
        raw = read_json(path if path is not None else state_path(), default={})
    except Exception:  # noqa: BLE001 - unreadable is the same as empty
        raw = {}
    if not isinstance(raw, dict):
        return MessageState()
    return MessageState(
        seen=_ids(raw.get("seen")),
        toasted=_ids(raw.get("toasted")),
        recorded=_ids(raw.get("recorded")),
        deferred=_ids(raw.get("deferred")),
        cleared=_ids(raw.get("cleared")),
    )


def _save(target: Path, state: MessageState) -> None:
    from quill.core.storage import write_json_atomic

    try:
        write_json_atomic(
            target,
            {
                "schema_version": _SCHEMA_VERSION,
                "seen": state.seen,
                "toasted": state.toasted,
                "recorded": state.recorded,
                "deferred": state.deferred,
                "cleared": state.cleared,
            },
        )
    except (OSError, TypeError, ValueError):
        pass


def mark(
    *,
    seen: Iterable[str] = (),
    toasted: Iterable[str] = (),
    recorded: Iterable[str] = (),
    deferred: Iterable[str] = (),
    cleared: Iterable[str] = (),
    path: Path | None = None,
) -> MessageState:
    """Add ids to the shared lists and save. Re-reads first. Never raises."""
    target = path if path is not None else state_path()
    state = load_state(target)
    for name, new in (
        ("seen", seen),
        ("toasted", toasted),
        ("recorded", recorded),
        ("deferred", deferred),
        ("cleared", cleared),
    ):
        current: list[str] = getattr(state, name)
        for item in new:
            if item and item not in current:
                current.append(item)
        setattr(state, name, current[-_MAX_IDS:])
    _save(target, state)
    return state


def restore(ids: Iterable[str], *, path: Path | None = None) -> MessageState:
    """Take *ids* off the cleared list, so they are listed again. Re-reads first."""
    target = path if path is not None else state_path()
    state = load_state(target)
    gone = set(ids)
    if gone & set(state.cleared):
        state.cleared = [item for item in state.cleared if item not in gone]
        _save(target, state)
    return state


def remind_later(message_id: str, *, path: Path | None = None) -> bool:
    """Remind Me Later. True when it will be shown again; False when that was its last time.

    ``qv.md``: a message is shown at most twice. The first Remind Me Later puts
    it off until the window is next opened; a message already put off once is
    seen from now on, whatever was chosen.
    """
    state = load_state(path)
    if message_id in state.deferred:
        mark(seen=[message_id], path=path)
        return False
    mark(deferred=[message_id], path=path)
    return True


# -- what to do about it -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Arrivals:
    """What the running app should do with the messages for it, right now."""

    #: Write to the Notifications list (every kind, once).
    to_record: tuple[NewsItem, ...] = ()
    #: Raise one Windows notification (urgent only, once).
    to_toast: tuple[NewsItem, ...] = ()
    #: Show once in the dialog (notices and urgent messages not yet seen),
    #: urgent first, then newest first.
    to_show: tuple[NewsItem, ...] = ()


def plan_arrivals(
    items: Iterable[NewsItem],
    audience: Audience,
    state: MessageState,
    *,
    on: date | None = None,
) -> Arrivals:
    """Decide, from the messages and what has been said, what is still to say."""
    day = on or today()
    cleared = set(state.cleared)
    mine = [item for item in for_audience(items, audience, on=day) if item.id not in cleared]
    to_record = tuple(  # a tip is only listed: never a Notifications record
        item
        for item in mine
        if item.id not in state.recorded and item.kind not in QUIET_KINDS and _is_fresh(item, day)
    )
    to_toast = tuple(
        item for item in mine if item.kind == "urgent" and item.id not in state.toasted
    )
    pending = [
        item for item in mine if item.kind in INTERRUPTING_KINDS and item.id not in state.seen
    ]
    pending.sort(key=lambda item: item.date, reverse=True)
    pending.sort(key=lambda item: item.kind != "urgent")  # stable: urgent first
    return Arrivals(to_record=to_record, to_toast=to_toast, to_show=tuple(pending))


def _is_fresh(item: NewsItem, day: date) -> bool:
    """Worth calling new: a notice or urgent message always, news for a month.

    A new install should not open to a list -- or a count -- of last year's
    announcements (:data:`RECORD_NEWS_WITHIN_DAYS`).
    """
    if item.kind in INTERRUPTING_KINDS:
        return True
    fresh_after = (day - timedelta(days=RECORD_NEWS_WITHIN_DAYS)).isoformat()
    return (item.starts or item.date) >= fresh_after


def unseen(
    items: Iterable[NewsItem],
    audience: Audience,
    state: MessageState,
    *,
    on: date | None = None,
) -> tuple[NewsItem, ...]:
    """The messages for *audience* nobody has seen yet, in any family app.

    The one count QuillVille's window title ("QuillVille, 2 new
    announcements") and its Help > Notifications row carry. A message is seen
    once it has been shown in its dialog or read in Family News or on
    QuillVille's Notifications page -- the same shared list every app marks, so the
    count falls wherever it was read. News older than
    :data:`RECORD_NEWS_WITHIN_DAYS` is never new, a tip never is, and neither
    is a message the person cleared.
    """
    day = on or today()
    seen = set(state.seen) | set(state.cleared)
    return tuple(
        item
        for item in for_audience(items, audience, on=day)
        if item.id not in seen and item.kind not in QUIET_KINDS and _is_fresh(item, day)
    )


def record_arrivals(
    items: Iterable[NewsItem],
    *,
    notifications: Path | None = None,
    state: Path | None = None,
) -> int:
    """Write *items* to the Notifications list and remember them. Returns how many.

    Re-checks the shared file first, so two apps starting together do not
    both write the same message.
    """
    from quill.core.notifications import add_notice

    already = set(load_state(state).recorded)
    written: list[str] = []
    for item in items:
        if item.id in already:
            continue
        try:
            add_notice(
                app="QuillVille",
                title=item.title,
                body=item.summary,
                target=target_for(item),
                category=item.kind,
                path=notifications,
            )
        except Exception:  # noqa: BLE001 - a full disk must not stop the app
            break
        written.append(item.id)
    if written:
        mark(recorded=written, path=state)
    return len(written)
