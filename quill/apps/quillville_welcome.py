"""The welcome QuillVille shows once, and Help > Welcome Again (``qv.md`` section 1a).

Four pages in one window, with Back, Next and, on the last page, Finish.
Skip, or Escape, closes it at any point; skipping counts as seen, because
showing it again next time would override a choice with a guess. The words
and the rules are :mod:`quill.core.quillville.welcome`'s.

**It says nothing of its own** (GATE-13). Each page's title becomes the
window's title, and focus moves to the page's first control, so the screen
reader already says where you are and what is there; announcing the page as
well would say it twice. The first page's first control is the read-only box
that says what QuillVille is, and focus is put there again once the window is
on screen (``wx.CallAfter``): a focus set while it is still being built is
lost on wxMSW when Windows activates it. Closing it -- Finish, Skip or Escape
-- puts focus on the app list.

Finish saves the answers into QuillVille's settings, which is what drives
every download afterwards (:func:`quill.core.quillville.actions.release_edition_portable`
reads them through the local environment), and installs the checked apps --
now if the releases are known, else as soon as the first check has read them.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.quillville.welcome import (
    PAGE_TITLES,
    WELCOME_TEXT,
    Suggestion,
    WelcomeChoices,
)
from quill.ui.accessible_group import GroupedRadioBox, describe_group
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip, dip_size

__all__ = ["QuillVilleWelcomeMixin", "WelcomeDialog"]

_FOLDER_TITLE = "Folder for Portable Apps"


class WelcomeDialog(wx.Dialog):
    """The four pages, one at a time."""

    def __init__(
        self,
        parent: Any,
        *,
        choices: WelcomeChoices,
        suggestions: list[Suggestion],
        show_modal: Callable[[Any, str], int],
    ) -> None:
        super().__init__(
            parent,
            title="Welcome to QuillVille (1 of 4)",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.choices = choices
        self.suggestions = suggestions
        self._show_modal = show_modal
        self._default_folder = choices.portable_folder
        self.index = 0
        gap = dip(self, 10)
        root = wx.BoxSizer(wx.VERTICAL)
        self.book = wx.Simplebook(self)
        self.book.SetHelpText(
            "The welcome's four pages, one at a time: what QuillVille does, installed "
            "or portable, updates, and your first apps. Next and Back move between "
            "them; the window's title says which page you are on."
        )
        self._first: list[Any] = []
        self._build_about()
        self._build_edition()
        self._build_updates()
        self._build_first_apps()
        root.Add(self.book, 1, wx.EXPAND | wx.ALL, gap)

        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer()
        self.back = wx.Button(self, wx.ID_ANY, "&Back")
        self.back.SetHelpText("Go back to the previous page. Your answers there are kept.")
        self.next = wx.Button(self, wx.ID_ANY, "&Next")
        self.next.SetHelpText("Go on to the next page.")
        self.finish = wx.Button(self, wx.ID_ANY, "&Finish")
        self.finish.SetHelpText(
            "Save these choices and install any app you checked. Every choice can be changed later."
        )
        # Skip is this window's Cancel, so it carries no access key: Escape is its key.
        self.skip = wx.Button(self, wx.ID_CANCEL, "Skip")
        self.skip.SetHelpText(
            "Close the welcome without changing anything. Help, Welcome Again brings it back."
        )
        bind_close_button(self, self.skip, modeless=False)
        for button in (self.back, self.next, self.finish, self.skip):
            row.Add(button, 0, wx.LEFT, dip(self, 6))
        root.Add(row, 0, wx.EXPAND | wx.ALL, gap)
        self.back.Bind(wx.EVT_BUTTON, lambda _e: self.go(-1))
        self.next.Bind(wx.EVT_BUTTON, lambda _e: self.go(1))
        self.finish.Bind(wx.EVT_BUTTON, lambda _e: self.done())
        self.SetSizer(root)
        self.SetMinSize(dip_size(self, 560, 420))
        self.SetSize(dip_size(self, 600, 460))
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Skip")
        self.show_page(0)
        self.Bind(wx.EVT_SHOW, self._on_show)

    # -- the pages ------------------------------------------------------------------ #

    def _page(self) -> tuple[Any, Any]:
        panel = wx.Panel(self.book)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)
        self.book.AddPage(panel, "")
        return panel, sizer

    def _build_about(self) -> None:
        panel, sizer = self._page()
        # A read-only box, not a label: it can be read again with the arrow keys.
        self.about = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP | wx.TE_NO_VSCROLL
        )
        self.about.SetName("What QuillVille is")
        self.about.SetHelpText("What QuillVille does, to read with the arrow keys.")
        self.about.ChangeValue(WELCOME_TEXT)
        sizer.Add(self.about, 1, wx.EXPAND)
        self._first.append(self.about)

    def _build_edition(self) -> None:
        panel, sizer = self._page()
        self.edition = GroupedRadioBox(
            panel,
            label="Install every app as",
            choices=[
                "&Installed (recommended): in Program Files, in Start, updated by itself",
                "&Portable: in a folder you choose, nothing written to Windows",
            ],
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        self.edition.SetHelpText(
            "Installed apps go in Program Files, appear in Start and in Add or Remove "
            "Programs, and update themselves. Portable apps go in a folder you choose, "
            "for example on a USB stick, and can be carried to another computer. One "
            "app can still be installed the other way later, from the Apps menu."
        )
        self.edition.SetSelection(1 if self.choices.portable else 0)
        self.edition.Bind(wx.EVT_RADIOBOX, lambda _e: self._sync_folder())
        sizer.Add(self.edition, 0, wx.EXPAND)
        # Its access key moves to the box after it (a label's key does, on Windows).
        self.folder_label = wx.StaticText(panel, label="Fol&der for portable apps:")
        sizer.Add(self.folder_label, 0, wx.TOP, dip(self, 12))
        folder_row = wx.BoxSizer(wx.HORIZONTAL)
        self.folder = wx.TextCtrl(panel, value=self.choices.portable_folder)
        self.folder.SetName("Folder for portable apps")
        self.folder.SetHelpText(
            "Where portable apps go. Each app gets its own folder inside this one."
        )
        folder_row.Add(self.folder, 1, wx.EXPAND)
        self.browse = wx.Button(panel, wx.ID_ANY, "Br&owse...")
        self.browse.SetHelpText("Choose the folder for portable apps.")
        self.browse.Bind(wx.EVT_BUTTON, lambda _e: self._choose_folder())
        folder_row.Add(self.browse, 0, wx.LEFT, dip(self, 6))
        sizer.Add(folder_row, 0, wx.EXPAND | wx.TOP, dip(self, 4))
        self._first.append(self.edition)
        self._sync_folder()

    def _build_updates(self) -> None:
        panel, sizer = self._page()
        self.updates = GroupedRadioBox(
            panel,
            label="Install updates automatically?",
            choices=[
                "Yes, install updates for &apps that are closed",
                "Ask &me first",
            ],
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        self.updates.SetHelpText(
            "Yes installs each update QuillVille finds, for apps that are not open. "
            "Ask me first only tells you an update is ready."
        )
        self.updates.SetSelection(0 if self.choices.install_automatically else 1)
        sizer.Add(self.updates, 0, wx.EXPAND)
        self.channel = GroupedRadioBox(
            panel,
            label="Release channel",
            choices=["&Stable (recommended)", "B&eta, for people who want to test"],
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        self.channel.SetHelpText(
            "Stable is the finished releases. Beta adds test builds, a little earlier "
            "and a little rougher. Each app can have its own channel later."
        )
        self.channel.SetSelection(1 if self.choices.beta else 0)
        sizer.Add(self.channel, 0, wx.EXPAND | wx.TOP, dip(self, 12))
        self._first.append(self.updates)

    def _build_first_apps(self) -> None:
        panel, sizer = self._page()
        self.boxes: list[Any] = []
        if self.suggestions:
            # A group, so the question is read with each checkbox: a plain
            # label above them is skipped when focus lands on a box.
            group = wx.StaticBoxSizer(
                wx.VERTICAL,
                panel,
                "What would you like to do first? Finish installs each one checked",
            )
            holder = group.GetStaticBox()
            for suggestion in self.suggestions:
                box = wx.CheckBox(holder, label=suggestion.checkbox_label)
                box.SetHelpText(f"Check to install {suggestion.app_name} when you press Finish.")
                # Said with each box (GATE-GROUP): a static box caption alone is not read.
                describe_group(group, box)
                self.boxes.append(box)
                group.Add(box, 0, wx.ALL, dip(self, 4))
            sizer.Add(group, 0, wx.EXPAND)
            self._first.append(self.boxes[0])
        else:
            self.none_left = wx.TextCtrl(
                panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL
            )
            self.none_left.SetName("Your first apps")
            self.none_left.SetHelpText("Why no app is offered here.")
            self.none_left.ChangeValue(
                "The apps the welcome suggests are already on this computer, or not "
                "available yet. Finish opens the list of every app."
            )
            sizer.Add(self.none_left, 1, wx.EXPAND)
            self._first.append(self.none_left)

    # -- moving ------------------------------------------------------------------------ #

    def show_page(self, index: int) -> None:
        self.index = max(0, min(len(PAGE_TITLES) - 1, index))
        self.book.SetSelection(self.index)
        self.SetTitle(PAGE_TITLES[self.index])
        last = self.index == len(PAGE_TITLES) - 1
        self.back.Enable(self.index > 0)
        self.next.Show(not last)
        self.finish.Show(last)
        (self.finish if last else self.next).SetDefault()
        self.Layout()
        if self.IsShown():  # before Show, _on_show focuses (a SetFocus now fails)
            self._first[self.index].SetFocus()

    def focus_page(self) -> None:
        """Focus the shown page's first control (the read-only box on page one)."""
        try:
            self._first[self.index].SetFocus()
        except RuntimeError:  # closed before the deferred call ran
            pass

    def _on_show(self, event: Any) -> None:
        event.Skip()
        if event.IsShown():
            wx.CallAfter(self.focus_page)

    def go(self, delta: int) -> None:
        self.show_page(self.index + delta)

    def _sync_folder(self) -> None:
        portable = self.edition.GetSelection() == 1
        for control in (self.folder_label, self.folder, self.browse):
            control.Enable(portable)

    def _choose_folder(self) -> None:
        dialog = wx.DirDialog(self, _FOLDER_TITLE, self.folder.GetValue())
        try:
            if self._show_modal(dialog, _FOLDER_TITLE) == wx.ID_OK:
                self.folder.SetValue(dialog.GetPath())
        finally:
            dialog.Destroy()
        self.folder.SetFocus()

    def read_choices(self) -> WelcomeChoices:
        # An emptied folder box means the folder QuillVille suggested.
        return WelcomeChoices(
            portable=self.edition.GetSelection() == 1,
            portable_folder=self.folder.GetValue().strip() or self._default_folder,
            install_automatically=self.updates.GetSelection() == 0,
            beta=self.channel.GetSelection() == 1,
            first_apps=[
                suggestion.app_key
                for suggestion, box in zip(self.suggestions, self.boxes, strict=True)
                if box.GetValue()
            ],
        )

    def done(self) -> None:
        self.choices = self.read_choices()
        if self.IsModal():
            self.EndModal(wx.ID_OK)


class QuillVilleWelcomeMixin:
    """The welcome's launch hook, Help > Welcome Again and Finish; mixed into the frame."""

    def maybe_show_welcome(self) -> bool:
        """At launch: the welcome, if it has never run. True when it ran."""
        if self._settings.welcome_shown or self._settings.read_only:  # type: ignore[attr-defined]
            return False
        self.cmd_welcome_again()
        return True

    def cmd_welcome_again(self) -> None:
        """Help > Welcome Again, and the first start."""
        from quill.core.quillville.welcome import initial_choices, suggest_first_apps

        env = self._local_env  # type: ignore[attr-defined]
        street = [row.app for row in self._rows]  # type: ignore[attr-defined]
        installed = [row.key for row in self._rows if row.local.installed]  # type: ignore[attr-defined]
        dialog = WelcomeDialog(
            self._dialog_parent(),  # type: ignore[attr-defined]
            choices=initial_choices(
                self._settings,  # type: ignore[attr-defined]
                env,
                beta=bool(self._services.prereleases_for("quillville")),  # type: ignore[attr-defined]
            ),
            suggestions=suggest_first_apps(street, installed),
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )
        try:
            answer = self._show_modal_dialog(dialog, dialog.GetTitle())  # type: ignore[attr-defined]
            choices = dialog.choices if answer == wx.ID_OK else None
        finally:
            dialog.Destroy()
            # Back to the window's first control, whichever way it closed.
            self._settle_focus()  # type: ignore[attr-defined]
        if choices is None:
            if not self._settings.welcome_shown:  # type: ignore[attr-defined]
                self._settings.welcome_shown = True  # type: ignore[attr-defined]
                self._save_settings()  # type: ignore[attr-defined]
            return
        self.finish_welcome(choices)

    def finish_welcome(self, choices: WelcomeChoices) -> None:
        """Save the answers, put the environment on them, and install the checked apps."""
        from quill.core.quillville.welcome import apply_choices, environment_for

        apply_choices(self._settings, choices)  # type: ignore[attr-defined]
        self._save_settings()  # type: ignore[attr-defined]
        self._local_env = environment_for(self._settings, self._local_env)  # type: ignore[attr-defined]
        if choices.beta:
            self._join_beta_if_unset("quillville")  # type: ignore[attr-defined]
        self._rebuild()  # type: ignore[attr-defined]
        self.sync_option_checks()  # type: ignore[attr-defined]
        if choices.first_apps:
            self._pending_installs = list(choices.first_apps)
            self.run_pending_installs()

    def run_pending_installs(self) -> None:
        """Install the apps the welcome checked, once the releases are known."""
        pending = list(getattr(self, "_pending_installs", []))
        if not pending:
            return
        if not self._releases_checked:  # type: ignore[attr-defined]
            if self._safe_mode:  # type: ignore[attr-defined]
                self._pending_installs = []
                self._no_downloads()  # type: ignore[attr-defined]
                return
            # The first check has not read the releases yet; it calls back here.
            self._start_refresh(quiet=True)  # type: ignore[attr-defined]
            return
        self._pending_installs = []
        for key in pending:
            if self.select_app(key):  # type: ignore[attr-defined]
                self.cmd_install_app(after_check=True)  # type: ignore[attr-defined]
