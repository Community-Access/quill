"""Round-trip playlists using the Radio save commands and temporary files."""

from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core.radio.favorites import FavoriteStation
from quill.core.radio.models import RadioStation
from quill.core.radio.page_links import PageStreamCandidate
from quill.core.radio.playlist_export import EXPORT_FORMATS, export_xspf
from quill.core.radio.playlist_formats import parse_playlist
from quill.ui import dialog_contract, modal_stack, outcome_report
from quill.ui.radio import favorite_folder_actions, find_streams_actions, playlist_export_ui

_URL = "https://radio.example/City%20FM?style=a&station=b"
_BROKEN = "https://radio.example/City FM"


def _entry(url):
    return FavoriteStation(
        station=RadioStation(
            name="City\x07 FM 🎵",
            stream_url=url,
            homepage="https://radio.example/City FM",
            favicon="https://radio.example/icon.png",
        )
    )


@pytest.fixture()
def chooser(monkeypatch, tmp_path):
    target = tmp_path / "music.m3u"
    target.write_bytes(b"previous playlist")
    dlg = MagicMock()
    dlg.__enter__.return_value = dlg
    dlg.ShowModal.return_value = wx.ID_OK
    dlg.GetPath.return_value = str(target)
    factory = Mock(return_value=dlg)
    monkeypatch.setattr(wx, "FileDialog", factory)
    monkeypatch.setattr(modal_stack, "parent_window", lambda frame: None)
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *a, **kw: wx.ID_OK)
    monkeypatch.setattr(outcome_report, "keep_outcome", Mock())
    monkeypatch.setattr(outcome_report, "report_outcome", Mock())
    return factory, target


@pytest.mark.parametrize("index", range(len(EXPORT_FORMATS)))
def test_save_as_playlist_counts_only_usable_entries(chooser, index):
    factory, target = chooser
    _, extension, _ = EXPORT_FORMATS[index]
    target = target.with_suffix("." + extension)
    dlg = factory.return_value
    dlg.GetFilterIndex.return_value = index
    dlg.GetPath.return_value = str(target)
    candidates = [
        PageStreamCandidate(url, "playlist", stream_name="City\x07 FM 🎵")
        for url in (_BROKEN, _URL)
    ]
    result = find_streams_actions.save_as_playlist(Mock(), wx, None, candidates, page_title="City")
    assert "Saved 1 stream " in result.sentence
    assert "Skipped 1 stream" in result.sentence
    stations = parse_playlist(target.read_text(encoding="utf-8"))
    assert [(s.name, s.stream_url) for s in stations] == [("City FM 🎵", _URL)]


def test_xspf_drops_unusable_optional_link_only():
    doc = export_xspf([_entry(_URL)])
    assert "<info>" not in doc
    assert "<image>https://radio.example/icon.png</image>" in doc
    assert parse_playlist(doc)[0].stream_url == _URL


@pytest.mark.parametrize("mode", ["station", "folder", "streams"])
def test_no_usable_rows_never_replaces_a_previous_playlist(chooser, mode, monkeypatch):
    factory, target = chooser
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [_entry(_BROKEN)]
    if mode == "station":
        playlist_export_ui.export_favorites_to_playlist(host)
        host._show_message_box.assert_called_once()
    elif mode == "folder":
        monkeypatch.setattr(
            favorite_folder_actions.folder_actions,
            "stations_in_folder",
            lambda *args: [_entry(_BROKEN)],
        )
        assert not favorite_folder_actions.export_folder(host, "City", store=object())
    else:
        result = find_streams_actions.save_as_playlist(
            host, wx, None, [PageStreamCandidate(_BROKEN, "playlist")], page_title="City"
        )
        assert result.sentence and "Saved" not in result.sentence
    factory.assert_not_called()
    assert target.read_bytes() == b"previous playlist"


def test_failed_export_preserves_old_file_and_reports_failure(chooser, monkeypatch):
    from quill.core import storage

    _, target = chooser
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [_entry(_URL)]
    monkeypatch.setattr(storage, "_atomic_replace", Mock(side_effect=PermissionError("in use")))
    playlist_export_ui.export_favorites_to_playlist(host)
    assert target.read_bytes() == b"previous playlist"
    assert "Could not write" in host._announce.call_args.args[0]
    outcome_report.report_outcome.assert_not_called()


@pytest.mark.parametrize("mode", ["station", "folder"])
def test_partial_export_reports_the_count_and_preserves_valid_rows(chooser, mode, monkeypatch):
    _, target = chooser
    host = Mock()
    rows = [_entry(_BROKEN), _entry(_URL)]
    if mode == "station":
        host._radio_favorites.favorites_in_display_order.return_value = rows
        playlist_export_ui.export_favorites_to_playlist(host)
        message = outcome_report.report_outcome.call_args.args[2]
    else:
        monkeypatch.setattr(
            favorite_folder_actions.folder_actions, "stations_in_folder", lambda *a: rows
        )
        assert favorite_folder_actions.export_folder(host, "City", store=object())
        message = host._announce.call_args.args[0]
    assert "Exported 1 station" in message and "Skipped 1 stream" in message
    assert [s.stream_url for s in parse_playlist(target.read_text(encoding="utf-8"))] == [_URL]


def test_victor_export_selects_and_round_trips_candidates(chooser, monkeypatch):
    factory, target = chooser
    target = target.with_suffix(".xspf")
    factory.return_value.GetPath.return_value = str(target)
    review = MagicMock()
    review.__enter__.return_value = review
    review.GetSelections.return_value = [0, 1, 2]
    monkeypatch.setattr(wx, "MultiChoiceDialog", Mock(return_value=review))
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [
        _entry(_URL),
        _entry(_URL),
        _entry("ootunes"),
    ]
    playlist_export_ui.export_victor_playlist(host)

    review.SetSelections.assert_called_once_with([0, 1])
    assert [s.stream_url for s in parse_playlist(target.read_text(encoding="utf-8"))] == [_URL]
    assert "<title>music</title>" in target.read_text(encoding="utf-8")
    assert (
        "Playback and device compatibility have not been verified"
        in (outcome_report.report_outcome.call_args.args[2])
    )


def test_victor_export_cancel_and_wrong_extension_do_not_write(chooser, monkeypatch):
    factory, target = chooser
    review = MagicMock()
    review.__enter__.return_value = review
    review.GetSelections.return_value = [0]
    monkeypatch.setattr(wx, "MultiChoiceDialog", Mock(return_value=review))
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [_entry(_URL)]
    playlist_export_ui.export_victor_playlist(host)
    assert target.read_bytes() == b"previous playlist"
    assert "ending in .xspf" in host._announce.call_args.args[0]
    outcome_report.report_outcome.assert_not_called()

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *a, **kw: wx.ID_CANCEL)
    factory.reset_mock()
    playlist_export_ui.export_victor_playlist(host)
    factory.assert_not_called()


def test_victor_export_without_exportable_selection_does_not_open_save(chooser, monkeypatch):
    factory, target = chooser
    review = MagicMock()
    review.__enter__.return_value = review
    review.GetSelections.return_value = [0]
    monkeypatch.setattr(wx, "MultiChoiceDialog", Mock(return_value=review))
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [_entry("ootunes")]

    playlist_export_ui.export_victor_playlist(host)

    factory.assert_not_called()
    assert target.read_bytes() == b"previous playlist"
    assert "No exportable stations" in host._announce.call_args.args[0]


def test_victor_export_write_failure_reports_error_and_preserves_file(chooser, monkeypatch):
    from quill.core import storage

    factory, target = chooser
    target = target.with_suffix(".xspf")
    target.write_bytes(b"previous playlist")
    factory.return_value.GetPath.return_value = str(target)
    review = MagicMock()
    review.__enter__.return_value = review
    review.GetSelections.return_value = [0]
    monkeypatch.setattr(wx, "MultiChoiceDialog", Mock(return_value=review))
    monkeypatch.setattr(storage, "_atomic_replace", Mock(side_effect=OSError("media removed")))
    host = Mock()
    host._radio_favorites.favorites_in_display_order.return_value = [_entry(_URL)]

    playlist_export_ui.export_victor_playlist(host)

    assert target.read_bytes() == b"previous playlist"
    assert "media removed" in host._announce.call_args.args[0]
    outcome_report.report_outcome.assert_not_called()
