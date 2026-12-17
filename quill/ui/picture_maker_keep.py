"""Bringing a picture in and keeping one out: the Picture Maker's file buttons.

Open a picture, Save As, Picture Tag and View in Browser, shared by every app's
Picture Maker (:mod:`quill.ui.studio_picture_maker`); kept apart so the window
module stays under its size budget.
"""

from __future__ import annotations

from pathlib import Path

import wx

#: Where a version's AI check begins in its description.
CHECK_MARK = "\n\nAI check: "


def described_words(text: str) -> tuple[str, str]:
    """``(alt, description)`` from a version's description: what the AI check saw.

    The verdict (Yes, Partly or No) is about the request, not the picture, so it
    stays out; the first sentence is the short alt, the whole is the description.
    """
    seen = text.split(CHECK_MARK, 1)[1] if CHECK_MARK in text else ""
    for verdict in ("Yes. ", "Partly. ", "No. "):
        seen = seen.removeprefix(verdict)
    seen = " ".join(seen.split())
    if not seen:
        return "", ""
    from quill.core.ai.picture_maker import first_sentence

    return first_sentence(seen), seen


def save_with_words(picture: Path, target: Path, text: str) -> str:
    """Save As: a copy that carries the AI's description inside it when there is one."""
    import shutil

    from quill.io.picture_metadata import DescribedCopyError, write_accessible_copy

    alt, description = described_words(text)
    if target.exists() and target.resolve() != picture.resolve():
        try:
            target.unlink()  # the person agreed to replace it
        except OSError as error:
            return f"The copy was not saved: {error}"
    try:
        if alt and target.suffix.lower() in (".jpg", ".jpeg", ".png"):
            saved = write_accessible_copy(picture, target, alt, description)
            return f"Saved {saved.name}, with its description inside."
        shutil.copyfile(picture, target)
    except (DescribedCopyError, ValueError, OSError) as error:
        return f"The copy was not saved: {error}"
    return f"Saved a copy as {target.name}. It has no description yet: choose Check with AI first."


class PictureKeepMixin:
    """Mixed into ``PictureMakerDialog``; uses its versions, list and callbacks."""

    def add_picture_file(self, path: Path, description: str = "") -> bool:
        """A picture the person brought becomes a new version, then "what is this?"."""
        description = description or f"Your picture: {path.name}."
        if self._inspect_version is not None:  # Studio keeps checked evidence per version
            from quill.core.studio_capture import verify_still_picture

            try:
                evidence = verify_still_picture(path, f"Your picture {path.name}")
            except (ValueError, OSError) as error:
                self._announce(f"That picture cannot be used: {error}")
                return False
            self.add_version(evidence, description)
        else:
            self._append_version(path, description)
        # Not a description to make from: a brought picture is changed with Revise.
        self.version_asked.append("")
        self._sync()
        if self._check is not None:
            wx.CallAfter(self.check_version, len(self.versions) - 1)
        return True

    def _on_open_picture(self, _event: wx.Event) -> None:
        from quill.ui.dialog_contract import show_modal_dialog

        with wx.FileDialog(
            self,
            "Open a picture",
            wildcard=(
                "Pictures (*.png;*.jpg;*.jpeg;*.bmp;*.tif;*.tiff;*.webp;*.heic)|"
                "*.png;*.jpg;*.jpeg;*.bmp;*.tif;*.tiff;*.webp;*.heic|All files (*.*)|*.*"
            ),
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if show_modal_dialog(picker, "Open a picture") != wx.ID_OK:
                return
            chosen = Path(picker.GetPath())
        if self.add_picture_file(chosen):
            self.list.SetFocus()

    def _chosen_text(self) -> str:
        index = self.list.GetSelection()
        return self.versions[index][1] if 0 <= index < len(self.versions) else ""

    def _on_save_as(self, _event: wx.Event) -> None:
        picture = self.chosen()
        if picture is None:
            return
        if self._save_as is not None:
            self._save_as(picture)
            return
        from quill.ui.dialog_contract import show_modal_dialog

        with wx.FileDialog(
            self,
            "Save the picture as",
            defaultFile=f"{picture.stem}.jpg",
            wildcard="JPEG picture, best for phones (*.jpg)|*.jpg|PNG picture (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as picker:
            if show_modal_dialog(picker, "Save the picture as") != wx.ID_OK:
                return
            target = Path(picker.GetPath())
        self._announce(save_with_words(picture, target, self._chosen_text()))

    def _on_tag(self, _event: wx.Event) -> None:
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.picture_tag_dialog import PictureTagDialog

        picture = self.chosen()
        if picture is None:
            return
        ask = None
        if self._check is not None:
            check = self._check

            def ask(question, answered, failed):  # noqa: ANN001, ANN202
                check(picture, question, answered, failed)

        dialog = PictureTagDialog(
            self, picture, ask=ask, announce=self._announce, description=self._chosen_text()
        )
        try:
            show_modal_dialog(dialog, dialog.GetTitle())
        finally:
            dialog.Destroy()

    def _on_view(self, _event: wx.Event) -> None:
        from quill.core.ai import picture_tag as pt
        from quill.ui.picture_tag_dialog import picture_size, view_in_browser

        picture = self.chosen()
        if picture is None:
            return
        text = self._chosen_text()
        alt = described_words(text)[0]
        tag = pt.picture_tag(picture.name, picture_size(picture), pt.TagChoice(alt))
        self._announce(view_in_browser(picture, alt, text, tag))
