"""The windows every blog provider shares: sign in, where the post goes, where it went.

WriteFreely, Micropub and Ghost (``quill/ui/writefreely_dialogs.py``,
``micropub_dialogs.py``, ``ghost_dialogs.py``) each have a sign-in window with
its own fields, and the same Publish and result windows; this is the one copy
of what they share, so an accessibility fix lands once:

* every label is created *before* its field, because on wxMSW a control is
  named by the StaticText created just before it, and its access key lands
  there too;
* focus is set once the window is shown (a SetFocus before that is lost);
* nothing focused is disabled while a sign-in is pending -- the fields are made
  read-only instead, and the button refuses a second press;
* an error is shown in the window and spoken *after* the focus moves to the
  field that needs fixing, so the reader's focus speech does not cut it off;
* an ended sign-in is said by the sign-in window's own text, not announced;
* Space in the "where it goes" list does not publish (only Enter does);
* the result box is named by its label, "Where the post went".

Each window is a thin ``wx.Dialog`` that does no network work: the sign-in
window is handed a ``sign_in`` callable that runs on the host's task manager
and answers on the UI thread. Keyboard contract: OK-type buttons have access
keys, Cancel and Close have none (Enter and Escape serve them, GATE-14), every
control has its help sentence inline, and sizes are device-independent.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids, dialog_alive
from quill.ui.dpi import dip

__all__ = [
    "BlogPublishWindow",
    "BlogResultWindow",
    "BlogSignInWindow",
    "PostPlace",
    "add_field",
    "add_label",
    "focus_on_show",
]

#: How wide a wrapped sentence in these windows may run.
_WRAP = 420


def add_label(wx: Any, dialog: Any, sizer: Any, text: str) -> Any:
    """A field's label. Create it *before* the field (see the module docstring)."""
    label = wx.StaticText(dialog, label=text)
    sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, dip(dialog, 12))
    return label


def add_field(wx: Any, dialog: Any, sizer: Any, control: Any, proportion: int = 0) -> None:
    sizer.Add(control, proportion, wx.EXPAND | wx.LEFT | wx.RIGHT, dip(dialog, 12))


def focus_on_show(dialog: Any, control: Any) -> None:
    """Focus *control* once the window is up; SetFocus before that is lost on wxMSW,
    and the contract's own first-control focus would then win."""
    from quill.ui.focus_when_shown import focus_when_shown

    dialog._quill_keep_initial_focus = True
    focus_when_shown(control)


# -- sign in ---------------------------------------------------------------------


class BlogSignInWindow:
    """A sign-in window's shared half. A provider subclass adds its fields.

    The subclass sets ``TITLE`` and implements :meth:`_add_fields` (creating
    each label before its field, with the field's help inline), :meth:`_values`
    (what ``sign_in`` is handed, in order) and :meth:`_field_for` (which field a
    failure sentence is about). It may add buttons in :meth:`_add_buttons`.
    ``sign_in(*values, done, failed)`` runs off the UI thread and calls
    ``done(session)`` or ``failed(sentence)`` back on it.
    """

    TITLE = ""

    def __init__(
        self,
        parent: Any,
        *,
        sign_in: Callable[..., None],
        announce: Callable[[str], None],
        intro: str,
        notice: str = "",
    ) -> None:
        import wx

        self._wx = wx
        self._sign_in = sign_in
        self._announce = announce
        self._busy = False
        #: Every field a person types in, in tab order; locked while busy.
        self._fields: list[Any] = []
        #: ``(field, what)`` for the fields that must not be empty.
        self._required: list[tuple[Any, str]] = []
        #: Fields whose text must not outlive the window (a token, a key, a password).
        self._secrets: list[Any] = []
        #: The signed-in session once a sign-in succeeds; None until then.
        self.session: Any = None

        self.dialog = wx.Dialog(parent, title=self.TITLE)
        root = wx.BoxSizer(wx.VERTICAL)
        # Dialog text, so a reader says it as the window opens (an ended
        # sign-in's notice) and Insert+B rereads it; failures land here too.
        # First, before the intro: a reader says a window's text in creation
        # order, and "your sign-in has ended" must not wait behind the intro.
        self.status = wx.StaticText(self.dialog, label=notice)
        self._status_text = notice
        if notice:
            self.status.Wrap(dip(self.dialog, _WRAP))
        root.Add(self.status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, dip(self.dialog, 12))
        self.intro = wx.StaticText(self.dialog, label=intro)
        self.intro.Wrap(dip(self.dialog, _WRAP))
        root.Add(self.intro, 0, wx.ALL, dip(self.dialog, 12))

        self._add_fields(wx, root)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.ok_button = wx.Button(self.dialog, wx.ID_OK, "&Sign In")
        self.ok_button.SetHelpText(
            "Signs in with what is typed above. The window stays open and says what "
            "went wrong if the site refuses."
        )
        self.ok_button.SetDefault()
        buttons.Add(self.ok_button, 0, wx.RIGHT, dip(self.dialog, 8))
        self._add_buttons(wx, buttons)
        cancel = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes this window without signing in.")
        buttons.Add(cancel, 0, wx.RIGHT, dip(self.dialog, 8))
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
        focus_on_show(self.dialog, self._first_focus())

    # -- the provider's half --------------------------------------------------

    def _add_fields(self, wx: Any, root: Any) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    def _add_buttons(self, wx: Any, buttons: Any) -> None:
        """Extra buttons between Sign In and Cancel; none by default."""

    def _values(self) -> tuple[str, ...]:  # pragma: no cover - abstract
        raise NotImplementedError

    def _field_for(self, message: str) -> Any:
        """The field a failure is about; the last field by default."""
        return self._fields[-1]

    def _first_focus(self) -> Any:
        """The first empty required field, else the last field (the secret, usually)."""
        return next(
            (field for field, _what in self._required if not field.GetValue().strip()),
            self._fields[-1],
        )

    def _on_close(self) -> None:
        """Called once as the window goes away, whatever closed it."""

    # -- the shared half ------------------------------------------------------

    def submit(self) -> None:
        """Sign In: check the fields, then sign in off the UI thread."""
        if self._still_busy() or not self._all_filled():
            return
        self._start("Signing in...")
        self._sign_in(*self._values(), self._succeeded, self._failed)

    def _all_filled(self) -> bool:
        for field, what in self._required:
            if not field.GetValue().strip():
                self._problem(f"Type {what}, then press Sign In.", field)
                return False
        return True

    def _still_busy(self) -> bool:
        """True while a sign-in is pending; a press then repeats what it is waiting for."""
        if self._busy:
            self._announce(self._status_text)
        return self._busy

    def _start(self, status: str) -> None:
        self._set_busy(True)
        self._set_status(status)  # the host says it too: this label is off focus

    def _set_status(self, text: str) -> None:
        """Show *text* in the status line; kept unwrapped, for saying it again."""
        self._status_text = text
        self.status.SetLabel(text)
        self._relayout()

    def _relayout(self) -> None:
        # Fit as well as Layout: a status that wraps to a second line would be
        # clipped for a person reading the screen.
        self.status.Wrap(dip(self.dialog, _WRAP))
        self.dialog.Layout()
        self.dialog.Fit()

    def _succeeded(self, session: Any) -> None:
        self.session = session
        if dialog_alive(self.dialog) and self.dialog.IsModal():
            self.dialog.EndModal(self._wx.ID_OK)

    def _failed(self, message: str) -> None:
        if not dialog_alive(self.dialog):
            return
        self._set_busy(False)
        self._problem(message, self._field_for(message))

    def _problem(self, message: str, field: Any) -> None:
        """Show and say what is wrong, then put the caret where it can be fixed."""
        self._set_status(message)
        field.SetFocus()
        field.SelectAll()
        # After the focus move, so the reader's focus speech does not cut it off;
        # the label changed off focus, so the reader would not say it at all.
        self._wx.CallAfter(self._announce, message)

    def _set_busy(self, busy: bool) -> None:
        # Locked, not disabled: disabling the focused control drops focus to
        # nothing, and a reader then says nothing until the reply arrives.
        self._busy = busy
        for control in self._fields:
            control.SetEditable(not busy)

    def show(self, show_modal: Callable[[Any, str], int]) -> Any:
        """Run the window; the session when signed in, else None."""
        try:
            result = show_modal(self.dialog, self.TITLE)
            return self.session if result == self._wx.ID_OK else None
        finally:
            self._on_close()
            for field in self._secrets:
                field.SetValue("")  # nothing of it outlives the window
            self.dialog.Destroy()


# -- where it goes ---------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PostPlace:
    """One row of "Where it goes"."""

    #: The row as the list shows it.
    label: str
    #: What the provider needs to send there (a blog's alias, a place key).
    key: str
    #: True when readers see the post at once; False for a draft.
    public: bool
    #: How the busy line names it: "Matt's Notes on write.as", "your Drafts on ...".
    spoken: str


class BlogPublishWindow:
    """The post's title and where it goes, with Sign Out; Enter sends, Space never does."""

    #: The result code for Sign Out, which closes the window to sign out.
    SIGN_OUT = 2

    def __init__(
        self,
        parent: Any,
        *,
        window_title: str,
        signed_in_as: str,
        post_title: str,
        places: Sequence[PostPlace],
        chosen: str = "",
    ) -> None:
        import wx

        self._wx = wx
        self._window_title = window_title
        self.places = list(places)

        self.dialog = wx.Dialog(parent, title=window_title)
        root = wx.BoxSizer(wx.VERTICAL)
        who = wx.StaticText(self.dialog, label=signed_in_as)
        root.Add(who, 0, wx.LEFT | wx.RIGHT | wx.TOP, dip(self.dialog, 12))

        add_label(wx, self.dialog, root, "&Title:")
        self.title = wx.TextCtrl(self.dialog, value=post_title)
        self.title.SetHelpText(
            "The post's title, taken from the document's first heading or its file "
            "name. Change it here, or leave it empty for a post with no title."
        )
        add_field(wx, self.dialog, root, self.title)

        add_label(wx, self.dialog, root, "&Where it goes:")
        self.where = wx.ListBox(
            self.dialog, choices=[place.label for place in self.places], style=wx.LB_SINGLE
        )
        self.where.SetMinSize((dip(self.dialog, 360), dip(self.dialog, 120)))
        self.where.SetHelpText(
            "Where the post goes. A row that publishes puts it in front of readers "
            "now; a Drafts row keeps it unpublished, where only you can see it, until "
            "you publish it on the site."
        )
        keys = [place.key for place in self.places]
        if chosen in keys:
            start = keys.index(chosen)
        else:
            # First time: a draft, so nothing goes public by accident.
            start = next((i for i, p in enumerate(self.places) if not p.public), 0)
        if self.places:
            self.where.SetSelection(start)
        add_field(wx, self.dialog, root, self.where, 1)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.ok_button = wx.Button(self.dialog, wx.ID_OK, "&Publish")
        self.ok_button.SetHelpText(
            "Sends the post to the place chosen in the list. The button says Save "
            "Draft when a Drafts row is chosen."
        )
        self.ok_button.SetDefault()
        self.sign_out_button = wx.Button(self.dialog, label="Sign &Out")
        self.sign_out_button.SetHelpText(
            f"{signed_in_as} Sign Out forgets that sign-in on this computer. Nothing is published."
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
        focus_on_show(self.dialog, self.title)

    def chosen_place(self) -> PostPlace | None:
        index = self.where.GetSelection()
        return self.places[index] if 0 <= index < len(self.places) else None

    def _sync_button(self) -> None:
        # The same access key either way, so Alt+P always sends.
        place = self.chosen_place()
        public = place is not None and place.public
        self.ok_button.SetLabel("&Publish" if public else "Save Draft (&P)")
        self.dialog.Layout()

    def ask(self, show_modal: Callable[[Any, str], int]) -> tuple[str, PostPlace] | str | None:
        """``(title, place)`` to send, ``"sign_out"``, or ``None`` for Cancel."""
        try:
            result = show_modal(self.dialog, self._window_title)
            if result == self.SIGN_OUT:
                return "sign_out"
            place = self.chosen_place()
            if result != self._wx.ID_OK or place is None:
                return None
            return self.title.GetValue().strip(), place
        finally:
            self.dialog.Destroy()


# -- where it went ----------------------------------------------------------------


class BlogResultWindow:
    """Where the post went, in a named read-only box, with its link to copy or open."""

    def __init__(
        self,
        parent: Any,
        *,
        window_title: str,
        message: str,
        url: str,
        announce: Callable[[str], None],
        copy_text: Callable[[str], None],
        open_url: Callable[[str], object],
    ) -> None:
        import wx

        self._wx = wx
        self._window_title = window_title
        self._url = url
        self._announce = announce
        self._copy_text = copy_text
        self._open_url = open_url

        self.dialog = wx.Dialog(parent, title=window_title)
        root = wx.BoxSizer(wx.VERTICAL)
        text = message + (f"\nLink: {url}" if url else "")
        add_label(wx, self.dialog, root, "&Where the post went:")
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
        add_field(wx, self.dialog, root, self.report, 1)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.copy_button = wx.Button(self.dialog, label="&Copy Link")
        self.copy_button.SetHelpText("Copies the post's address to the clipboard.")
        self.open_button = wx.Button(self.dialog, label="&Open in Browser")
        self.open_button.SetHelpText("Opens the post's address in your web browser.")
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
        focus_on_show(self.dialog, self.report)

    def copy_link(self) -> None:
        if self._url:
            self._copy_text(self._url)
            self._announce("Link copied.")

    def open_link(self) -> None:
        if self._url:
            self._open_url(self._url)

    def show(self, show_modal: Callable[[Any, str], int]) -> None:
        try:
            show_modal(self.dialog, self._window_title)
        finally:
            self.dialog.Destroy()
