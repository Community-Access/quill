"""Radio stores never save "nothing" over a file that failed to read (#3843).

One test per member fixed here. Each one fails without its fix: the file is
damaged or locked, a change is made, and the bytes that were on disk must
still be on disk afterwards.
"""

from __future__ import annotations

import json
import threading
import urllib.error
from pathlib import Path

import pytest

from quill.core import settings_recovery
from quill.core.auth.token_bundle import TokenBundle
from quill.core.radio import history as radio_history
from quill.core.radio import history_store, iptv, musicbrainz, xmltv, youtube_oauth
from quill.core.radio.catalog import sources as catalog_sources
from quill.core.radio.catalog.refresh import EMPTY_GUARD_FLOOR, SourceSpec, refresh
from quill.core.radio.catalog.store import CatalogStore, StationRow
from quill.core.radio.my_servers import ServerStore
from quill.core.radio.youtube_channel_alerts import AlertStore
from quill.core.radio.youtube_channels import YouTubeStoreWriteError
from quill.core.radio.youtube_saved import VIDEO, SavedStore

VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
CHANNEL_URL = "https://www.youtube.com/@example"


@pytest.fixture(autouse=True)
def _fresh_launch():
    settings_recovery._forget()
    history_store._UNREAD.clear()
    yield
    settings_recovery._forget()
    history_store._UNREAD.clear()


def _lock(monkeypatch: pytest.MonkeyPatch, target: Path) -> None:
    """Make every read of *target* fail the way a sharing violation does."""
    real_text, real_bytes, real_open = Path.read_text, Path.read_bytes, Path.open

    def text(self: Path, *args: object, **kwargs: object) -> str:
        if self == target:
            raise PermissionError(13, "sharing violation")
        return real_text(self, *args, **kwargs)  # type: ignore[arg-type]

    def data(self: Path) -> bytes:
        if self == target:
            raise PermissionError(13, "sharing violation")
        return real_bytes(self)

    def opened(self: Path, mode: str = "r", *args: object, **kwargs: object):
        if self == target and "r" in mode:
            raise PermissionError(13, "sharing violation")
        return real_open(self, mode, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", text)
    monkeypatch.setattr(Path, "read_bytes", data)
    monkeypatch.setattr(Path, "open", opened)


# -- #2800: history ------------------------------------------------------------


def test_a_torn_history_file_is_kept_before_the_next_save(tmp_path: Path) -> None:
    path = tmp_path / radio_history._FILE_NAME
    torn = b'{"resume_on_launch": true, "stations": [{"name": "Kept"'
    path.write_bytes(torn)

    history = history_store.load_history(tmp_path)
    history_store.save_history(tmp_path, history)

    copies = [p for p in tmp_path.iterdir() if p != path and p.read_bytes() == torn]
    assert copies, "the damaged history was overwritten with no copy kept"
    assert "could not be read" in settings_recovery.take_notice("Quill Radio")


def test_a_locked_history_file_is_not_saved_over(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / radio_history._FILE_NAME
    good = json.dumps({"resume_on_launch": True, "podcast_refresh_minutes": 60}).encode()
    path.write_bytes(good)
    _lock(monkeypatch, path)

    history = history_store.load_history(tmp_path)
    history_store.save_history(tmp_path, history)  # still locked: skipped
    monkeypatch.undo()

    assert path.read_bytes() == good
    assert settings_recovery.take_notice("Quill Radio")


def test_a_history_file_that_unlocks_is_copied_before_it_is_replaced(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / radio_history._FILE_NAME
    good = json.dumps({"resume_on_launch": True}).encode()
    path.write_bytes(good)
    _lock(monkeypatch, path)
    history = history_store.load_history(tmp_path)
    monkeypatch.undo()

    history_store.save_history(tmp_path, history)

    assert [p for p in tmp_path.iterdir() if p != path and p.read_bytes() == good]


def test_a_missing_history_file_still_saves(tmp_path: Path) -> None:
    history = history_store.load_history(tmp_path)
    history_store.save_history(tmp_path, history)
    assert (tmp_path / radio_history._FILE_NAME).is_file()


# -- #2800: the guide ----------------------------------------------------------


@pytest.mark.parametrize("stamp", ["99991231235959 -0100", "00010101000000 +0100"])
def test_a_programme_time_past_the_calendar_is_skipped_not_raised(stamp: str) -> None:
    assert xmltv.parse_instant(stamp) is None


def test_a_guide_that_raises_costs_the_note_not_the_browse(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def explode(_channel: str) -> str:
        raise OverflowError("date value out of range")

    monkeypatch.setattr(xmltv, "now_next_note", explode)
    assert iptv._guide_note("bbc.one") == ""


# -- #2758: the YouTube stores and My Servers ----------------------------------


def test_saved_links_are_not_rewritten_from_a_torn_file(tmp_path: Path) -> None:
    store = SavedStore(tmp_path)
    assert store.add(VIDEO, VIDEO_URL, "Kept") is not None
    path = store._path()
    path.write_bytes(path.read_bytes()[:-4])
    torn = path.read_bytes()

    with pytest.raises(YouTubeStoreWriteError):
        store.add(VIDEO, "https://www.youtube.com/watch?v=aaaaaaaaaaa")
    with pytest.raises(YouTubeStoreWriteError):
        store.remove(VIDEO_URL)

    assert path.read_bytes() == torn


def test_channel_bells_are_not_rewritten_from_a_torn_file(tmp_path: Path) -> None:
    store = AlertStore(tmp_path)
    assert store.set_notifying(CHANNEL_URL, True)
    store.remember(CHANNEL_URL, ["one", "two"])
    path = store._path()
    path.write_bytes(path.read_bytes()[:-4])
    torn = path.read_bytes()

    assert store.set_notifying("https://www.youtube.com/@other", True) is False
    store.remember(CHANNEL_URL, ["three"])
    store.stamp(123.0)
    store.forget(CHANNEL_URL)

    assert path.read_bytes() == torn


def test_a_store_file_of_the_wrong_shape_is_not_rewritten(tmp_path: Path) -> None:
    """Valid JSON that is not what the store writes is not "nothing saved"."""
    saved = SavedStore(tmp_path)
    saved._path().write_bytes(b'{"kept": true}')
    with pytest.raises(YouTubeStoreWriteError):
        saved.add(VIDEO, VIDEO_URL)
    assert saved._path().read_bytes() == b'{"kept": true}'

    alerts = AlertStore(tmp_path)
    alerts._path().write_bytes(b'["kept"]')
    assert alerts.set_notifying(CHANNEL_URL, True) is False
    alerts.stamp(123.0)
    assert alerts._path().read_bytes() == b'["kept"]'


def test_a_missing_store_file_still_takes_its_first_row(tmp_path: Path) -> None:
    assert SavedStore(tmp_path).add(VIDEO, VIDEO_URL) is not None
    assert AlertStore(tmp_path).set_notifying(CHANNEL_URL, True) is True
    assert ServerStore(tmp_path).add("https://one.example.org") is not None


def test_a_saved_link_added_while_another_lands_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SavedStore(tmp_path)
    inside = threading.Barrier(2, timeout=0.5)
    real_all = SavedStore.all

    def slow_all(self: SavedStore, kind: str | None = None):
        items = real_all(self, kind)
        try:
            inside.wait()
        except threading.BrokenBarrierError:
            pass
        return items

    monkeypatch.setattr(SavedStore, "all", slow_all)
    urls = [VIDEO_URL, "https://www.youtube.com/watch?v=aaaaaaaaaaa"]
    threads = [threading.Thread(target=store.add, args=(VIDEO, u)) for u in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    monkeypatch.undo()

    assert sorted(item.url for item in store.all()) == sorted(urls)


def test_two_bell_changes_at_once_both_land(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without the lock both threads read the same list and one bell is lost."""
    store = AlertStore(tmp_path)
    inside = threading.Barrier(2, timeout=0.5)
    real_read = AlertStore._read

    def slow_read(self: AlertStore) -> dict[str, dict[str, object]]:
        channels = real_read(self)
        try:
            inside.wait()  # both threads here together = the unlocked race
        except threading.BrokenBarrierError:
            pass  # the lock kept the other thread out, which is the fix
        return channels

    monkeypatch.setattr(AlertStore, "_read", slow_read)
    urls = ["https://www.youtube.com/@one", "https://www.youtube.com/@two"]
    threads = [threading.Thread(target=store.set_notifying, args=(u, True)) for u in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    monkeypatch.undo()

    assert store.notifying() == sorted(urls)


def test_two_servers_added_at_once_both_land(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = ServerStore(tmp_path)
    inside = threading.Barrier(2, timeout=0.5)
    real_all = ServerStore.all

    def slow_all(self: ServerStore):
        servers = real_all(self)
        try:
            inside.wait()
        except threading.BrokenBarrierError:
            pass
        return servers

    monkeypatch.setattr(ServerStore, "all", slow_all)
    roots = ["https://one.example.org", "https://two.example.org"]
    threads = [threading.Thread(target=store.add, args=(root,)) for root in roots]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    monkeypatch.undo()

    assert sorted(server.root for server in store.all()) == roots


# -- #3479: MusicBrainz ---------------------------------------------------------


@pytest.mark.parametrize("length", ["abc", None, [1], float("nan"), float("inf"), -5, True])
def test_a_bad_cached_length_reads_as_unknown(length: object) -> None:
    facts = musicbrainz._from_json({"title": "Song", "length_ms": length})
    assert facts.title == "Song"
    assert facts.length_ms == 0


def test_an_artist_credit_that_is_a_string_is_not_an_error() -> None:
    reply = json.dumps({"recordings": [{"title": "Song", "artist-credit": [{"artist": "x"}]}]})
    assert musicbrainz.parse_recording(reply).artist == ""


# -- #3540: an outage is not a lost sign-in -------------------------------------


def _expired_session(monkeypatch: pytest.MonkeyPatch) -> list[TokenBundle]:
    saved: list[TokenBundle] = []
    bundle = TokenBundle(access_token="old", refresh_token="refresh", expires_at=1.0)
    monkeypatch.setattr(youtube_oauth, "load_tokens", lambda: bundle)
    monkeypatch.setattr(youtube_oauth, "save_tokens", saved.append)
    monkeypatch.setattr(youtube_oauth, "bundled_client", lambda: ("id", "secret"))
    return saved


def test_an_outage_during_refresh_is_not_reported_as_signed_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved = _expired_session(monkeypatch)

    def offline(_request: object) -> tuple[int, bytes]:
        raise urllib.error.URLError("no route to host")

    with pytest.raises(youtube_oauth.YouTubeUnreachableError) as caught:
        youtube_oauth.get_access_token(opener=offline, now=1000.0)

    assert "Could not reach Google" in str(caught.value)
    assert saved == []


def test_a_rejected_refresh_token_is_still_a_lost_sign_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _expired_session(monkeypatch)

    def rejected(_request: object) -> tuple[int, bytes]:
        return 400, b'{"error": "invalid_grant"}'

    assert youtube_oauth.get_access_token(opener=rejected, now=1000.0) is None


# -- #2754: a partial station dump ---------------------------------------------


def _row(key: str) -> StationRow:
    return StationRow(
        key=key,
        name=f"Station {key}",
        stream_url=f"https://example.org/{key}",
        source_id="radio_browser",
        source_record_id=key,
    )


def test_a_fraction_of_a_populated_source_is_an_outage(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    total = EMPTY_GUARD_FLOOR * 4
    rows = [_row(f"k{i}") for i in range(total)]
    refresh([SourceSpec("radio_browser", "RB", lambda: iter([rows]))], store, now=1000.0)

    capped = rows[: EMPTY_GUARD_FLOOR // 2]
    summary = refresh(
        [SourceSpec("radio_browser", "RB", lambda: iter([capped]))], store, now=90000.0
    )

    assert summary.outcomes[0].status == "stale"
    assert "outage" in summary.outcomes[0].error
    store.reopen_if_stale()
    assert len(store.top_voted(limit=1000)) == total  # nothing tombstoned
    store.close()


def test_a_server_that_ignores_the_offset_does_not_page_for_ever(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.radio import radio_browser

    calls: list[int] = []

    def same_page(offset: int, size: int) -> list[dict[str, object]]:
        calls.append(offset)
        return [{} for _ in range(size)]  # always a "full" page

    monkeypatch.setattr(radio_browser, "fetch_station_page", same_page)
    monkeypatch.setattr(catalog_sources, "PAGE_SIZE", 3)
    monkeypatch.setattr(catalog_sources, "PAGE_GAP_SECONDS", 0.0)
    monkeypatch.setattr(catalog_sources, "MAX_PAGES", 5)

    assert list(catalog_sources._radio_browser_pages()) == []
    assert len(calls) == 5
