"""Radio members of fix family #3851: #3381, #3393, #3682, #2761."""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

import pytest

from quill.core.radio import browse_nodes, directory_search, musicbrainz
from quill.core.radio.enrichment.sources import StationCatalogSource


@pytest.mark.parametrize(
    "args",
    [("US", "New\tYork"), ("100%", "a%09b"), ("plain",), ("", "")],
)
def test_make_id_round_trips_tabs_and_percent(args: tuple[str, ...]) -> None:
    kind, parsed = browse_nodes.split_id(browse_nodes.make_id("rbstate", *args))
    assert kind == "rbstate"
    assert parsed == list(args)


def test_make_id_unchanged_for_ordinary_arguments() -> None:
    # Remembered browse positions must keep resolving.
    assert browse_nodes.make_id("iheartletter", "1310", "B") == "iheartletter:1310\tB"


def test_in_parallel_keeps_rows_beside_one_that_raises() -> None:
    def work(item: int) -> int:
        if item == 3:
            raise ValueError("bad parse")
        return item * 10

    assert directory_search._in_parallel(work, [1, 2, 3, 4]) == [10, 20, None, 40]
    assert directory_search._in_parallel(work, [3]) == [None]


def test_catalog_source_opens_a_path_with_uri_characters(tmp_path: Path) -> None:
    folder = tmp_path / "100% #1 odd"
    folder.mkdir()
    db = folder / "seed.db"
    con = sqlite3.connect(db)
    con.execute(
        "CREATE TABLE stations (key, name, stream_url, homepage, country, state, "
        "language, tags, last_seen, vanished_at)"
    )
    con.execute("INSERT INTO stations VALUES ('k','Name','http://s','','US','','en','',0,NULL)")
    con.commit()
    con.close()
    assert list(StationCatalogSource(db).records())


def test_lucene_phrase_escapes_quote_and_backslash() -> None:
    assert musicbrainz._lucene_phrase('Say "Hi" \\o/') == 'Say \\"Hi\\" \\\\o/'


def test_throttle_is_serialised(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(musicbrainz, "_last_request", 0.0)
    monkeypatch.setattr(musicbrainz, "MIN_INTERVAL_SECONDS", 0.2)
    stamps: list[float] = []

    def run() -> None:
        musicbrainz._throttle()
        stamps.append(time.monotonic())

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    stamps.sort()
    assert stamps[1] - stamps[0] >= 0.15
