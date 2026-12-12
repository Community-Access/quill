"""Privacy-first plans for the lightweight recorder; no UI or process calls."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from quill.core.capture_window_group import PAIR_CANVAS, WindowGroup, WindowIdentity, WindowPair
from quill.core.demo_recording import SOUND_FORMATS, CameraSetup, DemoPlan, SoundFormat, SoundSource
from quill.core.mic_processing import MicProcessing
from quill.core.studio_capture import CaptureTarget

CaptureMode = Literal["audio", "video", "both"]


CAPTURE_MODES = ("audio", "video", "both")


@dataclass(frozen=True)
class QuickCaptureRequest:
    mode: CaptureMode
    folder: Path
    target: CaptureTarget | None = None
    microphone: bool = False
    #: Every app included in the recording (Capture PRD, Audio Sources).
    application_audio: tuple[SoundSource, ...] = ()
    reader_audio: SoundSource | None = None
    window: WindowIdentity | None = None
    group: WindowGroup | None = None
    camera_device: str = ""
    camera_mirrored: bool = False
    pair: WindowPair | None = None
    pair_requested: bool = False
    microphone_device: str = ""
    microphone_endpoint: str = ""
    camera_selector: str = ""
    require_named_microphone: bool = False
    #: "mix" (both inputs mixed), "1" or "2" (MX-185, drop.md G2).
    microphone_channels: str = "mix"
    #: Gain, high-pass, gate, compressor and limiter (drop.md G1).
    microphone_processing: MicProcessing | None = None
    #: How loud the microphone is in the recording, in dB (0 is as it comes in).
    microphone_level_db: float = 0.0
    #: "mix", "separate" or "both" (quill.core.demo_tracks); Preferences > File format.
    tracks: str = "mix"
    #: The microphone's track number when tracks are separate (apps carry theirs).
    microphone_track: int = 1
    #: The file format of a sound-only recording (drop.md G9); a picture is MP4.
    sound_format: SoundFormat = "m4a"
    #: Preferences > Experimental: one window, an app's windows, two windows.
    window_recording: bool = False
    # A separate, explicitly reviewed choice. Never infer it from a missing PID.
    system_audio: bool = False


def system_source() -> SoundSource:
    """Use the recorder's system loopback, excluding the recorder process tree."""
    return SoundSource("system", "All system audio", "system", enabled=True)


def build_plan(request: QuickCaptureRequest, *, recorder_pid: int) -> DemoPlan:
    """Return a recorder plan or refuse rather than widen its capture scope."""
    if request.mode not in ("audio", "video", "both"):
        raise ValueError("Choose audio, video, or both.")
    picture = request.mode != "audio"
    sound = request.mode != "video"
    target = request.target if picture else None
    camera_name = request.camera_device.strip() if picture else ""
    camera = CameraSetup(
        enabled=bool(camera_name),
        device=camera_name,
        mirrored=request.camera_mirrored,
        face_alerts=False,
        selector=request.camera_selector if camera_name else "",
    )
    if picture and request.pair_requested and request.pair is None:
        raise ValueError("Choose two different windows for the left and right slots.")
    if picture and target is None and not camera.enabled:
        raise ValueError("Choose a screen or camera first.")
    isolated = (
        target is not None
        and target.kind == "window"
        and request.window is not None
        and request.window.hwnd == target.window_handle
        and request.window.pid == target.process_id
        and bool(request.window.image_path)
        and request.window.created > 0
    )
    if (
        request.group is not None
        and picture
        and (not isolated or request.window not in request.group.windows)
    ):
        raise ValueError("The app group does not include the selected window.")
    pair = request.pair if picture else None
    if pair is not None and (
        not isolated
        or request.window != pair.left
        or request.group is not None
        or any(window.pid == recorder_pid for window in pair.windows)
    ):
        raise ValueError("Review both windows again. No other source will be substituted.")
    if target is not None and not (target.kind in ("display", "desktop") or isolated):
        raise ValueError(
            "Private window recording is not available in this build. "
            "No other source will be substituted."
        )
    sources: list[SoundSource] = []
    if sound and request.microphone:
        if request.require_named_microphone and not request.microphone_endpoint:
            raise ValueError("Choose a named microphone, or turn off Include microphone.")
        sources.append(
            SoundSource(
                "microphone",
                request.microphone_device or "Microphone",
                "microphone",
                enabled=True,
                device=request.microphone_device,
                endpoint_id=request.microphone_endpoint,
                strict_endpoint=bool(request.microphone_endpoint),
                channel_mode=request.microphone_channels
                if request.microphone_channels in ("mix", "1", "2")
                else "mix",
                processing=request.microphone_processing,
                level_db=request.microphone_level_db,
                track=request.microphone_track,
            )
        )
    if sound and request.system_audio:
        if request.application_audio or request.reader_audio is not None:
            raise ValueError("Choose either All system audio or individual audio sources.")
        sources.append(system_source())
    if sound:
        for picked, kind in (
            *((app, "application") for app in request.application_audio),
            (request.reader_audio, "screen_reader"),
        ):
            if picked is None:
                continue
            if (
                picked.kind != kind
                or not picked.enabled
                or picked.process_id <= 0
                or picked.process_id == recorder_pid
                or not picked.process_name.strip()
                or picked.process_created is None
            ):
                raise ValueError("That audio source is not a verified individual process.")
            if any(source.process_id == picked.process_id for source in sources):
                raise ValueError("The same audio process cannot be included twice.")
            sources.append(replace(picked, follow_restarts=False))
        if not sources:
            raise ValueError("Choose a microphone or a specific audio source.")
    return DemoPlan(
        target_kind="window"
        if isolated
        else ("display" if target and target.kind == "display" else "desktop"),
        window_handle=target.window_handle if isolated and target else 0,
        process_id=target.process_id if isolated and target else 0,
        application=target.application if isolated and target else "",
        isolated_window=isolated,
        isolated_group=isolated and request.group is not None,
        isolated_pair=pair is not None,
        target_label=(
            f"Two windows: left {pair.left_label}; right {pair.right_label}"
            if pair
            else target.label
            if target
            else (camera.device or "Audio only")
        ),
        bounds=(0, 0, *PAIR_CANVAS) if pair else target.bounds if target else (0, 0, 0, 0),
        folder=str(request.folder),
        display_device=target.device if target else "",
        display_bounds=target.bounds if target and target.kind == "display" else (0, 0, 0, 0),
        target_identity=target.label if target else "",
        screen=target is not None,
        camera=camera,
        sources=tuple(sources),
        studio_process_id=recorder_pid,
        silent_track=False,
        sound_format=request.sound_format if request.sound_format in SOUND_FORMATS else "m4a",
        tracks=request.tracks if request.tracks in ("mix", "separate", "both") else "mix",
        countdown=0,
        do_not_disturb=False,
    )
