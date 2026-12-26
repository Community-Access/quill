"""Book Catalogs promises only what it does (owner decision 2026-12-25, issue #5193).

An added catalogue was stored and listed but never searched, so the window no
longer offers to add one; one added earlier stays harmless and says so. A
built-in switched off here is left out of the search, as the window says.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.library import catalogs as catalogs_module  # noqa: E402


@pytest.fixture
def app():
    try:
        application = shared_wx_app()
    except Exception:  # pragma: no cover - no display
        pytest.skip("wx cannot initialize in this environment")
    yield application


def _stored(data_dir: Path) -> None:
    current = catalogs_module.load(data_dir)
    catalogs_module.add(current, name="Mine", url="https://opds.example/feed")
    catalogs_module.save(data_dir, current)


def _labels(window) -> list[str]:
    return [c.GetLabel() for c in window.GetChildren() if isinstance(c, wx.Button)]


def test_the_window_offers_no_add_and_says_what_it_does(app, tmp_path: Path) -> None:
    from quill.ui.app_context_help import ensure_help_provider
    from quill.ui.library_catalogs_dialog import PURPOSE, LibraryCatalogsDialog

    ensure_help_provider(wx)  # without one, SetHelpText stores nothing
    host = LibraryCatalogsDialog(None, data_dir=tmp_path)
    try:
        labels = _labels(host.dialog)
        assert not any("Add" in label for label in labels)
        assert host.dialog.GetHelpText() == PURPOSE
        assert "not available yet" in PURPOSE
        texts = [c.GetLabel() for c in host.dialog.GetChildren() if isinstance(c, wx.StaticText)]
        assert PURPOSE in texts and not any("can be added" in t for t in texts)
        helped = [c for c in host.dialog.GetChildren() if isinstance(c, (wx.Button, wx.ListBox))]
        assert all(c.GetHelpText() for c in helped)
    finally:
        host.dialog.Destroy()


def test_a_catalog_added_earlier_says_it_is_not_searched_and_can_be_removed(
    app, tmp_path: Path
) -> None:
    from quill.ui.library_catalogs_dialog import LibraryCatalogsDialog

    _stored(tmp_path)
    said: list[str] = []
    host = LibraryCatalogsDialog(None, data_dir=tmp_path, announce=said.append)
    try:
        rows = list(host._list.GetStrings())
        assert (
            rows[-1] == "Mine -- added earlier, not searched: adding catalogs is not available yet"
        )
        host._list.SetSelection(len(rows) - 1)
        host._sync_buttons()
        assert not host._toggle_btn.IsEnabled()  # switching it would change nothing
        assert host.toggle_selected() is False
        assert host._remove_btn.IsEnabled()
        assert host.remove_selected() is True
        assert said[-1] == "Removed Mine."
        assert [c.id for c in catalogs_module.load(tmp_path)] == list(
            catalogs_module.BUILTIN_CATALOGS
        )
    finally:
        host.dialog.Destroy()


def _library(tmp_path: Path, seen: list[tuple[str, ...]], said: list[str]):
    from quill.ui.library_dialog import LibraryDialog

    def fake_search(query, *, sources, safe_mode=False, catalogs=None):
        seen.append(tuple(sources))
        return []

    data_dir = tmp_path / "data"
    return data_dir, LibraryDialog(
        None,
        dest_dir=data_dir / "library",
        data_dir=data_dir,
        search_fn=fake_search,
        download_fn=lambda *a, **k: data_dir,
        announce=said.append,
    )


def test_a_switched_off_builtin_is_left_out_of_the_search(app, tmp_path, monkeypatch) -> None:
    from quill.ui import library_dialog as mod

    monkeypatch.setattr(mod, "_dispatch", lambda fn: fn())
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch)
    seen: list[tuple[str, ...]] = []
    said: list[str] = []
    data_dir, dlg = _library(tmp_path, seen, said)
    try:
        current = catalogs_module.load(data_dir)
        catalogs_module.remove(current, "standard-ebooks")  # a built-in: switched off
        catalogs_module.save(data_dir, current)
        dlg.query.SetValue("austen")
        dlg.source.SetSelection(0)  # Everywhere free
        dlg._on_search(None)
        assert seen and "standard-ebooks" not in seen[-1] and "gutenberg" in seen[-1]

        seen.clear()
        dlg.source.SetSelection(2)  # Standard Ebooks alone
        dlg._on_search(None)
        assert seen == []
        assert said[-1] == "That catalog is switched off. Switch it on with Catalogs (Alt+G)."
    finally:
        dlg.Destroy()
