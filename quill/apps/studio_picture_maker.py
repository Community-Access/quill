"""Studio's Make a picture with AI command (roadmap V1).

Each request is approved first, naming the provider, model and endpoint, and
the cost notice; AI off and Safe Mode refuse it. The saved version opens in Inspector
for a separate review.
"""

from __future__ import annotations

from pathlib import Path

import wx


class StudioPictureMakerMixin:
    def make_picture_with_ai(self) -> None:
        self._open_picture_versions(None)

    def _open_picture_versions(self, evidence) -> None:
        from quill.ui.studio_picture_maker import PictureMakerDialog

        dialog = PictureMakerDialog(
            self.frame,
            request=self._request_picture,
            inspect_version=self._inspect_picture_version,
            revise=self._request_revision,
            make_video=lambda picture: wx.CallAfter(self.make_picture_video, "", str(picture)),
            announce=self._announce,
            check=self._check_picture_version
            if callable(getattr(self, "_ai_service", None))
            else None,
        )
        if evidence is not None:
            dialog.add_version(evidence, "Selected source picture.")
        self._picture_maker = dialog
        try:
            self._show_modal_dialog(dialog, dialog.GetTitle())
        finally:
            dialog.revision_lifetime.invalidate()
            self._picture_maker = None
            dialog.Destroy()

    def _check_picture_version(self, path, question, answered, failed):
        """Check with AI: Studio's chosen AI looks at the version, as Describe Image does."""
        from quill.ui.wordpress_media_host import ask_editor_ai

        if self._safe_mode:
            failed("Studio is in Safe Mode, so nothing is sent.")
            return
        if not ask_editor_ai(self, Path(path), question, answered, failed):
            failed("Not checked; nothing was sent.")

    def _inspect_picture_version(self, evidence):
        notes = getattr(self, "_capture_notes", {}).get(evidence.sha256, "")
        self._review_capture(evidence, notes)

    def _picture_connection(self):
        """The :class:`~quill.core.ai.picture_maker.PictureConnection`, or None after saying why."""
        from quill.core.ai.model_manager import load_ai_enabled
        from quill.core.ai.picture_maker import picture_connection

        if self._safe_mode or not load_ai_enabled():
            self._announce("AI is turned off or Studio is in Safe Mode, so no picture can be made.")
            return None
        from quill.ui.wordpress_picture_ai import own_key_provider

        follows = callable(getattr(self, "_ai_service", None))  # Studio's Choose Your AI
        connection = picture_connection(
            own_key_provider=own_key_provider(self) if follows else "", follows_choice=follows
        )
        if isinstance(connection, str):
            self._announce(connection)
            return None
        return connection

    def _request_revision(self, evidence, instructions, lifetime, done, failed):
        import hashlib
        from tempfile import NamedTemporaryFile

        from quill.core.ai.image_generation import EDIT_ENDPOINT, edit_image
        from quill.core.ai.model_manager import load_ai_enabled
        from quill.core.studio_capture_ai import revision_pixels
        from quill.ui.wordpress_picture_ai import own_key_provider

        connection = self._picture_connection()
        if connection is None or connection.image_provider != "openai" or not connection.api_key:
            failed(
                "Source revision needs a supported image-edit provider and a billing-enabled key."
            )
            return
        try:
            pixels = revision_pixels(evidence)
        except (OSError, ValueError) as error:
            failed(str(error))
            return
        answer = self._show_message_box(
            f"Send the visible pixels of {Path(evidence.path).name} ({evidence.target}) "
            f"to {connection.provider_label}?\nModel: {connection.model}\n"
            f"Endpoint: {EDIT_ENDPOINT}\n"
            f"Source SHA-256: {evidence.sha256}\nApproved PNG SHA-256: "
            f"{hashlib.sha256(pixels).hexdigest()}\nSize: {len(pixels)} bytes.\n"
            "A billing-enabled API key is required. API charges are separate from a chat "
            f"subscription.\n\nEdit instructions:\n{instructions}",
            "Revise this copy",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if answer not in (wx.YES, wx.ID_YES):
            failed("Nothing was sent.")
            return
        folder = self._picture_folder()

        def work(*, cancellation_token, **_kwargs):
            from quill.core.assistant_ai import load_provider_api_key
            from quill.core.studio_capture_ai import visible_png

            cancellation_token.raise_if_cancelled()
            if (
                not lifetime.is_alive
                or self._safe_mode
                or not load_ai_enabled()
                or own_key_provider(self) != connection.image_provider
            ):
                raise ValueError("Image-edit permission changed before sending.")
            key = load_provider_api_key(connection.image_provider)
            returned = edit_image(
                connection.image_provider, key or "", pixels, instructions, model=connection.model
            )
            rendered = visible_png(returned)
            folder.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(
                dir=folder, prefix="Revision-", suffix=".png", delete=False
            ) as output:
                path = Path(output.name)
                try:
                    output.write(rendered)
                    output.flush()
                except OSError:
                    output.close()
                    path.unlink(missing_ok=True)
                    raise
            return path

        self._task_manager.submit(
            "Revise this copy",
            work,
            on_success=lambda _task, path: done(
                path,
                f"Revision of {evidence.target} "
                f"({Path(evidence.path).name}, SHA-256 {evidence.sha256}).",
            ),
            on_failure=lambda _task, error: failed(str(error)),
            ui_lifetime=lifetime,
        )

    def _request_picture(self, turns, size, done, failed) -> None:
        """One version, through the shared Picture Maker core (wordpress.md 6.9)."""
        from quill.core.ai.image_generation import ImageGenerationError, conversation_prompt
        from quill.core.ai.picture_maker import make_picture

        connection = self._picture_connection()
        if connection is None:
            failed("No picture was made.")
            return
        try:
            prompt = conversation_prompt(turns)
        except ImageGenerationError as error:
            failed(str(error))
            return
        answer = self._show_message_box(
            f"Send these text instructions to {connection.provider_label}?\n"
            f"Model: {connection.model}\nEndpoint: {connection.host}\n"
            "A billing-enabled API key is required. API charges are separate from "
            f"a chat subscription.\n\nText-only generation prompt:\n{prompt}",
            "Make a picture with AI",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if answer not in (wx.YES, wx.ID_YES):
            failed("Nothing was sent.")
            return
        self._announce("Making the picture. This can take a minute.")

        def work(*, cancellation_token, **_kwargs):
            from quill.core.ai.model_manager import load_ai_enabled

            cancellation_token.raise_if_cancelled()
            if self._safe_mode or not load_ai_enabled():
                raise RuntimeError("AI was turned off before generation.")
            made = make_picture(connection, turns, size, self._picture_folder())
            return made.path, "Choose Inspect selected version to review this picture."

        def ready(_task, result):
            path, text = result
            done(path, text)

        def broke(_task, error):
            failed(f"No picture was made: {error}")

        self._task_manager.submit(
            "Make a picture",
            work,
            on_success=ready,
            on_failure=broke,
            ui_lifetime=self._demo_lifetime(),
        )

    def _picture_folder(self) -> Path:
        return self._demo_default_folder().parent / "QUILL Studio Pictures"
