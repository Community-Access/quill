"""Native, explicitly operated local-only collection queue (not Cast Play Queue)."""

from __future__ import annotations

from typing import Any

from quill.core.paths import app_data_dir
from quill.core.podcasts import public_collection_queue as queue
from quill.ui import collection_surface as life
from quill.ui.accessible_group import describe_group
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.podcasts.collection_membership import enabled
from quill.ui.podcasts.say_status import say_status


class CollectionQueueDialog:
    def __init__(self, host: Any) -> None:
        import wx

        self.host, self.wx = host, wx
        self.selected: queue.Entry | None = None
        self.snapshot = queue.load(app_data_dir())
        self.dialog = wx.Dialog(
            host.frame,
            title="Local Collection Play Queue",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self.dialog,
            label=(
                "Play downloaded collection episodes one at a time. "
                "Nothing downloads or starts automatically."
            ),
        )
        intro.Wrap(550)
        root.Add(intro, 0, wx.ALL | wx.EXPAND, 8)
        root.Add(wx.StaticText(self.dialog, label="&Episodes in queue:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.episodes = wx.ListBox(self.dialog, name="Local collection queue episodes")
        self.episodes.Bind(wx.EVT_LISTBOX, lambda _evt: self._selected_status())
        self.episodes.SetHelpText(
            "Review the local-only queue in order. Enter plays the selected "
            "verified local episode. "
            "A finished episode is removed; stopping leaves it in the queue. No downloading."
        )
        apply_listbox_activation(self.episodes, lambda _evt: self._play(False))
        root.Add(self.episodes, 1, wx.ALL | wx.EXPAND, 8)
        self.status = wx.StaticText(self.dialog, label="Queue ready.")
        root.Add(self.status, 0, wx.ALL | wx.EXPAND, 8)
        actions = wx.StaticBoxSizer(wx.HORIZONTAL, self.dialog, "Local queue actions")
        play = self._button(
            actions,
            "&Play Selected",
            "Open the selected already downloaded local episode. No media is fetched.",
            lambda: self._play(False),
        )
        next_btn = self._button(
            actions,
            "Play &Next",
            "Open the first queue row if its local MP3 is verified. No automatic next episode.",
            lambda: self._play(True),
        )
        up = self._button(
            actions,
            "Move &Up",
            "Move the selected queue entry one place up.",
            lambda: self._move(-1),
        )
        down = self._button(
            actions,
            "Move &Down",
            "Move the selected queue entry one place down.",
            lambda: self._move(1),
        )
        remove = self._button(
            actions,
            "&Remove",
            "Remove just the selected queue entry. Downloaded audio and "
            "podcasts you follow are unchanged.",
            self._remove,
        )
        transcribe = self._button(
            actions,
            "Transcribe &Episode...",
            "Transcribe the selected verified local audio.",
            self._transcribe,
        )
        describe_group(actions, play, next_btn, up, down, remove, transcribe)
        self.episodes.Bind(wx.EVT_CONTEXT_MENU, self._episode_menu)
        root.Add(actions, 0, wx.ALL | wx.EXPAND, 8)
        close = wx.Button(self.dialog, wx.ID_CANCEL, "&Close")
        close.SetHelpText("Close this queue without starting an episode.")
        bind_close_button(self.dialog, close, modeless=False)
        close_row = wx.BoxSizer(wx.HORIZONTAL)
        close_row.AddStretchSpacer()
        close_row.Add(close, 0, wx.ALL, 8)
        root.Add(close_row, 0, wx.EXPAND)
        self.dialog.SetSizer(root)
        self.dialog.SetMinSize(dip_size(self.dialog, 570, 350))
        self.dialog.SetSize(dip_size(self.dialog, 700, 420))
        self._rows()

    def _button(self, group: Any, label: str, help_text: str, action: Any) -> Any:
        button = self.wx.Button(group.GetStaticBox(), label=label)
        button.SetHelpText(help_text)
        button.Bind(self.wx.EVT_BUTTON, lambda _evt: action())
        group.Add(button, 1, self.wx.RIGHT, 5)
        return button

    def _say(self, message: str) -> None:
        say_status(self.status, message, self.host._announce)

    def _rows(self, keep: tuple[str, str, str] | None = None) -> None:
        from quill.core.podcasts import public_collection_library as library

        try:
            current = library.load(app_data_dir())
        except (OSError, ValueError, library.GuardedLibraryError):
            current = None
        labels = []
        for entry in self.snapshot.entries:
            show = current.find_show(entry.show_id) if current is not None else None
            episode = show.find_episode(entry.guid) if show is not None else None
            unavailable = (
                show is None
                or episode is None
                or getattr(show, "pending", False)
                or queue.enclosure_digest(episode.audio_url) != entry.enclosure_digest
            )
            labels.append(
                f"{entry.episode_title} from {entry.show_title}"
                + (", unavailable" if unavailable else "")
            )
        self.episodes.Set(labels)
        if labels:
            index = next((i for i, row in enumerate(self.snapshot.entries) if row.key == keep), 0)
            self.episodes.SetSelection(index)
        self._say(
            f"{len(labels)} episodes in your local collection queue. "
            "Local availability is checked before play."
        )

    def _current(self, first: bool = False) -> queue.Entry | None:
        index = 0 if first else self.episodes.GetSelection()
        if not 0 <= index < len(self.snapshot.entries):
            self._say("Choose an episode in the local collection queue first.")
            return None
        return self.snapshot.entries[index]

    def _selected_status(self) -> None:
        entry = self._current()
        if entry is None:
            return
        from quill.core.podcasts.public_collection_library import GuardedLibraryError

        try:
            available = queue.resolve(app_data_dir(), entry) is not None
        except (OSError, ValueError, queue.GuardedQueueError, GuardedLibraryError):
            available = False
        self._say(
            "Verified local episode ready to play."
            if available
            else (
                "Local audio unavailable. Remove this row or explicitly download "
                "the episode from Collections."
            )
        )

    def _reload_after_conflict(self) -> None:
        try:
            self.snapshot = queue.load(app_data_dir())
            self._rows()
        except (OSError, ValueError, queue.GuardedQueueError):
            self.episodes.Set([])
        self._say(
            "The local collection queue changed or could not be saved. "
            "No edit was applied; reopen and review."
        )

    def _move(self, offset: int) -> None:
        entry = self._current()
        if entry is None:
            return
        try:
            self.snapshot = queue.move(app_data_dir(), self.snapshot, entry.key, offset)
        except (OSError, ValueError, queue.GuardedQueueError):
            self._reload_after_conflict()
            return
        self._rows(entry.key)
        self._say(
            f"{entry.episode_title}, position {self.episodes.GetSelection() + 1} "
            f"of {len(self.snapshot.entries)}."
        )

    def _remove(self) -> None:
        entry = self._current()
        if entry is None:
            return
        try:
            self.snapshot = queue.remove(app_data_dir(), self.snapshot, entry.key)
        except (OSError, ValueError, queue.GuardedQueueError):
            self._reload_after_conflict()
            return
        self._rows()
        self._say(f"Removed {entry.episode_title} from the local collection queue only.")

    def _episode_menu(self, _event: Any) -> None:
        menu = self.wx.Menu()
        try:
            item = menu.Append(self.wx.ID_ANY, "Transcribe Episode...")
            menu.Bind(self.wx.EVT_MENU, lambda _e: self._transcribe(), item)
            self.episodes.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _transcribe(self) -> None:
        entry = self._current()
        if entry is None or not enabled() or not life.alive(self.host):
            return
        from quill.core.podcasts.public_collection_library import GuardedLibraryError
        from quill.ui.podcasts.episode_transcribe import run

        try:
            resolved = queue.resolve(app_data_dir(), entry)
        except (OSError, ValueError, queue.GuardedQueueError, GuardedLibraryError):
            resolved = None
        if resolved is None:
            self._say("Local audio unavailable. Nothing transcribed.")
            return
        show, episode, path = resolved
        run(self.host, show, episode, source=path)

    def _play(self, first: bool) -> None:
        entry = self._current(first)
        if entry is None or not enabled() or not life.alive(self.host):
            return
        if self.host._safe_mode:
            self._say("Local collection playback is off in Safe Mode.")
            return
        from quill.core.podcasts.public_collection_library import GuardedLibraryError

        try:
            current = queue.load(app_data_dir())
            if current != self.snapshot:
                self._reload_after_conflict()
                return
            if queue.resolve(app_data_dir(), entry) is None:
                self._say(
                    "That queue row is unavailable. Remove it, or return to the collection "
                    "podcast and explicitly download it. Nothing played."
                )
                return
        except (OSError, ValueError, queue.GuardedQueueError, GuardedLibraryError):
            self._say("Could not verify that local queue episode. Nothing played.")
            return
        self.selected = entry
        self.dialog.EndModal(self.wx.ID_OK)

    def show(self) -> queue.Entry | None:
        from quill.ui.dialog_contract import show_modal_dialog

        try:
            self.dialog.CentreOnParent()
            apply_modal_ids(self.dialog, cancel_id=self.wx.ID_CANCEL, cancel_label="&Close")
            self.episodes.SetFocus()
            answer = show_modal_dialog(
                self.dialog, "Local Collection Play Queue", announce=self.host._announce
            )
            return self.selected if answer == self.wx.ID_OK else None
        finally:
            self.dialog.Destroy()


def open_queue(host: Any) -> None:
    if not enabled() or not life.alive(host):
        return
    generation = life.begin(host)
    try:
        selected = CollectionQueueDialog(host).show()
    except (OSError, ValueError, queue.GuardedQueueError):
        host._announce("Could not read the local collection queue. Nothing was changed.")
        return
    if selected is None or not life.current(host, generation) or not enabled():
        return
    from quill.ui.podcasts.collection_episodes_dialog import show_episodes

    show_episodes(host, selected.show_id, queued_entry=selected)
