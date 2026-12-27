"""The radio seed leaves out sources whose data has no redistribution terms.

Xiph's directory publishes no terms for its data (2026-11-01 licensing
review), so the seed a release ships must not carry Xiph rows; the app still
refreshes Xiph live. This drives ``_build_stations`` with fake sources, so it
runs offline.
"""

from __future__ import annotations

import importlib.util
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.core.radio.catalog.sources as sources
from quill.core.radio import radio_browser
from quill.core.radio.catalog import seed
from quill.core.radio.catalog.store import CatalogStore

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "build_radio_catalog.py"
_spec = importlib.util.spec_from_file_location("build_radio_catalog", _SCRIPT)
assert _spec is not None and _spec.loader is not None
builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(builder)


class _Writer:
    def __init__(self) -> None:
        self.upserted: list[str] = []
        self.recorded: list[str] = []

    def upsert_stations(self, source_id: str, page: list[object], *, now: float) -> int:
        self.upserted.append(source_id)
        return len(page)

    def record_source(self, source_id: str, **_kwargs: object) -> None:
        self.recorded.append(source_id)


def test_xiph_is_excluded_from_the_seed() -> None:
    assert "xiph" in builder.SEED_EXCLUDED_SOURCES


def test_excluded_sources_are_never_fetched_or_written(monkeypatch) -> None:
    fetched: list[str] = []

    def spec(source_id: str) -> SimpleNamespace:
        def pages():
            fetched.append(source_id)
            yield [SimpleNamespace(stream_url="https://example.org/live")]

        return SimpleNamespace(id=source_id, fetch_pages=pages)

    monkeypatch.setattr(sources, "station_specs", lambda: [spec("radio_browser"), spec("xiph")])
    writer = _Writer()

    counts = builder._build_stations(writer, from_cache=None)

    assert counts == {"radio_browser": 1}
    assert fetched == ["radio_browser"]
    assert writer.upserted == ["radio_browser"]
    assert writer.recorded == ["radio_browser"]


def test_the_real_xiph_source_id_matches_the_exclusion() -> None:
    """A renamed source id would silently put Xiph back in the seed."""
    assert "xiph" in {item.id for item in sources.station_specs()}


def _station(name):
    return {"name": name, "url": f"https://example.org/{name}", "country": "Canada"}


@pytest.fixture
def build(monkeypatch, tmp_path):
    out = tmp_path / "seed"
    monkeypatch.setattr(sys, "argv", [str(_SCRIPT), "--out", str(out), "--skip-identities"])
    monkeypatch.setattr(sources, "PAGE_SIZE", 2)
    monkeypatch.setattr(sources, "PAGE_GAP_SECONDS", 0)

    build_stations = builder._build_stations

    def checked_stations(*args, **kwargs):
        try:
            return build_stations(*args, **kwargs)
        except builder.IncompleteSeedError as exc:
            # Only synthetic replies are used here. Surface unexpected runtime
            # failures with their traceback instead of just a CLI exit code.
            if isinstance(exc.__cause__, RuntimeError):
                raise AssertionError("Unexpected station source failure") from exc.__cause__
            raise

    monkeypatch.setattr(builder, "_build_stations", checked_stations)

    def run(*pages):
        owner = threading.current_thread()
        replies = iter(pages)

        def fetch(path):
            # A separate radio consumer must never take the seed's next page.
            # Refuse it locally, without falling through to a real transport.
            if threading.current_thread() is not owner or not path.startswith(
                "/json/stations?hidebroken=true&"
            ):
                raise radio_browser.RadioBrowserError("Outside the station seed fixture.")
            try:
                value = next(replies)
            except StopIteration:
                pytest.fail(f"Unexpected extra station page requested at {path}")
            if isinstance(value, Exception):
                raise value
            return value

        monkeypatch.setattr(radio_browser, "_http_json", fetch)
        return builder.main()

    return out, run


@pytest.mark.parametrize(
    "pages",
    [
        [[]],
        [[{"name": "no stream"}], []],
        [[{"name": "unusable stream", "url": "no-url"}], []],
        [TimeoutError("unavailable")],
        [[_station("A"), _station("B")], TimeoutError("interrupted")],
        [[_station("A")], TimeoutError("short then interrupted")],
        [[_station("A")], [_station("A")]],
        [[_station("A"), _station("B")], {"error": "unavailable"}],
        [[_station("A"), _station("B")], [None]],
    ],
    ids=[
        "empty",
        "filtered",
        "unusable",
        "offline",
        "interrupted",
        "short-then-error",
        "repeated",
        "wrong-shape",
        "bad-row",
    ],
)
def test_a_failed_build_preserves_the_last_good_seed_and_can_retry(build, tmp_path, pages):
    out, run = build
    assert run([_station("Previous")], []) == 0
    previous = {p.name: p.read_bytes() for p in out.iterdir()}
    assert run(*pages) != 0
    assert {p.name: p.read_bytes() for p in out.iterdir()} == previous

    # An exact multiple of the page size legitimately ends with a final empty page.
    assert run([_station("North"), _station("South")], []) == 0
    store = CatalogStore(tmp_path / "listener")
    try:
        assert seed.import_seed(store, directory=out)
        assert {row.name for row in store.by_country("Canada")} == {"North", "South"}
        assert store.source_health()[0].station_count == 2
    finally:
        store.close()


def test_a_build_without_any_included_source_cannot_create_a_seed(build, monkeypatch):
    out, run = build
    monkeypatch.setattr(sources, "station_specs", lambda: [])
    assert run() != 0
    assert not out.exists()


def test_one_complete_source_cannot_mask_a_second_outage(build, monkeypatch):
    out, run = build

    def unavailable():
        raise TimeoutError("no response")

    included = [spec for spec in sources.station_specs() if spec.id == "radio_browser"]
    included.append(sources.SourceSpec("fixture", "Test source", unavailable))
    monkeypatch.setattr(sources, "station_specs", lambda: included)
    assert run([_station("North")], []) != 0
    assert not out.exists()


def test_other_radio_requests_cannot_consume_the_seed_pages(build, monkeypatch):
    """The process-wide fake serves only the builder's own station dump."""
    from concurrent.futures import ThreadPoolExecutor

    _, run = build
    main = builder.main

    def interleaved():
        with ThreadPoolExecutor(max_workers=1) as pool:
            other = pool.submit(radio_browser.fetch_station_page, 0, 2)
            with pytest.raises(radio_browser.RadioBrowserError):
                other.result(timeout=5)
        return main()

    monkeypatch.setattr(builder, "main", interleaved)
    assert run([_station("Previous")], []) == 0


def test_the_seed_ships_no_gutenberg_shelf(build, tmp_path, monkeypatch):
    """The audiobook list is downloaded on request since 4.0.0, never shipped:
    a shipped shelf was only as fresh as the release, and on 2026-12-26 two
    builds staged an empty one while Gutendex answered 503."""
    from quill.core.radio import gutendex

    def refuse(*_args, **_kwargs):
        raise AssertionError("the seed builder must not ask Gutendex")

    monkeypatch.setattr(gutendex, "audiobooks", refuse)
    out, run = build
    assert run([_station("North")], []) == 0
    store = CatalogStore(tmp_path / "listener")
    try:
        assert seed.import_seed(store, directory=out)
        assert store.audiobooks("gutenberg") == []
    finally:
        store.close()
