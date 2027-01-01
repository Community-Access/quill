"""One sync pass over the plain, shared Listening Places folder.

:mod:`quill.core.sync.places` carries positions between two copies of QUILL,
encrypted, over its own ``quillsync`` subfolder. This is the **interchange**
pass: the same folder, a published plain-JSON format, and a second app on the
other end.

Both can be on at once and they do not interfere -- they read and write
different subfolders of the folder the listener chose, and each keeps the same
local stores as its source of truth.

WHAT THIS PASS DOES, IN ORDER
-----------------------------
1. Read every device file that is not this device's own.
2. Take, per id, the record with the newest ``updated_at`` across all of them.
3. Apply the wins to the local stores -- Cast's episode positions, and the
   content-keyed positions for local files and books.
4. Rewrite this device's own file from the now-updated local state, and skip
   the write entirely when nothing changed.

**Reading happens only where it cannot interrupt anything** -- at startup and
on an explicit Sync Now. Never on a timer, never on a file-change notification,
and never on a playback path. The reason is what a pulled position does: if a
read lands mid-session and finds the desktop moved you to 52 minutes in the
episode you are listening to at 40, every available behaviour is bad. Moving
the playhead under somebody is unacceptable, and it is worse for a screen
reader user, who gets no visual cue that anything happened. Restricting reads
to the two moments when nothing is playing removes the whole problem rather
than managing it.

**Writing follows activity** and is the caller's business: this function is one
pass, and the caller decides when a pass happens.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.core.sync.listening_places import (
    Disagreement,
    PlaceRecord,
    device_file_path,
    merge_records,
    read_other_devices,
    remote_sources,
    remote_view,
    write_device_file,
)
from quill.core.sync.listening_places_guard import ListeningPlacesWriteError

__all__ = ["InterchangeReport", "sync_interchange"]

#: What goes in the ``app`` field of this device's file, so somebody reading
#: the folder can tell which app wrote what.
APP_NAME = "quill-cast"


@dataclass(slots=True)
class InterchangeReport:
    """What one pass did, in numbers and in one sentence."""

    applied: int = 0
    written: bool = False
    sent: int = 0
    disagreements: list[Disagreement] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    #: Followed and unfollowed podcasts, each named (ear.md B3).
    subscription_news: list[str] = field(default_factory=list)
    #: Private feeds left out of the plain file, counted so it can be said.
    private_skipped: int = 0
    #: Set when another device was writing this device's file, and this device
    #: moved to a fresh id; the caller saves it (ear.md 6.8, item 2).
    new_device_id: str = ""
    #: Podcasts "New podcasts sync: No" just kept on this device; the caller
    #: saves them into the settings (ear.md 6.10).
    newly_local: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.applied or self.written)

    def summary(self) -> str:
        """One sentence, and it says nothing happened when nothing did.

        "Sync finished" after a sync that moved nothing is the message that
        teaches people to ignore the message.
        """
        news = " ".join(self.subscription_news)
        if self.private_skipped:
            noun = "feed" if self.private_skipped == 1 else "feeds"
            news = (news + f" {self.private_skipped} private {noun} stayed on this device.").strip()
        if self.problems and not self.changed:
            return (self.problems[0] + " " + news).strip()
        if not self.changed and self.subscription_news:
            return news  # something to say, so never "already up to date"
        if not self.changed:
            return ("Everything was already up to date. " + news).strip()
        parts: list[str] = []
        if self.applied:
            parts.append(f"brought back {self.applied} place{'' if self.applied == 1 else 's'}")
        if self.written:
            parts.append(f"shared {self.sent} place{'' if self.sent == 1 else 's'} from here")
        said = f"Sync {' and '.join(parts)}."
        if self.disagreements:
            count = len(self.disagreements)
            said += (
                f" {count} place{'' if count == 1 else 's'} disagreed between devices; "
                "the most recent was kept."
            )
        if self.problems:
            said += f" {self.problems[0]}"
            if len(self.problems) > 1:
                more = len(self.problems) - 1
                said += f" ({more} more note{'' if more == 1 else 's'} in the sync report.)"
        return (said + " " + news).strip()


def sync_interchange(
    *,
    data_dir: Path | str,
    remote_dir: Path | str,
    device_id: str,
    device_label: str,
    include_labels: bool = True,
    library: Any = None,
    save_library: Any = None,
    share_subscriptions: bool = False,
    subscription_policy: Any = None,
) -> InterchangeReport:
    """Read every other device, apply what is newer, rewrite this device's file.

    *library* and *save_library* are injected so this stays testable without a
    data directory; left out, the shared podcast library is loaded and saved
    the way every other Cast caller does it.
    """
    report = InterchangeReport()
    root = Path(remote_dir)
    if not root.is_dir():
        # Checked first: a cloud folder that has been renamed, unshared, or is
        # simply not mounted yet would otherwise report "everything was already
        # up to date", which is the most misleading thing this could say.
        report.problems.append(
            "The sync folder is not there. Check that it still exists and that "
            "the drive or cloud folder holding it is available. Your place is "
            "still saved on this device."
        )
        return report

    from quill.core.podcasts import position_sync

    if library is None:
        try:
            from quill.core.podcasts.subscriptions import load_library

            # strict: a library that cannot be read is not an empty one -- an empty read
            # would tombstone every subscription and unfollow them on every device.
            library = load_library(Path(data_dir), strict=True)
        except Exception as error:  # noqa: BLE001 - a sentence, never a traceback
            report.problems.append(f"The podcast library could not be read: {error}")
            return report

    try:
        # Skipped or corrected files each say one sentence (ear.md C4, 6.8).
        others = read_other_devices(root, device_id, problems=report.problems)
    except Exception as error:  # noqa: BLE001
        report.problems.append(f"Could not read the sync folder: {error}")
        return report

    from quill.core.sync.subscriptions_sync import SubscriptionPolicy

    rules = subscription_policy if subscription_policy is not None else SubscriptionPolicy()
    # This device only, or a feed that needs a sign-in: its places stay here
    # (ear.md 6.10), in both directions.
    keeps_local = rules.keeps_local
    local = {
        record.id: record
        for record in position_sync.collect_records(library, keeps_local=keeps_local)
    }
    incoming = remote_view(others)
    sources = remote_sources(others)
    merged, disagreements = merge_records(local, incoming)
    report.disagreements = disagreements

    applied = 0
    index: dict[str, Any] | None = None  # built on first need, once per pass (ear.md C1)
    finished: list[Any] = []
    for entity_id, record in merged.items():
        if entity_id in local and local[entity_id].updated_at >= record.updated_at:
            continue
        if index is None:
            index = position_sync.episode_index(library, keeps_local=keeps_local)
        episode = index.get(entity_id)
        was_played = bool(getattr(episode, "played", False))
        if position_sync.apply_record(
            library, record, device=sources.get(entity_id, ""), index=index
        ):
            applied += 1
            if record.played and not was_played and episode is not None:
                finished.append(episode)
    report.applied = applied
    if finished:
        _finish_from_elsewhere(library, finished, Path(data_dir))

    extra_rows: list[dict[str, object]] = []
    subscriptions_changed = False
    if share_subscriptions:
        from quill.core.sync.subscriptions_sync import sync_subscriptions

        try:
            subs = sync_subscriptions(
                library,
                Path(data_dir),
                others,
                subscription_policy,
                share=str(root),
                already_there=device_file_path(root, device_id).is_file(),
            )
        except Exception as error:  # noqa: BLE001 - a sentence, never a traceback
            report.problems.append(f"Podcasts you follow could not be shared: {error}")
        else:
            extra_rows = subs.rows
            subscriptions_changed = subs.changed
            report.subscription_news = subs.said
            report.private_skipped = subs.private_skipped
            report.newly_local = list(subs.newly_local)
            if subs.held:
                # First, so it is the one sentence an automatic sync speaks.
                report.problems.insert(
                    0,
                    f"{subs.held} podcasts you follow here were unfollowed on another device. "
                    "None was removed, because that is a lot at once. Open Carry My Place "
                    "Between Machines and choose Sync Now to go through them.",
                )

    if applied or subscriptions_changed:
        try:
            if save_library is not None:
                save_library(library)
            else:
                from quill.core.podcasts.subscriptions import save_library as _save

                _save(Path(data_dir), library)
        except Exception as error:  # noqa: BLE001
            report.problems.append(f"Those places could not be saved: {error}")

    outgoing = _outgoing_records(
        library, data_dir, include_labels=include_labels, keeps_local=keeps_local
    )
    report.sent = len(outgoing)

    def _write(as_device: str) -> bool:
        return write_device_file(
            root,
            device_id=as_device,
            device_label=device_label,
            app=_app_version(),
            records=outgoing,
            include_labels=include_labels,
            extra_rows=extra_rows,
        )

    try:
        report.written = _write(device_id)
    except ListeningPlacesWriteError as error:
        if not getattr(error, "not_ours", False):
            # Already one sentence for the listener, said without its code (E3).
            report.problems.append(str(error.args[0]) if error.args else str(error))
            return report
        # Another device is writing this device's file, usually because both
        # have the same id (a restored backup or a copied portable folder).
        # Never write over it: move this computer to a fresh id of its own, and
        # leave the other device's file exactly as it is (ear.md 6.8, item 2).
        from quill.core.sync.listening_places import new_device_id

        # Why the old file was left alone comes first (earshot.md E3).
        report.problems.append(str(error.args[0]) if error.args else str(error))
        fresh = new_device_id()
        try:
            report.written = _write(fresh)
        except Exception as retry_error:  # noqa: BLE001
            report.problems.append(f"Could not write to the sync folder: {retry_error}")
            return report
        report.new_device_id = fresh
        report.problems.append(
            "Another device was writing under this computer's sync name, so this computer "
            "now keeps a new file of its own. Nothing of the other device's was changed."
        )
    except Exception as error:  # noqa: BLE001
        report.problems.append(f"Could not write to the sync folder: {error}")
    return report


def _outgoing_records(
    library: Any, data_dir: Path | str, *, include_labels: bool, keeps_local: Any = None
) -> list[PlaceRecord]:
    """This device's whole view: podcast episodes, plus books and local files.

    Both, because the folder is one mailbox and the promise made to the listener
    is "my place follows me", not "my podcast place follows me". The two come
    from different local stores and land in one file under two id namespaces,
    which is exactly what the namespaces are for.
    """
    from quill.core.podcasts import position_sync

    records = position_sync.collect_records(
        library, include_labels=include_labels, keeps_local=keeps_local
    )
    records.extend(_file_records(data_dir, include_labels=include_labels))
    return records


def _file_records(data_dir: Path | str, *, include_labels: bool) -> list[PlaceRecord]:
    """The content-keyed positions -- audiobooks, imported audio -- as records."""
    try:
        from quill.core.media.positions import ListeningPosition, PositionStore

        store = PositionStore(Path(data_dir))
        rows: list[PlaceRecord] = []
        for entity_id in store.entity_ids():
            raw = store.get_record(entity_id)
            position = ListeningPosition.from_dict(raw) if raw is not None else None
            if position is None or not position.position_ms:
                continue
            rows.append(
                PlaceRecord(
                    id=f"file:{position.media_id}",
                    position_ms=position.position_ms,
                    duration_ms=position.duration_ms,
                    played=False,
                    updated_at=_as_z(position.updated_at),
                    label=position.label if include_labels else "",
                )
            )
        return rows
    except Exception:  # noqa: BLE001 - a store that will not read contributes nothing
        return []


def _finish_from_elsewhere(library: Any, episodes: list[Any], data_dir: Path) -> None:
    """What a finish on another device implies here (``ear.md`` C2).

    Cast's own finish (``finish_bookkeeping.record_finish``) also does
    delete-after-play and tells Quill Radio the episode is done, so Radio does
    not offer to resume it. A finish that arrived from the phone must do the
    same, or the outcome would depend on which device the listener happened to
    finish on. The listening statistics are not counted here: they record
    listening on this computer, and the phone keeps its own.

    Delete-after-play goes through the shared ``retention.on_episode_played``,
    which every "this is finished" path uses. A file the player still has open
    simply stays (Windows refuses the delete, and nothing is lost).
    """
    from quill.core.podcasts import retention
    from quill.core.podcasts.radio_listens import record_listen

    owner = {
        id(episode): show
        for show in getattr(library, "shows", []) or []
        for episode in getattr(show, "episodes", []) or []
    }
    for episode in episodes:
        show = owner.get(id(episode))
        try:
            retention.on_episode_played(library, show, episode)
        except Exception:  # noqa: BLE001 - a tidy-up never costs the sync
            pass
        feed_url = str(getattr(show, "feed_url", "") or "")
        audio_url = str(getattr(episode, "audio_url", "") or "")
        if feed_url and audio_url:
            record_listen(
                data_dir,
                feed_url=feed_url,
                audio_url=audio_url,
                title=str(getattr(episode, "title", "") or ""),
                position_ms=0,
                finished=True,
                app="cast",
            )


def _as_z(stamp: str) -> str:
    """A local ISO timestamp as RFC 3339 UTC with a trailing ``Z``.

    The position store writes ``datetime.now(UTC).isoformat()``, which ends
    ``+00:00``. Plain string comparison is the merge rule, so the two spellings
    of the same instant must not be allowed to sort against each other. The
    instant is converted to UTC first: reformatting a ``+01:00`` time without
    converting it stamped it an hour late (fixed with ``ear.md`` C3).
    """
    from quill.core.sync.listening_places import normalize_stamp

    return normalize_stamp(stamp) or stamp


def _app_version() -> str:
    try:
        from quill import __version__

        return f"{APP_NAME}/{__version__}"
    except Exception:  # noqa: BLE001
        return APP_NAME
