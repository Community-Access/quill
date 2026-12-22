"""Picture Maker in QUILL Scan: make a picture, change it, have it checked, keep a page.

The window is the family's own (:mod:`quill.ui.studio_picture_maker`, shared with
QUILL Studio, QUILLPress and QUILL's WordPress pictures); this is only Scan's
adapter, so the loop is one implementation. Two ways in:

- **AI > Picture Maker** starts from words: describe a picture, and your own
  OpenAI or Gemini key makes it.
- **Read > Revise this copy with AI** starts from the selected page, as version 1.

Either way each new version is checked by the picture AI Ask About This Page
uses (Yes, Partly or No, then what it shows), changes go to OpenAI's picture
editor, and **Add as a page** keeps the version you want as a new page. Nothing
replaces a page, and every send is approved first.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from threading import Event

import wx

from quill.apps.scan_send_ask import confirm_ai_send
from quill.stability.safe_mode import should_enable_safe_mode
from quill.stability.task_manager import CancellationToken, CancelledError
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

TITLE = "Picture Maker"
OFF = "Picture Maker is off: AI is turned off or Scan is in Safe Mode. Nothing is sent."
NO_EDIT = (
    "Changing a picture needs your own OpenAI key: OpenAI is the one company with a "
    "picture editor. Choose it in AI, Choose Your AI (Ctrl+4). Nothing was sent."
)
NO_FFMPEG = (
    "Making a video needs FFmpeg. Put ffmpeg.exe and ffprobe.exe in the tools, ffmpeg "
    "folder beside QuillScan.exe, or install FFmpeg for Windows. Nothing was made."
)
NO_CHECK = (
    "Checking needs a picture AI: your own Claude, Gemini or OpenAI key, chosen in AI, "
    "Choose Your AI (Ctrl+4)."
)


def pictures_folder() -> Path:
    """Where made and changed pictures are saved: real files the person keeps."""
    return Path(os.path.expanduser("~")) / "Pictures" / "QUILL Scan Pictures"


class ScanPictureMaker:
    """``cmd_scan_picture_maker`` and the window's make, change, check and keep."""

    def cmd_scan_picture_maker(self):
        """AI > Picture Maker (Ctrl+Alt+Shift+J): every route to the command lands here."""
        if self.busy:
            self.say("Wait for the current operation to finish.")
            return
        self.open_picture_maker()

    def picture_maker_states(self):
        return {"picture_maker": not self.busy}

    def _picture_ai_on(self):
        from quill.core.ai.model_manager import load_ai_enabled

        return not should_enable_safe_mode(sys.argv[1:], os.environ) and load_ai_enabled()

    def picture_connection(self, *, quiet=False):
        """The company that makes pictures, or None after saying why none can.

        *quiet* says nothing: opening the window needs no picture-making key,
        because a picture brought in is described, tagged, saved and made into
        a video without one. Make and Revise ask again, and say why.
        """
        from quill.apps.scan_revise import own_key_route
        from quill.core.ai.picture_maker import picture_connection

        if not self._picture_ai_on():
            if not quiet:
                self.say(OFF)
            return None
        active, provider = own_key_route(self)
        connection = picture_connection(
            own_key_provider=provider if active else "", follows_choice=True
        )
        if isinstance(connection, str):
            if not quiet:
                self.say(connection)
            return None
        return connection

    def open_picture_maker(self, start=None):
        """Open the window; *start* is a picture file to begin from, as version 1."""
        from quill.ui.studio_picture_maker import PageExtras, open_picture_maker

        if not self._picture_ai_on():
            self.say(OFF)
            return
        connection = self.picture_connection(quiet=True)
        approved_checker = []
        page = PageExtras(
            transparent=bool(connection and connection.can_make_transparent),
            insert=self.add_made_page,
            insert_label="Add as a pa&ge",
            insert_help=(
                "Add the chosen version as a new page at the end of the page list, where it is "
                "read like any other. The pages you have are not changed."
            ),
        )
        open_picture_maker(
            self,
            lambda dialog, label: show_modal_dialog(dialog, label),
            request=lambda *args, **kwargs: self._make(*args, **kwargs),
            make_video=self.make_picture_video,
            announce=self.say,
            title=TITLE,
            page=page,
            revise=self._change,
            check=lambda *args: self._check(approved_checker, *args),
            start=start,
        )
        self.page_list.SetFocus()

    # -- make -------------------------------------------------------------- #

    def _make(self, turns, size, done, failed, background="normal", colour=""):
        from quill.core.ai import picture_maker as pm

        connection = self.picture_connection()
        if connection is None:
            failed("Nothing was sent.")
            return
        if pm.asks_for_screenshot(" ".join(turns)):
            failed(pm.SCREENSHOT_NOTE)
            return
        if not confirm_ai_send(self, pm.consent_message(connection), "Make the picture"):
            failed("Nothing was sent.")
            return
        self.say("Making the picture. This can take a minute.")

        def made(result):
            if result.exception():
                failed(f"No picture was made: {result.exception()}")
                return
            picture = result.result()
            done(picture.path, f"Asked for: {picture.prompt}")

        self.worker(
            lambda: pm.make_picture(
                connection,
                turns,
                size,
                pictures_folder(),
                background=background,
                colour=colour,
            ),
            made,
        )

    # -- change ------------------------------------------------------------ #

    def _change(self, source, words, lifetime, done, failed):
        """Revise this copy on a version's file: OpenAI's picture editor, after approval."""
        from quill.core.ai import picture_maker as pm

        connection = self.picture_connection()
        if connection is None:
            failed("Nothing was sent.")
            return
        if connection.image_provider != "openai":
            failed(NO_EDIT)
            return
        path = Path(getattr(source, "path", source))
        if not confirm_ai_send(
            self, pm.revise_consent_message(connection, path.name, words), "Change the picture"
        ):
            failed("Nothing was sent.")
            return
        self.say("Changing the picture. This can take a minute.")

        def work():
            if not lifetime.is_alive or not self._picture_ai_on():
                raise ValueError("The window closed or AI was turned off. Nothing was sent.")
            return pm.revise_picture_file(connection, path, words, pictures_folder())

        def changed(result):
            if result.exception():
                failed(f"The picture was not changed: {result.exception()}")
                return
            done(result.result(), f"Changed: {words}")

        self.worker(work, changed)

    # -- check ------------------------------------------------------------- #

    def _check(self, approved, path, question, answered, failed):
        """One picture question to the picture AI; approved once per window."""
        from quill.apps.scan_alt_text import ScanAltHost
        from quill.core.ai.own_key import provider_name
        from quill.core.ai.reviewed_page_inspection import eligible_picture_route
        from quill.core.ai.reviewed_picture_alt import AltRequest, answer_question
        from quill.core.ai.text_only import with_family_instruction
        from quill.io.scanning.alt_text import page_picture

        if not self._picture_ai_on():
            failed(OFF)
            return
        host = ScanAltHost(self, False)
        route = eligible_picture_route(host._ai_service(), safe_mode=False, ai_enabled=True)
        if route is None:
            failed(NO_CHECK)
            return
        if not approved:
            if not confirm_ai_send(
                self,
                f"Check each picture in this window with {provider_name(route.provider)}?\n"
                f"Model: {route.model}\nEndpoint: {route.host}\n\nEach check sends that one "
                "picture and asks whether it does what was asked, and what it shows. You are "
                "asked once for this window. A billing-enabled API key is required.",
                "Check pictures with AI",
            ):
                failed("Not checked; nothing was sent.")
                return
            approved.append(route)
        elif approved[0] != route:
            approved.clear()
            failed("The picture AI changed. Choose Check with AI to approve the new one.")
            return
        prompt = with_family_instruction(question)

        def work():
            picture, _size = page_picture(Path(path), 0)
            request = AltRequest(route.provider, route.host, route.model, picture.version, prompt)
            return answer_question(picture.encoded, request)

        def checked(result):
            if result.exception():
                failed(str(result.exception()))
                return
            answered(result.result())

        self.worker(work, checked)

    # -- keep -------------------------------------------------------------- #

    def add_made_page(self, path):
        """Add as a page: the chosen version joins the end of the page list."""
        self.add_pictures([Path(path)], origin="Picture Maker")

    # -- video ------------------------------------------------------------- #

    def make_picture_video(self, picture):
        """Make a video with this picture: a picture and a sound file (an MP3 greeting,
        a podcast episode) become an MP4 ready for YouTube. Local; nothing is sent."""
        from dataclasses import replace

        from quill.core.demo_recording import DemoRecordingError, unique_path
        from quill.core.speech.ffmpeg import find_ffmpeg
        from quill.ui.studio_picture_video import PictureVideoDialog

        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            self.say(NO_FFMPEG)
            return
        dialog = PictureVideoDialog(
            self,
            choose_file=self._choose_media_file,
            picture=str(picture),
            intro=(
                "Choose a sound file, such as an MP3 greeting or a podcast episode. It goes into "
                "the video exactly as it is, and the video is made on this computer."
            ),
        )
        try:
            while show_modal_dialog(dialog, dialog.GetTitle()) == wx.ID_OK:
                try:
                    plan = dialog.build_plan()
                    break
                except DemoRecordingError as error:
                    show_message_box(str(error), dialog.GetTitle(), wx.OK | wx.ICON_ERROR, self)
            else:
                return
        finally:
            dialog.Destroy()
        if plan.output.exists():
            plan = replace(plan, output=unique_path(plan.output))
        # Escape (Cancel) sets this event, and the encoder is stopped with it.
        stop = self.ocr_cancel = Event()
        token = CancellationToken(event=stop)
        self.busy = True
        self.say("Making the video. This can take a minute. Escape cancels.")

        def work():
            from quill.platform.windows.picture_video_maker import make_picture_video

            return make_picture_video(ffmpeg, plan, token)

        def made(result):
            self.ocr_cancel = None
            error = result.exception()
            if isinstance(error, CancelledError):
                self.finish("Making the video was cancelled.")
            elif error:
                self.finish(f"The video could not be made: {error}")
            else:
                self.finish(f"{result.result().sentence} Saved as {plan.output.name}.")

        self.worker(work, made)

    def _choose_media_file(self, parent, what, wildcard):
        with wx.FileDialog(
            parent,
            f"Choose the {what.lower()}",
            wildcard=wildcard,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if show_modal_dialog(picker, f"Choose the {what.lower()}") == wx.ID_OK:
                return picker.GetPath()
            return None
