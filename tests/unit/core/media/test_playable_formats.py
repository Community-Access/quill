"""Plain files, folder books and Windows Explorer share one format source."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.media.folder_book import folder_tracks
from quill.core.media.playable_formats import (
    AUDIO,
    OPEN_WILDCARD,
    PLAYABLE_SUFFIXES,
    PLAYLISTS,
    VIDEO,
    scan_folder,
)
from quill.core.media.player_playlist import item_path, track_item
from quill.core.media.playlist_files import read_playlist_text, write_m3u8, write_xspf
from quill.tools.player_explorer import DESTINATION, registry_rows


def test_extensions_match_file_picker_folder_and_per_user_verbs(tmp_path: Path):
    expected = set(
        "mp3 mp2 aac m4a m4b ogg oga opus flac wav wma aiff aif ape wv mka ac3 eac3 "
        "dts amr au caf mpc tta spx mp4 m4v mkv webm avi mov wmv flv mpg mpeg ts 3gp".split()
    )
    assert PLAYABLE_SUFFIXES == {"." + item for item in expected}
    assert len(AUDIO + VIDEO) == len(expected)
    for suffix in (*AUDIO, *VIDEO, *PLAYLISTS, ".mid", ".midi", ".txt"):
        (tmp_path / ("A" + suffix.upper())).touch()
    assert {item.suffix.lower() for item in folder_tracks(tmp_path)} == PLAYABLE_SUFFIXES
    assert ".mid" not in OPEN_WILDCARD
    assert all(f"*{s}" in OPEN_WILDCARD for s in (*PLAYABLE_SUFFIXES, *PLAYLISTS))
    registry = registry_rows()
    assert DESTINATION.read_text(encoding="utf-8") == registry
    installer = DESTINATION.with_name("quill-player.iss").read_text(encoding="utf-8")
    assert installer.count('#include "player-queue.iss"') == 1
    assert "ChangesAssociations=yes" in installer
    assert registry.count('"""{app}\\QuillPlayer.exe"" --queue ""%1"""') == len(expected) + 1
    assert registry.count("uninsdeletekey") == 2 * (len(expected) + 1)
    assert "\\open\\command" not in registry
    assert "Directory\\shell\\QuillPlayer.Queue" in registry
    for suffix in PLAYABLE_SUFFIXES:
        assert f"SystemFileAssociations\\{suffix}\\shell\\QuillPlayer.Queue\\command" in registry


def test_folder_choice_and_skip_report(tmp_path):
    album = tmp_path / "album"
    album.mkdir()
    for file in [
        album / "10.wav",
        album / "2.wav",
        tmp_path / "video.webm",
        album / "skip.mid",
        tmp_path / "notes.txt",
    ]:
        file.touch()
    assert scan_folder(tmp_path).files == [tmp_path / "video.webm"]
    result = scan_folder(tmp_path, recursive=True)
    assert [p.name for p in result.files] == ["2.wav", "10.wav", "video.webm"]
    assert "skip.mid" in result.summary()
    assert "notes.txt" in result.summary()


@pytest.mark.parametrize("writer, suffix", [(write_m3u8, ".m3u8"), (write_xspf, ".xspf")])
def test_saved_playlist_keeps_non_ascii_paths_titles_and_urls(tmp_path, writer, suffix):
    file = tmp_path / "夜 & café.mp3"
    file.touch()
    items = [track_item(file), ("R&B", ("load", "https://example.org/a?x=1&y=two"))]
    assert read_playlist_text(writer(items), tmp_path / ("Album" + suffix)).items == items


def test_pls_titles_follow_numbers_even_for_relative_files(tmp_path):
    (tmp_path / "track.opus").touch()
    text = "[playlist]\nFile8=track.opus\nTitle8=Eight\nTitle2=Two\nFile2=https://example.org/2\nFile9=http://example.org/9"
    result = read_playlist_text(text, tmp_path / "Album.pls")
    assert [item[0] for item in result.items] == ["Two", "Eight"]
    assert item_path(result.items[1]) == str(tmp_path / "track.opus")
    assert result.skipped == 1


def test_cue_reads_relative_tracks_once_and_never_leaves_album(tmp_path):
    folder = tmp_path / "Album"
    folder.mkdir()
    file = folder / "disc 1.flac"
    file.touch()
    (tmp_path / "other.mp3").touch()
    text = (
        'FILE "disc 1.flac" WAVE\nTRACK 01 AUDIO\nTITLE "First"\nINDEX 01 00:00:00\n'
        'TRACK 02 AUDIO\nTITLE "Second"\nINDEX 01 00:30:15\n'
        'FILE "..\\other.mp3" MP3\nTRACK 01 AUDIO\nINDEX 01 00:00:00\n'
        'FILE "../other.mp3" MP3\nTRACK 01 AUDIO\nINDEX 01 00:00:00\n'
    )
    result = read_playlist_text(text, folder / "Album.cue")
    assert result.items == [track_item(file)]
    assert result.chapters[str(file)] == [(0, "First"), (30200, "Second")]
    assert result.skipped == 2


def test_unsafe_or_invalid_addresses_never_become_local_paths(tmp_path):
    text = "https://[bad/file\nhttps://a:b@example.org/x\nfile://example.org/track.mp3\nhttp://example.org/media\n"
    read = read_playlist_text(text, tmp_path / "Album.m3u")
    assert read.skipped == 4 and not read.items


@pytest.mark.parametrize("ext", [".m3u8", ".m3u", ".xspf", ".pls"])
def test_save_and_reload_explicit_and_selected_type(tmp_path, ext):
    from quill.core.media.playlist_files import SAVE_TYPES, playlist_file_text

    path = tmp_path / "An album & a song.opus"
    path.touch()
    items = [track_item(path), ("Stream", ("load", "https://example.org/song.mp3"))]
    target, text = playlist_file_text(items, tmp_path / "Mix", selected=SAVE_TYPES.index(ext))
    assert target.suffix == ext
    assert playlist_file_text(items, target) == (target, text)
    assert read_playlist_text(text, target).items == items
