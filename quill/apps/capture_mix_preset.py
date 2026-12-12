"""Capture's local preset. Restore a setup for review, never a live recording.

The only stored app identity is a verified executable path and file identity.
The audio source factory checks both again, even when the app is not running.
A process, window, reader or system-wide loopback choice never grants consent
to record another source on a later launch.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core import capture_app_list as apps
from quill.core.capture_devices import restore_selection
from quill.core.demo_pan import PanSettings
from quill.core.demo_recording import MIC_CHANNEL_LABELS
from quill.core.quick_capture import CAPTURE_MODES
from quill.core.storage import read_json, write_json_atomic
from quill.ui.spin_value import spin_value


def _idle(host: Any) -> bool:
    state = vars(host)
    return not (
        state.get("_busy") or state.get("_session") is not None or state.get("_record_starting")
    )


def _number(value: object, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _saved_app(host: Any, row: apps.AppRow, pan: PanSettings) -> dict[str, Any]:
    source = row.source
    verified = apps.pin_app(source)
    if not verified.process_path or not verified.process_file_id:
        raise ValueError("Choose the app again to confirm its identity.")
    return {
        "path": verified.process_path,
        "file_id": verified.process_file_id,
        "included": row.included,
        "level_db": source.level_db,
        "track": source.track,
        "muted": source.source_id in getattr(host, "_capture_muted", set()),
        "pan": pan.sources.get(source.source_id, 0),
    }


def save_mix_preset(host: Any) -> None:
    """Save only the apps chosen by the user, never a list of open programs."""
    if not _idle(host):
        return
    request = host._request()
    pan = getattr(host, "_capture_pan", None) or PanSettings()
    rows = [row for row in host._app_rows if row.included or apps.is_waiting_app(row.source)]
    if any(not apps.is_waiting_app(row.source) for row in rows):
        answer = host._show_message_box(
            "Include these apps in future setups even after they restart? "
            "Capture will verify the same executable before including it. "
            "This can include sound from other windows of the same app. "
            "Choose No to leave the saved preset unchanged.",
            "Save application audio choices",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if answer != wx.YES or not _idle(host):
            return
    try:
        choices = [_saved_app(host, row, pan) for row in rows]
        if len({item["file_id"] for item in choices}) != len(choices):
            raise ValueError("Choose only one instance of each app.")
        mic = host._selected_device(host.mic_device, host._microphones)
        write_json_atomic(
            host._preset,
            {
                "version": 2,
                "mode": request.mode,
                "folder": str(request.folder),
                "microphone": request.microphone and request.mode != "video",
                "microphone_channels": request.microphone_channels,
                "microphone_identity": mic.identity if mic else "",
                "microphone_level": int(spin_value(host.mic_level)),
                "microphone_track": request.microphone_track,
                "microphone_pan": pan.sources.get("microphone", 0),
                "tracks": request.tracks,
                "pan_by_track": pan.by_track,
                "track_pan": {str(key): value for key, value in pan.tracks.items()},
                "apps": choices,
            },
        )
    except (OSError, ValueError) as error:
        host._set_message(f"Could not save the preset. {error}")
        return
    host._set_message(
        "Preset saved. Review the sources before recording. Choose video, screen-reader "
        "audio or All system audio again when needed."
    )


def _restore_app(item: Any) -> apps.AppRow:
    if not isinstance(item, dict):
        raise ValueError
    path, identity = item.get("path"), item.get("file_id")
    level, track = item.get("level_db"), item.get("track")
    if not (
        isinstance(path, str)
        and path
        and isinstance(identity, str)
        and identity
        and type(item.get("included")) is bool
        and type(item.get("muted")) is bool
        and type(level) in (int, float)
        and -60 <= level <= apps.percent_to_db(apps.LEVEL_PERCENT[1])
        and _number(track, 0, 16)
        and _number(item.get("pan"), -100, 100)
    ):
        raise ValueError
    source = apps.waiting_app(path, file_id=identity)
    return apps.AppRow(
        replace(source, level_db=level, track=track),
        included=item["included"],
    )


def _restore_mix(host: Any, saved: dict[str, Any]) -> None:
    sources = {}
    mic_pan = saved.get("microphone_pan")
    if _number(mic_pan, -100, 100):
        sources["microphone"] = mic_pan
    track_pan = saved.get("track_pan")
    tracks = {}
    if isinstance(track_pan, dict):
        for index in range(1, 17):
            pan = track_pan.get(str(index))
            if _number(pan, -100, 100):
                tracks[index] = pan

    choices = saved.get("apps")
    if not isinstance(choices, list):
        host._preset_notice = "Saved apps could not be read. Review Application audio."
        choices = []
    seen: set[str] = set()
    rows: dict[str, apps.AppRow] = {}
    for item in choices:
        try:
            row = _restore_app(item)
        except (OSError, ValueError):
            continue
        key = row.source.source_id
        if key in seen:
            rows.pop(key, None)
            sources.pop(key, None)
            host._capture_muted.discard(key)
            continue
        seen.add(key)
        rows[key] = row
        sources[key] = item["pan"]
        if item["muted"]:
            host._capture_muted.add(key)
    if len(rows) != len(choices):
        host._preset_notice = (
            "Some saved apps could not be verified and were left out. "
            "Review Application audio before recording."
        )
    host._app_rows = list(rows.values())
    host._capture_pan = PanSettings(
        by_track=saved.get("pan_by_track") is True, sources=sources, tracks=tracks
    )


def load_mix_preset(host: Any) -> None:
    """Load once before source discovery. A preset cannot grant broad consent."""
    if not _idle(host):
        return
    host.system_audio.SetValue(False)
    host._capture_muted = set()
    host._capture_pan = PanSettings()
    host._app_rows = []
    host._preset_notice = ""
    host._preset_microphone = ""
    saved = read_json(host._preset, {})
    if not isinstance(saved, dict):
        return
    version = saved.get("version", 1)
    if not _number(version, 1, 2):
        return
    mode = saved.get("mode")
    if mode in CAPTURE_MODES:
        host.mode.SetSelection(CAPTURE_MODES.index(mode))
    host.mic.SetValue(saved.get("microphone") is True and mode != "video")
    channels = list(MIC_CHANNEL_LABELS.values())
    channel = saved.get("microphone_channels")
    if channel in channels:
        host.mic_channels.SetSelection(channels.index(channel))
    folder = saved.get("folder")
    if isinstance(folder, str) and "\x00" not in folder and Path(folder).is_absolute():
        host._folder = Path(folder)
    if version == 1:
        return

    identity = saved.get("microphone_identity")
    if isinstance(identity, str):
        host._preset_microphone = identity
    if _number(saved.get("microphone_level"), 0, 200):
        host.mic_level.SetValue(saved["microphone_level"])
    if _number(saved.get("microphone_track"), 1, 16):
        host.mic_track.SetValue(saved["microphone_track"])
    if saved.get("tracks") in ("mix", "separate", "both"):
        host._capture_tracks = saved["tracks"]
    _restore_mix(host, saved)


def restore_preset_microphone(host: Any) -> None:
    """Resolve a saved choice on initial discovery, never on a later hot-plug."""
    identity = getattr(host, "_preset_microphone", "")
    if not identity or not _idle(host):
        return
    host._preset_microphone = ""
    if host.mic_device.GetSelection() > 0:
        return
    position = restore_selection(host._microphones, ("microphone", identity))
    if position:
        host.mic_device.SetSelection(position)
        host._show_selection()
    elif host.mic.GetValue():
        host._set_message("Saved microphone unavailable. Choose a microphone before recording.")
