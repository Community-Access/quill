"""Filter the main Queue place and open its opt-in native folder view."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import queue as queue_ops
from quill.core.podcasts.queue_view import queue_view_rows


def use_folder_view(library: Any) -> bool:
    settings = library.settings
    return bool(
        library.folders
        and getattr(settings, "queue_copy_podcast_folders", False)
        and getattr(settings, "queue_use_folder_tree", True)
    )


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


class MainQueueControls:
    """The ordinary Queue place still has its original report list and tab order."""

    def __init__(self, host: Any) -> None:
        self.host = host
        wx = host._wx
        pane = host._content
        self.parent = pane.list_page
        self.bar = wx.Panel(self.parent, style=wx.TAB_TRAVERSAL)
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
        self.bar.MoveBeforeInTabOrder(pane.control)
        self.parent.GetSizer().Insert(1, self.bar, 0, wx.EXPAND | wx.ALL, 4)
        self.show(False)

    def show(self, shown: bool) -> None:
        if self.bar.IsShown() != shown:
            self.bar.Show(shown)
            self.parent.Layout()

    def _changed(self, _event: Any) -> None:
        if self.host._current_place == "queue":
            self.host._refresh_place(keep=True)

    def _set(self, field: str, value: bool) -> None:
        setattr(self.host._library.settings, field, value)
        self.host._on_library_changed()

    def _folders(self) -> None:
        self._set("queue_use_folder_tree", True)
        open_folder_view(self.host, self.filter.GetValue())

    def _menu(self, button: Any) -> None:
        wx = self.host._wx
        library = self.host._library
        copied = getattr(library.settings, "queue_copy_podcast_folders", False)
        menu = wx.Menu()
        try:
            copy = menu.AppendCheckItem(wx.ID_ANY, "Copy &Podcast Folder Structure")
            copy.Check(copied)
            menu.Bind(
                wx.EVT_MENU, lambda _e: self._set("queue_copy_podcast_folders", not copied), copy
            )
            menu.AppendSeparator()
            flat = menu.AppendRadioItem(wx.ID_ANY, "&Flat List")
            flat.Check(True)
            folders = menu.AppendRadioItem(wx.ID_ANY, "&Folder Tree")
            folders.Enable(copied and bool(library.folders))
            menu.Bind(wx.EVT_MENU, lambda _e: self._set("queue_use_folder_tree", False), flat)
            menu.Bind(wx.EVT_MENU, lambda _e: self._folders(), folders)
            button.PopupMenu(menu)
        finally:
            menu.Destroy()
