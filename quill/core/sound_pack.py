"""QSP (QUILL Sound Pack) loader.

A sound pack is either a ``.qsp`` ZIP archive or a plain directory sharing the
same layout:

    manifest.json           -- required; see quill/core/schemas/sound_pack.json
    expand.wav              -- any WAV files referenced by the manifest
    ...

Public API
----------
* :class:`SoundPack`       -- loaded pack: metadata + pre-buffered WAV bytes
* :class:`SoundPackError`  -- raised when a pack cannot be loaded
* :func:`validate_manifest` -- return a list of problems (empty == valid)
* :func:`load_sound_pack`  -- load and pre-buffer a pack from a path

The JSON schema at ``quill/core/schemas/sound_pack.json`` is the normative
contract for external tools. This module is the authority the loader enforces.
"""

from __future__ import annotations

import json
import logging
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from quill.core.error_codes import CodedError

logger = logging.getLogger(__name__)

_FORMAT = "qsp"
_VERSION = "1"
_MANIFEST_NAME = "manifest.json"
_TOP_LEVEL_KEYS = frozenset({
    "format",
    "version",
    "name",
    "author",
    "description",
    "license",
    "events",
})


# ---------------------------------------------------------------------------
# Public data model
# ---------------------------------------------------------------------------


@dataclass
class SoundPack:
    """A fully loaded sound pack ready for playback.

    ``events`` maps sound-event IDs (e.g. ``"abbreviation_expanded"``) to the
    raw bytes of the corresponding WAV file.  Only events whose WAV files were
    successfully read are present; missing files are logged and dropped.

    ``skipped_clips`` names each clip that was present but could not be read
    (damaged, locked, encrypted, ...), one human-readable line per clip. Such a
    clip is skipped and the rest of the pack still loads (#3098); callers that
    report on a pack (``artifact_validate``) surface these as warnings.
    """

    name: str
    author: str
    description: str
    license: str
    events: dict[str, bytes] = field(default_factory=dict)
    skipped_clips: list[str] = field(default_factory=list)


class SoundPackError(CodedError):
    """Raised when a QSP pack cannot be loaded or its manifest is invalid."""

    code = "QUILL-AUDIO-SOUND-PACK"


# ---------------------------------------------------------------------------
# Internal reader protocol: unifies ZIP and directory access
# ---------------------------------------------------------------------------


class _PackReader(Protocol):
    def read(self, name: str) -> bytes: ...
    def exists(self, name: str) -> bool: ...


#: A sound pack is short WAV earcons; 128 MiB uncompressed is far above any real one.
_MAX_PACK_UNCOMPRESSED = 128 * 1024 * 1024


class _ZipReader:
    def __init__(self, zf: zipfile.ZipFile) -> None:
        self._zf = zf
        self._names: frozenset[str] = frozenset(zf.namelist())

    def read(self, name: str) -> bytes:
        return self._zf.read(name)

    def exists(self, name: str) -> bool:
        return name in self._names


class _DirReader:
    def __init__(self, base: Path) -> None:
        self._base = base

    def read(self, name: str) -> bytes:
        from quill.core.safe_paths import safe_join

        return safe_join(self._base, name).read_bytes()

    def exists(self, name: str) -> bool:
        from quill.core.safe_paths import resolve_within

        target = resolve_within(self._base, name)
        return target is not None and target.is_file()


# ---------------------------------------------------------------------------
# Manifest validation (hand-rolled; no jsonschema dependency)
# ---------------------------------------------------------------------------


def _require_str(value: object, label: str, errors: list[str]) -> str | None:
    if not isinstance(value, str):
        errors.append(f"{label} must be a string")
        return None
    return value


def validate_manifest(raw: object) -> list[str]:
    """Validate a parsed manifest object and return human-readable problems.

    Returns an empty list when ``raw`` is a valid QSP manifest.
    Never raises for a malformed manifest.
    """
    errors: list[str] = []
    if not isinstance(raw, dict):
        return ["manifest must be a JSON object"]

    for key in raw:
        if key not in _TOP_LEVEL_KEYS:
            errors.append(f"manifest has unknown property '{key}'")

    fmt = raw.get("format")
    if fmt != _FORMAT:
        errors.append(f"format must be '{_FORMAT}' (got {fmt!r})")

    ver = raw.get("version")
    if ver != _VERSION:
        errors.append(f"version must be '{_VERSION}' (got {ver!r})")

    name = _require_str(raw.get("name"), "name", errors)
    if name is not None and not (1 <= len(name) <= 80):
        errors.append("name must be 1-80 characters")

    for opt_key, max_len in (("author", 120), ("description", 400), ("license", 64)):
        if opt_key in raw:
            candidate = _require_str(raw.get(opt_key), opt_key, errors)
            if candidate is not None and len(candidate) > max_len:
                errors.append(f"{opt_key} must be at most {max_len} characters")

    events = raw.get("events")
    if not isinstance(events, dict):
        errors.append("events must be an object")
    else:
        for event_id, wav_path in events.items():
            if not isinstance(event_id, str) or not event_id:
                errors.append(f"events key {event_id!r} must be a non-empty string")
                continue
            if not isinstance(wav_path, str) or not wav_path:
                errors.append(f"events[{event_id!r}] must be a non-empty string path")
                continue
            if _path_is_unsafe(wav_path):
                errors.append(f"events[{event_id!r}] path {wav_path!r} must not use '..' segments")

    return errors


def is_unsafe_path(wav_path: str) -> bool:
    """Return True when wav_path contains traversal sequences or is absolute.

    Public path-traversal guard for callers outside the QSP loader (for example
    Quillin's hand-built path arguments in ``sound_manager.register_quillin_sounds``).
    A leading ``..`` segment, a leading ``/`` or ``\\``, or a platform-absolute
    path all count as unsafe.
    """
    parts = Path(wav_path).parts
    # Path.is_absolute() on Windows requires a drive letter, so a POSIX-style
    # leading slash (e.g. "/etc/passwd") would be missed.  Check both.
    if ".." in parts:
        return True
    if Path(wav_path).is_absolute():
        return True
    if wav_path.startswith("/") or wav_path.startswith("\\"):
        return True
    # Drive-relative ("C:x"), UNC, stream and device-name parts (#2662).
    from quill.core.safe_paths import is_unsafe_relative

    return is_unsafe_relative(wav_path)


# Internal alias kept so the loader's own validator (which lives in this module)
# does not need to import the public name via itself.
_path_is_unsafe = is_unsafe_path


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


#: The earcon pack QUILL uses by default when sounds are enabled and the user
#: has not chosen another. This is QUILL's own bundled pack.
DEFAULT_SOUND_PACK_ID = "ink"

#: Prefix marking a stored choice as a bundled pack referenced by id (rather
#: than an absolute path), so the choice survives a move/reinstall.
BUNDLED_PREFIX = "bundled:"


@dataclass(frozen=True)
class BundledSoundPack:
    """An earcon pack that ships inside QUILL."""

    id: str  # directory name, e.g. "ink"
    name: str  # display name from the manifest, e.g. "Ink"
    path: Path

    @property
    def setting_value(self) -> str:
        """The value stored in ``settings.sound_pack_path`` for this pack.

        The default pack stores ``""`` (so existing installs keep working);
        every other bundled pack stores ``bundled:<id>``.
        """
        return "" if self.id == DEFAULT_SOUND_PACK_ID else f"{BUNDLED_PREFIX}{self.id}"


def bundled_sound_packs_dir() -> Path:
    """Directory holding the sound packs shipped inside the ``quill`` package."""
    import quill

    return Path(quill.__file__).resolve().parent / "assets" / "sound_packs"


def available_sound_packs() -> list[BundledSoundPack]:
    """Return the earcon packs that ship with QUILL, the default pack first.

    Indent-tone overlay packs (``indent_*``) are excluded: those are selected
    separately via the indentation-tones setting, not as the primary earcon pack.
    """
    base = bundled_sound_packs_dir()
    packs: list[BundledSoundPack] = []
    if not base.is_dir():
        return packs
    for child in sorted(base.iterdir()):
        if not child.is_dir() or child.name.startswith("indent_"):
            continue
        if not (child / _MANIFEST_NAME).is_file():
            continue
        name = child.name
        try:
            raw = json.loads((child / _MANIFEST_NAME).read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("name"), str) and raw["name"].strip():
                name = raw["name"].strip()
        except (OSError, ValueError):
            pass
        packs.append(BundledSoundPack(id=child.name, name=name, path=child))
    packs.sort(key=lambda p: (p.id != DEFAULT_SOUND_PACK_ID, p.name.lower()))
    return packs


def resolve_sound_pack_path(spec: str) -> Path | None:
    """Resolve a stored ``sound_pack_path`` value to an actual pack path, or None.

    Handles all three storage forms so the loader never has to:

    * ``""`` -> QUILL's default bundled pack (:data:`DEFAULT_SOUND_PACK_ID`).
    * ``bundled:<id>`` -> that bundled pack, resolved against the install at load
      time so the choice is not tied to an absolute path that a move/reinstall
      would break.
    * anything else -> a direct filesystem path to a ``.qsp`` file or directory.
    """
    spec = (spec or "").strip()
    if not spec:
        default = bundled_sound_packs_dir() / DEFAULT_SOUND_PACK_ID
        return default if default.exists() else None
    if spec.startswith(BUNDLED_PREFIX):
        bundled = bundled_sound_packs_dir() / spec[len(BUNDLED_PREFIX) :]
        return bundled if bundled.exists() else None
    path = Path(spec)
    return path if path.exists() else None


def load_sound_pack(path: Path) -> SoundPack:
    """Load and pre-buffer a QSP sound pack.

    ``path`` may be a ``.qsp`` ZIP file or a directory with the same layout.
    Raises :class:`SoundPackError` when the pack as a whole cannot be loaded:
    the manifest is missing, invalid or unreadable, or the archive itself is
    damaged or unreadable (a locked or cloud-only file, a bad central directory).
    Nothing else escapes, because callers such as ``SoundManager`` fall back to
    a silent pack on exactly that error (#3098).

    One bad clip does not fail the pack. A clip that is present but cannot be
    read (bad CRC, locked, encrypted or unsupported member) is logged, recorded
    in :attr:`SoundPack.skipped_clips`, and skipped; the rest of the pack loads.
    WAV files referenced in the manifest but absent from the pack are logged
    and dropped the same way, without a ``skipped_clips`` entry.
    """
    try:
        return _load_sound_pack(path)
    except SoundPackError:
        raise
    except _DAMAGED_PACK_ERRORS as exc:
        raise SoundPackError(f"{path}: damaged or unreadable sound pack: {exc}") from exc


#: What a damaged, locked or hostile pack raises out of pathlib, zipfile, zlib
#: and json: OSError (locked, cloud-only, gone), BadZipFile (bad CRC, truncated),
#: RuntimeError (encrypted member; RecursionError from deeply nested JSON),
#: NotImplementedError (unsupported compression), zlib.error and EOFError
#: (corrupt or truncated deflate data), ValueError (bad JSON or text).
_DAMAGED_PACK_ERRORS: tuple[type[BaseException], ...] = (
    OSError,
    zipfile.BadZipFile,
    RuntimeError,
    NotImplementedError,
    zlib.error,
    EOFError,
    ValueError,
)


def _load_sound_pack(path: Path) -> SoundPack:
    if path.is_dir():
        return _load_from_reader(path, _DirReader(path))
    if path.is_file():
        if not zipfile.is_zipfile(path):
            raise SoundPackError(f"{path}: not a ZIP archive and not a directory")
        with zipfile.ZipFile(path, "r") as zf:
            from quill.core.safe_archive import DecompressionBombError, check_zip_safety

            try:
                check_zip_safety(zf, max_total=_MAX_PACK_UNCOMPRESSED)
            except DecompressionBombError as exc:
                raise SoundPackError(f"{path}: refused: {exc}") from exc
            return _load_from_reader(path, _ZipReader(zf))
    raise SoundPackError(f"{path}: does not exist")


def _load_from_reader(path: Path, reader: _PackReader) -> SoundPack:
    if not reader.exists(_MANIFEST_NAME):
        raise SoundPackError(f"{path}: missing {_MANIFEST_NAME}")

    try:
        manifest_bytes = reader.read(_MANIFEST_NAME)
    except _DAMAGED_PACK_ERRORS as exc:
        raise SoundPackError(f"{path}: {_MANIFEST_NAME} cannot be read: {exc}") from exc
    try:
        raw_json = json.loads(manifest_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SoundPackError(f"{path}: {_MANIFEST_NAME} is not valid JSON: {exc}") from exc
    except RecursionError as exc:
        raise SoundPackError(f"{path}: {_MANIFEST_NAME} is nested too deeply") from exc

    errors = validate_manifest(raw_json)
    if errors:
        problems = "; ".join(errors)
        raise SoundPackError(f"{path}: invalid manifest: {problems}")

    assert isinstance(raw_json, dict)

    pack = SoundPack(
        name=str(raw_json["name"]),
        author=str(raw_json.get("author", "")),
        description=str(raw_json.get("description", "")),
        license=str(raw_json.get("license", "")),
    )

    events: dict[str, object] = raw_json.get("events", {})
    assert isinstance(events, dict)

    for event_id, wav_path_raw in events.items():
        wav_path = str(wav_path_raw)
        if not reader.exists(wav_path):
            logger.warning("sound pack %s: missing WAV for '%s': %s", path.name, event_id, wav_path)
            continue
        # Present but unreadable is damage to one clip, not to the pack: skip
        # it, log it and record it so it is reported rather than vanishing,
        # and keep the rest of the pack (#3098). Manifest and archive damage
        # stay fatal above.
        try:
            pack.events[event_id] = reader.read(wav_path)
        except Exception as exc:
            logger.warning(
                "sound pack %s: skipped unreadable WAV for '%s': %s",
                path.name,
                event_id,
                wav_path,
                exc_info=True,
            )
            pack.skipped_clips.append(f"WAV for '{event_id}' ({wav_path}) cannot be read: {exc}")

    logger.debug("sound pack '%s' loaded: %d event(s)", pack.name, len(pack.events))
    return pack
