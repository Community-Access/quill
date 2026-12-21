"""#2183 / #2185 through the real history window and the host's handlers.

The window is built in memory, never shown modally; the host's helpers run on an
inline thread against the shared local fake. No network, no token.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import wx

from quill.apps import converter_auphonic, converter_auphonic_history
from quill.core.publish.auphonic_history import HistoryEntry, load_history, save_history
from quill.ui import converter_auphonic_history_dialog as history_ui
from tests.unit.core.auphonic_fake import DONE, FakeAuphonic, auphonic_fake  # noqa: F401, F811
from tests.wx_session import patch_call_after, shared_wx_app


@pytest.fixture()
def wx_app():
    app = shared_wx_app()
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    yield app
    app.Destroy()


class _NowThread:
    def __init__(self, target: Any = None, **_k: Any) -> None:
        self._target = target

    def start(self) -> None:
        self._target()


@pytest.fixture()
def host(
    monkeypatch: pytest.MonkeyPatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
    tmp_path: Path,
):
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "tok")
    monkeypatch.setattr(converter_auphonic_history.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    return auphonic_fake


def _dialog(entries: list[HistoryEntry], **kwargs: Any) -> Any:
    said: list[str] = []
    args: dict[str, Any] = {
        "refresh": lambda _d: None,
        "open_folder": lambda _e: "",
        "remove": lambda _e: None,
        "announce": said.append,
    }
    args.update(kwargs)
    dialog = history_ui.AuphonicHistoryDialog(None, entries, **args)
    dialog.said = said
    return dialog


def _entry(uuid: str = "Fake1", **kw: Any) -> HistoryEntry:
    return HistoryEntry(uuid, "Talk", **kw)


# -- the report ----------------------------------------------------------------------


def test_the_report_button_reads_once_keeps_it_and_shows_it_in_details(
    wx_app, host: FakeAuphonic, tmp_path: Path
) -> None:
    store = tmp_path / "h.json"
    save_history(store, [_entry()])
    host.productions["Fake1"] = type(
        "P", (), {"uuid": "Fake1", "body": {}, "polls": 1, "uploads": [], "started": True}
    )()
    host.detail_extra = {"length": 120, "warnings": ["Quiet."]}
    dialog = _dialog(
        load_entries := [_entry()],
        report=lambda entry, deliver: converter_auphonic_history.start_report(
            store, entry, deliver
        ),
    )
    try:
        dialog.show_report()
        assert "Production report:" in dialog._details.GetValue()
        assert "  Quiet." in dialog._details.GetValue()
        assert dialog.said[-1].startswith("Report for Talk: Status: finished")
        assert load_history(store)[0].report  # kept for next time
        reads = len([r for r in host.requests if r.path == "/production/Fake1.json"])
        dialog.show_report()  # the kept one: no second request
        assert len([r for r in host.requests if r.path == "/production/Fake1.json"]) == reads
    finally:
        dialog.Destroy()
    assert load_entries[0].report


def test_a_report_that_cannot_be_read_is_said_not_raised(
    wx_app, host: FakeAuphonic, tmp_path
) -> None:
    host.fail("GET", r"/production/Fake1\.json", 500, "Server error")
    dialog = _dialog(
        [_entry()],
        report=lambda e, d: converter_auphonic_history.start_report(tmp_path / "h.json", e, d),
    )
    try:
        dialog.show_report()
        assert dialog.said[-1].startswith("Could not read the report:")
        assert not dialog._entries[0].report
    finally:
        dialog.Destroy()


def test_an_unfinished_production_report_is_shown_but_not_kept(
    wx_app, host: FakeAuphonic, tmp_path: Path
) -> None:
    store = tmp_path / "h.json"
    save_history(store, [_entry()])
    host.productions["Fake1"] = type(
        "P", (), {"uuid": "Fake1", "body": {}, "polls": 0, "uploads": [], "started": True}
    )()
    host.processing_polls = 5
    dialog = _dialog(
        [_entry()],
        report=lambda e, d: converter_auphonic_history.start_report(store, e, d),
    )
    try:
        dialog.show_report()
        assert dialog._entries[0].report[0].startswith("Status: not finished yet")
        assert load_history(store)[0].report == []
    finally:
        dialog.Destroy()


# -- Load Older ----------------------------------------------------------------------


def _account(host: FakeAuphonic, count: int) -> None:
    host.account_productions = [(f"P{n:03d}", f"Show {n}", DONE) for n in range(count)]


def test_load_older_waits_for_a_refresh_then_pages_100_at_a_time(
    wx_app, host: FakeAuphonic, tmp_path: Path
) -> None:
    store = tmp_path / "h.json"
    dest = tmp_path / "dest"
    _account(host, 230)
    dialog = _dialog(
        [],
        refresh=lambda d: converter_auphonic_history.start_history_refresh(store, dest, d),
        load_older=lambda off, d: converter_auphonic_history.start_load_older(store, dest, off, d),
    )
    try:
        assert not dialog._older_btn.IsEnabled()
        dialog.older()
        assert dialog.said[-1].startswith("Refresh from Auphonic first")
        dialog.refresh()
        assert len(dialog.entries()) == 100 and dialog._older_btn.IsEnabled()
        dialog.older()
        assert len(dialog.entries()) == 200
        assert dialog.said[-1] == "Loaded 100 older: 100 productions added to the list."
        dialog.older()
        assert len(dialog.entries()) == 230 and not dialog._older_btn.IsEnabled()
        assert len(load_history(store)) == 230
        gets = [r.url for r in host.requests if r.url.endswith(("offset=100", "offset=200"))]
        assert len(gets) == 2
    finally:
        dialog.Destroy()


def test_load_older_with_nothing_older_says_so(wx_app, host: FakeAuphonic, tmp_path: Path) -> None:
    _account(host, 100)
    store = tmp_path / "h.json"
    dialog = _dialog(
        [],
        refresh=lambda d: converter_auphonic_history.start_history_refresh(store, tmp_path, d),
        load_older=lambda off, d: converter_auphonic_history.start_load_older(
            store, tmp_path, off, d
        ),
    )
    try:
        dialog.refresh()
        assert dialog._older_btn.IsEnabled()  # a full page: there may be more
        dialog.older()
        assert dialog.said[-1] == "There are no older productions."
        assert not dialog._older_btn.IsEnabled()
    finally:
        dialog.Destroy()


def test_load_older_without_a_token_asks_nobody(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "")
    got: list[Any] = []
    converter_auphonic_history.start_load_older(
        tmp_path / "h.json", tmp_path, 100, lambda *a: got.append(a)
    )
    assert got[0][0] is None and "none is stored" in got[0][1]


# -- download one file ---------------------------------------------------------------------


def _finished(host: FakeAuphonic, formats: list[str]) -> None:
    host.productions["Fake1"] = type(
        "P",
        (),
        {
            "uuid": "Fake1",
            "body": {"output_files": [{"format": f} for f in formats]},
            "polls": 1,
            "uploads": [],
            "started": True,
        },
    )()


def test_pick_a_file_then_save_it_as_without_replacing_anything(
    wx_app, host: FakeAuphonic, tmp_path: Path
) -> None:
    _finished(host, ["mp3", "flac"])
    target = tmp_path / "mine" / "episode.flac"
    target.parent.mkdir()
    target.write_bytes(b"precious")
    asked: dict[str, Any] = {}

    def choose_file(_parent: Any, labels: list[str]) -> int:
        asked["labels"] = labels
        return 1

    def choose_target(_parent: Any, folder: str, name: str) -> str:
        asked["name"] = name
        return str(target)

    dialog = _dialog(
        [_entry()],
        list_files=converter_auphonic_history.start_file_list,
        save_file=converter_auphonic_history.start_file_save,
        choose_file=choose_file,
        choose_target=choose_target,
    )
    try:
        dialog.download_file()
        assert asked["labels"] == ["Fake1.mp3 (mp3)", "Fake1.flac (flac)"]
        assert asked["name"] == "Fake1.flac"
        assert target.read_bytes() == b"precious"
        assert (tmp_path / "mine" / "episode (2).flac").read_bytes() == b"fake-audio-bytes"
        assert "was already there, so it was not replaced" in dialog.said[-1]
    finally:
        dialog.Destroy()


def test_cancelling_either_picker_downloads_nothing(wx_app, host: FakeAuphonic, tmp_path) -> None:
    _finished(host, ["mp3"])
    saves: list[Any] = []
    dialog = _dialog(
        [_entry()],
        list_files=converter_auphonic_history.start_file_list,
        save_file=lambda *a: saves.append(a),
        choose_file=lambda _p, _l: None,
        choose_target=lambda *_a: "",
    )
    try:
        dialog.download_file()
        assert dialog.said[-1] == "Nothing was downloaded." and not saves
        dialog._choose_file = lambda _p, _l: 0
        dialog.download_file()
        assert dialog.said[-1] == "Nothing was downloaded." and not saves
    finally:
        dialog.Destroy()


def test_a_production_still_processing_has_no_files_to_pick(
    wx_app, host: FakeAuphonic, tmp_path: Path
) -> None:
    host.productions["Fake1"] = type(
        "P", (), {"uuid": "Fake1", "body": {}, "polls": 0, "uploads": [], "started": True}
    )()
    host.processing_polls = 3
    dialog = _dialog([_entry()], list_files=converter_auphonic_history.start_file_list)
    try:
        dialog.download_file()
        assert dialog.said[-1] == "Auphonic has no files for this production yet."
    finally:
        dialog.Destroy()


# -- the window ------------------------------------------------------------------------


def test_new_buttons_have_help_distinct_access_keys_and_dim_without_their_action(wx_app) -> None:
    dialog = _dialog([_entry()])
    try:
        buttons = (dialog._older_btn, dialog._report_btn, dialog._file_btn)
        assert all(b.GetHelpText() for b in buttons)
        assert not any(b.IsEnabled() for b in buttons)  # no action supplied: dimmed
        labels = [
            b.GetLabel()
            for b in dialog.GetChildren()
            if isinstance(b, (wx.Button, wx.StaticText)) and "&" in b.GetLabel()
        ]
        keys = [label.split("&")[1][0].lower() for label in labels]
        assert len(keys) == len(set(keys)), keys
    finally:
        dialog.Destroy()


def test_the_real_runner_reads_a_report_only_for_the_real_client(monkeypatch) -> None:
    from quill.core.publish import auphonic_run
    from quill.core.publish.auphonic_report import fetch_report

    assert converter_auphonic._report_reader() is fetch_report
    monkeypatch.setattr(auphonic_run, "_default_client", lambda: object())
    assert converter_auphonic._report_reader() is None
