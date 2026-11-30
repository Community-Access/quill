"""Dynamic menu rows built from a person's words: shown literally, one mnemonic.

``test_menu_accelerators`` walks the freshly built bar, which is exactly the
state the rebuilt rows are *not* in: Open Recent, the Window menu, Open
Documents and Recent Snapshots are rebuilt after it, from file names and
document titles. Two defects lived in that gap:

* an ``&`` in a name ("R&D.txt") was read by wx as an access-key marker, so the
  row displayed "RD.txt" and claimed a key of its own (#2697);
* the rebuilt Open Documents and Recent Snapshots rows never met the Alt-path
  pass, so they had no keyboard route at all (#2695).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core import recent_documents as rd  # noqa: E402
from quill.core.menu_text import escape_mnemonic  # noqa: E402
from quill.ui import main_frame_sessions  # noqa: E402
from quill.ui.main_frame import MainFrame  # noqa: E402
from quill.ui.main_frame_menu_editor import MenuEditorMixin  # noqa: E402
from quill.ui.main_frame_sessions import SessionsMixin  # noqa: E402
from quill.ui.menu_routes import mnemonic_of, reapply_menu_routes  # noqa: E402

NAME = "R&D plan.txt"


def _marker_count(label: str) -> int:
    """Unescaped ``&`` markers in *label*: ``&&`` is a literal ampersand."""
    return label.replace("&&", "").count("&")


def test_escape_mnemonic_doubles_every_ampersand() -> None:
    assert escape_mnemonic("Q&A & more") == "Q&&A && more"
    assert escape_mnemonic("plain") == "plain"


def test_recent_row_shows_the_ampersand_and_keeps_its_one_digit(wx_session_app) -> None:
    label = rd.menu_label(1, Path("C:/Smith & Sons") / NAME)
    menu = wx.Menu()
    item = menu.Append(wx.ID_ANY, label)
    assert NAME in item.GetItemLabelText()
    assert "Smith & Sons" in item.GetItemLabelText()
    assert mnemonic_of(item.GetItemLabel().split("\t")[0]) == "1"
    assert _marker_count(label.split("\t")[0]) == 1


class _Host(SessionsMixin):
    """The slice of MainFrame the sessions menus read, over a real wx menu bar."""

    def __init__(self, names: list[str]) -> None:
        self._wx = wx
        self.frame = wx.Frame(None)
        bar = wx.MenuBar()
        self._file_menu = wx.Menu()
        self._sessions_menu = wx.Menu()
        self._open_documents_menu = wx.Menu()
        self._recent_sessions_menu = wx.Menu()
        self._window_menu = wx.Menu()
        self._file_menu.AppendSubMenu(self._sessions_menu, "&Workspace")
        bar.Append(self._file_menu, "&File")
        bar.Append(self._window_menu, "&Window")
        self.frame.SetMenuBar(bar)
        self._id_save_session = wx.NewIdRef()
        self._id_open_session = wx.NewIdRef()
        self._id_clear_recent_sessions = wx.NewIdRef()
        self._session_menu_ids: dict[int, int] = {}
        self._recent_session_menu_ids: dict[int, Path] = {}
        self._window_doc_menu_ids: dict[int, int] = {}
        self._document_tabs = [SimpleNamespace(document=SimpleNamespace(name=n)) for n in names]
        self._active_tab_index = 0

    def _menu_updates_allowed(self) -> bool:
        return True

    def _request_menu_refresh(self) -> None:  # pragma: no cover - never reached
        raise AssertionError("menus were open")

    def _menu_label(self, title: str, _command_id: str) -> str:
        return title

    def _binding_for(self, _command_id: str) -> None:
        return None

    def _reapply_menu_routes(self) -> None:
        reapply_menu_routes(self.frame)


def _rows(menu: object) -> list[object]:
    return [i for i in menu.GetMenuItems() if not i.IsSeparator() and i.IsEnabled()]


@pytest.fixture
def host(wx_session_app, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main_frame_sessions, "load_recent_sessions", lambda: [Path("a.json")])
    monkeypatch.setattr(main_frame_sessions, "cached_session_title", lambda _p, _s: "Q&A snapshot")
    built = _Host([NAME, "Smith & Sons.docx", "plain.txt"])
    yield built
    built.frame.Destroy()


def test_open_documents_rows_show_names_literally_and_have_a_route(host) -> None:
    host._refresh_sessions_menu()
    rows = _rows(host._open_documents_menu)
    names = [NAME, "Smith & Sons.docx", "plain.txt"]
    assert len(rows) == len(names)
    for row, name in zip(rows, names, strict=True):
        assert row.GetItemLabelText().startswith(name)
    for row in rows:
        title = row.GetItemLabel().split("\t")[0]
        assert mnemonic_of(title), f"no keyboard route on {title!r}"
        assert _marker_count(title) == 1, title


def test_recent_snapshot_rows_show_titles_literally_and_have_a_route(host) -> None:
    host._refresh_sessions_menu()
    rows = _rows(host._recent_sessions_menu)
    snapshot = next(r for r in rows if "Q&A snapshot" in r.GetItemLabelText())
    assert mnemonic_of(snapshot.GetItemLabel().split("\t")[0])
    for row in rows:
        assert mnemonic_of(row.GetItemLabel().split("\t")[0]), row.GetItemLabel()


def test_window_menu_rows_show_names_literally_and_carry_one_digit(host) -> None:
    host._refresh_window_docs_menu()
    rows = _rows(host._window_menu)
    assert [r.GetItemLabelText().split(" (")[0] for r in rows[:2]] == [
        f"1: {NAME}",
        "2: Smith & Sons.docx",
    ]
    for number, row in enumerate(rows, start=1):
        title = row.GetItemLabel().split("\t")[0]
        assert mnemonic_of(title) == str(number)
        assert _marker_count(title) == 1


def test_menu_open_depth_cannot_drift_above_zero() -> None:
    """wxMSW fires one open per popup entered and one close per menu loop (#2691)."""
    frame = SimpleNamespace(
        _menu_open_depth=0,
        _pending_menu_refresh=False,
        _wx=SimpleNamespace(CallAfter=lambda *_a, **_k: None),
        _return_focus_to_editor=lambda: None,
    )
    frame._menu_updates_allowed = lambda: MainFrame._menu_updates_allowed(frame)
    frame._request_menu_refresh = lambda: None
    event = SimpleNamespace(Skip=lambda: None)
    MainFrame._on_menu_open(frame, event)  # File
    MainFrame._on_menu_open(frame, event)  # Edit, reached by arrowing across
    MainFrame._on_menu_open(frame, event)  # a submenu of Edit
    MainFrame._on_menu_close(frame, event)  # Escape ends the whole loop
    assert frame._menu_updates_allowed()


class _Editor(MenuEditorMixin):
    def _command_to_menu_id_map(self) -> dict[str, int]:
        return {"file.save_all": 4001, "file.close_document": 4002}


def test_menu_editor_keys_items_by_command_id(wx_session_app) -> None:
    """Items are discovered under their command id, the key rename looks up (#2693)."""
    menu = wx.Menu()
    menu.Append(4001, "Save &All")
    menu.Append(4002, "&Close Document")
    menu.Append(4003, "Row With No Command")
    assert _Editor()._discover_menu_items(menu) == [
        ("file.save_all", "Save All"),
        ("file.close_document", "Close Document"),
    ]


def test_studio_recent_books_show_titles_literally_and_carry_a_digit(wx_session_app) -> None:
    from quill.apps.studio_recent_menu import fill_recent_submenu

    frame = wx.Frame(None)
    menu = wx.Menu()
    books = [SimpleNamespace(title="Tom & Jerry", path="a")] + [
        SimpleNamespace(title=f"Book {n}", path=str(n)) for n in range(2, 12)
    ]
    ids = fill_recent_submenu(wx, frame, menu, books, lambda _p: None)
    rows = list(menu.GetMenuItems())
    assert len(ids) == len(rows) == 11
    assert rows[0].GetItemLabelText() == "1 Tom & Jerry"
    assert [mnemonic_of(r.GetItemLabel()) for r in rows[:9]] == list("123456789")
    assert mnemonic_of(rows[9].GetItemLabel()) == ""
    frame.Destroy()


def test_podcast_recently_played_rows_show_titles_literally_with_a_digit(wx_session_app) -> None:
    from quill.ui.main_frame_podcasts import PodcastsMixin

    class _Host:
        _wx = wx
        _podcast_history = SimpleNamespace(
            episodes=[SimpleNamespace(episode_title="Q&A Special", show_title="Ben & Jerry's Pod")]
        )

        def _retain_podcast_menu_ids(self, *_ids: object) -> None:
            return None

        def _play_recent_podcast_entry(self, _entry: object) -> None:
            return None

    outer = wx.Menu()
    frame = wx.Frame(None)
    frame.Bind(wx.EVT_MENU, lambda _e: None)
    PodcastsMixin._append_podcast_recent_submenu(_Host(), outer)  # type: ignore[arg-type]
    (row,) = outer.GetMenuItems()[0].GetSubMenu().GetMenuItems()
    assert row.GetItemLabelText() == "1 Q&A Special (Ben & Jerry's Pod)"
    assert mnemonic_of(row.GetItemLabel()) == "1"
    frame.Destroy()
