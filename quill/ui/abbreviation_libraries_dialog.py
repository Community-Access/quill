"""Libraries: subscribe, order, pin, allow keys, check and remove (IW-LIB-2 to IW-LIB-8).

Quill Inkwell's Abbreviations > Libraries (Ctrl+L). One list, the
subscriptions in the order they are used after your own entries, each row
saying its state in words ("1. Help desk replies 1.4.0, a web address,
updates automatically") -- no check boxes inside it -- and buttons for every
command, also on the list's context menu (the Applications key or Shift+F10).

Subscribing to a web address asks first, in the PRD's words ("Quill Inkwell
will check this address once a day"), and nothing is fetched before the
answer. A library with entries that press keys is added with those entries
off, and the window asks straight away whether to allow them. Reading a file
on a share or a web address runs in the background; the outcome is said when
it arrives, because the window does not change in a way the screen reader
would notice on its own.

The window talks to its host through a small surface (:class:`LibrariesHost`)
so tests drive it without Inkwell: the service, the user's library, saving it,
announcing, showing a nested window and running work in the background.

Hardened dialog (A11Y-4): exposes ``show()`` and ``close()``.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

import wx

from quill.core.expansion.libraries.service import (
    LibraryService,
    Outcome,
    describe_subscription,
)
from quill.core.expansion.libraries.store import Subscription
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = ["TITLE", "LibrariesDialog", "LibrariesHost"]

TITLE = "Abbreviation Libraries"
_FILE_WILDCARD = (
    "Inkwell libraries (*.inkwell-library.json;inkwell-library.txt)|"
    "*.inkwell-library.json;inkwell-library.txt|All files (*.*)|*.*"
)


class LibrariesHost(Protocol):
    """What the window needs from the app that opens it."""

    def libraries(self) -> LibraryService: ...
    def user_library(self) -> Any: ...
    def save_user_library(self) -> bool: ...
    def libraries_changed(self) -> None: ...
    def announce(self, message: str) -> None: ...
    def show_modal(self, dialog: Any, title: str) -> int: ...
    def background(
        self, name: str, work: Callable[[], Any], done: Callable[[Any], None]
    ) -> None: ...


class LibrariesDialog:
    """Every subscription, its order and its switches."""

    def __init__(self, parent: object, host: LibrariesHost) -> None:
        self._host = host
        self._service = host.libraries()
        self.subs: list[Subscription] = []
        self.dialog = wx.Dialog(
            parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 480))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(self.dialog, label="&Libraries, in the order they are used:"),
            0,
            wx.ALL,
            8,
        )
        self.list = wx.ListBox(self.dialog, choices=[])
        self.list.SetName("Libraries")
        self.list.SetHelpText(
            "Every library you subscribe to, in the order Inkwell uses them after your "
            "own abbreviations: where a trigger is in two, the one higher up wins, and "
            "yours always wins. Each row says its version, where it comes from, whether "
            "it is pinned and whether its keys are allowed. Subscribed entries cannot be "
            "edited; Entries copies one to your own abbreviations. The Applications key "
            "or Shift+F10 opens a menu with every command."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        add_row = wx.BoxSizer(wx.HORIZONTAL)
        self.add_file = self._button(
            add_row,
            "Subscribe to &File...",
            "Subscribe to a library file you were sent, for example in a shared OneDrive "
            "or Dropbox folder. Inkwell watches it: when the file changes, the library "
            "updates and says what changed. No network is used; Windows syncs the file.",
            self.subscribe_file,
        )
        self.add_folder = self._button(
            add_row,
            "Subscribe to F&older...",
            "Subscribe to a library folder, such as one on the office or classroom network "
            "share. The folder holds inkwell-library.txt and abbreviations.json.",
            self.subscribe_folder,
        )
        self.add_web = self._button(
            add_row,
            "Subscribe to &Web Address...",
            "Subscribe to a library at an https address. Inkwell asks first, then checks "
            "it once a day and whenever you press Check Now. Nothing about you is sent.",
            self.subscribe_web,
        )
        root.Add(add_row, 0, wx.ALL, 8)
        more_row = wx.BoxSizer(wx.HORIZONTAL)
        self.add_builtin = self._button(
            more_row,
            "&Built-in Libraries...",
            "Add one of Inkwell's own libraries: Markdown and HTML snippets that ask for "
            "a link's words and address, a heading or a table's columns, and Folders, "
            "whose entries type your real Downloads, Documents and other folder paths.",
            self.add_builtin_library,
        )
        self.community = self._button(
            more_row,
            "Co&mmunity Libraries...",
            "The reviewed list of community libraries on the QUILL site. Inkwell asks "
            "before fetching the list; each library you pick is a web address checked "
            "once a day, and must be signed by QUILL.",
            self.open_community,
        )
        root.Add(more_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        act_row = wx.BoxSizer(wx.HORIZONTAL)
        self.check = self._button(
            act_row,
            "Check &Now",
            "Check the selected library for a newer version now, even a web address "
            "checked earlier today. A pinned library says what is waiting and keeps "
            "its version.",
            self.check_selected,
        )
        self.up = self._button(
            act_row,
            "Move &Up",
            "Move the selected library earlier, so it wins over the libraries below it.",
            lambda: self.move(-1),
        )
        self.down = self._button(
            act_row,
            "Move &Down",
            "Move the selected library later, so the libraries above it win.",
            lambda: self.move(1),
        )
        self.pin = self._button(
            act_row,
            "&Pin Version",
            "Pin the selected library at the version it has: a newer one is noted and "
            "never taken until you press Update Now. Pressed again, it updates "
            "automatically.",
            self.toggle_pin,
        )
        root.Add(act_row, 0, wx.LEFT | wx.RIGHT, 8)
        own_row = wx.BoxSizer(wx.HORIZONTAL)
        self.update_now = self._button(
            own_row,
            "Update Now (&Take Waiting Version)",
            "Take the newer version a pinned library is waiting with, and stay pinned at it.",
            self.take_waiting,
        )
        self.keys = self._button(
            own_row,
            "Allow &Keys",
            "Let the selected library's entries that press keys or wait be used. They "
            "are off until you allow them, because a key such as Enter can send a form.",
            self.toggle_keys,
        )
        self.entries = self._button(
            own_row,
            "&Entries...",
            "List the selected library's entries. They are read-only; Copy to My "
            "Abbreviations makes an editable copy of one, which then wins.",
            self.show_entries,
        )
        self.remove = self._button(
            own_row,
            "&Remove",
            "Unsubscribe from the selected library. Its entries go with it; your own "
            "abbreviations are not touched.",
            self.remove_selected,
        )
        root.Add(own_row, 0, wx.ALL, 8)
        root.Add(
            wx.StaticText(self.dialog, label="What &changed, and conflicts:"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.details = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self.dialog, -1, 110)
        )
        self.details.SetName("What changed, and conflicts")
        self.details.SetHelpText(
            "For the selected library: its description, the last update's What changed "
            "list, one entry per line, and every trigger it shares with your own "
            "abbreviations or a library above it, in words."
        )
        root.Add(self.details, 0, wx.EXPAND | wx.ALL, 8)
        close = wx.Button(self.dialog, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close this window. Every change is already saved.")
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.AddStretchSpacer(1)
        bottom.Add(close, 0)
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")

        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self.sync())
        from quill.ui.list_context_menu import bind_list_context_menu

        bind_list_context_menu(self.list, self.context_rows)
        self.refresh(select=0)
        self.list.SetFocus()

    def _button(self, row: Any, label: str, help_text: str, handler: Callable[[], None]) -> Any:
        button = wx.Button(self.dialog, label=label)
        button.SetHelpText(help_text)
        button.Bind(wx.EVT_BUTTON, lambda _e: handler())
        row.Add(button, 0, wx.RIGHT, 6)
        return button

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    # -- state -------------------------------------------------------------------

    def selected(self) -> Subscription | None:
        index = self.list.GetSelection()
        return self.subs[index] if 0 <= index < len(self.subs) else None

    def refresh(self, select: int | None = None) -> None:
        index = self.list.GetSelection() if select is None else select
        self.subs = list(self._service.subscriptions)
        rows = [describe_subscription(s, i + 1) for i, s in enumerate(self.subs)]
        self.list.Set(rows or ["No libraries yet. Subscribe to one, or add a built-in library."])
        if self.subs:
            self.list.SetSelection(min(max(index, 0), len(self.subs) - 1))
        self.sync()

    def sync(self) -> None:
        sub = self.selected()
        have = sub is not None
        for button in (self.check, self.pin, self.keys, self.entries, self.remove):
            button.Enable(have)
        self.up.Enable(have and self.list.GetSelection() > 0)
        self.down.Enable(have and self.list.GetSelection() < len(self.subs) - 1)
        self.update_now.Enable(bool(sub and sub.waiting_version))
        self.check.Enable(bool(sub and sub.kind != "builtin"))
        self.pin.SetLabel("Update &Automatically" if sub and sub.pinned else "&Pin Version")
        self.keys.SetLabel("Turn Off &Keys" if sub and sub.allow_keys else "Allow &Keys")
        self.details.SetValue(self._details(sub))

    def _details(self, sub: Subscription | None) -> str:
        if sub is None:
            return ""
        content = self._service.content(sub.id)
        lines: list[str] = []
        if content is not None and content.manifest.description:
            author = f", by {content.manifest.author}" if content.manifest.author else ""
            lines.append(f"{content.manifest.description}{author}.")
        if sub.waiting_version:
            lines.append(f"Version {sub.waiting_version} is waiting; this one is pinned.")
        if sub.last_change:
            lines.append("What changed in the last update:")
            lines.extend(sub.last_change)
        conflicts = self._service.conflicts_for(sub.id, self._host.user_library())
        lines.extend(f"{line}." for line in conflicts)
        if not conflicts:
            lines.append("No conflicts: none of its triggers is taken ahead of it.")
        return "\n".join(lines)

    def context_rows(self) -> list[Any]:
        from quill.ui.list_context_menu import ContextRow

        sub = self.selected()
        have = sub is not None
        return [
            ContextRow(
                "Check &Now", "Alt+N", self.check_selected, bool(have and sub.kind != "builtin")
            ),  # type: ignore[union-attr]
            ContextRow("Move &Up", "Alt+U", lambda: self.move(-1), self.up.IsEnabled()),
            ContextRow("Move &Down", "Alt+D", lambda: self.move(1), self.down.IsEnabled()),
            ContextRow(
                self.pin.GetLabel(),
                "Alt+P" if not (sub and sub.pinned) else "Alt+A",
                self.toggle_pin,
                have,
            ),
            ContextRow(self.keys.GetLabel(), "Alt+K", self.toggle_keys, have),
            ContextRow("&Entries...", "Alt+E", self.show_entries, have),
            ContextRow("&Remove", "Alt+R", self.remove_selected, have),
        ]

    # -- outcomes ----------------------------------------------------------------

    def _said(self, outcome: Outcome) -> None:
        """Say *outcome*, refresh, and ask about held-back keys straight after adding."""
        self._host.libraries_changed()
        sub = outcome.subscription
        index = self.subs.index(sub) if sub in self.subs else None
        self.refresh(
            select=next((i for i, s in enumerate(self._service.subscriptions) if s is sub), index)
        )
        self._host.announce(outcome.sentence)
        if outcome.status == "added" and outcome.held_back and sub is not None:
            self._ask_keys(sub, outcome.held_back)

    def _ask_keys(self, sub: Subscription, count: int) -> None:
        from quill.ui.cancel_prompts import ask_yes_no_cancel

        noun = "entry presses" if count == 1 else "entries press"
        answer = ask_yes_no_cancel(
            self.dialog,
            "Allow Keys",
            f"{count} {noun} keys or waits in {sub.title}: a key such as Enter can send "
            "a form. They are off. Allow them for this library?",
            show_modal=self._host.show_modal,
        )
        if answer:
            self._host.announce(self._service.set_allow_keys(sub.id, True))
            self._host.libraries_changed()
            self.refresh()

    def _read_then_add(
        self, kind: str, source: str, *, consented: bool = False, signed: bool = False
    ) -> None:
        service, user = self._service, self._host.user_library()

        def work() -> Any:
            try:
                return service.read_new(kind, source, consented=consented, signed=signed)
            except Exception as error:  # noqa: BLE001 - every refusal is said
                return error

        def done(result: Any) -> None:
            if isinstance(result, BaseException):
                self._host.announce(
                    str(result.args[0]) if result.args else "That library could not be read."
                )
                return
            content, stamp = result
            self._said(service.add(kind, source, content, stamp, user, signed=signed))

        self._host.background("inkwell-library-read", work, done)

    # -- commands ----------------------------------------------------------------

    def _pick(self, dialog: Any, title: str) -> str:
        try:
            if self._host.show_modal(dialog, title) != wx.ID_OK:
                return ""
            return str(dialog.GetPath())
        finally:
            dialog.Destroy()

    def subscribe_file(self) -> None:
        title = "Subscribe to File"
        path = self._pick(
            wx.FileDialog(
                self.dialog,
                title,
                wildcard=_FILE_WILDCARD,
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ),
            title,
        )
        if path:
            self._read_then_add("file", str(Path(path)))

    def subscribe_folder(self) -> None:
        title = "Subscribe to Folder"
        path = self._pick(wx.DirDialog(self.dialog, title, style=wx.DD_DIR_MUST_EXIST), title)
        if path:
            self._read_then_add("folder", str(Path(path)))

    def subscribe_web(self) -> None:
        from quill.core.expansion.libraries.manifest import LibraryRefusedError
        from quill.core.expansion.libraries.web import consent_sentence, validate_address
        from quill.ui.cancel_prompts import ask_text, ask_yes_no_cancel

        address = ask_text(
            self.dialog,
            "Subscribe to Web Address",
            "Library web address, starting with https:",
            value="https://",
            show_modal=self._host.show_modal,
        )
        if not address or address == "https://":
            return
        try:
            address = validate_address(address)
        except LibraryRefusedError as error:
            self._host.announce(str(error.args[0]))
            return
        agreed = ask_yes_no_cancel(
            self.dialog,
            "Check This Address?",
            consent_sentence(address),
            show_modal=self._host.show_modal,
        )
        if not agreed:
            self._host.announce("Not subscribed. Nothing was fetched.")
            return
        self._read_then_add("web", address, consented=True)

    def add_builtin_library(self) -> None:
        from quill.core.expansion.libraries.builtin import BUILTIN_KEYS, builtin_library

        rows, keys = [], []
        for key in BUILTIN_KEYS:
            content = builtin_library(key)
            if content is not None:
                rows.append(f"{content.manifest.name}: {content.manifest.description}")
                keys.append(key)
        chooser = wx.SingleChoiceDialog(self.dialog, "Library to add:", "Built-in Libraries", rows)
        try:
            if self._host.show_modal(chooser, "Built-in Libraries") != wx.ID_OK:
                return
            key = keys[chooser.GetSelection()]
        finally:
            chooser.Destroy()
        self._said(self._service.subscribe("builtin", key, self._host.user_library()))

    def open_community(self) -> None:
        from quill.ui.abbreviation_library_entries_dialog import choose_community_library

        choose_community_library(
            self.dialog,
            self._host,
            lambda picked: self._read_then_add("web", picked.address, consented=True, signed=True),
        )

    def check_selected(self, *, take_pinned: bool = False) -> None:
        sub = self.selected()
        if sub is None:
            self._host.announce("No library selected.")
            return
        service, user = self._service, self._host.user_library()

        def work() -> Any:
            try:
                return service.read_existing(sub)
            except Exception as error:  # noqa: BLE001 - a failed check is said
                return error

        def done(result: Any) -> None:
            if isinstance(result, BaseException):
                self._said(
                    service.failed(
                        sub.id, str(result.args[0]) if result.args else "it could not be read."
                    )
                )
                return
            content, stamp = result
            self._said(service.apply(sub.id, content, stamp, user, take_pinned=take_pinned))

        self._host.background("inkwell-library-check", work, done)

    def take_waiting(self) -> None:
        self.check_selected(take_pinned=True)

    def move(self, delta: int) -> None:
        sub = self.selected()
        if sub is None:
            return
        self._host.announce(self._service.move(sub.id, delta))
        self._host.libraries_changed()
        self.refresh(select=self._service.subscriptions.index(sub))

    def toggle_pin(self) -> None:
        sub = self.selected()
        if sub is not None:
            self._host.announce(self._service.set_pinned(sub.id, not sub.pinned))
            self.refresh()

    def toggle_keys(self) -> None:
        sub = self.selected()
        if sub is None:
            return
        if sub.allow_keys:
            self._host.announce(self._service.set_allow_keys(sub.id, False))
            self._host.libraries_changed()
            self.refresh()
            return
        content = self._service.content(sub.id)
        from quill.core.expansion.keys import has_keys

        count = sum(1 for e in content.entries if has_keys(e.expansion)) if content else 0
        self._ask_keys(sub, count)

    def show_entries(self) -> None:
        from quill.ui.abbreviation_library_entries_dialog import LibraryEntriesDialog

        sub = self.selected()
        if sub is None:
            return
        window = LibraryEntriesDialog(self.dialog, self._host, sub)
        try:
            self._host.show_modal(window.dialog, window.title)
        finally:
            window.close()
        self.refresh()

    def remove_selected(self) -> None:
        sub = self.selected()
        if sub is None:
            return
        self._host.announce(self._service.remove(sub.id))
        self._host.libraries_changed()
        self.refresh()
