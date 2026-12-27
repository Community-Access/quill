"""The three WriteFreely windows: sign in, choose where the post goes, and where it went.

Shared by QUILL and QUILL Lite through :mod:`quill.ui.writefreely_commands`. Each
window is a thin ``wx.Dialog`` that does no network work of its own: the sign-in
window is handed a ``sign_in`` callable that runs on the host's task manager and
answers on the UI thread, so the window keeps answering while a slow server
thinks, and a second press of Sign In starts nothing.

Keyboard contract: OK-type buttons have access keys, Cancel and Close have none
(Enter and Escape already serve them, GATE-14), every control has its help
sentence inline (GATE-LITE-HELP), and sizes are in device-independent pixels.
What is spoken is only what the reader cannot see for itself: a sign-in failure
that arrives while focus is elsewhere, and the outcome of Copy Link.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.core.writefreely.api import WriteFreelyCollection
from quill.ui.dialog_contract import apply_modal_ids, dialog_alive
from quill.ui.dpi import dip

__all__ = [
    "DRAFTS_LABEL",
    "SIGN_IN_TITLE",
    "PUBLISH_TITLE",
    "RESULT_TITLE",
    "WriteFreelyPublishDialog",
    "WriteFreelyResultDialog",
    "WriteFreelySignInDialog",
]

SIGN_IN_TITLE = "Sign In to WriteFreely"
PUBLISH_TITLE = "Publish to WriteFreely"
RESULT_TITLE = "WriteFreely Post"
DRAFTS_LABEL = "Drafts (only you can see it)"

#: What a sign-in callable is given: the three fields, then the two ends.
SignIn = Callable[[str, str, str, Callable[[Any], None], Callable[[str], None]], None]


def _label(wx: Any, dialog: Any, sizer: Any, text: str) -> None:
    """A field's label. Create it *before* the field: on wxMSW a control is named
    by the StaticText created just before it, and its access key lands there too."""
    sizer.Add(wx.StaticText(dialog, label=text), 0, wx.LEFT | wx.RIGHT | wx.TOP, dip(dialog, 12))


def _field(wx: Any, dialog: Any, sizer: Any, control: Any, proportion: int = 0) -> None:
    sizer.Add(control, proportion, wx.EXPAND | wx.LEFT | wx.RIGHT, dip(dialog, 12))


def _focus_on_show(dialog: Any, control: Any) -> None:
    """Focus *control* once the window is up; SetFocus before that is lost on wxMSW,
    and the contract's own first-control focus would then win."""
    from quill.ui.focus_when_shown import focus_when_shown

    dialog._quill_keep_initial_focus = True
    focus_when_shown(control)


class WriteFreelySignInDialog:
    """Instance address, username and password, and a Sign In that runs off the UI thread."""

    def __init__(
        self,
        parent: Any,
        *,
        sign_in: SignIn,
        announce: Callable[[str], None],
        instance: str = "",
        username: str = "",
        notice: str = "",
    ) -> None:
        import wx

        self._wx = wx
        self._sign_in = sign_in
        self._announce = announce
        self._busy = False
        #: The signed-in session once Sign In succeeds; None until then.
        self.session: Any = None

        self.dialog = wx.Dialog(parent, title=SIGN_IN_TITLE)
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self.dialog,
            label=(
                "Sign in once. QUILL keeps only the sign-in WriteFreely gives back, "
                "never your password."
            ),
        )
        intro.Wrap(dip(self.dialog, 420))
        root.Add(intro, 0, wx.ALL, dip(self.dialog, 12))

        _label(wx, self.dialog, root, "&Instance address:")
        self.instance = wx.TextCtrl(self.dialog, value=instance or "write.as")
        self.instance.SetHelpText(
            "The address of your WriteFreely instance: write.as for Write.as itself, "
            "or your own instance's address. https is added for you."
        )
        _field(wx, self.dialog, root, self.instance)

        _label(wx, self.dialog, root, "&Username:")
        self.username = wx.TextCtrl(self.dialog, value=username)
        self.username.SetHelpText("Your WriteFreely username, the name you sign in with.")
        _field(wx, self.dialog, root, self.username)

        _label(wx, self.dialog, root, "&Password:")
        self.password = wx.TextCtrl(self.dialog, style=wx.TE_PASSWORD)
        self.password.SetHelpText(
            "Your WriteFreely password. It is sent once, to sign in, and never saved."
        )
        _field(wx, self.dialog, root, self.password)

        # Dialog text, so a reader says it as the window opens (an ended
        # sign-in's notice) and Insert+B rereads it; failures land here too.
        self.status = wx.StaticText(self.dialog, label=notice)
        if notice:
            self.status.Wrap(dip(self.dialog, 420))
        root.Add(self.status, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 12))

        buttons = wx.StdDialogButtonSizer()
        self.ok_button = wx.Button(self.dialog, wx.ID_OK, "&Sign In")
        self.ok_button.SetHelpText(
            "Signs in to the instance with this username and password. The window "
            "stays open and says what went wrong if the instance refuses."
        )
        self.ok_button.SetDefault()
        cancel = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes this window without signing in.")
        buttons.AddButton(self.ok_button)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 12))

        self.dialog.SetSizerAndFit(root)
        self.dialog.SetMinSize(self.dialog.GetSize())
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="&Sign In",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.ok_button.Bind(wx.EVT_BUTTON, lambda _e: self.submit())
        # The first empty field gets the caret: the password, on a second sign-in.
        first_empty = next(
            (field for field in (self.instance, self.username) if not field.GetValue().strip()),
            self.password,
        )
        _focus_on_show(self.dialog, first_empty)

    def submit(self) -> None:
        """Sign In: check the fields, then sign in off the UI thread."""
        if self._busy:
            return
        for field, what in (
            (self.instance, "the instance address"),
            (self.username, "your username"),
            (self.password, "your password"),
        ):
            if not field.GetValue().strip():
                self._problem(f"Type {what}, then press Sign In.", field)
                return
        self._set_busy(True)
        self.status.SetLabel("Signing in...")  # the host says it too: this label is off focus
        self._sign_in(
            self.instance.GetValue().strip(),
            self.username.GetValue().strip(),
            self.password.GetValue(),
            self._succeeded,
            self._failed,
        )

    def _succeeded(self, session: Any) -> None:
        self.session = session
        if dialog_alive(self.dialog) and self.dialog.IsModal():
            self.dialog.EndModal(self._wx.ID_OK)

    def _failed(self, message: str) -> None:
        if not dialog_alive(self.dialog):
            return
        self._set_busy(False)
        lowered = message.lower()
        if "address" in lowered or "reach" in lowered or "http" in lowered:
            field = self.instance
        elif "username" in lowered and "password" not in lowered:
            field = self.username
        else:
            field = self.password
        self._problem(message, field)

    def _problem(self, message: str, field: Any) -> None:
        """Show and say what is wrong, then put the caret where it can be fixed."""
        self.status.SetLabel(message)
        self.status.Wrap(dip(self.dialog, 420))
        self.dialog.Layout()
        field.SetFocus()
        field.SelectAll()
        # After the focus move, so the reader's focus speech does not cut it off;
        # the label changed off focus, so the reader would not say it at all.
        self._wx.CallAfter(self._announce, message)

    def _set_busy(self, busy: bool) -> None:
        # Locked, not disabled: disabling the focused control drops focus to
        # nothing, and a reader then says nothing until the reply arrives.
        self._busy = busy
        for control in (self.instance, self.username, self.password):
            control.SetEditable(not busy)

    def show(self, show_modal: Callable[[Any, str], int]) -> Any:
        """Run the window; the session when signed in, else None."""
        try:
            result = show_modal(self.dialog, SIGN_IN_TITLE)
            return self.session if result == self._wx.ID_OK else None
        finally:
            self.password.SetValue("")  # nothing of it outlives the window
            self.dialog.Destroy()


class WriteFreelyPublishDialog:
    """The post's title and where it goes: one of the account's blogs, or Drafts."""

    #: The result code for Sign Out, which closes the window to sign out.
    SIGN_OUT = 2

    def __init__(
        self,
        parent: Any,
        *,
        signed_in_as: str,
        title: str,
        blogs: Sequence[WriteFreelyCollection],
        destination: str = "",
    ) -> None:
        import wx

        self._wx = wx
        self._blogs = list(blogs)

        self.dialog = wx.Dialog(parent, title=PUBLISH_TITLE)
        root = wx.BoxSizer(wx.VERTICAL)
        who = wx.StaticText(self.dialog, label=signed_in_as)
        root.Add(who, 0, wx.LEFT | wx.RIGHT | wx.TOP, dip(self.dialog, 12))

        _label(wx, self.dialog, root, "&Title:")
        self.title = wx.TextCtrl(self.dialog, value=title)
        self.title.SetHelpText(
            "The post's title, taken from the document. Leave it empty and "
            "WriteFreely uses the post's first heading, if it has one."
        )
        _field(wx, self.dialog, root, self.title)

        _label(wx, self.dialog, root, "&Where it goes:")
        rows = [f"{blog.title} (blog)" for blog in self._blogs] + [DRAFTS_LABEL]
        self.where = wx.ListBox(self.dialog, choices=rows, style=wx.LB_SINGLE)
        self.where.SetMinSize((dip(self.dialog, 360), dip(self.dialog, 120)))
        self.where.SetHelpText(
            "Where the post goes. A blog publishes it there for readers now; Drafts "
            "keeps it unpublished, where only you can see it, until you publish it "
            "on WriteFreely."
        )
        aliases = [blog.alias for blog in self._blogs]
        self.where.SetSelection(
            aliases.index(destination) if destination in aliases else len(rows) - 1
        )
        _field(wx, self.dialog, root, self.where, 1)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.ok_button = wx.Button(self.dialog, wx.ID_OK, "&Publish")
        self.ok_button.SetHelpText(
            "Sends the post to the place chosen in the list. The button says Save "
            "Draft when Drafts is chosen."
        )
        self.ok_button.SetDefault()
        self.sign_out_button = wx.Button(self.dialog, label="Sign &Out")
        self.sign_out_button.SetHelpText(
            f"{signed_in_as} Sign Out ends that sign-in on this computer and on the "
            "instance, and forgets it here. Nothing is published."
        )
        cancel = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes this window without sending anything.")
        for button in (self.ok_button, self.sign_out_button, cancel):
            buttons.Add(button, 0, wx.RIGHT, dip(self.dialog, 8))
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 12))

        self.dialog.SetSizerAndFit(root)
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.sign_out_button.Bind(wx.EVT_BUTTON, lambda _e: self.dialog.EndModal(self.SIGN_OUT))
        self.where.Bind(wx.EVT_LISTBOX, lambda _e: self._sync_button())
        # Enter reaches the default button by itself. No apply_listbox_activation:
        # it makes Space activate, and one stray Space would publish for readers.
        self._sync_button()
        _focus_on_show(self.dialog, self.title)

    def chosen_alias(self) -> str:
        """The chosen blog's alias, or ``""`` for Drafts."""
        index = self.where.GetSelection()
        return self._blogs[index].alias if 0 <= index < len(self._blogs) else ""

    def chosen_label(self) -> str:
        index = self.where.GetSelection()
        return self._blogs[index].title if 0 <= index < len(self._blogs) else "Drafts"

    def _sync_button(self) -> None:
        # The same access key either way, so Alt+P always sends.
        self.ok_button.SetLabel("&Publish" if self.chosen_alias() else "Save Draft (&P)")
        self.dialog.Layout()

    def show(self, show_modal: Callable[[Any, str], int]) -> tuple[str, str, str] | str | None:
        """``(title, alias, label)`` to send, ``"sign_out"``, or ``None`` for Cancel."""
        try:
            result = show_modal(self.dialog, PUBLISH_TITLE)
            if result == self.SIGN_OUT:
                return "sign_out"
            if result != self._wx.ID_OK:
                return None
            return self.title.GetValue().strip(), self.chosen_alias(), self.chosen_label()
        finally:
            self.dialog.Destroy()


class WriteFreelyResultDialog:
    """Where the post went, with its link to copy or open."""

    def __init__(
        self,
        parent: Any,
        *,
        message: str,
        url: str,
        announce: Callable[[str], None],
        copy_text: Callable[[str], None],
        open_url: Callable[[str], object],
    ) -> None:
        import wx

        self._wx = wx
        self._url = url
        self._announce = announce
        self._copy_text = copy_text
        self._open_url = open_url

        self.dialog = wx.Dialog(parent, title=RESULT_TITLE)
        root = wx.BoxSizer(wx.VERTICAL)
        text = message + (f"\nLink: {url}" if url else "")
        _label(wx, self.dialog, root, "&Where the post went:")
        self.report = wx.TextCtrl(
            self.dialog,
            value=text,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP,
        )
        self.report.SetInsertionPoint(0)
        self.report.SetMinSize((dip(self.dialog, 460), dip(self.dialog, 80)))
        self.report.SetHelpText(
            "Where the post went, and its address. Read it line by line with the "
            "arrow keys; the buttons below copy or open the address, and Escape closes."
        )
        _field(wx, self.dialog, root, self.report, 1)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.copy_button = wx.Button(self.dialog, label="&Copy Link")
        self.copy_button.SetHelpText("Copies the post's address to the clipboard.")
        self.open_button = wx.Button(self.dialog, label="&Open in Browser")
        self.open_button.SetHelpText("Opens the post in your web browser.")
        close = wx.Button(self.dialog, wx.ID_CANCEL, "Close")
        close.SetHelpText("Closes this window. The post stays where it went.")
        for button in (self.copy_button, self.open_button, close):
            buttons.Add(button, 0, wx.RIGHT, dip(self.dialog, 8))
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 12))
        self.copy_button.Enable(bool(url))
        self.open_button.Enable(bool(url))
        if url:
            self.copy_button.SetDefault()

        self.dialog.SetSizerAndFit(root)
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.copy_button.Bind(wx.EVT_BUTTON, lambda _e: self.copy_link())
        self.open_button.Bind(wx.EVT_BUTTON, lambda _e: self.open_link())
        _focus_on_show(self.dialog, self.report)

    def copy_link(self) -> None:
        if self._url:
            self._copy_text(self._url)
            self._announce("Link copied.")

    def open_link(self) -> None:
        if self._url:
            self._open_url(self._url)

    def show(self, show_modal: Callable[[Any, str], int]) -> None:
        try:
            show_modal(self.dialog, RESULT_TITLE)
        finally:
            self.dialog.Destroy()
