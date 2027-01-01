"""Subscriptions and folders through Listening Places (ear.md B3; sync.md 6.7).

Positions answer "where am I"; this answers "what am I following". It follows
the shared proposal's section 6.7 exactly, because the whole value of the
format is that two apps agree on it -- nothing here is a Cast-only shape:

* **Identity.** ``sub:`` plus the first 16 hex characters of the SHA-256 of the
  canonical feed URL (scheme and host lower-cased, default port, fragment and
  trailing slash removed, path case and query kept). Two records whose
  ``alt_urls`` meet are the same subscription. Titles are never compared.
* **Same folder, same device file, same last-write-wins merge.** These rows go
  into this device's ``listening-places/1`` file beside the place rows.
* **Its own switch, off by default.** A plain file lists what somebody
  follows, readably, to anybody who can see the folder.
* **Private feeds never go into the plain file** -- a feed with a sign-in, or an
  address that looks like one listener's own (:mod:`feed_privacy`). They are
  said, never written.
* **Unsubscribing removes the subscription only**, never episodes, downloads
  or history; it is always named ("Stopped following X, removed on Studio
  PC"); and a tombstone older than when this device started following is
  ignored, so a deliberate resubscribe is not undone.
* **Carry what you cannot use.** A record's fields Cast does not understand
  (Earshot's extra folder memberships, its ``app_private`` bag, a folder's
  ``sortOrder``) are kept and written back untouched.
* **Only ``prefs.speed`` syncs** among per-show settings.

* **Many unfollows at once wait for the listener** (:mod:`subscriptions_review`).

Folders (:mod:`subscriptions_folders`): a subscription lists its ``folders`` in
order. Cast files a podcast in the first folder it knows and carries the rest;
moving it here replaces that first one only.

What is remembered between passes is in :mod:`subscriptions_state`. wx-free,
strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from quill.core.sync.feed_privacy import is_private, looks_private, without_sign_in
from quill.core.sync.places_fields import canonical_url, parse_instant
from quill.core.sync.subscriptions_folders import (
    apply_folder_removals,
    apply_folders,
    folder_rows,
    notice_folder_changes,
    record_names,
)
from quill.core.sync.subscriptions_policy import SubscriptionPolicy
from quill.core.sync.subscriptions_review import AT_ONCE, answer_for
from quill.core.sync.subscriptions_rows import Incoming, IncomingRows, newest_rows
from quill.core.sync.subscriptions_state import (
    fingerprint,
    join_folder,
    load_state,
    now_text,
    present_ids,
    save_state,
    subscription_id,
)

__all__ = [
    "SubscriptionPolicy",
    "SubscriptionsReport",
    "canonical_url",
    "is_private",
    "subscription_id",
    "sync_subscriptions",
]

_APP_KEY = "quill-cast"
#: The speeds Earshot accepts. It refuses a whole row outside them, so a faster
#: speed travels in Cast's own part of the row instead.
_SHARED_SPEEDS = (0.5, 4.0)
#: Fields a subscription record carries that Cast reads or writes itself; any
#: other field is carried through untouched.
_SUB_KNOWN = {
    "id",
    "kind",
    "feed_url",
    "alt_urls",
    "title",
    "artwork_url",
    "private",
    "subscribed_at",
    "updated_at",
    "folders",
    "prefs",
    "app_private",
    "deleted",
}


@dataclass(slots=True)
class SubscriptionsReport:
    """What one pass did with subscriptions, in sentences a person can act on."""

    rows: list[dict[str, Any]] = field(default_factory=list)
    said: list[str] = field(default_factory=list)
    changed: bool = False
    private_skipped: int = 0
    #: Podcasts newly kept on this device by "New podcasts sync: No"; the
    #: caller adds them to the saved settings (ear.md 6.10).
    newly_local: list[str] = field(default_factory=list)
    #: How many unfollows are waiting for the listener (subscriptions_review).
    held: int = 0


# -- the pass ------------------------------------------------------------------


def sync_subscriptions(
    library: Any,
    data_dir: Path | str,
    others: list[Any],
    policy: SubscriptionPolicy | None = None,
    *,
    share: str = "",
    already_there: bool = True,
) -> SubscriptionsReport:
    """Apply newer subscription and folder rows from *others*, then build this
    device's own rows. Mutates *library*; the caller saves it when
    ``report.changed`` and writes ``report.rows`` into the device file.

    *share* is the shared folder, and *already_there* whether this device's own
    file is in it; together they say whether the folder is a new one."""
    data = Path(data_dir)
    state = load_state(data)
    report = SubscriptionsReport()
    now = now_text()
    incoming = newest_rows(others)
    rules = policy or SubscriptionPolicy()
    if not rules.new_podcasts_share and state["first_seen"]:
        # Sharing has run here before, so a podcast never seen is new since.
        fresh = present_ids(library) - set(state["first_seen"]) - rules.local_only
        report.newly_local = sorted(fresh)
        rules = replace(rules, local_only=rules.local_only | fresh)
    join_folder(state, library, share, already_there=already_there, now=now)
    _notice_local_changes(library, state, now)
    if rules.folders:
        notice_folder_changes(library, state, now)
        apply_folders(library, state, incoming, report)
    _apply_subscriptions(library, state, incoming, report, now, rules)
    if rules.folders:
        apply_folder_removals(library, state, incoming, report)
    report.rows = _outgoing(library, state, report, now, rules)
    try:
        save_state(data, state)
    except OSError:
        report.said.append("What was shared could not be remembered; it will be sent again.")
    return report


def _notice_local_changes(library: Any, state: dict[str, Any], now: str) -> None:
    """Before reading anybody else: what changed here since the last pass.

    A podcast followed last time and gone now was unfollowed *here*, and that
    tombstone has to exist before another device's older "following" row is
    read, or the row would quietly follow it again. And every podcast followed
    here gets a first-seen time on its first pass, so an unfollow written
    before this device ever shared its list cannot remove it (sync.md 6.7).
    One followed again after being unfollowed counts as first seen now, or the
    other devices' echo of our own unfollow would remove it.
    """
    present = present_ids(library)
    for key in present:
        if key in state["tombstones"]:
            state["first_seen"][key] = state["updated"][key] = now
        state["first_seen"].setdefault(key, now)
    for key in list(state["fingerprints"]):
        if key.startswith("sub:") and key not in present:
            state["tombstones"].setdefault(key, now)
            del state["fingerprints"][key]


def _matching(shows: list[Any], record_id: str, row: dict[str, Any]) -> Any:
    wanted = {canonical_url(url) for url in row.get("alt_urls", [])}
    if row.get("feed_url"):
        wanted.add(canonical_url(str(row["feed_url"])))
    for show in shows:
        if subscription_id(show.feed_url) == record_id or canonical_url(show.feed_url) in wanted:
            return show
    return None


def _apply_subscriptions(
    library: Any,
    state: dict[str, Any],
    incoming: IncomingRows,
    report: SubscriptionsReport,
    now: str,
    rules: SubscriptionPolicy,
) -> None:
    told: dict[str, str] = state["told"]
    shows = [
        s for s in getattr(library, "shows", []) if canonical_url(getattr(s, "feed_url", "") or "")
    ]
    removals: list[tuple[str, Incoming, Any]] = []
    for record_id, item in incoming.best.items():
        if not record_id.startswith("sub:"):
            continue
        row = item.row
        at = str(row.get("updated_at", ""))
        local = _matching(shows, record_id, row)
        shared_before = False
        if local is not None and rules.keeps_local(local):
            # Kept on this device only: nothing from elsewhere is applied.
            if told.get(f"local:{record_id}") != at:
                told[f"local:{record_id}"] = at
                report.said.append(
                    f"{local.title} is kept on this device only, so its changes from "
                    f"{item.device} were not applied."
                )
            continue
        if local is not None:
            known = parse_instant(state["updated"].get(subscription_id(local.feed_url)))
            shared_before = known is not None
            # An unfollow wins a tie, for the same reason as below.
            if known and (item.instant < known or (item.instant == known and not item.deleted)):
                continue
        if item.deleted:
            if local is not None:
                removals.append((record_id, item, local))
            continue
        if bool(row.get("private")):
            continue  # never in the plain file; a writer that put it there erred
        _follow_or_update(
            library, state, item, report, now, rules, shows, local, shared_before=shared_before
        )
    _apply_removals(library, state, incoming, report, rules, removals)


def _apply_removals(
    library: Any,
    state: dict[str, Any],
    incoming: IncomingRows,
    report: SubscriptionsReport,
    rules: SubscriptionPolicy,
    removals: list[tuple[str, Incoming, Any]],
) -> None:
    told: dict[str, str] = state["told"]
    state["held"] = {}
    asked: list[tuple[str, Incoming, Any]] = []
    agreed: list[tuple[str, Incoming, Any]] = []
    for record_id, item, show in removals:
        at = str(item.row.get("updated_at", ""))
        first = parse_instant(state["first_seen"].get(subscription_id(show.feed_url)))
        if first and item.instant < first:
            continue  # an old unsubscribe must not undo a deliberate resubscribe
        if incoming.doubts(record_id, item.instant):
            if told.get(f"doubt:{record_id}") != at:
                told[f"doubt:{record_id}"] = at
                report.said.append(
                    f"{show.title} was unfollowed on {item.device}, but another device's "
                    "entry for it could not be read, so it is still followed here."
                )
            continue
        if rules.unfollows == "keep":
            # The listener's setting: say it once, keep following here.
            if told.get(f"kept:{record_id}") != at:
                told[f"kept:{record_id}"] = at
                report.said.append(
                    f"{show.title} was unfollowed on {item.device}; it is still "
                    "followed here, as your sync settings ask."
                )
            continue
        answer = answer_for(state, record_id, at)
        if answer is None:
            asked.append((record_id, item, show))
        elif answer:
            agreed.append((record_id, item, show))
    if len({show.id for _r, _i, show in asked}) > AT_ONCE:
        state["held"] = {
            record_id: {
                "title": show.title,
                "device": item.device,
                "at": str(item.row.get("updated_at", "")),
            }
            for record_id, item, show in asked
        }
        report.held = len({show.id for _record, _item, show in asked})
    else:
        agreed += asked
    for record_id, item, show in agreed:
        state["answers"].pop(record_id, None)
        if not library.remove_show(show.id):
            continue  # a second row for the same podcast
        report.changed = True
        report.said.append(f"Stopped following {show.title}, removed on {item.device}.")
        state["tombstones"][subscription_id(show.feed_url)] = str(item.row.get("updated_at", ""))


def _follow_or_update(
    library: Any,
    state: dict[str, Any],
    item: Incoming,
    report: SubscriptionsReport,
    now: str,
    rules: SubscriptionPolicy,
    shows: list[Any],
    local: Any,
    *,
    shared_before: bool,
) -> None:
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import new_id

    row = item.row
    record_id = str(row["id"])
    at = str(row.get("updated_at", ""))
    told: dict[str, str] = state["told"]
    offer_own = False
    private = row.get("app_private") if isinstance(row.get("app_private"), dict) else {}
    filed, folder = _first_known_folder(state, row) if rules.folders else ("", None)
    listed = row.get("folders")
    carried: dict[str, Any] = {k: v for k, v in row.items() if k not in _SUB_KNOWN}
    carried["alt_urls"] = sorted({str(u) for u in row.get("alt_urls", []) or []})
    carried["folders"] = [str(f) for f in listed] if isinstance(listed, list) else []
    carried["filed"] = filed
    carried["app_private"] = private
    state["carried"][record_id] = carried
    if local is None:
        if rules.follow_new == "suggest":
            if told.get(f"suggested:{record_id}") != at:
                told[f"suggested:{record_id}"] = at
                name = str(row.get("title", "") or "").strip()[:200] or "A podcast"
                report.said.append(
                    f"{name} is followed on {item.device}. Your sync settings ask "
                    "before following it here, so it was not added."
                )
            return
        removed = parse_instant(state["tombstones"].get(record_id))
        if removed and removed >= item.instant:
            # This device unfollowed at or after that follow; a tie keeps
            # the unfollow, because re-adding is the louder mistake.
            return
        feed_url = str(row.get("feed_url", "") or "").strip()
        title = str(row.get("title", "") or "").strip()[:200] or feed_url
        local = PodcastShow(
            id=new_id(),
            title=title,
            feed_url=feed_url,
            artwork_url=str(row.get("artwork_url", "") or ""),
            folder_id=folder,
        )
        if not library.add_show(local):
            return
        shows.append(local)
        state["first_seen"][subscription_id(feed_url)] = now
        state["tombstones"].pop(subscription_id(feed_url), None)
        report.changed = True
        report.said.append(
            f"Now following {title}, added on {item.device}. Its episodes arrive at the next check."
        )
    elif rules.folders:
        # An empty list means "in no folder" only from a device that shares
        # folders; from any other it means nothing was said.
        unfiled = listed == [] and item.shares_folders
        if unfiled and local.folder_id and not shared_before:
            # The first time these two meet, "in no folder" is not news: the
            # folder chosen here is kept, and shared from here instead.
            unfiled, offer_own = False, True
        if (folder or unfiled) and (local.folder_id or None) != folder:
            local.folder_id = folder
            report.changed = True
    own = private.get(_APP_KEY) if isinstance(private, dict) else None
    own = own if isinstance(own, dict) else {}
    if rules.speed:
        _apply_speed(library, local, row, own, report)
    if isinstance(own.get("is_favorite"), bool) and local.is_favorite != own["is_favorite"]:
        local.is_favorite = own["is_favorite"]
        report.changed = True
    key = subscription_id(local.feed_url)
    state["updated"][key] = at
    if offer_own:
        state["fingerprints"].pop(key, None)
        return
    state["fingerprints"][key] = fingerprint(
        _sub_core(library, local, record_names(library, state))
    )


def _first_known_folder(state: dict[str, Any], row: dict[str, Any]) -> tuple[str, str | None]:
    """The first listed folder this device has: its record id, and its local id."""
    for record_id in row.get("folders", []) or []:
        local = state["folder_map"].get(str(record_id))
        if local:
            return str(record_id), str(local)
    return "", None


def _apply_speed(
    library: Any, show: Any, row: dict[str, Any], own: dict[str, Any], report: SubscriptionsReport
) -> None:
    prefs = row.get("prefs")
    value = prefs.get("speed") if isinstance(prefs, dict) else own.get("speed")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return
    from quill.core.podcasts.models_settings import clamp_speed

    speed = clamp_speed(float(value))
    if _own_speed(library, show) != speed:
        library.apply_show_override(show, speed=speed)
        report.changed = True


def _own_speed(library: Any, show: Any) -> float | None:
    from quill.core.podcasts.settings_resolver import overrides_at

    value = overrides_at(library, level="show", scope_id=show.id).get("speed")
    return float(value) if isinstance(value, (int, float)) else None


def _sub_core(library: Any, show: Any, names: dict[str, str]) -> dict[str, Any]:
    """The fields that, when they change, make this a newer record."""
    row: dict[str, Any] = {
        "feed_url": without_sign_in(show.feed_url),
        "title": show.feed_title or show.title,
        "artwork_url": show.artwork_url,
        "folders": [names[show.folder_id]] if show.folder_id in names else [],
        "favorite": bool(show.is_favorite),
    }
    speed = _own_speed(library, show)
    if speed is not None:
        row["speed"] = speed
    return row


def _memberships(
    state: dict[str, Any], key: str, show: Any, primary: list[str], now: str
) -> list[str]:
    """The folders to list: where Cast files it, then the ones Cast cannot hold.

    When the podcast was moved here, the folder it was moved *out of* is
    dropped; every other membership another device gave it is kept.
    """
    carried = state["carried"].get(key) or {}
    others = [str(f) for f in carried.get("folders", []) or []]
    filed = carried.get("filed")
    if filed is None:  # remembered before this was kept: the first folder known here
        filed = _first_known_folder(state, {"folders": others})[0]
    current = primary[0] if primary else ""
    if filed and filed != current and filed in others:
        others.remove(filed)
        if state["folder_map"].get(filed) != (show.folder_id or None):
            state["updated"][key] = now  # really moved, not one folder under two ids
    if carried:
        carried["folders"] = others
        carried["filed"] = current
    gone = state["tombstones"]
    return primary + [f for f in others if f != current and f not in gone]


def _outgoing(
    library: Any,
    state: dict[str, Any],
    report: SubscriptionsReport,
    now: str,
    rules: SubscriptionPolicy,
) -> list[dict[str, Any]]:
    # With folder sharing off, this device's folders stay here; memberships
    # other devices wrote are still carried back untouched (sync.md 6.7).
    rows = folder_rows(library, state, now) if rules.folders else []
    names = record_names(library, state)
    told: dict[str, str] = state["told"]
    written = {str(row["id"]) for row in rows}
    for show in getattr(library, "shows", []):
        if not canonical_url(getattr(show, "feed_url", "") or "") or getattr(
            show, "is_local", False
        ):
            continue
        if is_private(show):
            report.private_skipped += 1
            continue
        if rules.keeps_local(show):
            continue  # this device only: not written, and never a tombstone
        key = subscription_id(show.feed_url)
        if looks_private(show.feed_url) and key not in rules.share_anyway:
            if f"withheld:{key}" not in told:
                told[f"withheld:{key}"] = now
                report.said.append(
                    f"{show.title} was left off the shared list because its address looks "
                    "private. If it is public, allow it in Settings for This Podcast."
                )
            written.add(key)  # followed here, so an old unfollow of it is over
            continue
        core = _sub_core(library, show, names)
        if state["fingerprints"].get(key) != fingerprint(core):
            state["fingerprints"][key] = fingerprint(core)
            state["updated"][key] = now
        state["first_seen"].setdefault(key, now)
        if rules.folders:
            folders = _memberships(state, key, show, core["folders"], now)
        else:
            folders = list((state["carried"].get(key) or {}).get("folders", []) or [])
        carried = dict(state["carried"].get(key, {}))
        alt = {u for u in carried.pop("alt_urls", []) or [] if not looks_private(u)}
        carried.pop("folders", None)
        carried.pop("filed", None)
        app_private = dict(carried.pop("app_private", {}) or {})
        app_private[_APP_KEY] = {"is_favorite": bool(show.is_favorite)}
        row = dict(carried)
        row.update({
            "id": key,
            "kind": "subscription",
            "feed_url": core["feed_url"],
            "alt_urls": sorted(alt - {core["feed_url"]}),
            "title": core["title"],
            "private": False,
            "subscribed_at": state["first_seen"][key],
            "updated_at": state["updated"][key],
            "app_private": app_private,
        })
        if folders or rules.folders:
            # Left out, not empty, when folders are not shared: an empty list
            # would say "in no folder" to every other device.
            row["folders"] = folders
        if show.artwork_url:
            row["artwork_url"] = show.artwork_url
        if "speed" in core and rules.speed:
            slowest, fastest = _SHARED_SPEEDS
            if slowest <= core["speed"] <= fastest:
                row["prefs"] = {"speed": core["speed"]}
            else:
                app_private[_APP_KEY]["speed"] = core["speed"]
        rows.append(row)
        written.add(key)
    # Tombstones are kept so they reach every device, and dropped once this
    # device follows the podcast, or has the folder, again.
    for key, at in sorted(state["tombstones"].items()):
        if key in written:
            del state["tombstones"][key]
        elif rules.folders or not key.startswith("folder:"):
            rows.append({"id": key, "deleted": True, "updated_at": at})
    return rows
