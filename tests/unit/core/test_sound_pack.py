"""Tests for QSP manifest validation and pack loading.

Covers :mod:`quill.core.sound_pack` and :mod:`quill.core.sound_events`.
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from pathlib import Path

import pytest

from quill.core.sound_events import SoundEvent
from quill.core.sound_pack import SoundPack, SoundPackError, load_sound_pack, validate_manifest

# Minimal WAV header (PCM, mono, 44100 Hz, 16-bit, 0 samples).
_EMPTY_WAV = (
    b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00"
    b"\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00"
    b"data\x00\x00\x00\x00"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _valid_manifest(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "format": "qsp",
        "version": "1",
        "name": "Test Pack",
        "events": {"abbreviation_expanded": "expand.wav"},
    }
    base.update(overrides)
    return base


def _make_zip(manifest: dict[str, object], wavs: dict[str, bytes] | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        for name, data in (wavs or {}).items():
            zf.writestr(name, data)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# SoundEvent enum
# ---------------------------------------------------------------------------


def test_sound_event_values_are_strings() -> None:
    assert SoundEvent.ABBREVIATION_EXPANDED == "abbreviation_expanded"
    assert isinstance(SoundEvent.DOCUMENT_SAVED, str)


def test_sound_event_str_roundtrip() -> None:
    for event in SoundEvent:
        assert SoundEvent(str(event)) is event


# ---------------------------------------------------------------------------
# validate_manifest - valid cases
# ---------------------------------------------------------------------------


def test_valid_minimal_manifest() -> None:
    assert validate_manifest(_valid_manifest()) == []


def test_valid_full_manifest() -> None:
    raw = _valid_manifest(
        author="A",
        description="D",
        license="CC0",
        events={
            "abbreviation_expanded": "expand.wav",
            "document_saved": "save.wav",
        },
    )
    assert validate_manifest(raw) == []


def test_valid_empty_events() -> None:
    assert validate_manifest(_valid_manifest(events={})) == []


# ---------------------------------------------------------------------------
# validate_manifest - required field errors
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["format", "version", "name", "events"])
def test_missing_required_field(field: str) -> None:
    raw = _valid_manifest()
    del raw[field]  # type: ignore[misc]
    errors = validate_manifest(raw)
    assert any(field in e for e in errors)


def test_wrong_format_value() -> None:
    errors = validate_manifest(_valid_manifest(format="other"))
    assert any("format" in e for e in errors)


def test_wrong_version_value() -> None:
    errors = validate_manifest(_valid_manifest(version="2"))
    assert any("version" in e for e in errors)


def test_name_too_long() -> None:
    errors = validate_manifest(_valid_manifest(name="x" * 81))
    assert any("name" in e for e in errors)


def test_unknown_top_level_key() -> None:
    raw = _valid_manifest()
    raw["extra"] = "oops"
    errors = validate_manifest(raw)
    assert any("extra" in e for e in errors)


def test_events_not_object() -> None:
    errors = validate_manifest(_valid_manifest(events=["not", "a", "dict"]))
    assert any("events" in e for e in errors)


def test_event_value_not_string() -> None:
    errors = validate_manifest(_valid_manifest(events={"abbreviation_expanded": 42}))
    assert errors


def test_path_traversal_rejected() -> None:
    errors = validate_manifest(_valid_manifest(events={"abbreviation_expanded": "../escape.wav"}))
    assert any(".." in e for e in errors)


def test_absolute_path_rejected() -> None:
    errors = validate_manifest(_valid_manifest(events={"abbreviation_expanded": "/etc/passwd"}))
    assert errors


def test_non_dict_manifest() -> None:
    errors = validate_manifest(["not", "a", "dict"])
    assert errors


# ---------------------------------------------------------------------------
# load_sound_pack - directory
# ---------------------------------------------------------------------------


def test_load_from_directory(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(
        json.dumps(_valid_manifest(events={"abbreviation_expanded": "expand.wav"}))
    )
    (tmp_path / "expand.wav").write_bytes(_EMPTY_WAV)

    pack = load_sound_pack(tmp_path)

    assert pack.name == "Test Pack"
    assert "abbreviation_expanded" in pack.events
    assert pack.events["abbreviation_expanded"] == _EMPTY_WAV


def test_load_from_directory_missing_wav_is_skipped(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(
        json.dumps(_valid_manifest(events={"abbreviation_expanded": "missing.wav"}))
    )

    pack = load_sound_pack(tmp_path)
    assert "abbreviation_expanded" not in pack.events


def test_load_from_directory_missing_manifest_raises(tmp_path: Path) -> None:
    with pytest.raises(SoundPackError, match="missing"):
        load_sound_pack(tmp_path)


# ---------------------------------------------------------------------------
# load_sound_pack - ZIP
# ---------------------------------------------------------------------------


def test_load_from_zip(tmp_path: Path) -> None:
    manifest = _valid_manifest(
        author="Jeff",
        description="Test",
        license="CC0",
        events={"document_saved": "save.wav"},
    )
    zip_bytes = _make_zip(manifest, {"save.wav": _EMPTY_WAV})
    qsp = tmp_path / "test.qsp"
    qsp.write_bytes(zip_bytes)

    pack = load_sound_pack(qsp)

    assert pack.name == "Test Pack"
    assert pack.author == "Jeff"
    assert pack.license == "CC0"
    assert pack.events["document_saved"] == _EMPTY_WAV


def test_load_from_zip_missing_wav_is_skipped(tmp_path: Path) -> None:
    manifest = _valid_manifest(events={"document_saved": "save.wav"})
    zip_bytes = _make_zip(manifest, wavs={})
    qsp = tmp_path / "test.qsp"
    qsp.write_bytes(zip_bytes)

    pack = load_sound_pack(qsp)
    assert "document_saved" not in pack.events


def test_load_from_zip_multiple_events(tmp_path: Path) -> None:
    manifest = _valid_manifest(
        events={
            "abbreviation_expanded": "expand.wav",
            "document_saved": "save.wav",
            "error": "error.wav",
        }
    )
    wavs = {
        "expand.wav": _EMPTY_WAV,
        "save.wav": _EMPTY_WAV,
        "error.wav": _EMPTY_WAV,
    }
    qsp = tmp_path / "test.qsp"
    qsp.write_bytes(_make_zip(manifest, wavs))

    pack = load_sound_pack(qsp)
    assert len(pack.events) == 3


def test_load_bad_json_raises(tmp_path: Path) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("manifest.json", "not json {{{")
    qsp = tmp_path / "bad.qsp"
    qsp.write_bytes(buf.getvalue())

    with pytest.raises(SoundPackError, match="not valid JSON"):
        load_sound_pack(qsp)


def test_load_invalid_manifest_raises(tmp_path: Path) -> None:
    bad = {"format": "wrong", "version": "1", "name": "X", "events": {}}
    qsp = tmp_path / "bad.qsp"
    qsp.write_bytes(_make_zip(bad))

    with pytest.raises(SoundPackError, match="invalid manifest"):
        load_sound_pack(qsp)


def test_load_not_a_zip_raises(tmp_path: Path) -> None:
    f = tmp_path / "garbage.qsp"
    f.write_bytes(b"this is not a zip")

    with pytest.raises(SoundPackError):
        load_sound_pack(f)


def test_load_nonexistent_path_raises(tmp_path: Path) -> None:
    with pytest.raises(SoundPackError, match="does not exist"):
        load_sound_pack(tmp_path / "nope.qsp")


# ---------------------------------------------------------------------------
# load_sound_pack - damaged or unreadable packs (#3098)
#
# The contract is "raises SoundPackError when a pack cannot be loaded", and
# SoundManager catches only SoundPackError. Anything else escaping the loader
# breaks startup or Settings apply instead of falling back to the silent
# "(error)" pack. Only manifest- and archive-level damage is pack-fatal: one
# damaged clip is skipped, logged and recorded in ``skipped_clips``, and the
# rest of the pack loads.
# ---------------------------------------------------------------------------


def _write_dir_pack(base: Path, manifest: object, wavs: dict[str, bytes] | None = None) -> Path:
    base.mkdir(parents=True, exist_ok=True)
    (base / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    for name, data in (wavs or {}).items():
        (base / name).write_bytes(data)
    return base


def test_normal_dir_and_zip_packs_still_load(tmp_path: Path) -> None:
    manifest = _valid_manifest(events={"document_saved": "save.wav"})
    folder = _write_dir_pack(tmp_path / "dir", manifest, {"save.wav": _EMPTY_WAV})
    qsp = tmp_path / "pack.qsp"
    qsp.write_bytes(_make_zip(manifest, {"save.wav": _EMPTY_WAV}))

    for path in (folder, qsp):
        pack = load_sound_pack(path)
        assert pack.events == {"document_saved": _EMPTY_WAV}


@pytest.mark.parametrize(
    "manifest",
    [
        _valid_manifest(name=5),
        _valid_manifest(events=["expand.wav"]),
        _valid_manifest(events={"abbreviation_expanded": 7}),
        _valid_manifest(author=["A"]),
        "just a string",
        None,
    ],
    ids=["name-int", "events-list", "event-path-int", "author-list", "string", "null"],
)
def test_wrongly_typed_manifest_is_reported(tmp_path: Path, manifest: object) -> None:
    folder = _write_dir_pack(tmp_path / "p", manifest)
    with pytest.raises(SoundPackError, match="invalid manifest"):
        load_sound_pack(folder)


def test_bad_json_in_directory_pack_is_reported(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_bytes(b"{not json")
    with pytest.raises(SoundPackError, match="not valid JSON"):
        load_sound_pack(tmp_path)


def test_manifest_not_utf8_is_reported(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_bytes(b"\xff\xfe\x00\xd8garbage")
    with pytest.raises(SoundPackError):
        load_sound_pack(tmp_path)


def test_deeply_nested_manifest_is_reported(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text("[" * 200_000 + "]" * 200_000)
    with pytest.raises(SoundPackError):
        load_sound_pack(tmp_path)


def test_manifest_with_bad_crc_is_reported(tmp_path: Path) -> None:
    text = json.dumps(_valid_manifest(events={}))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("manifest.json", text)
    data = bytearray(buf.getvalue())
    at = data.find(b'"Test Pack"')
    assert at > 0
    data[at + 1] ^= 0x20  # flip one byte of the stored member: the CRC no longer matches
    qsp = tmp_path / "crc.qsp"
    qsp.write_bytes(bytes(data))

    with pytest.raises(SoundPackError):
        load_sound_pack(qsp)


@pytest.mark.parametrize(
    "exc",
    [
        PermissionError(13, "locked"),
        OSError(22, "cloud file not available"),
        zipfile.BadZipFile("Bad CRC-32"),
        RuntimeError("File is encrypted, password required"),
        NotImplementedError("That compression method is not supported"),
    ],
    ids=["permission", "oserror", "badzip", "encrypted", "unsupported-compression"],
)
def test_unreadable_manifest_in_zip_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exc: BaseException
) -> None:
    from quill.core import sound_pack as mod

    qsp = tmp_path / "p.qsp"
    qsp.write_bytes(_make_zip(_valid_manifest(events={})))

    def boom(self: object, name: str) -> bytes:
        raise exc

    monkeypatch.setattr(mod._ZipReader, "read", boom)
    with pytest.raises(SoundPackError) as info:
        load_sound_pack(qsp)
    assert info.value.__cause__ is exc


def test_unreadable_manifest_in_directory_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import sound_pack as mod

    folder = _write_dir_pack(tmp_path / "p", _valid_manifest(events={}))

    def boom(self: object, name: str) -> bytes:
        raise PermissionError(13, "locked", name)

    monkeypatch.setattr(mod._DirReader, "read", boom)
    with pytest.raises(SoundPackError, match="manifest.json"):
        load_sound_pack(folder)


def test_locked_archive_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import sound_pack as mod

    qsp = tmp_path / "p.qsp"
    qsp.write_bytes(_make_zip(_valid_manifest(events={})))

    def locked(*_a: object, **_k: object) -> zipfile.ZipFile:
        raise PermissionError(13, "The process cannot access the file", str(qsp))

    monkeypatch.setattr(mod.zipfile, "ZipFile", locked)
    with pytest.raises(SoundPackError):
        load_sound_pack(qsp)


def test_unreadable_clip_is_skipped_and_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A clip that exists but cannot be read is skipped and reported, not fatal.

    The rest of the pack still loads; the bad clip is logged and named in
    ``skipped_clips`` so it does not vanish silently.
    """
    from quill.core import sound_pack as mod

    manifest = _valid_manifest(events={"document_saved": "save.wav", "document_opened": "open.wav"})
    folder = _write_dir_pack(
        tmp_path / "p", manifest, {"save.wav": _EMPTY_WAV, "open.wav": _EMPTY_WAV + b"o"}
    )
    real_read = mod._DirReader.read

    def read(self: object, name: str) -> bytes:
        if name == "save.wav":
            raise PermissionError(13, "locked", name)
        return real_read(self, name)  # type: ignore[arg-type]

    monkeypatch.setattr(mod._DirReader, "read", read)
    with caplog.at_level(logging.WARNING, logger="quill.core.sound_pack"):
        pack = load_sound_pack(folder)

    assert pack.events == {"document_opened": _EMPTY_WAV + b"o"}
    assert len(pack.skipped_clips) == 1
    assert "document_saved" in pack.skipped_clips[0]
    assert "save.wav" in pack.skipped_clips[0]
    assert any("document_saved" in r.getMessage() for r in caplog.records)


def test_damaged_clip_in_zip_is_skipped_and_reported(tmp_path: Path) -> None:
    manifest = _valid_manifest(events={"document_saved": "save.wav", "document_opened": "open.wav"})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("save.wav", _EMPTY_WAV)
        zf.writestr("open.wav", b"OPEN" + _EMPTY_WAV)
    data = bytearray(buf.getvalue())
    at = data.find(b"WAVEfmt")  # first occurrence: save.wav's stored bytes
    assert at > 0
    data[at] ^= 0x20  # the CRC of save.wav no longer matches
    qsp = tmp_path / "clip.qsp"
    qsp.write_bytes(bytes(data))

    pack = load_sound_pack(qsp)

    assert pack.events == {"document_opened": b"OPEN" + _EMPTY_WAV}
    assert len(pack.skipped_clips) == 1
    assert "document_saved" in pack.skipped_clips[0]


def test_missing_clip_is_dropped_without_a_skipped_entry(tmp_path: Path) -> None:
    manifest = _valid_manifest(events={"document_saved": "save.wav"})
    folder = _write_dir_pack(tmp_path / "p", manifest)
    pack = load_sound_pack(folder)
    assert pack.events == {}
    assert pack.skipped_clips == []


def test_repeat_failures_of_one_member_log_one_short_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The first failure of a pack member is logged in full, repeats in one line.

    A pack is reloaded every time sound settings change, and many events can
    name one member, so the same damage is hit again and again. Before this the
    full warning (with traceback) was logged on every hit and the log grew with
    each repeat.
    """
    from quill.core import sound_pack as mod

    # raising=False: start from a clean slate without failing on a module that has none.
    monkeypatch.setattr(mod, "_reported_members", set(), raising=False)
    manifest = _valid_manifest(events={"document_saved": "save.wav", "document_opened": "save.wav"})
    folder = _write_dir_pack(tmp_path / "p", manifest, {"save.wav": _EMPTY_WAV})

    real_read = mod._DirReader.read

    def read(self: object, name: str) -> bytes:
        if name == "save.wav":
            raise PermissionError(13, "locked", name)
        return real_read(self, name)  # type: ignore[arg-type]

    monkeypatch.setattr(mod._DirReader, "read", read)
    with caplog.at_level(logging.WARNING, logger="quill.core.sound_pack"):
        first = load_sound_pack(folder)
        second = load_sound_pack(folder)

    # Reporting in skipped_clips is unchanged: every event, every load.
    assert len(first.skipped_clips) == 2
    assert len(second.skipped_clips) == 2
    records = [r for r in caplog.records if r.name == "quill.core.sound_pack"]
    full = [r for r in records if r.exc_info]
    short = [r for r in records if "(repeat)" in r.getMessage()]
    assert len(full) == 1
    assert "skipped unreadable WAV" in full[0].getMessage()
    assert len(short) == 3
    assert all(r.exc_info is None for r in short)
    assert short[0].getMessage() == "sound pack p: save.wav still unreadable (repeat)"


def test_reported_member_memory_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    """The set of already-reported members cannot grow without limit."""
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_reported_members", set())
    for i in range(mod._MAX_REPORTED_MEMBERS * 3):
        assert mod._first_report(Path("pack.qsp"), f"clip{i}.wav")
    assert len(mod._reported_members) <= mod._MAX_REPORTED_MEMBERS
    assert not mod._first_report(Path("pack.qsp"), f"clip{mod._MAX_REPORTED_MEMBERS * 3 - 1}.wav")


# ---------------------------------------------------------------------------
# SoundPack dataclass
# ---------------------------------------------------------------------------


def test_sound_pack_defaults() -> None:
    pack = SoundPack(name="X", author="", description="", license="")
    assert pack.events == {}


# ---------------------------------------------------------------------------
# Bundled pack discovery + setting resolution (sound-pack dropdown)
# ---------------------------------------------------------------------------


def test_available_sound_packs_lists_bundled_default_first() -> None:
    from quill.core.sound_pack import DEFAULT_SOUND_PACK_ID, available_sound_packs

    packs = available_sound_packs()
    ids = [p.id for p in packs]
    # The default QUILL pack ships and is listed first; no indent overlays.
    assert DEFAULT_SOUND_PACK_ID in ids
    assert ids[0] == DEFAULT_SOUND_PACK_ID
    assert not any(i.startswith("indent_") for i in ids)
    # Each pack exposes a display name and a real directory.
    for pack in packs:
        assert pack.name
        assert pack.path.is_dir()


def test_default_pack_setting_value_is_empty_others_prefixed() -> None:
    from quill.core.sound_pack import DEFAULT_SOUND_PACK_ID, available_sound_packs

    for pack in available_sound_packs():
        if pack.id == DEFAULT_SOUND_PACK_ID:
            assert pack.setting_value == ""
        else:
            assert pack.setting_value == f"bundled:{pack.id}"


def test_resolve_empty_returns_default_bundled_pack() -> None:
    from quill.core.sound_pack import (
        DEFAULT_SOUND_PACK_ID,
        bundled_sound_packs_dir,
        resolve_sound_pack_path,
    )

    resolved = resolve_sound_pack_path("")
    assert resolved == bundled_sound_packs_dir() / DEFAULT_SOUND_PACK_ID
    assert resolved.is_dir()


def test_resolve_bundled_reference_and_custom_path(tmp_path: Path) -> None:
    from quill.core.sound_pack import resolve_sound_pack_path

    # bundled:<id> resolves against the install (location-independent).
    assert resolve_sound_pack_path("bundled:ink").name == "ink"
    # A bundled id that does not exist resolves to None.
    assert resolve_sound_pack_path("bundled:does-not-exist") is None
    # A direct path is used when it exists, else None.
    real = tmp_path / "mypack.qsp"
    real.write_text("x", encoding="utf-8")
    assert resolve_sound_pack_path(str(real)) == real
    assert resolve_sound_pack_path(str(tmp_path / "missing.qsp")) is None


# -- audio identity families ---------------------------------------------------


def test_progress_sound_event_maps_five_percent_steps() -> None:
    from quill.core.sound_events import progress_sound_event

    assert progress_sound_event(0) == ""
    assert progress_sound_event(4) == ""
    assert progress_sound_event(5) == "progress_5"
    assert progress_sound_event(47) == "progress_45"
    assert progress_sound_event(100) == "progress_100"
    assert progress_sound_event(250) == "progress_100"
    assert progress_sound_event(-3) == ""


def test_ink_pack_maps_every_identity_event_to_a_real_file() -> None:
    import json
    from pathlib import Path

    from quill.core.sound_events import SoundEvent

    pack_dir = Path("quill/assets/sound_packs/ink")
    events = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))["events"]
    identity = (
        [f"copy_slot_{n}" for n in range(1, 13)]
        + [f"bookmark_slot_{n}" for n in range(10)]
        + [f"progress_{pct}" for pct in range(5, 101, 5)]
        + [
            "progress_tick",
            "selection_started",
            "selection_completed",
            "document_top",
            "document_bottom",
            "keepalive",
        ]
    )
    known = {str(event) for event in SoundEvent}
    for event_id in identity:
        assert event_id in known, f"{event_id} missing from SoundEvent"
        assert event_id in events, f"{event_id} missing from the Ink manifest"
        assert (pack_dir / events[event_id]).exists(), f"{events[event_id]} not generated"


# ---------------------------------------------------------------------------
# load_sound_pack - bounds (#2662, remaining limits)
#
# The drive-relative path guard and check_zip_safety (#3900) are tested above
# and in test_safe_paths_call_sites.py. These cover what was still unbounded:
# manifest and clip bytes, the number of events, and many events re-reading
# one member. Limits are lowered with monkeypatch so the fixtures stay small.
# ---------------------------------------------------------------------------


def _zip_path(tmp_path: Path, manifest: dict[str, object], wavs: dict[str, bytes]) -> Path:
    qsp = tmp_path / "pack.qsp"
    qsp.write_bytes(_make_zip(manifest, wavs))
    return qsp


@pytest.mark.parametrize("kind", ["dir", "zip"])
def test_oversized_manifest_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_MAX_MANIFEST_BYTES", 32)
    manifest = _valid_manifest(events={})
    path = (
        _write_dir_pack(tmp_path / "p", manifest)
        if kind == "dir"
        else _zip_path(tmp_path, manifest, {})
    )
    with pytest.raises(SoundPackError, match="manifest.json"):
        load_sound_pack(path)


@pytest.mark.parametrize("kind", ["dir", "zip"])
def test_oversized_clip_is_skipped_and_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    """An oversized clip is one bad clip, not a bad pack: skip it, keep the rest."""
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_MAX_CLIP_BYTES", len(_EMPTY_WAV) - 1)
    manifest = _valid_manifest(events={"document_saved": "save.wav", "document_opened": "o.wav"})
    wavs = {"save.wav": _EMPTY_WAV, "o.wav": b"RIFF"}
    path = (
        _write_dir_pack(tmp_path / "p", manifest, wavs)
        if kind == "dir"
        else _zip_path(tmp_path, manifest, wavs)
    )
    pack = load_sound_pack(path)
    assert pack.events == {"document_opened": b"RIFF"}
    assert len(pack.skipped_clips) == 1
    assert "document_saved" in pack.skipped_clips[0]
    assert "too large" in pack.skipped_clips[0]


def test_clip_at_the_limit_still_loads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_MAX_CLIP_BYTES", len(_EMPTY_WAV))
    monkeypatch.setattr(mod, "_MAX_MANIFEST_BYTES", 4096)
    manifest = _valid_manifest(events={"document_saved": "save.wav"})
    folder = _write_dir_pack(tmp_path / "p", manifest, {"save.wav": _EMPTY_WAV})
    assert load_sound_pack(folder).events == {"document_saved": _EMPTY_WAV}


def test_directory_clip_read_is_bounded_even_if_size_lies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file that grows after it is measured is still read only up to the cap."""
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_MAX_CLIP_BYTES", 16)
    manifest = _valid_manifest(events={"document_saved": "save.wav"})
    folder = _write_dir_pack(tmp_path / "p", manifest, {"save.wav": b"x" * 4096})
    real_size = mod._DirReader.size

    def lying_size(self: object, name: str) -> int:
        return 1 if name == "save.wav" else real_size(self, name)  # type: ignore[arg-type]

    monkeypatch.setattr(mod._DirReader, "size", lying_size)
    pack = load_sound_pack(folder)
    assert pack.events == {}
    assert len(pack.skipped_clips) == 1
    assert "document_saved" in pack.skipped_clips[0]


def test_too_many_events_are_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import sound_pack as mod

    monkeypatch.setattr(mod, "_MAX_EVENTS", 3)
    events = {f"e{i}": "save.wav" for i in range(4)}
    assert any("events" in e for e in validate_manifest(_valid_manifest(events=events)))
    folder = _write_dir_pack(
        tmp_path / "p", _valid_manifest(events=events), {"save.wav": _EMPTY_WAV}
    )
    with pytest.raises(SoundPackError, match="invalid manifest"):
        load_sound_pack(folder)


@pytest.mark.parametrize("kind", ["dir", "zip"])
def test_many_events_on_one_member_read_it_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    from quill.core import sound_pack as mod

    events = {f"e{i}": "save.wav" for i in range(20)}
    manifest = _valid_manifest(events=events)
    wavs = {"save.wav": _EMPTY_WAV}
    path = (
        _write_dir_pack(tmp_path / "p", manifest, wavs)
        if kind == "dir"
        else _zip_path(tmp_path, manifest, wavs)
    )
    reader_cls = mod._DirReader if kind == "dir" else mod._ZipReader
    real_read = reader_cls.read
    reads: list[str] = []

    def counting_read(self: object, name: str) -> bytes:
        reads.append(name)
        return real_read(self, name)  # type: ignore[arg-type]

    monkeypatch.setattr(reader_cls, "read", counting_read)
    pack = load_sound_pack(path)
    assert len(pack.events) == 20
    assert reads.count("save.wav") == 1


@pytest.mark.parametrize("kind", ["dir", "zip"])
def test_many_events_on_one_bad_member_read_it_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    """A damaged member named by many events is read once and skipped for each."""
    from quill.core import sound_pack as mod

    events = {f"e{i}": "save.wav" for i in range(20)}
    manifest = _valid_manifest(events=events)
    wavs = {"save.wav": _EMPTY_WAV}
    path = (
        _write_dir_pack(tmp_path / "p", manifest, wavs)
        if kind == "dir"
        else _zip_path(tmp_path, manifest, wavs)
    )
    reader_cls = mod._DirReader if kind == "dir" else mod._ZipReader
    real_read = reader_cls.read
    reads: list[str] = []

    def failing_read(self: object, name: str) -> bytes:
        if name == "save.wav":
            reads.append(name)
            raise OSError(5, "damaged", name)
        return real_read(self, name)  # type: ignore[arg-type]

    monkeypatch.setattr(reader_cls, "read", failing_read)
    pack = load_sound_pack(path)
    assert pack.events == {}
    assert len(pack.skipped_clips) == 20
    assert reads == ["save.wav"]


def test_total_bytes_read_is_bounded_for_directory_packs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Directory packs never pass through check_zip_safety, so the loader caps them."""
    from quill.core import sound_pack as mod

    manifest = _valid_manifest(events={"a": "a.wav", "b": "b.wav", "c": "c.wav"})
    folder = _write_dir_pack(
        tmp_path / "p", manifest, {"a.wav": _EMPTY_WAV, "b.wav": _EMPTY_WAV, "c.wav": _EMPTY_WAV}
    )
    manifest_size = (folder / "manifest.json").stat().st_size
    monkeypatch.setattr(mod, "_MAX_PACK_UNCOMPRESSED", manifest_size + 2 * len(_EMPTY_WAV))
    # Going over the whole pack's budget is a hostile or broken pack, not one
    # bad clip: it stays pack-fatal, unlike an oversized clip.
    with pytest.raises(SoundPackError, match="total byte budget"):
        load_sound_pack(folder)
