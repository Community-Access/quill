"""Deterministic library command delivery without network or real windows."""

from unittest.mock import Mock

from quill.core.library import providers
from quill.core.library.model import Book
from quill.ui import library_dialog as ui


def dialog(monkeypatch, tmp_path, work):
    d = ui.LibraryDialog.__new__(ui.LibraryDialog)
    d._job = None
    d.search_btn = Mock()
    d.query = Mock()
    d.query.GetValue.return_value = "example"
    d.results = Mock()
    d._selected_sources = lambda: ("gutenberg",)
    d._safe_mode = True
    d._data_dir = d._dest_dir = tmp_path
    d._set_status = Mock()
    d._on_open = Mock()
    d.IsModal = lambda: False
    d._search_fn = Mock(return_value=[])
    d._apply_filter = Mock()
    d._download_fn = ui.library.download_to_path
    d.selected_book = lambda: Book(
        book_id="pg",
        source="gutenberg",
        title="Example",
        authors=("Author",),
        formats={"txt": "https://example.invalid/test.txt"},
    )
    d._chosen_format = lambda: "txt"
    monkeypatch.setattr(ui, "_dispatch", work.append, raising=False)
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch)
    return d


def test_cancelled_search_never_replaces_results(tmp_path, monkeypatch):
    work = []
    d = dialog(monkeypatch, tmp_path, work)
    d._on_search(None)
    d._search_fn.assert_not_called()
    d._on_search(None)
    work.pop()()
    d._apply_filter.assert_not_called()
    assert "cancel" in d._set_status.call_args.args[0].lower()


def test_cancel_during_fetch_never_saves_or_opens(tmp_path, monkeypatch):
    work = []
    d = dialog(monkeypatch, tmp_path, work)

    def fetch(*args, **kw):
        d._on_search(None)
        return b"fixture"

    monkeypatch.setattr("quill.core.library.http.fetch_bytes", fetch)
    d._download(open_after=True)
    assert len(work) == 1
    work.pop()()
    assert not list(tmp_path.iterdir())
    d._on_open.assert_not_called()
    assert "cancel" in d._set_status.call_args.args[0].lower()


def test_cancel_between_sources_stops_requests(monkeypatch):
    second = Mock(return_value=[])
    monkeypatch.setattr(providers.gutendex, "search", lambda *a, **kw: [])
    monkeypatch.setattr(providers.googlebooks, "search", second)
    cancel = Mock(side_effect=[False, True])
    assert providers.search("example", sources=("gutenberg", "googlebooks"), cancelled=cancel) == []
    second.assert_not_called()


def test_closed_library_drops_queued_download_outcome(tmp_path, monkeypatch):
    work, posted = [], []
    d = dialog(monkeypatch, tmp_path, work)
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch, lambda fn, *args: posted.append(lambda: fn(*args)))
    monkeypatch.setattr("quill.core.library.http.fetch_bytes", lambda *a, **kw: b"fixture")
    d._download(open_after=True)
    work.pop()()
    assert (tmp_path / "Example.txt").read_bytes() == b"fixture"
    d._on_search(None)
    assert "already being saved" in d._set_status.call_args.args[0]
    close = Mock()
    close.GetEventObject.return_value = d
    d._leaving(close)
    d._set_status.reset_mock()
    posted.pop()()
    d._set_status.assert_not_called()
    d._on_open.assert_not_called()


def test_download_failure_is_reported_without_opening(tmp_path, monkeypatch):
    work = []
    d = dialog(monkeypatch, tmp_path, work)
    d._download_fn = Mock(side_effect=OSError())
    d._download(open_after=True)
    work.pop()()
    assert "Download failed" in d._set_status.call_args.args[0]
    d._on_open.assert_not_called()
    assert d._job is None
