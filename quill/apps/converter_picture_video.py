"""Converter's local picture-and-sound video command."""

from __future__ import annotations

import threading
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.audio.convert import CancelToken, default_destination
from quill.core.audio.ffmpeg_live import LiveHooks
from quill.core.demo_recording import DemoRecordingError, unique_path
from quill.core.picture_video import SOUND_TYPES


def _choose_file(host: Any, parent: wx.Window, what: str, wildcard: str) -> str | None:
    dialog = wx.FileDialog(
        parent,
        f"Choose the {what.lower()}",
        wildcard=wildcard,
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    )
    try:
        if host._show_modal_dialog(dialog, f"Choose the {what.lower()}") == wx.ID_OK:
            return dialog.GetPath()
        return None
    finally:
        dialog.Destroy()


def open_dialog(host: Any) -> None:
    if host._busy:
        host._announce("A job is already running.")
        return
    ffmpeg = host._ffmpeg()
    if ffmpeg is None:
        return
    from quill.core import converter_queue
    from quill.ui.studio_picture_video import PictureVideoDialog

    sound = ""
    index = host._list.GetSelection()
    if 0 <= index < len(host._entries):
        source = converter_queue.as_pair(host._entries[index])[0]
        if source.is_file() and source.suffix.lower() in SOUND_TYPES:
            sound = str(source)
    dialog = PictureVideoDialog(
        host.frame,
        choose_file=lambda parent, what, wildcard: _choose_file(host, parent, what, wildcard),
        sound=sound,
        include_upload_text=False,
        create_picture=lambda parent: _create_picture(host, parent),
        announce=host._announce,
    )
    try:
        while host._show_modal_dialog(dialog, dialog.GetTitle()) == wx.ID_OK:
            try:
                plan = dialog.build_plan()
                break
            except DemoRecordingError as error:
                host._show_message_box(str(error), dialog.GetTitle(), wx.OK | wx.ICON_ERROR)
        else:
            return
    finally:
        dialog.Destroy()
        host._list.SetFocus()

    destination = host._dest.GetValue().strip()
    folder = Path(destination) if destination else default_destination(plan.sound)
    cancel = CancelToken()
    host._begin_work("Making a video", cancel)
    host._background_label = "Making a video"

    def worker() -> None:
        from quill.platform.windows.picture_video_maker import make_picture_video

        try:
            folder.mkdir(parents=True, exist_ok=True)
            output = unique_path(folder / plan.output.name)
            hooks = LiveHooks(
                cancel=cancel,
                on_fraction=lambda fraction: wx.CallAfter(
                    host._note_progress, "Making a video", int(fraction * 100), 100
                ),
            )
            result = make_picture_video(
                ffmpeg,
                replace(plan, output=output),
                live_hooks=hooks,
                no_overwrite=True,
                save_sidecars=False,
            )
        except Exception as error:  # noqa: BLE001 - delivered to the UI
            message = (
                f"Video processing did not finish: {error}. Check {folder} for any saved video."
            )
            wx.CallAfter(_finished, host, message, folder, None)
            return
        message = f"Video {result.state.lower()}: {output}. {result.sentence}"
        wx.CallAfter(_finished, host, message, folder, output if result.state != "Failed" else None)

    host._work_thread = threading.Thread(target=worker, daemon=True, name="converter-picture-video")
    host._work_thread.start()


def _finished(host: Any, message: str, folder: Path, output: Path | None) -> None:
    host._background_label = ""
    host._finish_simple(message, folder, action="Make a video", made=output)


def _create_picture(host: Any, parent: wx.Window) -> str | None:
    if not host._ai_switched_on():
        return None
    from quill.core.ai.image_generation import ImageGenerationError, conversation_prompt
    from quill.core.ai.picture_maker import (
        consent_message,
        make_picture,
        picture_connection,
        vision_recipient,
    )
    from quill.core.paths import app_data_dir
    from quill.stability.task_manager import UiLifetimeToken
    from quill.ui.studio_picture_maker import PictureMakerDialog
    from quill.ui.wordpress_picture_ai import own_key_provider

    lifetime = UiLifetimeToken()
    chosen: list[Path] = []

    def request(turns, size, done, failed) -> None:
        if not host._ai_ready():
            failed("Nothing was sent.")
            return
        connection = picture_connection(
            own_key_provider=own_key_provider(host), follows_choice=True
        )
        if isinstance(connection, str):
            failed(connection.replace("Ctrl+4", "Ctrl+Shift+F8"))
            return
        try:
            conversation_prompt(turns)
        except ImageGenerationError as error:
            failed(str(error))
            return
        consent = consent_message(connection, described_by=vision_recipient(connection))
        consent += (
            "\n\nYour picture instructions go to both services, and the generated picture "
            "goes to the vision service. Audio is not sent."
        )
        answer = host._show_message_box(
            consent, "Make a picture with AI", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        )
        if answer not in (wx.YES, wx.ID_YES):
            failed("Nothing was sent.")
            return
        host._announce("Making and checking the picture. This can take a minute.")

        def work(**_kwargs):
            from quill.core.ai.own_key import scrub
            from quill.core.ai.vision import describe_image

            def describe(path, prompt):
                return describe_image(connection.settings, connection.api_key, path, prompt=prompt)

            try:
                made = make_picture(
                    connection,
                    turns,
                    size,
                    app_data_dir() / "converter-pictures",
                    describe=describe,
                )
                return made, ""
            except Exception as error:  # noqa: BLE001 - delivered without logging request content
                return None, scrub(str(error), connection.api_key)

        def ready(_task, result):
            made, error = result
            if made is None:
                failed(f"The picture could not be made: {error}")
            else:
                done(made.path, made.description)

        def broke(_task, error):
            from quill.core.ai.own_key import scrub

            failed(f"The picture could not be made: {scrub(str(error), connection.api_key)}")

        host._task_manager.submit(
            "Make a picture for Converter",
            work,
            on_success=ready,
            on_failure=broke,
            ui_lifetime=lifetime,
        )

    def inspect(path, question, done, failed) -> None:
        if not host._ai_ready():
            failed("Nothing was sent.")
            return
        connection = picture_connection(
            own_key_provider=own_key_provider(host), follows_choice=True
        )
        if isinstance(connection, str):
            failed(connection.replace("Ctrl+4", "Ctrl+Shift+F8"))
            return
        answer = host._show_message_box(
            f"Send this picture, your question and earlier questions and answers about this "
            f"version to {vision_recipient(connection)}?\n\n"
            "The audio is not sent. Charges or usage limits may apply.",
            "Ask about this picture",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if answer not in (wx.YES, wx.ID_YES):
            failed("Nothing was sent.")
            return
        host._announce("Asking about the picture.")

        def work(**_kwargs):
            from quill.core.ai.own_key import scrub
            from quill.core.ai.vision import describe_image

            try:
                text, error = describe_image(
                    connection.settings, connection.api_key, path, prompt=question
                )
                return text, scrub(error or "", connection.api_key)
            except Exception as error:  # noqa: BLE001 - delivered without logging request content
                return None, scrub(str(error), connection.api_key)

        def ready(_task, result):
            text, error = result
            if text:
                done(text)
            else:
                failed(f"The picture could not be described: {error or 'no answer returned'}")

        def broke(_task, error):
            from quill.core.ai.own_key import scrub

            failed(f"The picture could not be described: {scrub(str(error), connection.api_key)}")

        host._task_manager.submit(
            "Ask about a Converter picture",
            work,
            on_success=ready,
            on_failure=broke,
            ui_lifetime=lifetime,
        )

    dialog = PictureMakerDialog(
        parent,
        request=request,
        make_video=chosen.append,
        announce=host._announce,
        inspect=inspect,
        use_label="&Use this picture",
        use_help="Use the chosen version in the video. Review its description first.",
    )
    try:
        host._show_modal_dialog(dialog, dialog.GetTitle())
    finally:
        lifetime.invalidate()
        dialog.Destroy()
    return str(chosen[0]) if chosen else None
