"""The Quillin enablement and grants store (``extensions/state.json``).

Split out of :mod:`quill.core.quillins.loader` on 2026-12-24, when the store
learned to stay restrictive while it cannot be read (#4717 A02) and the loader
would have passed its size budget. ``loader`` re-exports every public name, so
callers and tests keep importing from there.

This module imports no ``wx`` and no platform code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.storage import (
    StoreUnreadableError,
    quarantine_damaged,
    read_json_strict,
    write_json_atomic,
)

STATE_SCHEMA_VERSION = 1
_STATE_FILENAME = "state.json"


@dataclass(slots=True)
class _ExtensionStateEntry:
    # None: no choice saved (a grant or event toggle made the entry); third-party
    # reads it as off, bundled as on, so only a real Disable stops one (#2706).
    enabled: bool | None = None
    # Set only by ``set_enabled``: older builds wrote ``enabled: false`` on any
    # event or grant toggle, so a bundled Quillin obeys only a marked choice.
    enabled_explicit: bool = False
    granted_capabilities: tuple[str, ...] = ()
    # Events the user has explicitly disabled for this Quillin. Checked
    # at dispatch time; ``enabled_by_default: false`` starts events here.
    disabled_events: frozenset[str] = field(default_factory=frozenset)


@dataclass(slots=True)
class ExtensionState:
    """Per-extension enablement and granted capabilities."""

    entries: dict[str, _ExtensionStateEntry] = field(default_factory=dict)
    # The saved choices exist but could not be read this time (#4717 A02). Never
    # saved. ``damaged`` says the bytes were read and are not a state store;
    # False means the file is only busy and must be left exactly as it is.
    unreadable: bool = False
    damaged: bool = False
    # Saved once a damaged store was set aside and a new one started: the
    # choices that were lost may have included "off", so nothing comes back on
    # by default until the person turns it on again.
    recovered: bool = False

    @property
    def held(self) -> bool:
        """True while a Quillin with no saved choice must stay off.

        A bundled Quillin is on unless it was turned off. When the choices
        cannot be read, "no choice here" no longer means "never turned off",
        and turning everything back on would undo a Disable without a word.
        """
        return self.unreadable or self.recovered

    def entry(self, extension_id: str) -> _ExtensionStateEntry:
        return self.entries.get(extension_id, _ExtensionStateEntry())

    def to_dict(self) -> dict[str, object]:
        extensions: dict[str, object] = {}
        for extension_id, entry in sorted(self.entries.items()):
            record: dict[str, object] = {}
            if entry.enabled is not None:
                record["enabled"] = entry.enabled
            if entry.enabled_explicit:
                record["enabled_explicit"] = True
            record["granted_capabilities"] = list(entry.granted_capabilities)
            record["disabled_events"] = sorted(entry.disabled_events)
            extensions[extension_id] = record
        saved: dict[str, object] = {
            "schema_version": STATE_SCHEMA_VERSION,
            "extensions": extensions,
        }
        if self.recovered:
            saved["recovered_from_damage"] = True
        return saved


def extensions_root(*, root: Path | None = None) -> Path:
    """Return the directory that holds installed Quillins."""

    base = root if root is not None else app_data_dir()
    return base / "extensions"


def _state_path(*, root: Path | None = None) -> Path:
    return extensions_root(root=root) / _STATE_FILENAME


def load_state(*, root: Path | None = None) -> ExtensionState:
    """Read the enablement state store, tolerating a missing or partial file."""

    state = ExtensionState()
    try:
        raw = read_json_strict(_state_path(root=root), default=None)
    except StoreUnreadableError as exc:
        state.unreadable, state.damaged = True, exc.damaged
        return state
    if raw is None:
        return state  # no file: nothing was ever chosen
    extensions = raw.get("extensions") if isinstance(raw, dict) else None
    if not isinstance(extensions, dict):
        # Valid JSON that is not a state store is as lost as unparseable bytes.
        state.unreadable = state.damaged = True
        return state
    state.recovered = raw.get("recovered_from_damage") is True
    for extension_id, value in extensions.items():
        if not isinstance(extension_id, str) or not isinstance(value, dict):
            continue
        raw_enabled = value.get("enabled")
        enabled = None if raw_enabled is None else bool(raw_enabled)
        raw_caps = value.get("granted_capabilities", [])
        caps = (
            tuple(item for item in raw_caps if isinstance(item, str))
            if isinstance(raw_caps, list)
            else ()
        )
        raw_disabled = value.get("disabled_events", [])
        disabled_events = (
            frozenset(item for item in raw_disabled if isinstance(item, str))
            if isinstance(raw_disabled, list)
            else frozenset()
        )
        state.entries[extension_id] = _ExtensionStateEntry(
            enabled=enabled,
            enabled_explicit=enabled is not None and value.get("enabled_explicit") is True,
            granted_capabilities=caps,
            disabled_events=disabled_events,
        )
    return state


def save_state(state: ExtensionState, *, root: Path | None = None) -> None:
    """Persist the enablement state store atomically."""

    base = root if root is not None else app_data_dir()
    write_json_atomic(_state_path(root=root), state.to_dict(), base=base)


def _load_state_for_change(*, root: Path | None = None) -> ExtensionState:
    """The state a change is about to be saved over, never an empty stand-in.

    ``load_state`` answers an unreadable store with no entries. Saving one
    change on top of that erased every other saved choice (#4717 A02). A busy
    file is left alone and the change refused; a damaged one is set aside as
    ``state.json.bad-<n>`` first, and the new store remembers that it replaced
    one (:attr:`ExtensionState.recovered`).
    """

    state = load_state(root=root)
    if not state.unreadable:
        return state
    path = _state_path(root=root)
    if not state.damaged:
        raise StoreUnreadableError(
            f"{path.name} could not be read right now, so the change was not saved. "
            "Your saved Quillin choices were left as they are."
        )
    if quarantine_damaged(path) is None:
        raise StoreUnreadableError(
            f"{path.name} is damaged and could not be set aside, so the change was not saved.",
            damaged=True,
        )
    return ExtensionState(recovered=True)


def state_problem(*, root: Path | None = None) -> str:
    """What to tell the person when their saved Quillin choices are not in force.

    Empty when the store read normally. Otherwise the sentence says what
    happened, that nothing was turned on, and where to turn things back on.
    """

    state = load_state(root=root)
    if state.unreadable and not state.damaged:
        return (
            "Your saved Quillin choices could not be read just now, so Quillins without "
            "a readable choice are off for this session. Nothing was changed. "
            "Restart QUILL to try again."
        )
    if state.unreadable:
        return (
            "Your saved Quillin choices are damaged and could not be read, so every "
            "Quillin is off until you turn it on again in Quillins Manager. "
            "The damaged file is kept and is set aside when you make your first choice."
        )
    return ""
