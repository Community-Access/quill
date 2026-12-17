"""Picture tag: the web tag for a picture, with alternative text a person chooses.

Opened from the shared Picture Maker (Scan, Studio, QUILLPress and QUILL). The
person says why the picture is there (**Purpose**: Informative, Decorative,
Functional, Image of text or Complex) and, if they like, where it is used; the
picture AI drafts Short, Medium and Long alternative text for that purpose;
**Try again** asks for fresh drafts as often as wanted; every draft is editable.
A **decorative** picture is never sent: its tag is ``alt=""`` with no caption,
and Copy and Save with description say why they have nothing to give. The tag
is shown read-only, updated as the choices change, and copied with one button.
**View in browser** writes a simple local page a sighted helper can look at.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import picture_tag as pt
from quill.core.ai.reviewed_picture_alt import (
    DECORATIVE_NOTE,
    PURPOSE_SETTLE_MS,
    PURPOSES,
    is_decorative,
)
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, set_accessible_name
from quill.ui.dpi import dip_size

#: ``ask(question, answered, failed)``: one question about the picture to its AI.
Ask = Callable[[str, Callable[[str], None], Callable[[str], None]], None]


def picture_size(path: Path) -> tuple[int, int]:
    from PIL import Image

    with Image.open(path) as image:
        return image.size


def write_viewing_page(
    picture: Path, alt: str, description: str, tag: str, *, decorative: bool = False
) -> Path:
    """The local page beside the picture, or in the temporary folder if that is read-only."""
    import tempfile

    page = pt.viewing_page(picture, alt, description, tag, decorative=decorative)
    for folder in (picture.parent, Path(tempfile.gettempdir()) / "QUILL picture pages"):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / f"{picture.stem} - view.html"
            target.write_text(page, encoding="utf-8")
            return target
        except OSError:
            continue
    raise OSError("No folder could hold the page.")


def view_in_browser(
    picture: Path, alt: str, description: str, tag: str, *, decorative: bool = False
) -> str:
    """Open the local page; returns the sentence to say. Nothing is sent anywhere."""
    try:
        page = write_viewing_page(picture, alt, description, tag, decorative=decorative)
    except OSError as error:
        return f"The page could not be written: {error}"
    if wx.LaunchDefaultBrowser(page.resolve().as_uri()):
        return "Opened the picture in your web browser."
    return f"The page is saved as {page}, but no browser opened."


class PictureTagDialog(wx.Dialog):
    """Alternative text (Short, Medium, Long, Try again), size, and the tag to copy."""

    def __init__(
        self,
        parent: Any,
        picture: Path,
        *,
        ask: Ask | None,
        announce: Callable[[str], None],
        description: str = "",
        purpose: str = "Informative",
    ) -> None:
        super().__init__(
            parent,
            title=f"Picture tag: {picture.name}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.picture = picture
        self._ask = ask
        self._announce = announce
        self.description_text = description
        self.pixels = picture_size(picture)
        self.drafts: dict[str, str] = {label: "" for label, _key in pt.LENGTHS}
        self._shown = "Short"
        self._waiting = False
        self.purpose_name = purpose if purpose in PURPOSES else "Informative"
        self._drafted_for = ""  # the purpose the drafts on screen were written for
        self._settled = self.purpose_name  # the purpose whose consequences have run
        self._settle: wx.CallLater | None = None
        layout = wx.BoxSizer(wx.VERTICAL)

        # Why the picture is there comes first: it decides what good alternative
        # text is far more than its length does (W3C images tutorial order).
        layout.Add(wx.StaticText(self, label="&Purpose of the picture"), 0, wx.ALL, 8)
        self.purpose = wx.Choice(self, choices=list(PURPOSES))
        set_accessible_name(self.purpose, "Purpose of the picture")
        self.purpose.SetStringSelection(self.purpose_name)
        self.purpose.SetHelpText(
            "Informative: it shows something. Decorative: it adds nothing, so its "
            'alternative text is empty (alt="") and it is never sent to AI. Functional: '
            "it is a link or button. Image of text: its words. Complex: a chart, diagram "
            "or map, with a long description."
        )
        self.purpose.Bind(wx.EVT_CHOICE, self._on_purpose)
        layout.Add(self.purpose, 0, wx.LEFT | wx.RIGHT, 8)
        self.note = wx.StaticText(self, label=DECORATIVE_NOTE)
        self.note.Wrap(self.FromDIP(520))  # sized in, then hidden: no gap, no squeeze
        layout.Add(self.note, 0, wx.ALL, 8)

        layout.Add(
            wx.StaticText(self, label="Where it is &used (optional)"), 0, wx.LEFT | wx.RIGHT, 8
        )
        self.context = wx.TextCtrl(self, size=dip_size(self, 520, -1))
        set_accessible_name(self.context, "Where it is used (optional)")
        self.context.SetHelpText(
            "A few words about the page or post the picture goes in. They go to your "
            "picture AI with the picture when you press Try again."
        )
        layout.Add(self.context, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        layout.Add(wx.StaticText(self, label="&Length of the alternative text"), 0, wx.ALL, 8)
        self.length = wx.Choice(self, choices=[label for label, _key in pt.LENGTHS])
        self.length.SetSelection(0)
        self.length.SetHelpText(
            "Short is one sentence. Medium adds context. Long is tagged with a short alt and "
            "the long description as a caption under the picture."
        )
        self.length.Bind(wx.EVT_CHOICE, self._on_length)
        layout.Add(self.length, 0, wx.LEFT | wx.RIGHT, 8)

        layout.Add(wx.StaticText(self, label="&Alternative text"), 0, wx.ALL, 8)
        self.alt = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 520, 90))
        self.alt.SetHelpText(
            "The words a screen reader says for the picture. Change them freely; your "
            "changes are kept for this length."
        )
        self.alt.Bind(wx.EVT_TEXT, self._on_alt)
        layout.Add(self.alt, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self.again = wx.Button(self, label="&Try again")
        self.again.SetHelpText(
            "Ask your picture AI for three new drafts, Short, Medium and Long. As often as "
            "you like; the picture is sent each time."
        )
        self.again.Bind(wx.EVT_BUTTON, lambda _e: self.request_drafts())
        self.again.Show(ask is not None)
        layout.Add(self.again, 0, wx.ALL, 8)

        layout.Add(wx.StaticText(self, label="&Width"), 0, wx.LEFT | wx.RIGHT, 8)
        width, height = self.pixels
        self.widths = [0] + [w for w in pt.WIDTHS if w < width]
        self.width = wx.Choice(
            self,
            choices=[f"Actual size, {width} by {height} pixels"]
            + [f"{w} pixels wide" for w in self.widths[1:]],
        )
        self.width.SetSelection(0)
        self.width.SetHelpText("How wide the picture shows; the height keeps its proportion.")
        self.width.Bind(wx.EVT_CHOICE, lambda _e: self.refresh_tag())
        layout.Add(self.width, 0, wx.ALL, 8)

        self.shrink = wx.CheckBox(self, label="&Shrink to fit small screens")
        self.shrink.SetValue(True)
        self.shrink.SetHelpText(
            "Adds max-width 100 percent and height auto, so the picture never runs off a "
            "phone screen."
        )
        self.shrink.Bind(wx.EVT_CHECKBOX, lambda _e: self.refresh_tag())
        layout.Add(self.shrink, 0, wx.LEFT | wx.RIGHT, 8)

        layout.Add(wx.StaticText(self, label="Picture ta&g"), 0, wx.ALL, 8)
        self.tag = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 520, 110)
        )
        self.tag.SetHelpText(
            "The HTML for a web page, read-only. Read it line by line, or copy it with Copy Tag."
        )
        layout.Add(self.tag, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        copy_tag = wx.Button(self, label="&Copy tag")
        copy_tag.SetHelpText("Put the picture tag on the clipboard.")
        copy_tag.Bind(wx.EVT_BUTTON, lambda _e: self.copy(self.tag.GetValue(), "Tag"))
        copy_alt = wx.Button(self, label="Copy alternative te&xt")
        copy_alt.SetHelpText("Put only the alternative text on the clipboard.")
        copy_alt.Bind(wx.EVT_BUTTON, lambda _e: self.copy_alt())
        browser = wx.Button(self, label="View in &browser")
        browser.SetHelpText(
            "Open a simple page on this computer showing the picture, its alternative text "
            "and the tag, for anyone who can see the screen. Nothing is sent."
        )
        browser.Bind(wx.EVT_BUTTON, lambda _e: self.open_page())
        embed = wx.Button(self, label="Save with &description...")
        embed.SetHelpText(
            "Save a copy of the picture with this alternative text written inside it, so "
            "iPhone Photos, Windows and photo libraries show and speak it wherever the "
            "picture goes. JPEG is what every phone reads. The picture itself is not changed."
        )
        embed.Bind(wx.EVT_BUTTON, lambda _e: self.save_described())
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close. Copied text stays on the clipboard.")
        for button in (copy_tag, copy_alt, browser, embed):
            row.Add(button, 0, wx.RIGHT, 8)
        row.Add(close, 0)
        layout.Add(row, 0, wx.ALL, 8)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        bind_close_button(self, close, modeless=False)
        self.SetSizerAndFit(layout)
        self._apply_purpose()
        self.refresh_tag()
        (self.alt if self.alt.IsEnabled() else self.purpose).SetFocus()
        if ask is not None and not is_decorative(self.purpose_name):
            wx.CallAfter(self.request_drafts)

    # -- drafts ---------------------------------------------------------- #

    def request_drafts(self) -> None:
        if self._ask is None or self._waiting or is_decorative(self.purpose_name):
            return
        self._waiting = True
        if wx.Window.FindFocus() is self.again:  # a disabled button drops focus to nowhere
            self.alt.SetFocus()
        self.again.Enable(False)
        self._drafted_for = self.purpose_name
        self._announce("Asking your picture AI for alternative text.")
        self._ask(
            pt.drafts_question(self.context.GetValue().strip(), self.purpose_name),
            self._answered,
            self._failed,
        )

    def _answered(self, answer: str) -> None:
        if not self:
            return
        self._waiting = False
        self.again.Enable(not is_decorative(self.purpose_name))
        try:
            drafts = pt.read_drafts(answer)
        except (ValueError, KeyError) as error:
            self._announce(f"The alternative text could not be read: {error}. Try again.")
            return
        self.drafts = drafts
        self._show(self._shown)
        self._announce(f"Alternative text ready. {self._shown}: {drafts[self._shown]}")

    def _failed(self, why: str) -> None:
        if not self:
            return
        self._waiting = False
        self.again.Enable(not is_decorative(self.purpose_name))
        self._announce(f"No alternative text: {why}")

    # -- choices --------------------------------------------------------- #

    def decorative(self) -> bool:
        return is_decorative(self.purpose_name)

    def _apply_purpose(self) -> None:
        """Decorative sets the words aside: read only, still readable, never used.

        Read only rather than disabled: a disabled box leaves the Tab order, and a
        screen reader user could no longer reach the words kept for them. Length
        stays usable for the same reason; only Try again, which would send, is off.
        """
        decorative = self.decorative()
        for control in (self.context, self.alt):
            control.SetEditable(not decorative)
        self.again.Enable(not decorative and not self._waiting)
        self.note.Show(decorative)
        self.Layout()

    def _on_purpose(self, _event: wx.Event | None) -> None:
        """At once: the tag and what can be edited. After a rest: everything else."""
        self.purpose_name = self.purpose.GetStringSelection() or "Informative"
        self._apply_purpose()
        self.refresh_tag()
        if self._settle is not None:
            self._settle.Stop()
        self._settle = wx.CallLater(PURPOSE_SETTLE_MS, self.purpose_settled)

    def purpose_settled(self) -> None:
        """The purpose has rested: pick its length and say what changed, once."""
        self._settle = None
        if not self or self.purpose_name == self._settled:
            return
        self._settled = self.purpose_name
        # The length that suits the purpose: a chart wants its long description.
        if self.purpose_name == "Complex":
            self.length.SetStringSelection("Long")
            self._show("Long")
        elif self.purpose_name in ("Functional", "Image of text"):
            self.length.SetStringSelection("Short")
            self._show("Short")
        if self.decorative():
            self._announce(DECORATIVE_NOTE)
        elif self._ask is not None and self._drafted_for and self._drafted_for != self.purpose_name:
            self._announce(f"Press Try again for drafts written for {self.purpose_name}.")

    def _show(self, label: str) -> None:
        self._shown = label
        self.alt.ChangeValue(self.drafts.get(label, ""))
        self.refresh_tag()

    def _on_length(self, _event: wx.Event) -> None:
        self._show(self.length.GetStringSelection() or "Short")

    def _on_alt(self, _event: wx.Event) -> None:
        self.drafts[self._shown] = self.alt.GetValue()
        self.refresh_tag()

    def choice(self) -> pt.TagChoice:
        width = self.widths[max(0, self.width.GetSelection())]
        if self.decorative():
            return pt.TagChoice("", "", width, self.shrink.GetValue(), decorative=True)
        if self._shown == "Long":
            # The web's way: a short alt, and the long description as a caption.
            short = self.drafts.get("Short", "") or self.alt.GetValue()
            return pt.TagChoice(short, self.alt.GetValue(), width, self.shrink.GetValue())
        return pt.TagChoice(self.alt.GetValue(), "", width, self.shrink.GetValue())

    def refresh_tag(self) -> None:
        self.tag.ChangeValue(pt.picture_tag(self.picture.name, self.pixels, self.choice()))

    # -- out ------------------------------------------------------------- #

    def copy(self, text: str, what: str) -> None:
        from quill.ui.say_commands import set_clipboard_text

        if not text.strip():
            self._announce(f"{what} is empty; nothing was copied.")
        elif set_clipboard_text(text):
            self._announce(f"{what} copied.")
        else:
            self._announce("The clipboard is busy. Try again.")

    def copy_alt(self) -> None:
        if self.decorative():
            self._announce("Decorative: the alternative text is empty on purpose. Nothing copied.")
            return
        self.copy(self.alt.GetValue(), "Alternative text")

    def save_described(self) -> None:
        from quill.io.picture_metadata import DescribedCopyError, write_accessible_copy
        from quill.ui.dialog_contract import show_modal_dialog

        if self.decorative():
            # A described copy carries words for photo apps to speak; a decorative
            # picture has none by definition, so nothing is saved rather than a copy
            # whose description fields say the wrong thing.
            self._announce(
                "A decorative picture has no description to save inside it. "
                "Choose another purpose to describe it. Nothing was saved."
            )
            self.purpose.SetFocus()
            return
        choice = self.choice()
        if not choice.alt.strip():
            self._announce("Write the alternative text first; nothing was saved.")
            self.alt.SetFocus()
            return
        with wx.FileDialog(
            self,
            "Save the picture with its description",
            defaultDir=str(self.picture.parent),
            defaultFile=f"{self.picture.stem} - described.jpg",
            wildcard="JPEG picture, best for phones (*.jpg)|*.jpg|PNG picture (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as picker:
            if show_modal_dialog(picker, "Save the picture with its description") != wx.ID_OK:
                return
            target = Path(picker.GetPath())
        long_text = choice.long_description or self.drafts.get("Long", "")
        try:
            saved = write_accessible_copy(self.picture, target, choice.alt, long_text)
        except (DescribedCopyError, ValueError) as error:
            self._announce(f"Not saved: {error}")
            return
        self._announce(f"Saved {saved.name} with its description inside.")

    def open_page(self) -> None:
        self._announce(
            view_in_browser(
                self.picture,
                self.choice().alt,
                self.description_text,
                self.tag.GetValue(),
                decorative=self.decorative(),
            )
        )
