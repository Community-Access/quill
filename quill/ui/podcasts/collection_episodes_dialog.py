"""Native Cast-only collection episode review and verified local playback."""

from __future__ import annotations

from typing import Any

from quill.ui import collection_surface as life
from quill.ui.accessible_group import describe_group
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.podcasts.collection_episode_session import CollectionEpisodeSession
from quill.ui.podcasts.say_status import say_status


class CollectionEpisodesDialog:
    def __init__(self, host: Any, show_id: str, *, queued_entry: Any = None) -> None:
        import wx

        self.host, self.wx = host, wx
        self.queued_entry = queued_entry
        self.dialog = wx.Dialog(
            host.frame,
            title="Collection Podcast Episodes",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.session = CollectionEpisodeSession(host, show_id, self._status, self._update_show)
        self.rows: tuple[Any, ...] = ()
        self._level: int | None = None
        self._muted = False
        root = wx.BoxSizer(wx.VERTICAL)
        self.heading = wx.StaticText(self.dialog, label="Collection podcast")
        root.Add(self.heading, 0, wx.ALL | wx.EXPAND, 8)
        root.Add(wx.StaticText(self.dialog, label="&Episodes:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.episodes = wx.ListBox(self.dialog, name="Collection episodes")
        self.episodes.SetHelpText(
            "Choose an episode. Enter downloads the selected public MP3 if needed, "
            "then plays its verified local file."
        )
        self.episodes.Bind(wx.EVT_LISTBOX, lambda _evt: self._description())
        apply_listbox_activation(self.episodes, lambda _evt: self._play(True))
        root.Add(self.episodes, 2, wx.ALL | wx.EXPAND, 8)
        root.Add(
            wx.StaticText(self.dialog, label="Episode &information:"), 0, wx.LEFT | wx.RIGHT, 8
        )
        self.notes = wx.TextCtrl(
            self.dialog, name="Selected episode information", style=wx.TE_MULTILINE | wx.TE_READONLY
        )
        self.notes.SetHelpText(
            "Publisher's text and local listening position. Nothing is fetched by selecting a row."
        )
        root.Add(self.notes, 1, wx.ALL | wx.EXPAND, 8)
        self.status = wx.StaticText(
            self.dialog, label="Ready. Playback is from verified local MP3 files only."
        )
        root.Add(self.status, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        rows = wx.StaticBoxSizer(wx.HORIZONTAL, self.dialog, "Playback and download")
        play_btn = self._button(
            rows,
            "Download and &Play",
            "Play after the guarded download is complete; local audio only.",
            lambda: self._play(True),
        )
        download_btn = self._button(
            rows,
            "&Download",
            "Save this public episode without playing it.",
            lambda: self._play(False),
        )
        pause_btn = self._button(
            rows, "Pause or &Resume", "Pause or resume the current local episode.", self._pause
        )
        stop_btn = self._button(
            rows,
            "&Stop",
            "Stop playback or cancel the pending download or feed refresh.",
            self._stop,
        )
        queue_btn = self._button(
            rows,
            "Add to Collection &Queue",
            "Add this episode only if its local MP3 is already downloaded and verified. "
            "Nothing downloads automatically.",
            self._add_queue,
        )
        transcribe = self._button(
            rows,
            "Transcribe &Episode...",
            "Open transcription options for the selected verified local episode.",
            self._transcribe,
        )
        describe_group(rows, play_btn, download_btn, pause_btn, stop_btn, queue_btn, transcribe)
        self.episodes.Bind(wx.EVT_CONTEXT_MENU, self._episode_menu)
        root.Add(rows, 0, wx.ALL | wx.EXPAND, 8)
        rows = wx.StaticBoxSizer(wx.HORIZONTAL, self.dialog, "Seek and collection actions")
        back_btn = self._button(
            rows,
            "&Back 30 Seconds",
            "Move back thirty seconds in verified local audio.",
            lambda: self._seek(-30000),
        )
        forward_btn = self._button(
            rows,
            "For&ward 30 Seconds",
            "Move forward thirty seconds in verified local audio.",
            lambda: self._seek(30000),
        )
        refresh_btn = self._button(
            rows,
            "Refresh &Feed",
            "Explicitly check this guarded feed for new episodes. No automatic downloads.",
            self.session.refresh,
        )
        unfollow_btn = self._button(
            rows,
            "&Unfollow Podcast",
            "Stop following this collection podcast without changing your personal library.",
            self._unfollow,
        )
        describe_group(rows, back_btn, forward_btn, refresh_btn, unfollow_btn)
        root.Add(rows, 0, wx.ALL | wx.EXPAND, 8)
        rows = wx.StaticBoxSizer(wx.HORIZONTAL, self.dialog, "Local audio level")
        louder = self._button(
            rows,
            "Volume &Higher",
            "Increase only this local player's volume.",
            lambda: self._volume(5),
        )
        quieter = self._button(
            rows,
            "Volume &Lower",
            "Decrease only this local player's volume.",
            lambda: self._volume(-5),
        )
        mute = self._button(
            rows, "&Mute or Unmute", "Toggle mute only for this local player.", self._mute
        )
        describe_group(rows, louder, quieter, mute)
        root.Add(rows, 0, wx.ALL | wx.EXPAND, 8)
        close = wx.Button(self.dialog, wx.ID_CANCEL, "&Close")
        close.SetHelpText("Close this episode list and stop local playback or pending downloads.")
        bind_close_button(self.dialog, close, modeless=False)
        close_row = wx.BoxSizer(wx.HORIZONTAL)
        close_row.AddStretchSpacer()
        close_row.Add(close, 0, wx.ALL, 8)
        root.Add(close_row, 0, wx.EXPAND)
        self.dialog.SetSizer(root)
        self.dialog.SetMinSize(dip_size(self.dialog, 700, 520))
        self.dialog.SetSize(dip_size(self.dialog, 770, 600))
        self.dialog.CentreOnParent()

    def _button(self, sizer: Any, label: str, help_text: str, action: Any) -> Any:
        button = self.wx.Button(sizer.GetStaticBox(), label=label)
        button.SetHelpText(help_text)
        button.Bind(self.wx.EVT_BUTTON, lambda _evt: action())
        sizer.Add(button, 1, self.wx.RIGHT, 5)
        return button

    def _status(self, text: str) -> None:
        if self.session.active and self.dialog:
            say_status(
                self.status, text, speak=False
            )  # the session speaks outcomes and paced progress

    def _selection(self) -> Any:
        index = self.episodes.GetSelection()
        return self.rows[index] if 0 <= index < len(self.rows) else None

    def _update_show(self, show: Any) -> None:
        selected = self._selection()
        self.rows = tuple(show.episodes) if show is not None else ()
        if show is not None and getattr(show, "pending", False):
            self.heading.SetLabel(
                f"{show.title}: synced membership only. Choose Refresh Feed to check its publisher."
            )
        else:
            self.heading.SetLabel(
                f"{show.title}: {len(self.rows)} episodes in My Collection Podcasts"
                if show is not None
                else "Collection podcast no longer followed."
            )
        labels = [
            f"{episode.title}, {episode.published or 'Date unavailable'}"
            + (", played" if episode.played else "")
            for episode in self.rows
        ]
        self.episodes.Set(labels)
        if self.rows:
            index = next(
                (
                    i
                    for i, item in enumerate(self.rows)
                    if selected is not None and item.guid == selected.guid
                ),
                0,
            )
            self.episodes.SetSelection(index)
        self._description()

    def _description(self) -> None:
        episode = self._selection()
        if episode is None:
            self.notes.SetValue("No episode selected.")
            return
        from quill.core.media.timecode import format_spoken

        position = (
            f"Saved position: {format_spoken(episode.position_ms)}."
            if episode.position_ms
            else "No saved position."
        )
        self.notes.SetValue(
            f"{episode.title}\n{position}\n\n{episode.description or 'No episode description.'}"
        )

    def _audio_level(self) -> int:
        if self._level is None:
            ordinary = getattr(self.host, "_podcast_controller", None)
            self._muted = bool(getattr(ordinary, "muted", False))
            value = getattr(ordinary, "_pre_mute_volume" if self._muted else "volume_percent", None)
            self._level = max(0, min(100, value)) if type(value) is int else 30
        return self._level

    def _volume(self, delta: int) -> None:
        self._level = max(0, min(100, self._audio_level() + delta))
        self._muted = False
        if self.session.player is not None:
            self.session.player.set_volume(self._level)
        self.session.say(f"Local playback volume {self._level} percent.")

    def _mute(self) -> None:
        self._audio_level()
        self._muted = not self._muted
        if self.session.player is not None:
            self.session.player.toggle_mute()
        self.session.say("Local playback muted." if self._muted else "Local playback unmuted.")

    def _create_player(self, token: object) -> Any:
        from quill.ui.podcasts.player_controller import PodcastPlayerController, PodcastPlayerState

        class LocalCollectionPlayer(PodcastPlayerController):
            def _on_loaded(self, length_ms: int) -> None:
                try:
                    self._apply_engine_volume()  # before any native play/seek-resume call
                except (OSError, RuntimeError):
                    self._on_error("Could not establish the local playback volume.")
                    return
                super()._on_loaded(length_ms)

            def _on_error(self, message: str) -> None:
                # Never invoke ordinary redirect, cache, or alternate playback fallback.
                self._set_state(
                    PodcastPlayerState.ERROR,
                    message="The verified local audio could not be played.",
                )

        def current() -> bool:
            return self.session.active and self.session.play_token is token

        def on_state(state: Any) -> None:
            if current():
                if state.state is PodcastPlayerState.ERROR:
                    self.session.player_failed(token)
                self.session.say(state.status_text)

        def checkpoint(show_id: str, guid: str, position: int) -> None:
            if current():
                self.session.checkpoint(show_id, guid, position)

        def finished(show_id: str, guid: str) -> None:
            if current():
                self.session.finished(show_id, guid)

        # Independent local controller; never attach ordinary host callbacks,
        # history, fallback, streaming redirect resolution or queue hooks.
        output_device = ""
        for name in ("_podcast_controller", "_radio_controller"):
            other = getattr(self.host, name, None)
            if other is not None:
                other.stop()
                if name == "_podcast_controller" and callable(
                    getattr(other, "output_device", None)
                ):
                    output_device = other.output_device()

        player = LocalCollectionPlayer(
            self.dialog,
            on_state_changed=on_state,
            on_episode_finished=finished,
            on_position_checkpoint=checkpoint,
            output_device=output_device,
        )
        try:
            player.set_volume(self._audio_level())
            if self._muted:
                player.toggle_mute()
        except Exception:  # noqa: BLE001 - close partially initialized native audio
            player.shutdown()
            raise
        return player

    def _play(self, play: bool) -> None:
        selected = self._selection()
        if selected is None:
            self.session.say("Choose an episode first.")
            return
        self.session.download_or_play(selected.guid, play=play, create_player=self._create_player)

    def _episode_menu(self, _event: Any) -> None:
        menu = self.wx.Menu()
        try:
            item = menu.Append(self.wx.ID_ANY, "Transcribe Episode...")
            menu.Bind(self.wx.EVT_MENU, lambda _e: self._transcribe(), item)
            self.episodes.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _transcribe(self) -> None:
        if not self.session.alive() or getattr(self.host, "_safe_mode", False):
            return
        selected = self._selection()
        if selected is None:
            self.session.say("Choose an episode first.")
            return
        from quill.ui.podcasts.episode_transcribe import local_collection

        local_collection(self.host, self.session.show_id, selected.guid, selected.audio_url)

    def _add_queue(self) -> None:
        selected = self._selection()
        if selected is None:
            self.session.say("Choose an episode first.")
            return
        from quill.core.paths import app_data_dir
        from quill.core.podcasts import public_collection_queue as queue
        from quill.core.podcasts.public_collection_library import GuardedLibraryError

        try:
            current = queue.load(app_data_dir())
            saved = queue.add_local(app_data_dir(), current, self.session.show_id, selected.guid)
        except (OSError, ValueError, queue.GuardedQueueError, GuardedLibraryError):
            self.session.say(
                "This episode could not be queued. Download it first, or reopen the local "
                "collection queue to review unavailable rows."
            )
            return
        self.session.say(
            f"Added {selected.title} to the local collection queue."
            if saved != current
            else "This local episode is already in the collection queue."
        )

    def _pause(self) -> None:
        if self.session.player is None:
            self.session.say("No local episode is playing yet.")
            return
        self.session.player.toggle_play_pause()

    def _seek(self, delta: int) -> None:
        player = self.session.player
        if player is None or player.length_ms() <= 0:
            self.session.say("No seekable local audio is loaded.")
            return
        try:
            player.seek(max(0, min(player.length_ms(), player.position_ms() + delta)))
        except (OSError, RuntimeError):
            self.session.say("The local player could not seek.")

    def _stop(self) -> None:
        self.session.stop()
        self.session.say("Stopped collection playback or pending work.")

    def _unfollow(self) -> None:
        from quill.ui.podcasts.collection_membership import unfollow

        self.session.stop()
        if unfollow(self.host, self.session.show_id):
            self.dialog.EndModal(self.wx.ID_CANCEL)

    def show(self) -> None:
        from quill.core.podcasts.public_collection_library import GuardedLibraryError
        from quill.ui.dialog_contract import show_modal_dialog

        try:
            _snapshot, show = self.session.fetch_show()
            if show is None:
                self.session.say("This collection podcast is no longer followed.")
                return
            self._update_show(show)
            if self.queued_entry is not None:
                index = next(
                    (i for i, row in enumerate(self.rows) if row.guid == self.queued_entry.guid), -1
                )
                if index >= 0:
                    self.episodes.SetSelection(index)
                    self._description()
                    self.wx.CallAfter(
                        lambda: self.session.play_queue_entry(
                            self.queued_entry, self._create_player
                        )
                    )
                else:
                    self.session.say(
                        "The queued local episode is no longer available. Nothing played."
                    )
            apply_modal_ids(self.dialog, cancel_id=self.wx.ID_CANCEL, cancel_label="&Close")
            self.episodes.SetFocus()
            show_modal_dialog(
                self.dialog, "Collection Podcast Episodes", announce=self.host._announce
            )
        except (OSError, GuardedLibraryError):
            self.session.say("Could not read the collection episodes.")
        finally:
            self.session.close()
            self.dialog.Destroy()


def show_episodes(host: Any, show_id: str, *, queued_entry: Any = None) -> None:
    from quill.ui.podcasts.collection_membership import enabled

    if not enabled() or not life.alive(host):
        return
    if getattr(host, "_guarded_collection_dialog", None) is not None:
        host._announce("A collection episode window is already open.")
        return
    dialog = CollectionEpisodesDialog(host, show_id, queued_entry=queued_entry)
    host._guarded_collection_dialog = dialog
    try:
        dialog.show()
    finally:
        host._guarded_collection_dialog = None


def stop_for_competing_playback(host: Any) -> None:
    """Let ordinary media take over without mixing audio or late download play."""
    dialog = getattr(host, "_guarded_collection_dialog", None)
    if dialog is not None:
        dialog.session.stop()
