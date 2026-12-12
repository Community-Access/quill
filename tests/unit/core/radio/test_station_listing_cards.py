"""Find Streams with saved, ordinary station listings. No connections."""

import json

import pytest

from quill.core.radio import iprd, link_finder, server_listings

ROOT = "https://radio.example.org"


def _card(index: int) -> str:
    return (
        f"<h3>Mount Point /station{index}</h3>"
        "<table><tr><td><b>Content Type:</b></td><td>audio/mpeg</td></tr>"
        f"<tr><td>Stream Title:</td><td>Arts &amp; Culture {index}</td></tr></table>"
    )


def test_find_streams_skips_an_incomplete_card_and_keeps_following_stations(monkeypatch):
    page = ROOT + "/status.xsl"
    html = "<h3>Mount Point /preview</h3><table><tr><td>Title</td></tr></table>" + _card(2)

    def fetch(url):
        return {page: html, ROOT + "/status-json.xsl": "{}"}[url]

    monkeypatch.setattr(link_finder, "_fetch_html", fetch)
    monkeypatch.setattr(iprd, "_memo", None)
    monkeypatch.setattr(iprd, "_fetch", lambda: pytest.fail("unexpected catalogue fetch"))
    monkeypatch.setattr(iprd.directory_cache, "load", lambda key: None)
    result = link_finder.scan_page_for_streams(page)
    assert [(row.url, row.label) for row in result.candidates] == [
        (ROOT + "/station2", "Arts & Culture 2")
    ]


def test_large_catalogue_stops_reading_facts_at_the_existing_limit(monkeypatch):
    seen = []
    clean = server_listings._clean

    def counted(value):
        seen.append(value)
        return clean(value)

    monkeypatch.setattr(server_listings, "_clean", counted)
    cap = server_listings.MAX_MOUNTS
    mounts = server_listings.parse_icecast_html("".join(_card(i) for i in range(cap + 25)), ROOT)
    assert len(mounts) == cap
    assert mounts[-1].name == f"Arts & Culture {cap - 1}"
    assert len(seen) <= cap * 4


@pytest.mark.parametrize("kind", ["icecast", "shoutcast"])
def test_optional_listener_counts_do_not_drop_the_station(kind):
    if kind == "icecast":
        data = {"icestats": {"source": {"mount": "/arts", "listeners": "unknown"}}}
        mounts = server_listings.parse_icecast_json(json.dumps(data), ROOT)
    else:
        data = {
            "streams": [
                {
                    "streampath": "/arts",
                    "streamstatus": 1,
                    "content": "audio/mpeg",
                    "currentlisteners": None,
                }
            ]
        }
        mounts = server_listings.parse_shoutcast_json(json.dumps(data), ROOT)
    assert mounts == [server_listings.ServerMount(ROOT + "/arts")]


def test_temporary_url_parse_failure_is_local_to_one_station(monkeypatch):
    import urllib.parse

    split = urllib.parse.urlsplit

    def interrupted(url):
        if url == ROOT + "/unavailable":
            raise ValueError("No address available")
        return split(url)

    monkeypatch.setattr(urllib.parse, "urlsplit", interrupted)
    data = {"icestats": {"source": [{"listenurl": ROOT + "/unavailable"}, {"mount": "/local"}]}}
    assert server_listings.parse_icecast_json(json.dumps(data), ROOT) == [
        server_listings.ServerMount(ROOT + "/local")
    ]
