"""Behaviour of Split Selected Track Channels and Preview Selected Tracks.

Both run their ffmpeg work on the shared task manager (GATE-40: no raw thread in
quill/ui). The manager is replaced by a ``_Deferred`` stand-in that records the job
so a test can run it, cancel it first, or make it fail -- the three branches each
window has to get right. ffmpeg itself is never started.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.audio.multitrack_mix import LocalMixError
from quill.ui import converter_auphonic_channel_split as split_ui
from quill.ui import converter_auphonic_local_preview as preview_ui


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    return wx_session_app


class _Deferred:
    """A task-manager ``submit`` that holds the job until the test runs it."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, dict[str, Any]]] = []

    def __call__(self, name, func, **callbacks):  # noqa: ANN001
        self.jobs.append((name, func, callbacks))

    def run(self) -> None:
        name, func, callbacks = self.jobs.pop(0)
        on_progress = callbacks.get("on_progress")

        def report(payload: Any) -> None:
            if on_progress is not None:
                on_progress("id", payload)

        try:
            result = func(cancellation_token=None, operation_id="id", progress_callback=report)
        except Exception as error:  # noqa: BLE001 - the manager's own failure path
            callbacks["on_failure"]("id", error)
        else:
            callbacks["on_success"]("id", result)


# -- Split Selected Track Channels ----------------------------------------------------------


def _split_dialog(tmp_path: Path, submit: _Deferred):
    said: list[str] = []
    source = tmp_path / "interview.wav"
    source.write_bytes(b"RIFF")
    dialog = split_ui.ChannelSplitDialog(None, "ffmpeg.exe", source, said.append, submit=submit)
    return dialog, said


def test_split_runs_on_the_task_manager_and_offers_the_files(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    folder = tmp_path / "QUILL channel split-1"
    folder.mkdir()
    files = (folder / "Channel 01.wav", folder / "Channel 02.wav")

    def fake_split(ffmpeg, source, *, cancel, on_progress):  # noqa: ANN001
        on_progress("Splitting channel 1 of 2.")
        return files

    monkeypatch.setattr(split_ui, "split_channels", fake_split)
    submit = _Deferred()
    dialog, said = _split_dialog(tmp_path, submit)
    try:
        dialog.begin()
        assert [name for name, _f, _c in submit.jobs] == ["converter-auphonic-channel-split"]
        assert not dialog._split.IsEnabled() and dialog._stop.IsEnabled()
        dialog.begin()  # a second press while running starts nothing
        assert len(submit.jobs) == 1
        submit.run()
        assert dialog.files == files
        assert said == [
            "Inspecting the selected track's channels.",
            "Splitting channel 1 of 2.",
            "Saved 2 mono tracks.",
        ]
        assert dialog._add.IsEnabled() and not dialog._stop.IsEnabled()
        assert "Saved 2 mono tracks in" in dialog._status.GetValue()
    finally:
        dialog.Destroy()


def test_stopping_a_split_cancels_the_work_and_says_so_once(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    seen: dict[str, Any] = {}

    def fake_split(ffmpeg, source, *, cancel, on_progress):  # noqa: ANN001
        seen["cancelled"] = cancel.is_cancelled()
        raise LocalMixError("Split stopped. Nothing was saved.")

    monkeypatch.setattr(split_ui, "split_channels", fake_split)
    submit = _Deferred()
    dialog, said = _split_dialog(tmp_path, submit)
    try:
        dialog.begin()
        dialog.stop()
        assert not dialog._stop.IsEnabled()
        submit.run()
        assert seen["cancelled"] is True
        assert dialog.files == ()
        assert said[-2] == "Stopping the channel split."
        assert said[-1].endswith("Split stopped. Nothing was saved.")
        assert dialog._split.IsEnabled() and not dialog._add.IsEnabled()
    finally:
        dialog.Destroy()


def test_a_failed_split_is_said_and_the_button_works_again(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    def fake_split(ffmpeg, source, *, cancel, on_progress):  # noqa: ANN001
        raise LocalMixError("Splitting needs one readable audio stream.")

    monkeypatch.setattr(split_ui, "split_channels", fake_split)
    submit = _Deferred()
    dialog, said = _split_dialog(tmp_path, submit)
    try:
        dialog.begin()
        submit.run()
        assert said[-1].endswith("Splitting needs one readable audio stream.")
        assert dialog._status.GetValue() == said[-1]
        assert dialog._split.IsEnabled() and not dialog._stop.IsEnabled()
    finally:
        dialog.Destroy()


def test_a_split_that_ends_after_the_window_closed_says_nothing(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(split_ui, "split_channels", lambda *a, **k: (tmp_path / "Channel 01.wav",))
    submit = _Deferred()
    dialog, said = _split_dialog(tmp_path, submit)
    try:
        dialog.begin()
        dialog._closed = True
        dialog.stop()
        submit.run()
        assert dialog.files == ()
        assert said == ["Inspecting the selected track's channels.", "Stopping the channel split."]
    finally:
        dialog.Destroy()


def test_split_buttons_have_their_own_access_keys(wx_app, tmp_path: Path) -> None:
    dialog, _said = _split_dialog(tmp_path, _Deferred())
    try:
        labels = [b.GetLabel() for b in (dialog._split, dialog._stop, dialog._add)]
        letters = [label[label.index("&") + 1].lower() for label in labels]
        assert len(set(letters)) == len(letters), labels
    finally:
        dialog.Destroy()


# -- Preview Selected Tracks ----------------------------------------------------------------


def _preview_dialog(tmp_path: Path, submit: _Deferred):
    said: list[str] = []
    track = SimpleNamespace(track_id="host")
    dialog = preview_ui.LocalTrackPreview(
        None, "ffmpeg.exe", (tmp_path / "host.wav",), (track,), said.append, submit=submit
    )
    return dialog, said


@pytest.fixture()
def no_sound(monkeypatch):
    played: list[Path] = []
    monkeypatch.setattr(preview_ui, "play_wav", played.append)
    monkeypatch.setattr(preview_ui, "stop_wav", lambda: played.append(None))
    return played


def test_preview_renders_on_the_task_manager_then_plays_and_cleans_up(
    wx_app, tmp_path: Path, monkeypatch, no_sound
) -> None:
    def fake_render(ffmpeg, paths, tracks, output, *, cancel):  # noqa: ANN001
        output.write_bytes(b"RIFF")
        return ["Pan is approximate."]

    monkeypatch.setattr(preview_ui, "render_selection", fake_render)
    submit = _Deferred()
    dialog, said = _preview_dialog(tmp_path, submit)
    try:
        dialog.start()
        assert [name for name, _f, _c in submit.jobs] == ["converter-auphonic-local-preview"]
        folder = dialog._folder
        submit.run()
        assert no_sound == [folder / "sample.wav"]
        assert said == ["Preparing the local preview.", "Playing the local preview."]
        assert "Pan is approximate." in dialog._details.GetValue()
        dialog.stop()
        assert not folder.exists()
        assert dialog._play.IsEnabled() and not dialog._stop.IsEnabled()
    finally:
        dialog._closed = True
        dialog.stop()
        dialog.Destroy()


def test_stopping_a_preview_while_it_renders_removes_the_sample_silently(
    wx_app, tmp_path: Path, monkeypatch, no_sound
) -> None:
    def fake_render(ffmpeg, paths, tracks, output, *, cancel):  # noqa: ANN001
        assert cancel.is_cancelled()
        output.write_bytes(b"RIFF")
        raise LocalMixError("Preview stopped.")

    monkeypatch.setattr(preview_ui, "render_selection", fake_render)
    submit = _Deferred()
    dialog, said = _preview_dialog(tmp_path, submit)
    try:
        dialog.start()
        folder = dialog._folder
        dialog.stop()
        submit.run()
        assert not folder.exists()
        assert no_sound == []
        assert said == ["Preparing the local preview."]
        assert dialog._play.IsEnabled()
    finally:
        dialog.Destroy()


def test_a_failed_preview_is_said_once_and_leaves_nothing_behind(
    wx_app, tmp_path: Path, monkeypatch, no_sound
) -> None:
    def fake_render(ffmpeg, paths, tracks, output, *, cancel):  # noqa: ANN001
        output.write_bytes(b"RIFF")
        raise LocalMixError("Choose at least one track to hear.")

    monkeypatch.setattr(preview_ui, "render_selection", fake_render)
    submit = _Deferred()
    dialog, said = _preview_dialog(tmp_path, submit)
    try:
        dialog.start()
        folder = dialog._folder
        submit.run()
        assert len(said) == 2 and said[0] == "Preparing the local preview."
        assert said[1].endswith("Choose at least one track to hear.")
        assert not folder.exists()
        assert no_sound == []
        assert dialog._play.IsEnabled() and not dialog._stop.IsEnabled()
    finally:
        dialog.Destroy()


def test_a_preview_that_ends_after_the_window_closed_is_removed_unheard(
    wx_app, tmp_path: Path, monkeypatch, no_sound
) -> None:
    def fake_render(ffmpeg, paths, tracks, output, *, cancel):  # noqa: ANN001
        output.write_bytes(b"RIFF")
        return []

    monkeypatch.setattr(preview_ui, "render_selection", fake_render)
    submit = _Deferred()
    dialog, said = _preview_dialog(tmp_path, submit)
    try:
        dialog.start()
        folder = dialog._folder
        dialog._closed = True
        dialog.stop()
        submit.run()
        assert not folder.exists()
        assert no_sound == []
        assert said == ["Preparing the local preview."]
    finally:
        dialog.Destroy()
