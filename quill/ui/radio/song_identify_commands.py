"""Identify This Song: the command, its menu row, and the wiring to a worker.

The pipeline and every sentence live in :mod:`quill.core.radio.song_recognition`;
this module only gathers what that needs from the running app -- the key, fpcalc,
and a sample from the buffer -- and speaks the answer when it comes back.

Order matters, and it is the order a listener can act on: no key first (the one
step they must take by hand), then no fpcalc, then nothing playing or the wrong
engine, and only then any audio. Every refusal is a sentence; nothing here can
fail silently, because a key that does nothing is indistinguishable from a
broken one.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any

from quill.core.radio.recognition_sample import CaptureStatus, prepare_sample

#: ``(command id, palette title)``.
COMMAND_ID = "radio.identify_song"
PALETTE_TITLE = "Internet Radio: Identify This Song"


def append_menu_item(host: Any, menu: Any, wx: Any) -> Any:
    """Identify This Song, on Playback beside What's Playing. Returns the id."""
    item_id = wx.NewIdRef()
    # The id written out, not COMMAND_ID: the keyboard reference harvests
    # titles from literal _menu_label calls.
    menu.Append(item_id, host._menu_label("Identif&y This Song", "radio.identify_song"))
    host.frame.Bind(wx.EVT_MENU, lambda _e: identify_song(host), id=item_id)
    return item_id


def _sample_dir() -> Path:
    """A private folder for one sample, in the machine-local cache."""
    from quill.core.paths import machine_local_dir

    root = machine_local_dir() / "radio-recognition"
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="sample-", dir=root))


def _service(host: Any) -> str:
    from quill.core.radio import song_recognition

    history = getattr(host, "_radio_history", None)
    return song_recognition.normalise_service(getattr(history, "recognition_service", ""))


def identify_song(host: Any) -> None:
    """Listen to what is playing and say what the chosen service thinks it is.

    AcoustID by default; AudD when the listener chose it in Preferences (an
    idea from BlindRadio by serrebidev, MIT). Only ever on this command.
    """
    from quill.core.radio import acoustid, audd, chromaprint, song_recognition

    controller = getattr(host, "_radio_controller", None)
    station = getattr(getattr(controller, "state", None), "station", None)
    from quill.core.radio.public_audio_session import (
        is_capability_url,
        is_followed_row,
        is_guarded_session,
    )

    if (
        is_guarded_session(station)
        or is_followed_row(station)
        or is_capability_url(getattr(station, "stream_url", "") or "")
    ):
        host._announce("Song recognition is not available for guarded playlist playback.")
        return
    service = _service(host)
    if service == song_recognition.SERVICE_AUDD:
        blocker = song_recognition.precheck(
            key="", fpcalc=None, service=service, audd_token=audd.stored_token()
        )
    else:
        blocker = song_recognition.precheck(
            key=acoustid.stored_key(), fpcalc=chromaprint.find_fpcalc()
        )
    if blocker:
        host._announce(blocker)
        return
    if controller is None or station is None:
        host._announce("Nothing is playing.")
        return
    if getattr(host, "_safe_mode", False):
        host._announce("Song recognition is disabled in Safe Mode.")
        return
    engine = getattr(controller, "_mpv_engine", None)
    if engine is None or not controller._is_mpv_active():
        host._announce(song_recognition.NEEDS_MPV)
        return
    task_manager = getattr(host, "_task_manager", None)
    if task_manager is None:
        host._announce("Song recognition is unavailable right now.")
        return
    try:
        folder = _sample_dir()
    except OSError:
        host._announce("Song recognition could not make a place to keep the sample.")
        return
    # mpv chooses the muxer from the filename extension. Matroska accepts
    # the audio codecs commonly used by radio streams; an extensionless
    # filename fails before the recognition backend is even contacted.
    sample = folder / "sample.mka"
    seconds = song_recognition.sample_seconds(service)
    status = engine.dump_recent_audio(seconds, str(sample))
    if status is not CaptureStatus.READY:
        shutil.rmtree(folder, ignore_errors=True)
        host._announce(
            song_recognition.NOT_ENOUGH_AUDIO
            if status is CaptureStatus.SHORT
            else song_recognition.CAPTURE_FAILED
        )
        return
    start_worker(host, task_manager, sample, folder)


def start_worker(host: Any, task_manager: Any, sample: Path, folder: Path) -> None:
    """Fingerprint and look up *sample* off the UI thread, then speak the answer."""
    from quill.core.radio import acoustid, audd, chromaprint, song_recognition

    use_audd = _service(host) == song_recognition.SERVICE_AUDD
    key = audd.stored_token() if use_audd else acoustid.stored_key()
    fpcalc = "" if use_audd else chromaprint.find_fpcalc() or ""
    safe_mode = bool(getattr(host, "_safe_mode", False))
    host._announce(song_recognition.LISTENING)

    def _work(**kwargs: Any) -> Any:
        try:
            token = kwargs.get("cancellation_token")
            if token is not None:
                token.raise_if_cancelled()
            wav = folder / "sample.wav"
            status = prepare_sample(
                sample,
                wav,
                song_recognition.sample_seconds(
                    song_recognition.SERVICE_AUDD if use_audd else song_recognition.SERVICE_ACOUSTID
                ),
            )
            if status is not CaptureStatus.READY:
                return song_recognition.Recognition(
                    song_recognition.NOT_ENOUGH_AUDIO
                    if status is CaptureStatus.SHORT
                    else song_recognition.CAPTURE_FAILED
                )
            if token is not None:
                token.raise_if_cancelled()
            if use_audd:
                return song_recognition.recognise_with_audd(wav, token=key, safe_mode=safe_mode)
            return song_recognition.recognise(wav, key=key, fpcalc=fpcalc, safe_mode=safe_mode)
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def _ok(_op: str, result: Any) -> None:
        host._wx.CallAfter(host._announce, result.sentence)

    def _failed(_op: str, _error: BaseException) -> None:
        host._wx.CallAfter(host._announce, song_recognition.DID_NOT_FINISH)

    try:
        task = task_manager.submit("radio-identify-song", _work, on_success=_ok, on_failure=_failed)
        # If cancelled before the executor starts, _work's finally never runs.
        future = getattr(task, "future", None)
        if future is not None:
            future.add_done_callback(
                lambda completed: (
                    shutil.rmtree(folder, ignore_errors=True) if completed.cancelled() else None
                )
            )
    except Exception:  # noqa: BLE001 - submission failure must clean up the private sample
        shutil.rmtree(folder, ignore_errors=True)
        host._announce(song_recognition.DID_NOT_FINISH)
