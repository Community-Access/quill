"""Release channels: Stable, Beta and Dev, and where each app's choice is kept.

The channel is a property of the *listing*, not of the program: the same build
moves from Dev to Beta to Stable unchanged (release-channels plan, section 0).
So the channel a person is on is their setting, kept here, and never something
compiled into the app.

**Where it is kept.** One family file, ``channels.json``, in
``%LOCALAPPDATA%\\QuillVille`` for installed copies, or in the portable bundle's
``data`` folder for a portable copy. One file, because "move all my apps
together" is then one write, every app can see which channel its siblings are
on (the shared-runtime rule needs that), and QUILL Lite -- whose own data lives
somewhere else -- is not left out::

    {"version": 1,
     "apps": {"radio": {"channel": "beta", "pending_return": false,
                        "joined_at": "2026-10-03T10:00:00Z", "joined_from": "3.2.0",
                        "snapshot": "C:\\\\...\\\\radio-3.2.0-joined-beta-20261003.qrbackup"}}}

A missing entry reads as Stable. A malformed JSON document can be set aside
for recovery. A decoding or sharing failure leaves the original in place
and blocks saving the fallback view.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Literal

from quill.core.file_lock import guarded_write

__all__ = [
    "BETA",
    "CHANNELS",
    "DEV",
    "STABLE",
    "Channel",
    "ChannelState",
    "ChannelsFile",
    "channel_label",
    "channel_meaning",
    "channels_path",
    "family_dir",
    "includes_prereleases",
    "is_riskier",
    "load_channels",
    "save_channels",
    "shown_channel",
    "state_for",
    "update_states",
]

Channel = Literal["stable", "beta", "dev"]

STABLE: Channel = "stable"
BETA: Channel = "beta"
DEV: Channel = "dev"

#: Least risky first; the index is the risk.
CHANNELS: tuple[Channel, ...] = (STABLE, BETA, DEV)

_LABELS: dict[str, str] = {STABLE: "Stable", BETA: "Beta", DEV: "Dev"}

#: The one-line meaning shown beside each choice (plan 2.1), in the family's
#: plain, people-first voice.
_MEANINGS: dict[str, str] = {
    STABLE: (
        "The version we recommend. It has been checked with JAWS and NVDA, "
        "and it is what most people use."
    ),
    BETA: (
        "New features a few weeks early. Mostly finished, but some things may not work right yet."
    ),
    DEV: (
        "Builds from the work in progress, sometimes several a week. Things "
        "will break. Only choose this if a developer asked you to, or you "
        "enjoy testing."
    ),
}

_FILE_NAME = "channels.json"
_SCHEMA_VERSION = 1
# Only contention waits: an uncontended write takes the lock at once. Waiting
# is bounded but generous, because giving up drops an app's channel choice
# (a check swallows the failed save) and a loaded machine easily keeps a
# sibling app's write in flight for longer than a quarter of a second.
_LOCK_TIMEOUT_S = 3.0


def channel_label(channel: str) -> str:
    """``"Beta"`` for ``"beta"``; an unknown value reads as Stable."""
    return _LABELS.get(str(channel), _LABELS[STABLE])


def channel_meaning(channel: str) -> str:
    return _MEANINGS.get(str(channel), _MEANINGS[STABLE])


def normalize_channel(value: object) -> Channel:
    text = str(value or "").strip().lower()
    if text == BETA:
        return BETA
    if text == DEV:
        return DEV
    return STABLE


def is_riskier(target: str, current: str) -> bool:
    """True when *target* is a less finished channel than *current*."""
    return CHANNELS.index(normalize_channel(target)) > CHANNELS.index(normalize_channel(current))


@dataclass(frozen=True)
class ChannelState:
    """One app's channel and the facts that go with it."""

    channel: Channel = STABLE
    #: On Beta or Dev, asked to come back to Stable, and waiting for Stable to
    #: reach the version installed (plan 5.3). Offers stop meanwhile.
    pending_return: bool = False
    #: While waiting, keep taking Beta fixes anyway (plan 5.3; off by default).
    keep_beta_while_waiting: bool = False
    joined_at: str = ""
    joined_from: str = ""
    #: The copy of this app's settings saved when it joined Beta or Dev.
    snapshot: str = ""
    #: Who set it: "you" (the Release Channel dialog), "installed" (the app
    #: found it was a pre-release with nothing stored), "legacy" (QUILL's old
    #: Get beta updates box).
    set_by: str = ""

    @property
    def is_stable(self) -> bool:
        return self.channel == STABLE

    def to_json(self) -> dict[str, object]:
        data = asdict(self)
        # Keep the file small and readable: defaults are left out.
        defaults = asdict(ChannelState())
        return {key: value for key, value in data.items() if value != defaults[key]} | {
            "channel": self.channel
        }

    @classmethod
    def from_json(cls, raw: object) -> ChannelState:
        if not isinstance(raw, dict):
            return cls()
        return cls(
            channel=normalize_channel(raw.get("channel")),
            pending_return=bool(raw.get("pending_return", False)),
            keep_beta_while_waiting=bool(raw.get("keep_beta_while_waiting", False)),
            joined_at=str(raw.get("joined_at") or ""),
            joined_from=str(raw.get("joined_from") or ""),
            snapshot=str(raw.get("snapshot") or ""),
            set_by=str(raw.get("set_by") or ""),
        )


@dataclass(frozen=True)
class ChannelsFile:
    """The whole ``channels.json``: every app's :class:`ChannelState`."""

    apps: dict[str, ChannelState] = field(default_factory=dict)
    #: Keys a newer build wrote that this one does not understand; kept and
    #: written back so an older app never erases a newer one's facts.
    extra: dict[str, object] = field(default_factory=dict)
    #: True when the file exists but could not be read (a sharing violation, an
    #: antivirus hold). Such a value is *not* "everything on Stable": writing
    #: it back would erase every other app's channel, so :func:`save_channels`
    #: refuses it (#2329).
    read_failed: bool = False
    # Persist only the edits made since the read. An explicitly constructed
    # document (None) supplies all of its rows as initial values.
    _edited: frozenset[str] | None = field(default=None, repr=False, compare=False)

    def state(self, app_key: str) -> ChannelState:
        return self.apps.get(app_key, ChannelState())

    def has(self, app_key: str) -> bool:
        return app_key in self.apps

    def with_state(self, app_key: str, state: ChannelState) -> ChannelsFile:
        apps = dict(self.apps)
        apps[app_key] = state
        edits = frozenset(self.apps) if self._edited is None else self._edited
        return replace(self, apps=apps, _edited=edits | {app_key})

    def to_json(self) -> dict[str, object]:
        return {
            **self.extra,
            "version": _SCHEMA_VERSION,
            "apps": {key: self.apps[key].to_json() for key in sorted(self.apps)},
        }

    @classmethod
    def from_json(cls, raw: object) -> ChannelsFile:
        if not isinstance(raw, dict):
            raise ValueError("channels.json must hold a JSON object")
        apps_raw = raw.get("apps", {})
        if not isinstance(apps_raw, dict):
            raise ValueError("channels.json 'apps' must be an object")
        apps = {str(key): ChannelState.from_json(value) for key, value in apps_raw.items()}
        extra = {key: value for key, value in raw.items() if key not in ("version", "apps")}
        return cls(apps=apps, extra=extra, _edited=frozenset())


# -- where it lives -----------------------------------------------------------


def family_dir() -> Path:
    """The QuillVille family folder ``channels.json`` (and the history) live in.

    Dev builds honour ``QUILL_FAMILY_DIR``, and follow ``QUILL_DATA_DIR`` into a
    ``QuillVille`` folder beside the test's own data, so a test can never read
    or write a developer's real channel. A portable copy keeps it in its own
    ``data`` folder: nothing a portable copy does may land on the host.
    """
    from quill.core import paths

    if paths._DEV_BUILD:
        family = os.environ.get("QUILL_FAMILY_DIR", "").strip()
        if family:
            return Path(family).expanduser()
        if os.environ.get("QUILL_DATA_DIR", "").strip():
            return paths.app_data_dir() / "QuillVille"
    try:
        if paths.portable_bundle_root() is not None:
            return paths.app_data_dir()
    except (OSError, RuntimeError):
        pass
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if local:
        return Path(local) / "QuillVille"
    return paths.app_data_dir() / "QuillVille"


def channels_path() -> Path:
    return family_dir() / _FILE_NAME


_READ_ATTEMPTS = 4
_READ_RETRY_SECONDS = 0.05


# -- reading and writing --------------------------------------------------------


def _read_document(target: Path) -> dict[str, object]:
    """Retry sharing errors. Only a missing file is a fresh profile."""
    for attempt in range(_READ_ATTEMPTS):
        try:
            text = target.read_text(encoding="utf-8")
            break
        except FileNotFoundError:
            return {}
        except UnicodeError as error:
            raise OSError("channels.json could not be decoded") from error
        except OSError:
            if attempt + 1 == _READ_ATTEMPTS:
                raise
            time.sleep(_READ_RETRY_SECONDS)
    raw = json.loads(text)
    if not isinstance(raw, dict) or not isinstance(raw.get("apps", {}), dict):
        raise ValueError("Invalid channels.json document")
    return raw


def load_channels(path: Path | None = None) -> ChannelsFile:
    """Read choices, preserving unreadable bytes and previous recovery copies."""
    target = path or channels_path()
    try:
        try:
            return ChannelsFile.from_json(_read_document(target))
        except ValueError:
            # Another app might have repaired the file since our first read.
            # Check again under the writer lock before setting any bytes aside.
            with guarded_write(
                target, require_lock=True, timeout_s=_LOCK_TIMEOUT_S, stale_after_s=60
            ):
                try:
                    return ChannelsFile.from_json(_read_document(target))
                except ValueError:
                    backup = target.with_name(target.name + ".unreadable")
                    if backup.exists():
                        return ChannelsFile(read_failed=True)
                    os.replace(target, backup)
                    return ChannelsFile()
    except OSError:
        return ChannelsFile(read_failed=True)


def save_channels(data: ChannelsFile, path: Path | None = None) -> None:
    """Merge edits from a check or dialog without replacing newer sibling rows."""
    if data.read_failed:
        raise OSError(
            "channels.json could not be read just now, so it was not rewritten "
            "(writing it would have forgotten the other apps' channels)."
        )
    _commit(data, path)


def _commit(data: ChannelsFile, path: Path | None) -> ChannelsFile:
    from quill.core.storage import write_json_atomic

    target = path or channels_path()
    # Never hold a lock across a snapshot, user confirmation or release check.
    with guarded_write(target, require_lock=True, timeout_s=_LOCK_TIMEOUT_S, stale_after_s=60):
        try:
            raw = _read_document(target)
        except ValueError as error:
            raise OSError("channels.json could not be read, so it was not rewritten") from error
        rows = raw.get("apps", {})
        assert isinstance(rows, dict)
        known = asdict(ChannelState())
        # A new document needs every initial row, including an unchanged file
        # explicitly saved to a new destination. Existing files get edits only.
        keys = data.apps.keys() if not raw or data._edited is None else data._edited
        for key in keys:
            state = data.apps[key]
            old = rows.get(key, {})
            if not isinstance(old, dict):
                raise OSError("Invalid app entry in channels.json")
            # Retain future fields but remove defaults such as a cleared wait.
            rows[key] = {k: v for k, v in old.items() if k not in known} | state.to_json()
        document = {"version": _SCHEMA_VERSION, **(raw or data.extra), "apps": rows}
        write_json_atomic(target, document)
        return ChannelsFile.from_json(document)


def state_for(app_key: str, path: Path | None = None) -> ChannelState:
    """An app reads as Stable when nothing is stored."""
    return load_channels(path).state(app_key)


def update_states(changes: dict[str, ChannelState], path: Path | None = None) -> ChannelsFile:
    """Write several apps' states in one read-modify-write and return the result."""
    return _commit(ChannelsFile(apps=changes), path)


# -- what the channel means for an update check ---------------------------------


def includes_prereleases(state: ChannelState) -> bool:
    """Whether an update check on *state* may offer a pre-release build.

    Stable never does. Beta and Dev do -- unless the person asked to come back
    to Stable and is waiting for it to catch up, when offers stop unless they
    checked "keep getting Beta fixes while I wait".
    """
    if state.channel == STABLE:
        return False
    if state.pending_return:
        return state.keep_beta_while_waiting
    return True


def shown_channel(state: ChannelState) -> str:
    """The channel as the Release Channel dialog and Preferences say it."""
    if state.pending_return:
        return "Stable (waiting for it to catch up with your version)"
    return channel_label(state.channel)
