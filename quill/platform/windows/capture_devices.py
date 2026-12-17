"""Discover recordable Windows endpoints without opening streams or changing Windows."""

from quill.core.capture_devices import CaptureDevice, DeviceKind, camera_monikers


def discover_capture_devices() -> tuple[list[CaptureDevice], set[DeviceKind]]:
    import subprocess

    from quill.core.demo_recording_ffmpeg import list_cameras_command
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.platform.windows.audio_routing import CAPTURE, list_devices
    from quill.stability.safe_subprocess import run_subprocess_safely

    devices: list[CaptureDevice] = []
    success: set[DeviceKind] = set()
    try:
        devices.extend(
            CaptureDevice("microphone", item.device_id, item.name)
            for item in list_devices(CAPTURE)
            if item.device_id
        )
        success.add("microphone")
    except (OSError, ImportError, RuntimeError, ValueError):
        pass
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        try:
            result = run_subprocess_safely(list_cameras_command(ffmpeg), timeout_seconds=10)
            text = (result.stdout or "") + (result.stderr or "")
            cameras = camera_monikers(text)
            if (
                cameras
                or "alternative name" in text.casefold()
                or "could not enumerate video devices" in text.casefold()
            ):
                devices.extend(cameras)
                success.add("camera")
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            pass
    return devices, success


def default_microphone_id() -> str:
    """The endpoint ID of the Windows default microphone, or ``""``."""
    try:
        from quill.platform.windows.audio_routing import CAPTURE, list_devices

        return next((d.device_id for d in list_devices(CAPTURE) if d.is_default), "")
    except (OSError, ImportError, RuntimeError, ValueError):
        return ""
