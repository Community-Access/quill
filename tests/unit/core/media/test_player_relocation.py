"""Explicit relocation never guesses, probes shares, or changes media files."""

from pathlib import Path

from quill.core.media import local_paths
from quill.core.media import player_relocation as relocation
from quill.core.media.player_playlist import item_path, track_item
from quill.core.media.playlist_files import read_playlist_text, write_m3u8
from quill.core.media.positions import media_identity


def test_exact_folder_plan_preserves_duplicate_occurrences_and_order(tmp_path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    (new / "album").mkdir(parents=True)
    destination = new / "album" / "Música one.mp3"
    destination.write_bytes(b"synthetic audio only")
    originals = [
        track_item(old / "album" / "Música one.mp3"),
        track_item(old / "other" / "Música one.mp3"),
        track_item(old / "album" / "Música one.mp3"),
    ]
    matches = relocation.folder_plan(originals, [2, 1, 0], str(old), new)
    assert [m.matched for m in matches] == [True, False, True]
    result = relocation.apply_plan(originals, originals, matches)
    assert result is not None
    assert [item_path(i) for i in result] == [
        str(destination),
        item_path(originals[1]),
        str(destination),
    ]
    assert destination.read_bytes() == b"synthetic audio only"


def test_windows_relative_mapping_and_unavailable_share(tmp_path, monkeypatch):
    target = tmp_path / "Album"
    target.mkdir()
    (target / "Track one.mp3").write_bytes(b"test")
    old = r"C:\Old Music\Album\Track one.mp3"
    rows = [track_item(old)]
    matches = relocation.folder_plan(rows, [0], r"C:\Old Music", tmp_path)
    assert matches[0].new == str(target / "Track one.mp3")
    from unittest.mock import patch

    with patch.object(Path, "stat", side_effect=AssertionError("share probed")):
        assert relocation.availability(r"\\Server\Share\Track.mp3") == relocation.UNAVAILABLE


def test_revalidation_rejects_changed_media_and_playing_track(tmp_path):
    destination = tmp_path / "new.mp3"
    destination.write_bytes(b"before")
    items = [track_item(tmp_path / "old.mp3")]
    plan = [relocation.single_plan(items, 0, destination)]
    assert relocation.apply_plan(items, items, plan, playing_row=0) is None
    assert relocation.apply_plan(items, [track_item(tmp_path / "old.mp3")], plan) is None
    destination.write_bytes(b"a different length")
    assert relocation.apply_plan(items, items, plan) is None


def test_remembered_media_identity_verified_and_atomic(tmp_path):
    old = tmp_path / "old.mp3"
    old.write_bytes(b"synthetic identity")
    identifier = media_identity(old)
    local_paths.remember(tmp_path, identifier, old)
    new = tmp_path / "new.mp3"
    old.rename(new)
    before = local_paths.known_paths(tmp_path)
    wrong = tmp_path / "wrong.mp3"
    wrong.write_bytes(b"wrong")
    assert not local_paths.relocate_verified(tmp_path, before, {identifier: str(wrong)})
    assert local_paths.known_paths(tmp_path) == before
    assert local_paths.relocate_verified(tmp_path, before, {identifier: str(new)})
    assert local_paths.path_for(tmp_path, identifier) == new
    assert not local_paths.relocate_verified(tmp_path, before, {identifier: str(wrong)})


def test_pls_and_xspf_missing_references_remain_in_source_order(tmp_path):
    for text, suffix in (
        ("[playlist]\nFile1=first.mp3\nFile2=first.mp3\nFile3=other.mp3", ".pls"),
        (
            "<playlist><trackList><track><location>first.mp3</location></track>"
            "<track><location>first.mp3</location></track>"
            "<track><location>other.mp3</location></track></trackList></playlist>",
            ".xspf",
        ),
    ):
        read = read_playlist_text(text, tmp_path / ("list" + suffix))
        assert [item_path(i) for i in read.items] == [
            str(tmp_path / "first.mp3"),
            str(tmp_path / "first.mp3"),
            str(tmp_path / "other.mp3"),
        ]
        assert write_m3u8(read.items).count(str(tmp_path / "first.mp3")) == 2


def test_untrusted_xspf_entity_expansion_is_refused(tmp_path):
    text = """<!DOCTYPE playlist [<!ENTITY blocked SYSTEM "file:///never-read.mp3">]>
    <playlist><trackList><track><location>&blocked;</location></track>
    </trackList></playlist>"""
    result = read_playlist_text(text, tmp_path / "unsafe.xspf")
    assert result.items == []
    assert result.skipped == 1


def test_xspf_locations_are_addresses_so_escaped_names_find_their_files(tmp_path):
    """A location is a URI: My%20Song.mp3 names "My Song.mp3" beside the playlist."""
    (tmp_path / "My Song.mp3").write_bytes(b"synthetic audio only")
    (tmp_path / "50%20off.mp3").write_bytes(b"synthetic audio only")
    sub = tmp_path / "Caf\u00e9 live"
    sub.mkdir()
    (sub / "One & two.mp3").write_bytes(b"synthetic audio only")
    locations = [
        "My%20Song.mp3",
        "My Song.mp3",
        "50%20off.mp3",
        "Caf%C3%A9%20live/One%20%26%20two.mp3",
        "100%.mp3",
        "bad%00name.mp3",
        "https://example.org/a%20b.mp3",
    ]
    tracks = "".join(
        f"<track><location>{place.replace('&', '&amp;')}</location></track>" for place in locations
    )
    text = f'<playlist xmlns="http://xspf.org/ns/0/"><trackList>{tracks}</trackList></playlist>'
    result = read_playlist_text(text, tmp_path / "list.xspf")
    assert [item_path(item) for item in result.items[:5]] == [
        str(tmp_path / "My Song.mp3"),
        str(tmp_path / "My Song.mp3"),
        str(tmp_path / "50%20off.mp3"),
        str(sub / "One & two.mp3"),
        str(tmp_path / "100%.mp3"),
    ]
    assert result.items[5][1] == ("load", "https://example.org/a%20b.mp3")
    assert result.skipped == 1
