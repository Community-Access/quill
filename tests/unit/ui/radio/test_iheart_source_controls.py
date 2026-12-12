"""Exercise Radio's search controls without contacting a directory (#3955)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import federated_browse, iheart, link_finder
from quill.ui.radio import search_sources_dialog, settings_commands, station_lookup_lane
from quill.ui.radio.station_browser_dialog import _CATEGORIES, _SEARCH_RESULTS, StationBrowserDialog


@pytest.fixture
def requests_seen(monkeypatch):
    calls = []

    def fetch(url):
        calls.append(url)
        if "search/all?" in url:
            return '{"results":{"stations":[{"id":7}]}}'
        if "liveStations/7" in url:
            return (
                '{"hits":[{"id":7,"name":"Example","streams":'
                '{"secure_shoutcast_stream":"https://example.org/station.mp3"}}]}'
            )
        return "<sitemapindex/>"

    monkeypatch.setattr(iheart, "_fetch", fetch)
    # Exclude personal tags, saved stations and sports searches from this test.
    monkeypatch.setattr(station_lookup_lane, "lane_rows", lambda *a, **kw: [])
    return calls


@pytest.fixture
def browser():
    window = StationBrowserDialog.__new__(StationBrowserDialog)
    window._safe_mode = False
    window._enabled_sources = ("iheart",)
    window._app_host = SimpleNamespace(
        _radio_history=SimpleNamespace(search_sources_enabled=("iheart",)),
        frame=None,
        _show_modal_dialog=Mock(),
        _save_radio_history=Mock(),
        _announce=Mock(),
    )
    window._wx = SimpleNamespace(
        NOT_FOUND=-1, EVT_CHOICE=SimpleNamespace(typeId=1), EVT_COMBOBOX=SimpleNamespace(typeId=2)
    )
    window._category_list = Mock()
    window._category_list.GetSelection.return_value = _CATEGORIES.index(_SEARCH_RESULTS)
    window._source_facet = Mock()
    window._source_facet.GetStringSelection.return_value = "All sources"
    window._status = Mock()
    window._announce = Mock()
    window._refresh_btn = Mock()
    window._search_btn = Mock()
    window._more_btn = Mock()
    window._name_ctrl = Mock()
    window._name_ctrl.GetValue.return_value = "Example"
    window._country_ctrl = Mock()
    window._country_ctrl.GetStringSelection.return_value = ""
    window._tag_ctrl = Mock()
    window._tag_ctrl.GetValue.return_value = ""
    window._remember_search = Mock()
    window._task_manager = Mock()
    return window


def _opt_out(browser, monkeypatch):
    dialog = Mock()
    dialog.return_value.show.return_value = ()
    monkeypatch.setattr(search_sources_dialog, "SearchSourcesDialog", dialog)
    settings_commands.search_sources(browser._app_host)
    assert browser._app_host._radio_history.search_sources_enabled == ()


def _work(browser):
    return browser._task_manager.submit.call_args.args[1]()


def test_open_search_honors_opt_out(browser, requests_seen, monkeypatch):
    _opt_out(browser, monkeypatch)
    browser._on_search(None)
    _work(browser)
    assert not requests_seen


def test_changing_facet_cannot_restore_old_source_selection(browser, monkeypatch):
    _opt_out(browser, monkeypatch)
    browser._on_search_prefs_changed = Mock()
    browser._save_search_prefs()
    browser._on_search_prefs_changed.assert_called_once_with((), "All sources")


def test_disabled_refresh_never_submits_directory_work(browser, requests_seen):
    browser._app_host._radio_history.search_sources_enabled = browser._enabled_sources = ()
    browser._on_refresh(None)
    browser._task_manager.submit.assert_not_called()
    browser._announce.assert_called_once()
    assert "iHeart" in browser._announce.call_args.args[0]
    assert not requests_seen


def test_queued_refresh_respects_later_opt_out(browser, requests_seen, monkeypatch):
    browser._on_refresh(None)
    _opt_out(browser, monkeypatch)
    with pytest.raises(iheart.IHeartError):
        _work(browser)
    assert not requests_seen


def test_safe_mode_does_not_issue_directory_or_page_requests(browser, requests_seen):
    browser._safe_mode = True
    browser._on_search(None)
    browser._on_refresh(None)
    browser._task_manager.submit.assert_not_called()
    with pytest.raises(iheart.IHeartError):
        iheart.resolve_stream("https://www.iheart.com/live/example-7/", safe_mode=True)
    assert not requests_seen


def test_enabled_search_returns_a_native_stream(browser, requests_seen):
    browser._on_search(None)
    _, extras = _work(browser)
    assert extras[0].source == "iHeart"
    assert extras[0].stream_url == "https://example.org/station.mp3"
    assert any("/api/v3/search/all?" in call for call in requests_seen)
    assert any("/api/v2/content/liveStations/7" in call for call in requests_seen)


def test_browse_has_its_own_visibility_setting(requests_seen):
    targets = tuple(t for t in federated_browse.TARGETS if t.seed_id == "iheart")
    result = federated_browse.search_everything("Example", targets=targets, visible=set())
    assert not result.rows
    assert not requests_seen
    visible = federated_browse.search_everything("Example", targets=targets, visible={"iheart"})
    assert visible.rows
    assert requests_seen


def test_explicit_web_addresses_are_separate_from_browse_directories(monkeypatch, requests_seen):
    scan = Mock(return_value=SimpleNamespace(candidates=[]))
    monkeypatch.setattr(link_finder, "scan_page_for_streams", scan)
    address = "https://www.iheart.com/live/example-7/"
    federated_browse.search_everything(address, visible=set(), safe_mode=True)
    scan.assert_not_called()
    federated_browse.search_everything(address, visible=set())
    scan.assert_called_once_with(address, safe_mode=False, check_live=True)
    assert not requests_seen


def test_explicit_opt_in_allows_refresh_and_keeps_native_cache_in_memory(browser, monkeypatch):
    from quill.core.radio.iheart import IHeartStation

    browser._enabled_sources = ()
    station = IHeartStation("7", "Example", "example", "https://www.iheart.com/live/example-7/")
    fetch = Mock(return_value=[station])
    monkeypatch.setattr(iheart, "fetch_station_index", fetch)
    browser._on_refresh(None)
    assert _work(browser) == 1
    fetch.assert_called_once_with(safe_mode=False)
    assert browser._iheart_index_cache == [station]
