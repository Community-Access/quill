"""What the one capture button on the player is, and what it does.

Split out of ``quill/apps/radio.py`` under GATE-11 (extract, never rebaseline)
the day the button stopped meaning one thing. It used to be Record, always,
which meant that while a podcast episode played the player offered to *record*
a file -- an hour of ffmpeg transcoding in real time to obtain a worse copy of
something the publisher was already handing out (reported 2026-08-18: "when
playing a podcast the record button should not be available but perhaps change
it to a download button?").

The decision itself is wx-free and lives in
:func:`quill.core.radio.downloadable.capture_button`; this is the wiring that
reads the player's state, asks it, and applies the answer. Keeping the two
apart is what lets the four states -- Record, Stop Recording, Download, Remove
Download -- be tested without a window.

The button dispatches on that state rather than always toggling recording, so
it can never say Download and then start recording.
"""

from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from quill.core.radio import downloadable
from quill.ui.dialog_contract import set_accessible_name


@lru_cache(maxsize=1)
def _titles(data_dir: Path, revision: tuple[int, int, int]) -> dict[str, str]:
    """Index just the first title per feed for this saved library revision."""
    from quill.core.podcasts.subscriptions import load_library

    titles: dict[str, str] = {}
    for show in load_library(data_dir, strict=True).shows:
        if show.feed_url:
            titles.setdefault(show.feed_url, show.title or "")
    return titles


def _download_group(data_dir: Path, station: Any) -> str:
    """Find the same show folder as Browse, without computing menu counts or alerts."""
    from quill.core.podcasts.subscriptions import library_path
    from quill.core.radio import download_prefs

    feed = str(getattr(station, "homepage", "") or "").strip()
    if (
        not feed
        or download_prefs.kind_of(getattr(station, "source", "")) != download_prefs.FOLDER_PODCASTS
    ):
        return ""
    try:
        stat = library_path(data_dir).stat()
        revision = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
        return _titles(data_dir, revision).get(feed, "")
    except Exception:  # noqa: BLE001 - an unavailable filing hint must never break the button
        return ""


@dataclass
class _Check:
    station: Any
    token: int
    group: str = ""
    downloaded: bool = False
    pending: bool = True
    task: Any = None

    def matches(self, app: Any) -> bool:
        player = app._radio_controller
        return bool(self.token == player.play_token and self.station == player.state.station)


def _show(button: Any, state: downloadable.CaptureButton) -> None:
    if button.GetLabel() != state.label:
        button.SetLabel(state.label)
        set_accessible_name(button, state.name)


def _recording(app: Any) -> bool:
    return bool(getattr(app._radio_recorder, "is_recording", False))


def act(app: Any) -> None:
    """Dispatch the displayed verb and folder. Never guess while a check is pending."""
    from quill.core.paths import app_data_dir
    from quill.core.radio import downloaded_media
    from quill.ui.radio import download_command

    station = app._radio_controller.state.station
    if _recording(app) or not getattr(station, "is_recording", False):
        app.radio_record_toggle()
        return
    check = getattr(app, "_capture_check", None)
    if check is None or not check.matches(app) or check.pending:
        app._announce("Checking for a saved download. Try again in a moment.")
        refresh(app)
        return
    if check.downloaded:
        app._announce(downloaded_media.remove_download(app_data_dir(), station, group=check.group))
    else:
        download_command.download_station(app, station, group=check.group)
    refresh(app)


def refresh(app: Any) -> None:
    """Keep Record and Stop Recording immediate. Coalesce bounded-media checks."""
    from quill.core.paths import app_data_dir
    from quill.core.radio import downloaded_media
    from quill.ui.surface_lifetime import window_is_going

    button = getattr(app, "_record_btn", None)
    if button is None:
        return
    player = app._radio_controller
    station = player.state.station
    recording = _recording(app)
    if recording or not getattr(station, "is_recording", False):
        app._capture_check = None
        _show(button, downloadable.capture_button(station, recording_active=recording))
        return

    check = getattr(app, "_capture_check", None)
    if check is not None and check.matches(app):
        if check.pending and not (check.task and check.task.future.cancelled()):
            return
        check.pending = True
    else:
        check = _Check(copy(station), player.play_token)
        app._capture_check = check
        _show(button, downloadable.capture_button(station))

    def work(**_kwargs: Any) -> tuple[str, bool]:
        data_dir = app_data_dir()
        group = _download_group(data_dir, check.station)
        return group, downloaded_media.is_downloaded(data_dir, check.station, group=group)

    def ready(_op: str, result: tuple[str, bool]) -> None:
        if app._capture_check is not check:
            return
        if (
            window_is_going(button)
            or app._record_btn is not button
            or _recording(app)
            or not check.matches(app)
        ):
            app._capture_check = None
            return
        check.group, check.downloaded = result
        check.task = None
        check.pending = False
        _show(button, downloadable.capture_button(station, downloaded=check.downloaded))

    def failed(_op: str, _error: BaseException) -> None:
        if app._capture_check is check:
            app._capture_check = None

    try:
        check.task = app._task_manager.submit(
            "radio-capture-download", work, on_success=ready, on_failure=failed
        )
    except RuntimeError as exc:  # shutdown may already have stopped the executor
        failed("", exc)
