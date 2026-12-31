"""The suggested words of a post about what is playing, and which links it may hold."""

from __future__ import annotations

import pytest

from quill.core.listening_post import episode_post, file_post, public_link, station_post


def test_a_file_names_its_title_artist_and_album() -> None:
    assert file_post("Song", "Artist", "Album") == "Listening to Song by Artist, from Album"
    assert file_post("Song") == "Listening to Song"
    assert file_post("Album", "Artist", "album") == "Listening to Album by Artist"
    assert file_post("  ", "Artist") == ""


def test_an_episode_names_its_podcast_place_and_page() -> None:
    assert episode_post("Ep\n 1", "Show", 2_472_000, "https://show.example.com/") == (
        "Listening to Ep 1, from Show, at 41 minutes 12 seconds\nhttps://show.example.com/"
    )
    assert episode_post("Ep 1", "Show", 0) == "Listening to Ep 1, from Show"
    assert episode_post("", "Show") == ""


def test_a_station_names_the_song_when_it_knows_it() -> None:
    assert station_post("WXYZ", "Song", "Artist") == "Listening to Song by Artist on WXYZ"
    assert station_post("WXYZ", "wxyz") == "Listening to WXYZ"
    assert station_post("WXYZ", homepage="http://wxyz.example.com") == (
        "Listening to WXYZ\nhttp://wxyz.example.com"
    )
    assert station_post("", "Song") == ""


@pytest.mark.parametrize(
    "address",
    [
        "",
        "ftp://example.com/",
        "quill-cast://episode?feed=x",
        "file:///C:/Users/me/book.mp3",
        "https://user:secret@example.com/",
        "https://example.com/feed?token=abc",
        "http://localhost:8000/",
        "http://192.168.1.20/radio",
        "http://[::1]/",
        "http://server/",
        "http://nas.local/",
        "https://example.com/a b",
        "https://[broken",
    ],
)
def test_an_address_that_may_be_private_is_never_suggested(address: str) -> None:
    assert public_link(address) == ""
    assert "\n" not in station_post("WXYZ", homepage=address)
