"""Move my setup to another machine: one file, exported and imported.

OPML moves subscriptions and nothing else. It does not move your favorite
stations, the folders you filed them into, the places you saved, your Go To
list, your quiet hours, your Quick Action order, or the speeds you chose --
which is to say it moves the part that was easiest to standardise and leaves
the part you actually built (list.md 11.10).

So: one file. A ``.quillsetup`` is an ordinary ZIP holding the settings files
named in :data:`ITEMS` plus a ``manifest.json`` saying what is inside, which
app wrote it and when. Ordinary on purpose -- somebody who wants to know what
they are carrying between machines can open it, and somebody restoring onto a
machine that no longer runs this software can still get their subscription
list out of it.

Three rules the shape follows:

* **A declared inventory, not "everything in the folder."** Each entry names
  a file, says what it is in the words the listener would use, and says which
  app it belongs to. A new store is carried only when somebody adds it here,
  which is the point: a sweep of the data folder would eventually carry a
  cache, a lock file, or a credential nobody meant to move.
* **No secrets, ever.** Feed passwords, saved server credentials and unlock
  codes live in the Windows credential store and in DPAPI-protected files;
  none of them is in :data:`ITEMS` and none of them can be. The import report
  says so out loud rather than leaving somebody to discover it.
* **Import is counted, and says what it did not do.** Restored, skipped (not
  in the file), and failed, each with a number -- the same rule every other
  bulk verb in this family follows (11.4).
* **And it names them.** A count alone ("11 skipped") is what made a Quill
  Radio listener about to reset their computer ask whether their favorites had
  gone missing (2026-10-04). :func:`export_setup_report` and
  :func:`import_setup_report` return each item left out by name, with the
  reason, so the window can offer the list.

Pure: no wx, no clock of its own for the *decision* (the caller stamps the
manifest), and every failure is reported rather than raised.
"""

from __future__ import annotations

import json
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from quill.core.atomic_io import atomic_output
from quill.core.counted import Counted
from quill.core.safe_archive import DecompressionBombError, open_zip
from quill.core.skipped_files import REASON_NOT_ON_THIS_COMPUTER, SkippedFile, classify_error

__all__ = [
    "EXTENSION",
    "ITEMS",
    "MANIFEST_NAME",
    "SetupItem",
    "TransferReport",
    "describe_contents",
    "export_setup",
    "export_setup_report",
    "import_setup",
    "import_setup_report",
    "read_manifest",
]

#: What one of these files is called. Not ``.zip``: the extension is what
#: makes "which of these is my setup?" answerable in a folder listing.
EXTENSION = ".quillsetup"
MANIFEST_NAME = "manifest.json"
FORMAT_VERSION = 1


@dataclass(frozen=True, slots=True)
class SetupItem:
    """One store the setup file carries."""

    #: The file's name in the data folder, and inside the archive.
    filename: str
    #: What it is, in the words a listener would use.
    label: str
    #: "radio", "cast", or "both" -- which app would miss it.
    app: str


#: Everything a setup file carries. Ordered so the export report reads in the
#: order somebody would ask about it: what you follow, then what you saved,
#: then how it behaves.
ITEMS: tuple[SetupItem, ...] = (
    SetupItem("podcasts_library.json", "your podcast subscriptions, folders and playlists", "cast"),
    SetupItem("radio_favorites.json", "your favorite stations, folders and saved places", "radio"),
    SetupItem("radio_history.json", "your radio settings and recently played stations", "radio"),
    SetupItem("podcast_history.json", "your podcast settings", "cast"),
    SetupItem("radio-go-to.json", "your Go To list, in the order you put it", "radio"),
    SetupItem("radio-station-tags.json", "your tags on stations you have not saved", "radio"),
    SetupItem("podcast_quick_actions.json", "your Quick Action order", "cast"),
    SetupItem("radio-youtube-saved.json", "your saved YouTube rows", "radio"),
    SetupItem("radio-youtube-channels.json", "the YouTube channels you follow", "radio"),
    SetupItem("radio-my-servers.json", "your own streaming servers", "radio"),
    SetupItem("radio_recording_schedule.json", "your scheduled recordings", "radio"),
    SetupItem("radio_recording_settings.json", "how recordings are made and filed", "radio"),
    SetupItem("radio-listens.json", "where you had got to in each podcast, from Radio", "both"),
    SetupItem("radio-actions.json", "your row-action order in Radio", "radio"),
    SetupItem("podcast-ask-prefs.json", "the confirmations you asked not to see again", "cast"),
    SetupItem("quiet-hours.json", "your quiet hours", "both"),
    SetupItem("bookmarks.json", "your bookmarks", "both"),
    SetupItem(
        "media_bookmarks.json",
        "the moments you bookmarked in podcasts, stations and recordings",
        "both",
    ),
    SetupItem("keymap.json", "the keys you rebound", "both"),
)

_BY_NAME = {item.filename: item for item in ITEMS}

#: Said in the export and import reports. The one thing somebody must not
#: assume moved with the rest.
SECRETS_NOTE = (
    "Passwords are not included: private-feed sign-ins, server credentials and "
    "unlock codes stay on the machine that holds them, and have to be entered "
    "again on the new one. Guarded collection subscriptions and listening positions "
    "are carried only by QUILL Cast's versioned Back Up command; guarded audio "
    "can be downloaded again in Cast."
)


def describe_contents(present: list[str]) -> str:
    """What a setup file holds, as one readable sentence per app."""
    if not present:
        return "This setup file is empty."
    labels = [_BY_NAME[name].label for name in present if name in _BY_NAME]
    unknown = len(present) - len(labels)
    parts = "; ".join(labels)
    tail = f"; and {unknown} item(s) this version does not recognise" if unknown else ""
    return f"It carries {parts}{tail}."


@dataclass(frozen=True, slots=True)
class TransferReport:
    """The counted tally, plus every item left out by name and reason."""

    tally: Counted
    #: Items deliberately left (not on this computer, not in the file).
    skipped: tuple[SkippedFile, ...] = ()
    #: Items attempted that could not be read or written.
    failed: tuple[SkippedFile, ...] = ()

    @property
    def left_out(self) -> tuple[SkippedFile, ...]:
        return self.failed + self.skipped


def _capital(label: str) -> str:
    return f"{label[:1].upper()}{label[1:]}"


def export_setup(data_dir: Path, target: Path, *, app: str, stamped: str) -> Counted:
    """The tally of :func:`export_setup_report`."""
    return export_setup_report(data_dir, target, app=app, stamped=stamped).tally


def export_setup_report(data_dir: Path, target: Path, *, app: str, stamped: str) -> TransferReport:
    """Write *target* holding every item of :data:`ITEMS` that exists.

    Returns the tally -- how many stores were found and written, and how many
    were skipped because this machine has never made one -- and each skipped
    or failed store by name. *stamped* is an ISO-8601 timestamp the caller
    supplies, so this stays clock-free.
    """
    written: list[str] = []
    skipped: list[SkippedFile] = []
    failures: list[SkippedFile] = []
    from quill.core.podcasts.public_collection_library import FILENAME as guarded_file

    guarded_present = (data_dir / guarded_file).exists()
    if guarded_present:
        skipped.append(
            SkippedFile(
                "Guarded collection subscriptions", "use QUILL Cast's versioned Back Up command"
            )
        )
    try:
        with (
            atomic_output(target, require_nonempty=True) as temp,
            zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as archive,
        ):
            for item in ITEMS:
                source = data_dir / item.filename
                if not source.is_file():
                    skipped.append(SkippedFile(_capital(item.label), REASON_NOT_ON_THIS_COMPUTER))
                    continue
                try:
                    payload = source.read_bytes()
                except OSError as exc:
                    reason = classify_error(exc, source)
                    failures.append(SkippedFile(_capital(item.label), reason, str(exc)))
                    continue
                archive.writestr(item.filename, payload)
                written.append(item.filename)
            archive.writestr(
                MANIFEST_NAME,
                json.dumps(
                    {
                        "format": FORMAT_VERSION,
                        "app": app,
                        "created": stamped,
                        "files": written,
                        "note": SECRETS_NOTE,
                    },
                    indent=2,
                ),
            )
    except (OSError, zipfile.LargeZipFile, zlib.error):
        return TransferReport(
            Counted(done=0, skipped=0, failed=1, nothing_because="the file could not be written")
        )
    return TransferReport(
        Counted(
            done=len(written),
            skipped=len(skipped),
            failed=len(failures),
            skipped_because=(
                "not on this computer or requires its app's backup"
                if guarded_present
                else "this machine has never made one"
            ),
            nothing_because="there is nothing here to carry yet",
        ),
        tuple(skipped),
        tuple(failures),
    )


#: A setup file holds a few JSON stores; 256 MiB uncompressed is far past any real one.
_IMPORT_MAX_UNCOMPRESSED = 256 * 1024 * 1024


_ENTRY_ERRORS = (
    OSError,
    KeyError,
    ValueError,
    EOFError,
    zipfile.BadZipFile,
    zlib.error,
    RuntimeError,
    DecompressionBombError,
)


def read_manifest(source: Path) -> dict:
    """Use the import limits before the confirmation prompt reads any data."""
    try:
        with open_zip(source, max_total=_IMPORT_MAX_UNCOMPRESSED) as archive:
            data = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
    except _ENTRY_ERRORS:
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        return {}
    return data


def import_setup(source: Path, data_dir: Path, *, only: set[str] | None = None) -> Counted:
    """The tally of :func:`import_setup_report`."""
    return import_setup_report(source, data_dir, only=only).tally


def import_setup_report(
    source: Path, data_dir: Path, *, only: set[str] | None = None
) -> TransferReport:
    """Restore the stores in *source* into *data_dir*, overwriting.

    Overwriting is the point -- "move my setup to another machine" means the
    other machine ends up with this setup, and a merge of two libraries is a
    different feature with different questions. The caller is expected to have
    said so before calling; nothing here asks.

    *only* limits the restore to those filenames (the caller's checklist).
    Anything in the archive that is not in :data:`ITEMS` is skipped rather
    than written: a setup file is not a way to drop an arbitrary file into
    somebody's data folder.
    """
    restored = 0
    skipped: list[SkippedFile] = []
    failures: list[SkippedFile] = []
    try:
        with open_zip(source, max_total=_IMPORT_MAX_UNCOMPRESSED) as archive:
            names = set(archive.namelist())
            from quill.core.podcasts.public_collection_library import FILENAME as guarded_file

            if guarded_file in names:
                skipped.append(
                    SkippedFile(
                        "Guarded collection subscriptions", "restore only from a QUILL Cast backup"
                    )
                )
            for item in ITEMS:
                label = _capital(item.label)
                if item.filename not in names:
                    skipped.append(SkippedFile(label, "not in this setup file"))
                    continue
                if only is not None and item.filename not in only:
                    skipped.append(SkippedFile(label, "not chosen for this import"))
                    continue
                try:
                    # The archive budget also bounds each store. A read failure
                    # here must not erase the tally for earlier stores.
                    value = json.loads(archive.read(item.filename).decode("utf-8"))
                except _ENTRY_ERRORS:
                    failures.append(SkippedFile(label, "damaged in the setup file"))
                    continue
                target = data_dir / item.filename
                try:
                    from quill.core.storage import write_json_atomic

                    if item.filename == "podcasts_library.json":
                        from quill.core.podcasts.public_collection_release import (
                            SHARED_LIBRARY_MESSAGE,
                            contains_guarded_shared_records,
                            follow_enabled,
                        )

                        if not follow_enabled() and contains_guarded_shared_records(value):
                            failures.append(SkippedFile(label, SHARED_LIBRARY_MESSAGE))
                            continue
                    write_json_atomic(target, value)
                    restored += 1
                except OSError as exc:
                    failures.append(SkippedFile(label, classify_error(exc, target), str(exc)))
                except (RecursionError, ValueError):
                    failures.append(SkippedFile(label, "damaged in the setup file"))
    except (OSError, zipfile.BadZipFile, DecompressionBombError):
        return TransferReport(
            Counted(
                done=0, skipped=0, failed=1, nothing_because="that file is not a Quill setup file"
            )
        )
    return TransferReport(
        Counted(
            done=restored,
            skipped=len(skipped),
            failed=len(failures),
            skipped_because="not in this setup file",
            nothing_because="that setup file holds nothing this version can restore",
        ),
        tuple(skipped),
        tuple(failures),
    )
