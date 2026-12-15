"""Filter the main Queue place and open its opt-in native folder view."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import queue as queue_ops
from quill.core.podcasts.queue_view import (
    COPY_FOLDERS,
    FOLDER_TREE,
    copying_folders,
    queue_view_rows,
    tree_enabled,
)


def use_folder_view(library: Any) -> bool:
    return tree_enabled(library)


def queue_pairs(library: Any, query: str = "") -> list[tuple[Any, Any]]:
    """Keep one global queue order, including after a text filter."""
    return [
        pair
        for row in queue_view_rows(library, query)
        if (pair := queue_ops.resolve(library, library.queue[row.index])) is not None
    ]


def open_folder_view(host: Any, query: str = "") -> None:
    from quill.ui.podcasts.play_queue_dialog import PlayQueueDialog

    dialog = PlayQueueDialog(
        host.frame,
        library=host._library,
        announce_cb=host._announce,
        on_library_changed=host._on_library_changed,
        on_play=host._winamp_play_pair,
    )
    if query:
        dialog._queue_view.filter.ChangeValue(query)
        dialog._reload()
    dialog.show()
    if host._current_place == "queue":
        host._refresh_place(keep=True)


def install(host: Any, parent: Any, column: Any, wx: Any) -> None:
    """Keep the original pane unchanged until Queue is actually shown."""
    host._queue_controls_parent = (parent, column, wx)

    def frame_visibility(event: Any) -> None:
        event.Skip()
        if event.IsShown() and getattr(host, "_current_place", "") == "queue":
            wx.CallAfter(show_controls, host, True)

    host.frame.Bind(wx.EVT_SHOW, frame_visibility)


def show_controls(host: Any, visible: bool) -> None:
    build = getattr(host, "_queue_controls_parent", None)
    if build is None:
        return
    show = visible and host.frame.IsShown() and host._current_place == "queue"
    controls = getattr(host, "_queue_controls", None)
    if controls is None and show:
        host._queue_controls = MainQueueControls(host, *build)
    elif controls is not None:
        controls.show(show)


class MainQueueControls:
    """The ordinary Queue place still has its original report list and tab order."""

    def __init__(self, host: Any, parent: Any, column: Any, wx: Any) -> None:
        self.host = host
        self.parent = parent
        self.timer: Any = None
        self.bar = wx.Panel(parent, style=wx.TAB_TRAVERSAL)
        layout = wx.BoxSizer(wx.HORIZONTAL)
        prompt = wx.StaticText(self.bar, label="&Filter episodes:")
        layout.Add(prompt, 0, wx.ALIGN_CENTER_VERTICAL)
        self.filter = wx.TextCtrl(self.bar, name="Filter episodes")
        self.filter.SetHelpText("Filter the Play Queue by episode or podcast name.")
        self.filter.Bind(wx.EVT_TEXT, self._changed)
        layout.Add(self.filter, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        button = wx.Button(self.bar, label="Queue &View")
        button.SetHelpText("Choose the flat Play Queue or the optional podcast folder tree.")
        button.Bind(wx.EVT_BUTTON, lambda _event: self._menu(button))
        layout.Add(button)
        self.bar.SetSizer(layout)
        # Constructed after the episode list; explicitly place it before the
        # list for both visual and keyboard navigation.
        self.bar.MoveBeforeInTabOrder(host._content.book)
        column.Insert(0, self.bar, 0, wx.EXPAND | wx.ALL, 4)
        parent.Layout()

    def show(self, shown: bool) -> None:
        if self.bar.IsShown() != shown:
            self.bar.Show(shown)
            self.parent.Layout()

    def _changed(self, _event: Any) -> None:
        if self.timer is not None:
            self.timer.Stop()

        def apply() -> None:
            if (
                self.host._current_place == "queue"
                and not getattr(self.host, "_cast_closed", False)
                and not getattr(self.host, "_cast_closing", False)
            ):
                self.host._refresh_place(keep=True)

        self.timer = self.host._wx.CallLater(180, apply)

    def _set(self, field: str, value: bool) -> None:
        self.host._library.extra_settings[field] = value
        self.host._on_library_changed()

    def _folders(self) -> None:
        self._set(FOLDER_TREE, True)
        open_folder_view(self.host, self.filter.GetValue())

    def _menu(self, button: Any) -> None:
        wx = self.host._wx
        library = self.host._library
        copied = copying_folders(library)
        menu = wx.Menu()
        try:
            copy = menu.AppendCheckItem(wx.ID_ANY, "Copy &Podcast Folder Structure")
            copy.Check(copied)
            menu.Bind(wx.EVT_MENU, lambda _e: self._set(COPY_FOLDERS, not copied), copy)
            menu.AppendSeparator()
            flat = menu.AppendRadioItem(wx.ID_ANY, "&Flat List")
            flat.Check(True)
            folders = menu.AppendRadioItem(wx.ID_ANY, "Folder &Tree")
            folders.Enable(copied and bool(library.folders))
            menu.Bind(wx.EVT_MENU, lambda _e: self._set(FOLDER_TREE, False), flat)
            menu.Bind(wx.EVT_MENU, lambda _e: self._folders(), folders)
            button.PopupMenu(menu)
        finally:
            menu.Destroy()
