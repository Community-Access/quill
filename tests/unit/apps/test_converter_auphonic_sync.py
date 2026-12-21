"""#2200 PR 4 through the Converter's real entry points: the Sync Tracks length
warning in the confirmation, and the More Auphonic Options track-files choice.

The window host, fake client and scripted dialogs are the ones the other
Converter Auphonic tests use; no network, no token, no upload.
"""

# ruff: noqa: F811 -- pytest fixtures imported from the shared Converter Auphonic tests

from __future__ import annotations

from pathlib import Path

import wx

from quill.apps import converter_auphonic
from quill.core.publish import auphonic_credit
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_tracks import MasterSettings, MultitrackPlan, TrackPlan
from quill.ui import converter_auphonic_options_dialog as options_ui
from tests.unit.apps.test_converter_auphonic import (  # noqa: F401
    _answer,
    env,
    wx_app,
)


def _choices(files: list[Path], *, sync: bool | None) -> AuphonicChoices:
    plan = MultitrackPlan(tuple(TrackPlan(p.stem) for p in files), MasterSettings(sync_tracks=sync))
    return AuphonicChoices(mode=MULTITRACK, title="Panel", tracks=plan, track_files=tuple(files))


def test_a_short_track_is_warned_about_in_the_confirmation_before_anything_is_sent(
    env,
    monkeypatch,
) -> None:
    host, files = env["host"], env["files"]
    lengths = {"host.wav": 900.0, "guest.wav": 30.0}
    monkeypatch.setattr(auphonic_credit, "probe_seconds", lambda path: lengths[path.name])
    shown = _answer(monkeypatch, (_choices(files, sync=True), "tok", False, ""), confirmed=False)
    host.process_with_auphonic()
    (text,) = shown
    assert text.index("Before you send") < text.index("multitrack production")
    assert "guest (30 seconds)" in text and "about 70 seconds" in text
    assert host.exclusive  # measured off the UI thread, like the file check
    assert env["client"].calls == []  # declined: nothing was contacted


def test_no_measuring_and_no_warning_when_sync_is_not_asked_for(
    env,
    monkeypatch,
) -> None:
    host, files = env["host"], env["files"]

    def boom(_path: Path) -> float:
        raise AssertionError("lengths are only measured for Sync Tracks")

    monkeypatch.setattr(auphonic_credit, "probe_seconds", boom)
    for sync in (None, False):
        shown = _answer(
            monkeypatch, (_choices(files, sync=sync), "tok", False, ""), confirmed=False
        )
        host.process_with_auphonic()
        assert "Before you send" not in shown[0]


def test_a_long_enough_set_of_tracks_gets_no_warning(env, monkeypatch) -> None:
    host, files = env["host"], env["files"]
    monkeypatch.setattr(auphonic_credit, "probe_seconds", lambda _path: 600.0)
    shown = _answer(monkeypatch, (_choices(files, sync=True), "tok", False, ""), confirmed=False)
    host.process_with_auphonic()
    assert "Before you send" not in shown[0]


def test_the_track_files_choice_is_for_multitrack_and_comes_back_in_the_choices(wx_app) -> None:
    from quill.core.publish.auphonic_options import CustomProcessing

    def build(multitrack: bool, zip_kind: str = "") -> options_ui.AuphonicMoreDialog:
        return options_ui.AuphonicMoreDialog(
            None,
            custom=CustomProcessing(),
            second_format="",
            transcript=False,
            language="en",
            tracks_zip=zip_kind,
            multitrack=multitrack,
        )

    dialog = build(True, "wav.zip")
    try:
        assert dialog._tracks.IsEnabled()
        assert dialog.track_files() == "wav.zip"
        dialog._tracks.SetSelection(dialog._tracks.keys.index("flac.zip"))
        assert dialog.track_files() == "flac.zip"
        assert dialog._tracks.GetHelpText()  # F1 sentence is authored inline
    finally:
        dialog.Destroy()
    dialog = build(False, "wav.zip")
    try:
        assert not dialog._tracks.IsEnabled()
        assert dialog.track_files() == ""  # a separate production never asks for it
    finally:
        dialog.Destroy()


def test_edit_more_keeps_the_choice_on_ok_and_drops_it_on_cancel(wx_app) -> None:
    extras = AuphonicChoices(mode=MULTITRACK, output_format="mp3")

    def pick(dialog: wx.Dialog, title: str) -> int:
        dialog._tracks.SetSelection(dialog._tracks.keys.index("flac.zip"))
        return wx.ID_OK

    kept = options_ui.edit_more(None, extras, pick)
    assert kept.tracks_zip == "flac.zip"
    cancelled = options_ui.edit_more(None, extras, lambda _d, _t: wx.ID_CANCEL)
    assert cancelled.tracks_zip == ""
    assert converter_auphonic  # the module the Converter window mixes in
