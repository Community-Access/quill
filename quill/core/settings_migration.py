"""Versioned, nested serialization and migration for :class:`Settings` (SET-5).

This is the settings half of QUILL's release-to-release persistence contract
(the keymap and feature-flag stores follow the same rule):

    **Defaults live in code; disk stores only the user's deltas from those
    defaults, stamped with a schema version.**

Why a *delta*, not a full snapshot? Because it is what makes upgrades "just
work":

* A **new** setting added in a release is absent from an old file, so the user
  picks up its default automatically.
* A **changed default** reaches every user who never overrode that field --
  their delta has no entry for it, so it resolves to the new default. (A full
  snapshot, by contrast, pins every field to its value at save time, so a
  changed default would never reach an existing user. That was the latent bug
  this rewrite removes; see ``schema_version`` 2 below.)
* A **user customization** is the only thing actually written, so it is
  preserved verbatim across upgrades.

Document shape (``schema_version`` 2)::

    {"schema_version": 2, "groups": {"general": {<overrides>}, "_ungrouped": {...}}}

Only fields whose value differs from ``Settings()`` (the canonical default
instance, the single source of truth) are written, grouped by their registry
group for readability. A pristine ``Settings()`` therefore serializes to
``{"schema_version": 2, "groups": {}}``.

Other design guarantees:

* **Round-trip fidelity** - ``from_versioned(to_versioned(s)) == s`` still
  holds: the dropped fields equal their defaults, and :meth:`Settings.from_dict`
  refills any missing field with that same default.
* **Corrupt-file recovery that preserves other settings** - a bad value in one
  group falls back to that field's default without discarding the rest, because
  the flattened payload is validated field-by-field through
  :meth:`Settings.from_dict`.
* **Backward compatibility** - any older shape is read transparently: a
  ``schema_version`` 1 *full snapshot*, a stamp-less legacy *flat* document, or
  junk. :func:`is_legacy_settings_document` reports whether the on-disk shape
  predates the current schema so the loader can back it up before rewriting it
  to the canonical delta (see ``quill.core.settings.load_settings``).

No ``wx`` imports: this is pure model code. It is imported lazily by
:mod:`quill.core.settings` to avoid an import cycle with the registry.
"""

from __future__ import annotations

import json
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any

from quill.core.settings import Settings
from quill.core.settings_registry import find_spec

#: Bump when the on-disk document shape changes in a way that should trigger the
#: one-time legacy clean-up + backup on load. History:
#:   1 - nested ``{"schema_version", "groups"}`` *full snapshot* of every field.
#:   2 - nested ``groups`` hold only the *delta* from ``Settings()`` defaults,
#:       so changed/added defaults reach existing users automatically.
SETTINGS_SCHEMA_VERSION = 2

#: Bucket for fields that have no registry spec (still serialized when they
#: differ from the default, never lost).
UNGROUPED_KEY = "_ungrouped"

#: Settings keys retired by the QuillRichEdit promotion (0.9.0-beta3): the
#: editor-surface experiment is decided, so every surface knob is gone and the
#: braille fix is on by default (``braille_editor_system_edit_fix`` +
#: ``braille_editor_hide_border`` on the Braille tab). Old overrides — including
#: an experimental-era ``editor_hide_border`` False — are dropped on load so
#: every upgrader lands on the promoted default. The keys are stripped here (not
#: just ignored by ``Settings.from_dict``) so the UI can surface the one-time
#: "your editor settings were simplified" notice and rewrite the cleaned file.
RETIRED_SETTINGS_KEYS = frozenset({
    "editor_control_kind",
    "editor_use_legacy_richedit",
    "experimental_editor_surface",
    "experimental_editor_surfaces_enabled",
    "experimental_richedit_emulate_sysedit",
    "editor_hide_border",
    # The read-only rich text lens (never shipped on; superseded by rich mode).
    "editor_surface",
    # Post-Save-As surface reload sync (superseded by the Document Format
    # switcher's explicit retargeting).
    "save_as_surface_sync",
})

#: Settings keys that moved to another store and are dropped here on load,
#: without the retired-keys notice: the values were carried across first, so
#: nothing was lost. The GitHub check's three moved to the GitHub Workbench's
#: own preferences (``quill/core/github/workbench_prefs.py``, GitHub PRD 4.1),
#: which ``settings._hand_moved_settings_to_workbench`` copies in beforehand.
MOVED_SETTINGS_KEYS = frozenset({
    "github_poll_interval_minutes",
    "github_poll_audible_tick",
    "github_poll_interrupt_speech",
})

#: Retired keys actually seen in the loaded document this launch (consume-once
#: via :func:`pop_retired_settings_keys`). In-process only, like
#: ``migration_backup._recent_migrations``.
_retired_keys_seen: list[str] = []


def pop_retired_settings_keys() -> list[str]:
    """Return and clear the retired keys found in the loaded settings file.

    Non-empty exactly when the user upgraded across the QuillRichEdit promotion
    with old surface overrides on disk; the UI surfaces the one-time migration
    notice and saves the cleaned delta back.
    """
    seen = list(_retired_keys_seen)
    _retired_keys_seen.clear()
    return seen


def _group_for_key(key: str) -> str:
    spec = find_spec(key)
    if spec is not None and spec.group:
        return spec.group
    return UNGROUPED_KEY


def to_versioned(settings: Settings) -> dict[str, Any]:
    """Return the nested, versioned *delta* document for ``settings``.

    Shape::

        {"schema_version": 2, "groups": {"general": {<overrides>}, ...}}

    Only fields whose value differs from ``Settings()`` -- the canonical default
    instance and the single source of truth for "what is the default" -- are
    written, each under its registry group (fields without a spec go to the
    ``_ungrouped`` bucket). Omitting defaults is deliberate: it is what lets a
    later change to a default reach existing users (see the module docstring).
    """
    defaults = asdict(Settings())
    groups: dict[str, dict[str, Any]] = {}
    for key, value in asdict(settings).items():
        if value == defaults.get(key):
            # Equal to the default -> omit, so the field tracks the current
            # default on every load rather than being pinned to this value.
            continue
        groups.setdefault(_group_for_key(key), {})[key] = value
    return {"schema_version": SETTINGS_SCHEMA_VERSION, "groups": groups}


def is_legacy_settings_document(raw: object) -> bool:
    """Return True when ``raw`` predates the current ``SETTINGS_SCHEMA_VERSION``.

    Covers an unstamped legacy flat document and any stamped document whose
    version is below the current one (e.g. the v1 full snapshot). The loader
    uses this to decide whether to back the file up before rewriting it to the
    canonical delta shape, so a one-time migration is always recoverable.
    """
    if not isinstance(raw, dict):
        return False
    version = raw.get("schema_version")
    if not isinstance(version, int):
        return True
    return version < SETTINGS_SCHEMA_VERSION


def _flatten_groups(groups: object) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    if not isinstance(groups, dict):
        return flat
    for bucket in groups.values():
        if isinstance(bucket, dict):
            for key, value in bucket.items():
                flat[str(key)] = value
    return flat


def migrate(raw: object) -> dict[str, Any]:
    """Return a flat settings mapping from any supported on-disk shape.

    Accepts the nested ``{"schema_version", "groups"}`` document, a legacy flat
    mapping, or junk (returns an empty mapping). The result is suitable for
    :meth:`Settings.from_dict`, which validates and defaults field-by-field.
    """
    if not isinstance(raw, dict):
        return {}
    if "groups" in raw:
        flat = _flatten_groups(raw.get("groups"))
    else:
        # Legacy flat document: every key is already a candidate field.
        flat = {str(key): value for key, value in raw.items() if key != "schema_version"}
    for key in MOVED_SETTINGS_KEYS & flat.keys():
        flat.pop(key)
    for key in sorted(RETIRED_SETTINGS_KEYS & flat.keys()):
        flat.pop(key)
        if key not in _retired_keys_seen:
            _retired_keys_seen.append(key)
    return flat


def _accepts(key: str, value: Any) -> bool:
    try:
        Settings.from_dict({key: value})
    except (TypeError, ValueError, OverflowError):
        return False
    return True


def _safe_from_dict(flat: dict[str, Any]) -> Settings:
    # OverflowError is included alongside (TypeError, ValueError): a JSON ``1e999``
    # parses to ``float('inf')`` and an ``int(inf)`` cast inside ``from_dict``
    # raises OverflowError, which -- uncaught -- would crash startup on every
    # launch. Treating it like any other bad value drops the offending field.
    try:
        return Settings.from_dict(flat)
    except (TypeError, ValueError, OverflowError):
        # A corrupt value raised on the whole load; keep every field that
        # validates on its own and drop only the offending ones.
        good: dict[str, Any] = {}
        for key, value in flat.items():
            try:
                Settings.from_dict({key: value})
                good[key] = value
            except (TypeError, ValueError, OverflowError):
                continue
        return Settings.from_dict(good)


def from_versioned(raw: object) -> Settings:
    """Build a validated :class:`Settings` from any supported document shape.

    A corrupt individual value is dropped (falling back to that field's
    default) without discarding the surrounding settings; an unreadable
    document yields an all-defaults :class:`Settings`.
    """
    return _safe_from_dict(migrate(raw))


_TIMEOUT_LABELS = {
    "quill_key_timeout_seconds": "Quill key",
    "console_python_timeout": "Python console",
    "console_typescript_timeout": "TypeScript console",
}
_timeout_changes: dict[str, float] = {}


def load_with_timeout_notice(raw: object) -> Settings:
    """Remember repairs from disk only, never from previews or validation."""
    flat = migrate(raw)
    settings = _safe_from_dict(flat)
    for key in _TIMEOUT_LABELS.keys() & flat.keys():
        value = getattr(settings, key)
        try:
            if float(flat[key]) == value:
                continue
        except (ValueError, TypeError, OverflowError):
            pass
        _timeout_changes[key] = value
    return settings


def pop_timeout_notice(settings: Settings) -> str:
    """Describe only corrections still in effect at startup, once."""
    parts = [
        f"{label} {value:g} seconds"
        for key, label in _TIMEOUT_LABELS.items()
        if (value := _timeout_changes.get(key)) is not None and getattr(settings, key) == value
    ]
    _timeout_changes.clear()
    if not parts:
        return ""
    return "QUILL adjusted invalid timeouts to " + ", ".join(parts) + ". Review them in Settings."


def is_future_settings_document(raw: object) -> bool:
    """Return True when ``raw`` was written by a *newer* schema than this build.

    The shared ``%APPDATA%\\Quill`` store is written by several apps of possibly
    different vintages. A file stamped with a schema above this build's must not
    be rewritten (that would downgrade a newer app's data); the loader reads it
    for in-memory use and leaves it untouched.
    """
    if not isinstance(raw, dict):
        return False
    version = raw.get("schema_version")
    return isinstance(version, int) and version > SETTINGS_SCHEMA_VERSION


def _known_setting_keys() -> set[str]:
    # Fields this build recognizes, plus keys it deliberately retires -- neither
    # is "unknown". Anything else in a same-version file was written by a newer
    # sibling app and must survive this build's rewrite.
    return {f.name for f in fields(Settings)} | RETIRED_SETTINGS_KEYS | MOVED_SETTINGS_KEYS


def for_save(path: Path, settings: Settings) -> dict[str, Any]:
    """The document :func:`quill.core.settings.save_settings` writes to *path*.

    :func:`to_versioned`, with what this build does not recognize in the file
    already there written back unchanged (#2560, downgrade safety): after an
    update is undone, or beside a newer sibling app, the older build saving one
    setting must not delete the newer build's. Unknown override keys keep their
    group and value, unknown top-level keys are kept, and a file stamped with a
    newer schema keeps that stamp, so the newer build still reads it as its own.
    An unreadable or legacy file adds nothing: migration owns those.
    """
    desired = to_versioned(settings)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return desired
    if not isinstance(raw, dict) or not isinstance(raw.get("groups"), dict):
        return desired
    merged = reconcile_unknown_overrides(raw, desired)
    extra = {key: value for key, value in raw.items() if key not in merged}
    if extra or is_future_settings_document(raw):
        merged = {**extra, **merged}
        if is_future_settings_document(raw):
            merged["schema_version"] = raw["schema_version"]
    return merged


def reconcile_unknown_overrides(raw: dict[str, Any], desired: dict[str, Any]) -> dict[str, Any]:
    """Return ``desired`` with override keys this build does not recognize
    carried forward from ``raw`` -- verbatim, in their original group.

    Adding a setting *field* does not bump ``schema_version``, so the common
    multi-vintage case is two same-version apps where one has a field the other
    lacks. Without this, the older app's rewrite (dropping the unknown field)
    silently discards the newer app's setting. Retired and known keys are left
    to the normal delta path; only genuinely unrecognized keys are preserved.
    """
    raw_groups = raw.get("groups")
    if not isinstance(raw_groups, dict):
        # A legacy flat file has no "groups"; migration owns that shape.
        return desired
    known = _known_setting_keys()
    merged_groups = {
        name: dict(bucket)
        for name, bucket in desired.get("groups", {}).items()
        if isinstance(bucket, dict)
    }
    carried = False
    for group_name, bucket in raw_groups.items():
        if not isinstance(bucket, dict):
            continue
        for key, value in bucket.items():
            if str(key) not in known:
                merged_groups.setdefault(str(group_name), {})[str(key)] = value
                carried = True
    if not carried:
        return desired
    return {**desired, "groups": merged_groups}
