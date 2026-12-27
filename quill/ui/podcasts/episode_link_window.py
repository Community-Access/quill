"""Open one shared podcast episode without following or playing it implicitly."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.podcasts.apple_episode_discovery import parse_episode_link, resolve_episode
from quill.core.podcasts.cast_episode_links import parse_link
from quill.core.podcasts.models import PodcastEpisode
from quill.ui.dialog_contract import bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.podcasts import context_help
from quill.ui.podcasts.browse_playback import act_on_browse_episode
from quill.ui.podcasts.episode_link_clipboard import copy_episode_link
from quill.ui.podcasts.peer_window import open_peer
from quill.ui.podcasts.say_status import say_status
from quill.ui.surface_lifetime import surface_tasks


class EpisodeLinkWindow:
    TITLE = "Open Episode Link"
    MENU_TITLE = "&Episode Link"

    def __init__(self, host: Any) -> None:
        self._host = host
        self.frame = wx.Frame(
            host.frame, title="Open Episode Link", size=dip_size(host.frame, 620, 220)
        )
        self._tasks = surface_tasks(host._task_manager, lambda: self.frame)
        self._revision = 0
        self._identity: tuple[str, str, str] | None = None
        self._resolved: tuple[str, str, PodcastEpisode] | None = None
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(panel, label="Podcast episode &link:"), 0, wx.ALL, 8)
        self.url = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        self.url.SetName("Podcast episode link")
        self.url.SetHelpText(
            "Paste a link with Ctrl+V. Press Enter to check which episode it opens."
        )
        self.url.Bind(wx.EVT_TEXT, self._edited)
        self.url.Bind(wx.EVT_TEXT_ENTER, self._resolve)
        root.Add(self.url, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self._status = wx.StaticText(panel, label="")
        root.Add(self._status, 0, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.open_button = wx.Button(panel, label="&Open")
        self.open_button.SetHelpText("Verify the episode without following the show or playing it.")
        self.open_button.Bind(wx.EVT_BUTTON, self._resolve)
        row.Add(self.open_button, 0, wx.RIGHT, 6)
        self.play_button = wx.Button(panel, label="&Play")
        self.play_button.SetHelpText(
            "Start the verified episode in Cast without following its show."
        )
        self.play_button.Bind(wx.EVT_BUTTON, lambda _e: self._act(enqueue=False))
        row.Add(self.play_button, 0, wx.RIGHT, 6)
        self.queue_button = wx.Button(panel, label="Add to Play &Queue")
        self.queue_button.SetHelpText("Queue the verified episode without following its show.")
        self.queue_button.Bind(wx.EVT_BUTTON, lambda _e: self._act(enqueue=True))
        row.Add(self.queue_button, 0, wx.RIGHT, 6)
        self.copy_button = wx.Button(panel, label="Cop&y QUILL Cast Link")
        self.copy_button.SetHelpText("Copy a Cast link to the verified episode, without its audio.")
        self.copy_button.Bind(wx.EVT_BUTTON, self._copy)
        row.Add(self.copy_button, 0, wx.RIGHT, 6)
        close = wx.Button(panel, label="Close")
        close.SetHelpText("Close without playing or adding anything else.")
        bind_close_button(self.frame, close, modeless=True)
        row.Add(close)
        root.Add(row, 0, wx.ALL, 8)
        panel.SetSizer(root)
        context_help.install(self.frame)
        self.refresh()

    def focus_target(self) -> wx.TextCtrl:
        return self.url

    def refresh(self) -> None:
        """Invalidate pending callbacks and start with a fresh empty form."""
        self.url.ChangeValue("")
        self._reset_result()
        self._say("")

    def _say(self, message: str) -> None:
        say_status(self._status, message, self._host._announce)

    def _reset_result(self) -> None:
        self._revision += 1
        self._identity = None
        self._resolved = None
        self.copy_button.Enable(False)
        self.play_button.Enable(False)
        self.queue_button.Enable(False)
        self.open_button.Enable(True)

    def _edited(self, event: Any) -> None:
        self._reset_result()
        self._say("")
        event.Skip()

    def _resolve(self, _event: Any) -> None:
        if not self.open_button.IsEnabled():
            return
        self._reset_result()
        if self._host._safe_mode:
            self._say("Opening episode links is unavailable in Safe Mode.")
            return
        value = self.url.GetValue().strip()
        native_link = parse_link(value)
        parsed = parse_episode_link(native_link.apple_url() if native_link else value)
        if parsed is None:
            self._say(
                "Paste a QUILL Cast or Apple Podcasts link to a specific episode, not a show."
            )
            return
        country, episode = parsed
        revision = self._revision
        self.open_button.Enable(False)
        self._say("Checking the episode with Apple Podcasts and its publisher…")

        def ready(_op: str, value: tuple[str, str, PodcastEpisode] | None) -> None:
            if revision != self._revision or not self.frame.IsShown():
                return
            self.open_button.Enable(True)
            if value is None:
                self._say("Cast could not match this exact episode to the publisher's feed.")
                return
            _feed, show, chosen = value
            self._resolved = value
            self._identity = (country, episode.show_id, episode.episode_id)
            self.copy_button.Enable(True)
            self.play_button.Enable(True)
            self.queue_button.Enable(True)
            self._say(f"{chosen.title} from {show}. Choose Play or Add to Play Queue.")

        def failed(_op: str, _error: BaseException) -> None:
            if revision == self._revision and self.frame.IsShown():
                self.open_button.Enable(True)
                self._say("Cast could not check this episode. Check your connection or try again.")

        self._tasks.submit(
            "cast-open-episode-link",
            lambda **_kw: resolve_episode(episode, country, safe_mode=self._host._safe_mode),
            on_success=ready,
            on_failure=failed,
        )

    def _copy(self, _event: Any) -> None:
        if self._identity is not None:
            copy_episode_link(*self._identity, say=self._say)

    def open_verified_route(self, link: str) -> None:
        if parse_link(link) is not None:
            self.url.ChangeValue(link)
            self._resolve(None)

    def _act(self, *, enqueue: bool) -> None:
        if self._resolved is not None:
            feed, title, episode = self._resolved
            act_on_browse_episode(self._host, feed, title, episode, enqueue=enqueue, say=self._say)


def open_episode_link(host: Any, *, link: str = "") -> None:
    if link and parse_link(link) is None:
        return
    window = open_peer(host, "_cast_episode_link_window", EpisodeLinkWindow)
    if link:
        window.open_verified_route(link)


def append_open_episode_link(host: Any, menu: Any) -> None:
    ident = wx.NewIdRef()
    # No access letter: every letter of the title is taken on the Podcasts
    # menu, and an appended "(&J)" read as a stray letter beside the chord.
    # The label's route is its chord (GATE-14: no mnemonic rather than a
    # duplicate or a letter the title does not have).
    label = host._menu_label("Open Episode Link...", "podcasts.open_episode_link")
    menu.Append(ident, label)
    host.frame.Bind(wx.EVT_MENU, lambda _e: open_episode_link(host), id=ident)
    host._keep_menu_ids(ident)
