"""Make a picture with AI, by conversation (roadmap V1, wordpress.md 6.9).

Describe the picture, choose its shape, and press Make the picture. Then ask
for changes in words ("make the background darker") and press it again: each
version is kept in the Versions list, with a description from a separate look
by the vision model, so you hear what was actually drawn. Every request is
approved first, by the host, naming the provider, model and endpoint.

One window for every app: QUILL Studio opens it with Make a Video, and QUILL
and QUILL Lite open it from File > WordPress > Media and Files > Picture Maker
with the page's extras (a background, Suggest from Page Content, Describe,
Save As and Insert into Document). The work behind it is
:mod:`quill.core.ai.picture_maker`, also shared.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.ai.image_generation import IMAGE_SIZES
from quill.core.ai.picture_maker import BACKGROUNDS, PictureSuggestion
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size
from quill.ui.picture_maker_keep import CHECK_MARK, PictureKeepMixin
from quill.ui.picture_preview import PicturePreview

# a11y: needs manual verification -- screen-reader/braille announcements,
# keyboard focus order, high contrast, and layout at increased Windows scaling.

Request = Callable[..., None]
#: ``check(path, question, answered, failed)``: one question to the app's picture AI.
Check = Callable[[Path, str, Callable[[str], None], Callable[[str], None]], None]
#: Where a version's check answer starts in its description.


class PictureMakerDialog(PictureKeepMixin, wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        *,
        request: Request,
        make_video: Callable[[Path], None] | None,
        announce: Callable[[str], None],
        inspect_version: Callable[..., None] | None = None,
        revise: Request | None = None,
        title: str = "Make a picture with AI",
        page: PageExtras | None = None,
        check: Check | None = None,
        start: Path | None = None,
    ) -> None:
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        from quill.stability.task_manager import UiLifetimeToken

        self._revise = revise
        #: Asks the app's own picture AI one question about a version's file
        #: (:func:`~quill.core.ai.picture_maker.check_question`): what was asked of
        #: it, and was it done. Every new version is checked; ``None`` never checks.
        self._check = check
        #: What each version was asked to be, for its check ("" for a brought picture).
        self.version_asked: list[str] = []
        self.revision_lifetime = UiLifetimeToken()
        self._inspect_version = inspect_version
        self._request = request
        self._make_video = make_video
        self._announce = announce
        self._page = page
        self._save_as = page.save_as if page is not None else None
        self.turns: list[str] = []
        self.versions: list[tuple[Path, str]] = []
        self.version_evidence = []
        self._busy = False
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(
            wx.StaticText(self, label="&Describe the picture, or the change you want"),
            0,
            wx.LEFT | wx.TOP,
            10,
        )
        self.words = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 560, 80))
        set_accessible_name(self.words, "Describe the picture, or the change you want")
        self.words.SetHelpText(
            "First, describe the whole picture. After that, say only what to change, such as "
            "make the background darker; every earlier request is kept."
        )
        layout.Add(self.words, 0, wx.EXPAND | wx.ALL, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label="S&hape"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.shape = wx.Choice(self, choices=[label for label, _s, _a in IMAGE_SIZES.values()])
        set_accessible_name(self.shape, "Shape")
        self.shape.SetHelpText("Wide for a YouTube video, square for a cover, tall for Shorts.")
        self.shape.SetSelection(0)
        row.Add(self.shape, 0, wx.RIGHT, 8)
        self.make = wx.Button(self, label="&Make the picture")
        self.make.SetHelpText(
            "Send the description to your AI provider after you approve it, then have the "
            "picture described to you."
        )
        if inspect_version is not None:
            self.make.SetHelpText(
                "Generate from text after approval with a billing-enabled API key. "
                "Inspect the result separately."
            )
        self.make.Bind(wx.EVT_BUTTON, self._on_make)
        row.Add(self.make, 0)
        layout.Add(row, 0, wx.LEFT | wx.RIGHT, 10)
        self.background: wx.Choice | None = None
        self.colour: wx.TextCtrl | None = None
        self._backgrounds: list[tuple[str, str]] = []
        if page is not None:
            self._add_page_choices(layout, page)
        layout.Add(wx.StaticText(self, label="&Versions"), 0, wx.LEFT | wx.TOP, 10)
        self.list = wx.ListBox(self, size=dip_size(self, 560, 90))
        set_accessible_name(self.list, "Versions")
        self.list.SetHelpText(
            "Every picture made so far, newest last. Choose one to hear its description."
        )
        self.list.Bind(wx.EVT_LISTBOX, self._on_version)
        layout.Add(self.list, 0, wx.EXPAND | wx.ALL, 10)
        layout.Add(wx.StaticText(self, label="Description of the chosen version"), 0, wx.LEFT, 10)
        self.description = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 560, 110)
        )
        set_accessible_name(self.description, "Description of the chosen version")
        self.description.SetHelpText(
            "What the vision model sees in the picture, from a separate look, not the "
            "generator's own claim."
        )
        layout.Add(self.description, 0, wx.EXPAND | wx.ALL, 10)
        self.preview = PicturePreview(self, "Chosen version", (560, 300))
        self.preview.SetHelpText(
            "The chosen version, for anyone who can see the screen. Its description is above."
        )
        layout.Add(self.preview, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.inspect = wx.Button(self, label="&Inspect selected version...")
        self.inspect.SetHelpText(
            "Open this version in Screenshot Inspector. Local OCR and editing work offline."
        )
        self.inspect.Bind(wx.EVT_BUTTON, self._on_inspect)
        self.compare = wx.Button(self, label="Compare with first versi&on")
        self.compare.SetHelpText(
            "Measure pixel differences between the first and selected versions locally."
        )
        self.compare.Bind(wx.EVT_BUTTON, self._on_compare)
        self.compare.Show(inspect_version is not None)
        row.Add(self.compare, 0, wx.RIGHT, 8)
        self.revise = wx.Button(self, label="&Revise this copy...")
        self.revise.SetHelpText(
            "Preview sending the selected version and edit instructions "
            "to your supported image-edit provider. A billing-enabled API key is required."
        )
        self.revise.Bind(wx.EVT_BUTTON, lambda event: self._on_make(event, revision=True))
        self.revise.Show(revise is not None)
        row.Add(self.revise, 0, wx.RIGHT, 8)
        self.checker = wx.Button(self, label="&Check with AI")
        self.checker.SetHelpText(
            "Ask your picture AI, separately, about the chosen version: did it do what was "
            "asked, Yes, Partly or No, and what does it show now. Every new version is "
            "checked by itself; this checks the chosen one again."
        )
        self.checker.Bind(wx.EVT_BUTTON, lambda _e: self.check_version(self.list.GetSelection()))
        self.checker.Show(check is not None)
        row.Add(self.checker, 0, wx.RIGHT, 8)
        self.opener = wx.Button(self, label="Open a pic&ture...")
        self.opener.SetHelpText(
            "Start from a picture on this computer: it becomes a new version, is described, "
            "and can then be changed with Revise this copy as often as you like."
        )
        self.opener.Bind(wx.EVT_BUTTON, self._on_open_picture)
        self.opener.Show(revise is not None or check is not None)
        row.Add(self.opener, 0, wx.RIGHT, 8)
        self.saver = wx.Button(self, label="Save &As...")
        self.saver.SetHelpText("Save a copy of the chosen version wherever you like.")
        self.saver.Bind(wx.EVT_BUTTON, self._on_save_as)
        row.Add(self.saver, 0, wx.RIGHT, 8)
        self.tagger = wx.Button(self, label="Picture tag and alt te&xt...")
        self.tagger.SetHelpText(
            "The web tag for the chosen version: Short, Medium or Long alternative text from "
            "your picture AI (Try again for new drafts), a width, and Copy Tag."
        )
        self.tagger.Bind(wx.EVT_BUTTON, self._on_tag)
        row.Add(self.tagger, 0, wx.RIGHT, 8)
        self.viewer = wx.Button(self, label="View in &browser")
        self.viewer.SetHelpText(
            "Open a simple page on this computer with the chosen version and its description, "
            "for anyone who can see the screen. Nothing is sent."
        )
        self.viewer.Bind(wx.EVT_BUTTON, self._on_view)
        row.Add(self.viewer, 0, wx.RIGHT, 8)
        self.inspect.Show(inspect_version is not None)
        row.Add(self.inspect, 0, wx.RIGHT, 8)
        self.video = wx.Button(self, label="Make a video &with this picture...")
        self.video.SetHelpText("Use the chosen version as the picture of a YouTube video.")
        self.video.Bind(wx.EVT_BUTTON, self._on_video)
        row.Add(self.video, 0, wx.RIGHT, 8)
        self.folder = wx.Button(self, label="Open &folder")
        self.folder.SetHelpText("Open the folder where the pictures are saved.")
        self.folder.Bind(wx.EVT_BUTTON, self._on_folder)
        row.Add(self.folder, 0, wx.RIGHT, 8)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close. The pictures stay saved.")
        row.Add(close, 0)
        layout.Add(row, 0, wx.ALL, 10)
        self.page_buttons: list[wx.Button] = []
        if page is not None:
            self._add_page_buttons(layout, page)
        self.video.Show(make_video is not None)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)
        self._sync()
        self.words.SetFocus()
        if start is not None:
            self.add_picture_file(start)

    # -- the page's extras (wordpress.md 6.9) ------------------------------ #

    def _add_page_choices(self, layout: wx.BoxSizer, page: PageExtras) -> None:
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label="Bac&kground"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._backgrounds = [
            (key, label) for key, label in BACKGROUNDS if key != "transparent" or page.transparent
        ]
        self.background = wx.Choice(self, choices=[label for _k, label in self._backgrounds])
        set_accessible_name(self.background, "Background")
        self.background.SetHelpText(
            "Normal lets the picture have its own background. Solid colour uses the colour you "
            "name. Transparent is offered only when your provider can make one: OpenAI image "
            "models can, Google Imagen cannot."
        )
        self.background.SetSelection(0)
        self.background.Bind(wx.EVT_CHOICE, lambda _e: self._sync())
        row.Add(self.background, 0, wx.RIGHT, 8)
        row.Add(wx.StaticText(self, label="Co&lour"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.colour = wx.TextCtrl(self, size=dip_size(self, 160, -1))
        set_accessible_name(self.colour, "Colour")
        palette = f" Your site's colours: {', '.join(page.palette)}." if page.palette else ""
        self.colour.SetHelpText(
            "The solid background colour, in words, such as navy or warm cream." + palette
        )
        row.Add(self.colour, 0)
        layout.Add(row, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        suggest = page.suggest
        if suggest is not None:
            button = wx.Button(self, label="Suggest from &Page Content")
            button.SetHelpText(
                "Your chosen AI reads the page, or the selection, and proposes a description, a "
                "shape and a background. They land in these fields for you to change; nothing "
                "is made until you press Make the Picture."
            )
            button.Bind(wx.EVT_BUTTON, lambda _e: suggest(self.fill))
            layout.Add(button, 0, wx.LEFT | wx.TOP, 10)

    def _add_page_buttons(self, layout: wx.BoxSizer, page: PageExtras) -> None:
        row = wx.WrapSizer(wx.HORIZONTAL)
        actions: list[tuple[str, str, Callable[[Path], None] | None]] = [
            (
                "Describe &Image",
                "A fresh, longer description of the chosen version from your chosen AI: subject, "
                "arrangement, colours, any words, and problems.",
                page.describe,
            ),
            (
                "Open in Image Vi&ewer",
                "Open the chosen version in the picture viewer Windows uses.",
                page.open_viewer,
            ),
            (page.insert_label, page.insert_help, page.insert),
        ]
        for label, help_text, run in actions:
            if run is None:
                continue
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, r=run: self._on_page_action(r))
            row.Add(button, 0, wx.RIGHT | wx.BOTTOM, 8)
            self.page_buttons.append(button)
        layout.Add(row, 0, wx.LEFT | wx.RIGHT, 10)

    def _on_page_action(self, run: Callable[[Path], None]) -> None:
        picture = self.chosen()
        if picture is not None:
            run(picture)

    def fill(self, suggestion: PictureSuggestion) -> None:
        """Put a suggestion in the fields, to be changed; nothing is made."""
        if not self:
            return
        self.words.ChangeValue(suggestion.description)
        sizes = list(IMAGE_SIZES)
        if suggestion.shape in sizes:
            self.shape.SetSelection(sizes.index(suggestion.shape))
        if self.background is not None:
            keys = [key for key, _label in self._backgrounds]
            if suggestion.background in keys:
                self.background.SetSelection(keys.index(suggestion.background))
        if self.colour is not None:
            self.colour.ChangeValue(suggestion.colour)
        self._sync()
        self.words.SetFocus()

    def background_choice(self) -> tuple[str, str]:
        """``(background key, colour)`` as chosen; ``("normal", "")`` without the extras."""
        if self.background is None or self.colour is None or not self._backgrounds:
            return "normal", ""
        index = max(0, self.background.GetSelection())
        return self._backgrounds[index][0], self.colour.GetValue().strip()

    def _sync(self) -> None:
        has = bool(self.versions)
        self.preview.show_file(self.chosen())
        self.revise.Enable(has and not self._busy)
        self.checker.Enable(has and not self._busy)
        self.opener.Enable(not self._busy)
        for button in (self.saver, self.tagger, self.viewer):
            button.Enable(has)
        self.compare.Enable(self.list.GetSelection() > 0)
        self.inspect.Enable(has)
        self.video.Enable(has)
        self.folder.Enable(has)
        for button in getattr(self, "page_buttons", []):
            button.Enable(has)
        if self.colour is not None:
            self.colour.Enable(self.background_choice()[0] == "solid")
        again = "&Make another from text" if self._inspect_version else "&Make the change"
        self.make.SetLabel(again if self.turns else "&Make the picture")
        self.make.Enable(not self._busy)

    def _on_make(self, _event: wx.Event, *, revision: bool = False) -> None:
        words = self.words.GetValue().strip()
        if not words:
            self._announce(
                "Describe the picture first." if not self.turns else "Say what to change first."
            )
            self.words.SetFocus()
            return
        if self._busy:
            return
        turns = [*self.turns, words]
        size = list(IMAGE_SIZES)[max(0, self.shape.GetSelection())]
        self._busy = True
        self._sync()

        def done(path: Path, description: str) -> None:
            if not self:
                return
            self._busy = False
            if self._inspect_version is not None:
                from quill.core.studio_capture import verify_still_picture

                try:
                    evidence = verify_still_picture(
                        path, f"Picture Maker version {len(self.versions) + 1}"
                    )
                except (ValueError, OSError) as error:
                    failed(str(error))
                    return
                self.add_version(evidence, description)
            else:
                self._append_version(path, description)
            if not revision:
                self.turns = turns
            self.version_asked.append(words if revision else "; ".join(turns))
            self.words.ChangeValue("")
            self._sync()
            self.description.SetFocus()
            if self._check is not None:
                self.check_version(len(self.versions) - 1)

        def failed(message: str) -> None:
            if not self:
                return
            self._busy = False
            self._sync()
            self._announce(message)

        if revision:
            index = self.list.GetSelection()
            if self._revise is None or not 0 <= index < len(self.versions):
                failed("Choose a source version first.")
                return
            # Studio's versions carry checked evidence; every other app's are files.
            source = (
                self.version_evidence[index]
                if index < len(self.version_evidence)
                else self.versions[index][0]
            )
            self._revise(source, words, self.revision_lifetime, done, failed)
            return
        if self._page is None:
            self._request(turns, size, done, failed)
            return
        background, colour = self.background_choice()
        self._request(turns, size, done, failed, background=background, colour=colour)

    def check_version(self, index: int) -> None:
        """Ask the picture AI about version *index*; its answer joins the description."""
        if self._check is None or self._busy or not 0 <= index < len(self.versions):
            return
        from quill.core.ai.picture_maker import check_question, check_verdict, first_sentence

        path, _description = self.versions[index]
        asked = self.version_asked[index] if index < len(self.version_asked) else ""
        number = index + 1
        self._busy = True
        self._sync()
        self._announce(f"Checking version {number} with your picture AI.")

        def answered(answer: str) -> None:
            if not self:
                return
            self._busy = False
            verdict, seen = check_verdict(answer)
            seen = seen or "No answer came back."
            words = f"{verdict}. {seen}" if verdict else seen
            base = self.versions[index][1].split(CHECK_MARK, 1)[0]
            self.versions[index] = (path, f"{base}{CHECK_MARK}{words}")
            if self.list.GetSelection() == index:
                self.description.ChangeValue(self.versions[index][1])
            self._sync()
            first = first_sentence(seen).rstrip(".")
            said = f"{verdict}. {first}" if verdict else first
            self._announce(f"Version {number} checked: {said}.")

        def failed(message: str) -> None:
            if not self:
                return
            self._busy = False
            self._sync()
            self._announce(f"Version {number} was not checked: {message}")

        self._check(path, check_question(asked), answered, failed)

    def add_version(self, evidence, description):
        self.version_evidence.append(evidence)
        self._append_version(Path(evidence.path), description)
        self._sync()

    def _append_version(self, path, description):
        self.versions.append((path, description))
        self.list.Append(f"Version {len(self.versions)}: {path.name}")
        self.list.SetSelection(len(self.versions) - 1)
        self.description.ChangeValue(description)

    def _on_version(self, _event: wx.Event) -> None:
        index = self.list.GetSelection()
        if 0 <= index < len(self.versions):
            self.description.ChangeValue(self.versions[index][1])
            self._sync()

    def chosen(self) -> Path | None:
        index = self.list.GetSelection()
        return self.versions[index][0] if 0 <= index < len(self.versions) else None

    def _on_compare(self, _event: wx.Event) -> None:
        from quill.core.screenshot_project import compare_screenshots

        index = self.list.GetSelection()
        if index <= 0:
            return
        try:
            result = compare_screenshots(self.version_evidence[0], self.version_evidence[index])
            summary = result["status"]
            if result["same_dimensions"]:
                summary += f". {result['changed_pixels']} pixels differ"
                summary += f" ({result['changed_percent']:.2f}%)."
        except (OSError, ValueError) as error:
            summary = str(error)
        self.description.ChangeValue(f"Version 1 compared with version {index + 1}. {summary}")
        self.description.SetFocus()

    def _on_inspect(self, _event: wx.Event) -> None:
        path = self.chosen()
        if path is not None and self._inspect_version is not None:
            self._inspect_version(self.version_evidence[self.list.GetSelection()])
            self.list.SetFocus()

    def _on_video(self, _event: wx.Event) -> None:
        picture = self.chosen()
        if picture is not None and self._make_video is not None:
            self.EndModal(wx.ID_CANCEL)
            self._make_video(picture)

    def _on_folder(self, _event: wx.Event) -> None:
        picture = self.chosen()
        if picture is not None:
            import os

            os.startfile(str(picture.parent))  # noqa: S606 - the user's own folder


class PageExtras:
    """What the WordPress Picture Maker adds to the window (wordpress.md 6.9).

    Each callable gets the chosen version's file; ``None`` leaves its button out.
    *suggest* gets :meth:`PictureMakerDialog.fill`, to call when the AI answers.
    """

    def __init__(
        self,
        *,
        transparent: bool,
        palette: list[str] | None = None,
        suggest: Callable[[Callable[[PictureSuggestion], None]], None] | None = None,
        describe: Callable[[Path], None] | None = None,
        open_viewer: Callable[[Path], None] | None = None,
        save_as: Callable[[Path], None] | None = None,
        insert: Callable[[Path], None] | None = None,
        insert_label: str = "I&nsert into Document...",
        insert_help: str = (
            "Open the picture dialog for the chosen version: alternative text, caption and "
            "width. It is uploaded to the Media Library when you press Insert."
        ),
    ) -> None:
        self.transparent = transparent
        self.palette = palette or []
        self.suggest = suggest
        self.describe = describe
        self.open_viewer = open_viewer
        self.save_as = save_as
        self.insert = insert
        self.insert_label = insert_label
        self.insert_help = insert_help


def open_picture_maker(parent: Any, show_modal: Callable[[Any, str], int], **kwargs: Any) -> None:
    """Run the Picture Maker through the editor's own modal path."""
    dialog = PictureMakerDialog(parent, **kwargs)
    try:
        show_modal(dialog, dialog.GetTitle())
    finally:
        dialog.Destroy()
