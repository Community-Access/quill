"""Regression tests: each converted call site refuses what it used to accept (#3847)."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest


def _zip_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def _zip_file(tmp_path: Path, entries: dict[str, bytes], name: str = "a.zip") -> Path:
    path = tmp_path / name
    path.write_bytes(_zip_bytes(entries))
    return path


def test_ffmpeg_extract_flattens_and_refuses_bomb(tmp_path: Path) -> None:
    from quill.core.speech.ffmpeg_install import FFmpegInstallError, _extract_ffmpeg_from_zip

    good = _zip_file(tmp_path, {"b/bin/ffmpeg.exe": b"x", "b/bin/ffprobe.exe": b"y", "../e": b"z"})
    # "../e" is not a wanted name, so it is skipped rather than refused.
    dest = tmp_path / "out"
    assert _extract_ffmpeg_from_zip(good, dest) == dest / "ffmpeg.exe"
    assert (dest / "ffprobe.exe").read_bytes() == b"y"
    bomb = _zip_file(tmp_path, {"bin/ffmpeg.exe": b"\0" * (60 * 1024 * 1024)}, "bomb.zip")
    with pytest.raises(FFmpegInstallError):
        _extract_ffmpeg_from_zip(bomb, tmp_path / "out2")


def test_piper_extract_refuses_traversal_and_device_names(tmp_path: Path) -> None:
    from quill.core.speech.piper_install import PiperInstallError, _extract_piper_from_zip

    good = _zip_file(tmp_path, {"piper/": b"", "piper/piper.exe": b"p", "piper/d/x.dll": b"d"})
    dest = tmp_path / "ok"
    assert _extract_piper_from_zip(good, dest) == dest / "piper.exe"
    assert (dest / "d" / "x.dll").read_bytes() == b"d"
    for evil in ("piper/../../evil.txt", "piper/NUL.txt", "piper/C:/x"):
        bad = _zip_file(tmp_path, {"piper/piper.exe": b"p", evil: b"e"}, "bad.zip")
        with pytest.raises(PiperInstallError):
            _extract_piper_from_zip(bad, tmp_path / "bad")
    assert not (tmp_path / "evil.txt").exists()


def test_vosk_extract_refuses_traversal(tmp_path: Path) -> None:
    from quill.core.speech.providers.vosk import SpeechError, _safe_extract

    with zipfile.ZipFile(io.BytesIO(_zip_bytes({"m/conf/x": b"1", "../evil": b"2"}))) as zf:
        with pytest.raises(SpeechError):
            _safe_extract(zf, tmp_path / "model")
    assert not (tmp_path / "evil").exists()


def test_updater_extract_refuses_drive_and_bomb(tmp_path: Path) -> None:
    from quill.core.updates import extract_portable_update

    ok = _zip_file(tmp_path, {"Quill/a.txt": b"1"})
    extract_portable_update(ok, tmp_path / "ok")
    assert (tmp_path / "ok" / "Quill" / "a.txt").exists()
    for evil in ("../x.txt", "C:/x.txt", "//h/s/x"):
        bad = _zip_file(tmp_path, {evil: b"1"}, "bad.zip")
        with pytest.raises(ValueError):
            extract_portable_update(bad, tmp_path / "bad")


def test_scribe_daisy_zip_with_traversal_leaves_nothing(tmp_path: Path) -> None:
    from quill.core.scribe.results import daisy_entry

    archive = _zip_file(tmp_path, {"book/x.ncx": b"<ncx/>", "../evil.txt": b"e"}, "book.zip")
    assert daisy_entry(archive) is None
    assert not (tmp_path / "evil.txt").exists()
    assert not (tmp_path / "book").exists()


def test_sound_pack_drive_relative_and_dir_escape(tmp_path: Path) -> None:
    from quill.core.sound_pack import SoundPackError, is_unsafe_path, load_sound_pack

    assert is_unsafe_path("C:evil.wav")
    assert is_unsafe_path("sub/NUL.wav")
    assert not is_unsafe_path("sounds/ok.wav")
    outside = tmp_path / "secret.wav"
    outside.write_bytes(b"RIFF")
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "manifest.json").write_text(
        json.dumps({"name": "n", "version": "1", "events": {"e": "..\\secret.wav"}})
    )
    # An unsafe event path is refused (invalid manifest) or dropped, never read.
    try:
        loaded = load_sound_pack(pack)
        assert "e" not in loaded.events
    except SoundPackError:
        pass


def test_sound_pack_bomb_refused(tmp_path: Path) -> None:
    from quill.core.sound_pack import SoundPackError, load_sound_pack

    manifest = json.dumps({"name": "n", "version": "1", "events": {}}).encode()
    archive = _zip_file(
        tmp_path, {"manifest.json": manifest, "big.wav": b"\0" * (200 * 1024 * 1024)}, "p.qsp"
    )
    with pytest.raises(SoundPackError):
        load_sound_pack(archive)


def test_podcast_backup_safe_relative_refuses_unsafe() -> None:
    from quill.core.podcasts.backup import _safe_relative

    assert _safe_relative("show/ep.mp3") == "show/ep.mp3"
    for bad in ("../x", "C:x", "show/NUL.mp3", "a.mp3:stream", "\\\\h\\s\\a"):
        assert _safe_relative(bad) == ""


def test_radio_backup_plain_name_refuses_device() -> None:
    from quill.core.radio.backup import _is_plain_name

    assert _is_plain_name("rec.mp3")
    assert not _is_plain_name("NUL.mp3")
    assert not _is_plain_name("C:evil.mp3")


def test_mobi_carry_pictures_stays_inside(tmp_path: Path) -> None:
    from quill.io.mobi_open import carry_pictures

    src = tmp_path / "a" / "book.mobi"
    dst = tmp_path / "b" / "book.md"
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    secret = tmp_path / "secret_pictures"
    secret.mkdir()
    (secret / "s.png").write_bytes(b"x")
    text = "![x](..%2Fsecret_pictures/s.png)"
    carry_pictures(text, src, dst)
    assert not (tmp_path / "b" / "secret_pictures").exists()
    own = tmp_path / "a" / "book_pictures"
    own.mkdir()
    (own / "p.png").write_bytes(b"x")
    carry_pictures("![x](book_pictures/p.png)", src, dst)
    assert (tmp_path / "b" / "book_pictures" / "p.png").exists()


def test_snapshot_media_name_cannot_escape(tmp_path: Path) -> None:
    from quill.core.wordpress.workbench_snapshot import _save_files

    media = tmp_path / "media"
    rows = [{"id": 7, "source_url": "https://x/y/..%5C..%5Cevil.png"}]
    rows.append({"id": 8, "source_url": "https://x/NUL"})
    failed = _save_files(rows, media, lambda url: b"data")
    assert not failed
    assert all(p.parent == media for p in media.iterdir())
    assert not (tmp_path / "evil.png").exists()


def test_static_archive_same_slug_does_not_overwrite() -> None:
    from quill.core.wordpress.static_archive import assign_item_paths

    items = [
        {"type": "page", "slug": "about", "id": 1},
        {"type": "page", "slug": "about", "id": 2},
        {"type": "post", "slug": "hi", "id": 3, "date": "2026-01-02T00:00:00"},
        {"type": "post", "slug": "hi", "id": 4, "date": "2026-01-02T00:00:00"},
        {"type": "page", "slug": "nul", "id": 5},
    ]
    paths = assign_item_paths(items)
    assert len(set(p.casefold() for p in paths)) == len(paths)
    assert paths[0] == "pages/about.html"
    assert paths[4] == "pages/item-5.html"


def test_cross_site_local_pictures_refuses_unc_and_escape(tmp_path: Path) -> None:
    from quill.core.wordpress.cross_site import local_pictures

    base = tmp_path / "doc"
    base.mkdir()
    (base / "ok.png").write_bytes(b"x")
    (tmp_path / "outside.png").write_bytes(b"x")
    (base / "notes.txt").write_text("secret")
    text = (
        "![a](ok.png) ![b](../outside.png) ![c](//host/share/p.png) "
        "![d](file://host/share/p.png) ![e](notes.txt)"
    )
    found = local_pictures(text, base)
    assert [p.reference for p in found] == ["ok.png"]


def test_workbench_carry_refuses_picture_outside_folder(tmp_path: Path) -> None:
    from quill.core.wordpress.workbench_carry import document_refs

    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "in.png").write_bytes(b"x")
    (tmp_path / "out.png").write_bytes(b"x")
    refs = document_refs("![a](in.png) ![b](../out.png)", folder / "d.md", [])
    assert list(refs.pictures) == ["in.png"]
    assert any("outside its folder" in line for line in refs.left_out)


def test_publishing_secret_path_is_confined(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import publishing

    monkeypatch.setattr(publishing, "app_data_dir", lambda: tmp_path)
    path = publishing._publishing_secret_path("..\\..\\evil")
    assert path.parent == tmp_path
    assert publishing._publishing_secret_path("pub-abc123def456").name == (
        "publishing-secret-pub-abc123def456.json"
    )


def test_setup_import_refuses_bomb(tmp_path: Path) -> None:
    from quill.core import setup_transfer

    archive = _zip_file(tmp_path, {"junk.bin": b"\0" * (50 * 1024 * 1024)}, "s.zip")
    report = setup_transfer.import_setup_report(archive, tmp_path / "data")
    assert report.tally.failed == 1


def test_batch_speech_same_stem_gets_distinct_outputs(tmp_path: Path) -> None:
    from quill.ui.batch_speech_runner import _distinct_output

    claimed: set[str] = set()
    first = _distinct_output(tmp_path / "a.mp3", tmp_path / "a.md", claimed)
    second = _distinct_output(tmp_path / "a.mp3", tmp_path / "a.txt", claimed)
    third = _distinct_output(tmp_path / "a.mp3", tmp_path / "A.txt", claimed)
    assert first.name == "a.mp3"
    assert second.name == "a (txt).mp3"
    assert third.name not in {first.name, second.name}
