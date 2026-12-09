"""Describe from Camera: one picture of what you hold up, described (issue #2285).

Shared by QuillBeacon and QUILL Studio, so the two apps cannot drift: each app
runs its own AI gate and its own description request, and this module does the
camera part between them, the same way in both.

1. **Which camera.** The one Windows names, or a choice when there are several,
   remembered for the session.
2. **Every time, a question first.** Before the camera turns on: which camera,
   which AI the picture goes to, and that nothing is kept unless you save it.
   Yes or No, No the default. This is on top of the shared first-picture
   consent each app has already asked (10B.4), because a camera picture is not
   a file you chose: it is whatever is in front of the lens.
3. **A spoken capture cue.** "Camera on. Hold it steady..." the moment the
   camera is on, then "Picture taken." with the camera shutter sound when the
   sound scheme has one. Both are said in every feedback mode: they are the
   only way to know when to hold still, not a confirmation of a key.
4. **Time limits.** Opening, holding and taking each have one
   (:mod:`quill.core.camera_snapshot`); running out says what happened and
   sends nothing.
5. **Nothing stored.** The picture lives in memory. The description window
   has **Save the Picture...**, which writes it where you choose; closing the
   window without it leaves nothing on disk. (The apps write the fitted copy to
   a scratch folder for the moment the request needs it and remove it at once,
   as Describe a Picture always has.)

Safe Mode and the family's AI Off are each app's ``_ai_switched_on`` gate,
asked before any of this, so in Safe Mode the camera never turns on.

The idea comes from Kelly Ford's QuickDescribe (``Services/Camera.cs``, MIT);
this is QUILL's own code over QUILL Scan's camera stack
(:mod:`quill.io.scanning.camera_devices`).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import wx

__all__ = [
    "CAMERA_TITLE",
    "HOLD_SECONDS",
    "capture_cue",
    "TAKEN",
    "ask_to_take",
    "available_cameras",
    "camera_opener",
    "choose_camera",
    "failure_sentence",
    "picture_name",
    "save_picture",
    "show_camera_answer",
    "take_in_background",
]

#: The command's name, the questions' caption and the answer window's title.
CAMERA_TITLE = "Describe from Camera"
#: Seconds between the camera coming on and the picture (camera_snapshot's hold).
HOLD_SECONDS = 3.0
#: Said, with the shutter sound, when the picture has been taken.
TAKEN = "Picture taken. The camera is off."
SAVE_TITLE = "Save the Camera Picture"


# -- the camera ---------------------------------------------------------------------------------


def available_cameras() -> list[Any]:
    """The cameras Windows names (``camera_devices.Camera``), generic rows if none."""
    from quill.io.scanning.camera_devices import list_cameras

    return list_cameras()


def camera_opener(camera: Any) -> Callable[[], Any]:
    """What opens *camera* for one still (``camera_devices.opener_for``)."""
    from quill.io.scanning.camera_devices import opener_for

    return opener_for(camera)


def _not_started(name: str) -> Callable[[], str]:
    def sentence() -> str:
        from quill.io.scanning.camera_devices import camera_access, camera_problem

        return f"{camera_problem(name, camera_access())} Nothing was sent."

    return sentence


def choose_camera(host: Any) -> Any:
    """The camera to use: the only one, the one chosen earlier this session, or asked.

    None when the list is empty or the choice is cancelled.
    """
    cameras = available_cameras()
    if not cameras:
        host._announce("No camera was found. Nothing was sent.")
        return None
    if len(cameras) == 1:
        return cameras[0]
    chosen = getattr(host, "_camera_describe_choice", "")
    for camera in cameras:
        if chosen and camera.label == chosen:
            return camera
    labels = [str(camera.label) for camera in cameras]
    dialog = wx.SingleChoiceDialog(
        host._ai_parent(), "Which camera should take the picture?", CAMERA_TITLE, labels
    )
    dialog.SetHelpText(
        "The cameras Windows names on this computer. The one you choose is used for "
        "Describe from Camera until you close the app."
    )
    try:
        if _modal(host, dialog, CAMERA_TITLE) != wx.ID_OK:
            return None
        index = dialog.GetSelection()
    finally:
        dialog.Destroy()
    if index < 0:
        return None
    host._camera_describe_choice = labels[index]
    return cameras[index]


def ask_to_take(host: Any, camera_label: str, receiver: str) -> bool:
    """The question asked every time, before the camera turns on. No is the default."""
    message = (
        f"Describe from Camera turns on {camera_label} for a few seconds, takes one picture "
        f"and sends it to {receiver} to be described. Nothing is kept on this computer "
        "unless you choose Save the Picture afterwards.\n\n"
        "Turn on the camera and take the picture?"
    )
    style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
    return _ask(host, message, CAMERA_TITLE, style) in (wx.YES, wx.ID_YES)


def take_in_background(
    host: Any,
    camera: Any,
    *,
    submit: Callable[
        [str, Callable[..., bytes], Callable[[bytes], None], Callable[[BaseException], None]],
        None,
    ],
    call_after: Callable[..., None],
    on_picture: Callable[[bytes], None],
) -> None:
    """Take one still off the UI thread, with the capture cue; *on_picture* gets it.

    *submit* runs its work on a worker and calls the success function (with the
    picture) or the failure function (with the error) back on the UI thread, each
    app its own way; *call_after* marshals the capture cue, which comes from the
    worker the moment the camera is on.
    """
    from quill.core.camera_snapshot import CameraSnapshotError, take_still
    from quill.core.sound_events import SoundEvent

    name = str(getattr(camera, "label", "") or "The camera")

    def work(**_kwargs: Any) -> bytes:
        try:
            opener = camera_opener(camera)
        except ImportError as error:  # OpenCV is part of the shared runtime; not in a bare dev tree
            raise CameraSnapshotError(
                "Describe from Camera needs the camera support in QUILL's shared runtime, "
                "and it is not on this computer. Nothing was sent."
            ) from error
        return take_still(
            opener,
            name=name,
            not_started=_not_started(name),
            on_open=lambda: call_after(_say, host, capture_cue(), ""),
            hold_seconds=HOLD_SECONDS,
        )

    def took(data: bytes) -> None:
        _say(host, TAKEN, SoundEvent.SCAN_CAMERA_SHUTTER)
        on_picture(data)

    host._announce(f"Turning on {name}.")
    submit("camera-still", work, took, lambda error: _say(host, failure_sentence(error), ""))


def capture_cue() -> str:
    """Said the moment the camera is on: what to do, and how long there is."""
    seconds = round(HOLD_SECONDS)
    when = "now" if seconds <= 0 else f"in {seconds} second{'s' if seconds != 1 else ''}"
    return (
        "Camera on. Hold the page or package steady in front of the camera. "
        f"Taking the picture {when}."
    )


def failure_sentence(error: BaseException) -> str:
    """What to say for a still that was not taken: the error's own sentence."""
    message = str(error.args[0]) if error.args else str(error)
    return message or "The picture could not be taken. Nothing was sent."


# -- the answer, and saving the picture ---------------------------------------------------------


def show_camera_answer(host: Any, answer: str, data: bytes) -> Any:
    """The description, said and kept in a result window with Save the Picture."""
    from quill.core.ai.spoken_answer import speakable_line
    from quill.ui.hosted_ai_pad import AiResultFrame

    host._announce(speakable_line(answer))
    frame = AiResultFrame(
        host._ai_parent(),
        action="",
        text=answer,
        used="",
        on_replace=None,
        on_insert=None,
        on_again=None,
        announce=host._announce,
        on_save=lambda: save_picture(host, data),
    )
    frame.SetTitle(CAMERA_TITLE)
    host._show_ai_window(frame)
    return frame


def picture_name(now: datetime | None = None) -> str:
    """The suggested file name, like Camera picture 2026-12-09 21-05-03.jpg."""
    return f"Camera picture {(now or datetime.now()).strftime('%Y-%m-%d %H-%M-%S')}.jpg"


def save_picture(host: Any, data: bytes) -> Path | None:
    """Ask where, then write the picture there; the only way it reaches the disk."""
    folder = Path.home() / "Pictures"
    dialog = wx.FileDialog(
        getattr(host, "_last_shown_ai_window", None) or host._ai_parent(),
        SAVE_TITLE,
        defaultDir=str(folder if folder.is_dir() else Path.home()),
        defaultFile=picture_name(),
        wildcard="JPEG pictures (*.jpg)|*.jpg",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    )
    try:
        if _modal(host, dialog, SAVE_TITLE) != wx.ID_OK:
            return None
        target = Path(dialog.GetPath())
    finally:
        dialog.Destroy()
    if target.suffix.lower() not in {".jpg", ".jpeg"}:
        target = target.with_name(target.name + ".jpg")
    try:
        from quill.core.atomic_io import atomic_output

        with atomic_output(target, require_nonempty=True) as temp:
            temp.write_bytes(data)
    except OSError as error:
        host._announce(f"The picture could not be saved: {error.strerror or error}")
        return None
    host._announce(f"Saved as {target.name}.")
    return target


# -- the host's dialogs, whichever kind of app it is ---------------------------------------------


def _say(host: Any, sentence: str, sound: str) -> None:
    if sound:
        host._announce(sentence, sound=sound)
    else:
        host._announce(sentence)


def _ask(host: Any, message: str, caption: str, style: int) -> int:
    ask = getattr(host, "_show_message_box", None)
    if callable(ask):
        return int(ask(message, caption, style))
    from quill.ui.dialog_contract import show_message_box

    return int(show_message_box(message, caption, style, host._ai_parent()))


def _modal(host: Any, dialog: Any, label: str) -> int:
    show = getattr(host, "_show_modal_dialog", None)
    if callable(show):
        return int(show(dialog, label))
    from quill.ui.dialog_contract import show_modal_dialog

    return int(show_modal_dialog(dialog, label))
