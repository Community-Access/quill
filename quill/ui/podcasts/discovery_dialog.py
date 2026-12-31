"""Native Cast browse tree, sharing the Add Podcast preview/follow path."""

from __future__ import annotations

import webbrowser
from typing import Any

import wx

from quill.core.podcasts import apple_episode_discovery as episodes
from quill.core.podcasts import apple_podcasts as apple
from quill.core.podcasts import cast_discovery as discovery
from quill.core.podcasts.itunes_search import PodcastSearchResult
from quill.core.radio.audition import AuditionState
from quill.ui.dialog_contract import bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.podcasts import context_help
from quill.ui.podcasts.browse_playback import act_on_browse_episode, preview_action
from quill.ui.podcasts.episode_link_clipboard import copy_episode_link
from quill.ui.podcasts.preview_command import preview_search_result
from quill.ui.podcasts.say_status import say_status
from quill.ui.surface_lifetime import surface_tasks


class DiscoveryWindow:
    TITLE = "Browse Podcasts"
    MENU_TITLE = "&Browse"

    def __init__(self, host: Any, owner: Any) -> None:
        self._owner = owner
        self._host = host
        self._safe_mode = owner._safe_mode
        self._announce = owner._announce
        self.frame = wx.Frame(
            host.frame, title="Browse Podcasts", size=dip_size(host.frame, 670, 560)
        )
        self._task_manager = surface_tasks(host._task_manager, lambda: self.frame)
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(panel, label="Apple chart &country:"), 0, wx.ALL, 8)
        self.country = wx.Choice(panel, choices=[title for _, title in apple.DEFAULT_STOREFRONTS])
        self.country.SetName("Apple chart country")
        self.country.SetHelpText("Choose which country supplies the Apple charts.")
        self.country.SetSelection(0)
        root.Add(self.country, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        root.Add(wx.StaticText(panel, label="&Podcast directory:"), 0, wx.ALL, 8)
        self.tree = wx.TreeCtrl(panel, style=wx.TR_HAS_BUTTONS | wx.TR_HIDE_ROOT)
        self.tree.SetName("Podcast directory")
        self.tree.SetHelpText(
            "Right Arrow expands a branch. Enter previews a show or plays an episode. "
            "Shift+F10 opens the row menu."
        )
        root.Add(self.tree, 1, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self._status = wx.StaticText(panel, label="")
        root.Add(self._status, 0, wx.EXPAND | wx.ALL, 8)
        controls = wx.BoxSizer(wx.HORIZONTAL)
        reload_btn = wx.Button(panel, label="&Refresh")
        reload_btn.SetHelpText("Reload the discovery tree and start again at Apple Top Podcasts.")
        reload_btn.Bind(wx.EVT_BUTTON, lambda _e: self._reset())
        controls.Add(reload_btn, 0, wx.RIGHT, 6)
        close = wx.Button(panel, label="Close")
        close.SetHelpText("Close Browse Podcasts and return to where you opened it.")
        bind_close_button(self.frame, close, modeless=True)
        controls.Add(close)
        root.Add(controls, 0, wx.ALL, 8)
        panel.SetSizer(root)
        context_help.install(self.frame)
        self._revision = 0
        self._play_request = 0
        self._opening = False
        self._audition_state = AuditionState()
        self.tree.Bind(wx.EVT_TREE_ITEM_EXPANDING, self._expanding)
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, lambda e: self._activate(e.GetItem()))
        self.tree.Bind(wx.EVT_TREE_ITEM_MENU, lambda e: self._menu(e.GetItem()))
        self.tree.Bind(wx.EVT_CONTEXT_MENU, lambda _e: self._menu(self.tree.GetSelection()))
        self.country.Bind(wx.EVT_CHOICE, lambda _e: self._reset())
        self._reset()

    def focus_target(self) -> wx.TreeCtrl:
        return self.tree

    def _say(self, text: str) -> None:
        say_status(self._status, text, self._announce)

    def _node(
        self,
        parent: Any,
        title: str,
        data: Any = None,
        *,
        expand: bool = False,
    ) -> Any:
        item = self.tree.AppendItem(parent, title)
        self.tree.SetItemData(item, data)
        if expand:
            self.tree.SetItemHasChildren(item)
        return item

    def _reset(self) -> None:
        self._revision += 1
        self._opening = False
        self.tree.DeleteAllItems()
        root = self.tree.AddRoot("Browse Podcasts")
        first = self._node(root, "Apple Top Podcasts", ("chart", ""), expand=True)
        self._node(root, "Apple Top Episodes", ("episodes",), expand=True)
        self._node(root, "Categories", ("categories",), expand=True)
        self._node(root, "Podcast Index Trending", ("trending",), expand=True)
        self.tree.SelectItem(first)

    def _expanding(self, event: Any) -> None:
        item = event.GetItem()
        data = self.tree.GetItemData(item)
        if isinstance(data, tuple) and data[0] not in {"loading", "loaded"}:
            self._load(item, data)
        event.Skip()

    def _genre(self, parent: Any, genre: apple.AppleGenre) -> None:
        item = self._node(parent, genre.name)
        self._node(item, f"Top {genre.name} Shows", ("chart", genre.genre_id), expand=True)
        self._node(item, "Combined Shows", ("combined", genre.genre_id, genre.name), expand=True)
        for child in genre.subgenres:
            self._genre(item, child)

    def _load(self, item: Any, data: tuple[str, ...]) -> None:
        country = apple.DEFAULT_STOREFRONTS[self.country.GetSelection()][0]
        revision = self._revision
        kind = data[0]
        self.tree.SetItemData(item, ("loading",))
        self.tree.DeleteChildren(item)
        self._node(item, "Loading…")
        self._say("Loading podcasts…")

        def work(**_kwargs: Any) -> Any:
            safe = self._safe_mode
            if kind == "episodes":
                return episodes.chart_episodes(country, safe_mode=safe), []
            if kind == "categories":
                return apple.fetch_genres(safe_mode=safe), []
            if kind == "trending":
                return discovery.index_shows(safe_mode=safe), []
            if kind == "combined":
                return discovery.combined_category(country, data[1], data[2], safe_mode=safe)
            shows = apple.fetch_charts(country, genre_id=data[1], safe_mode=safe)
            return [discovery.apple_show(show) for show in shows], []

        def ready(_op: str, value: Any) -> None:
            if revision != self._revision:
                return
            rows, problems = value
            self.tree.DeleteChildren(item)
            self.tree.SetItemData(item, ("loaded",))
            for row in rows:
                if kind == "categories":
                    self._genre(item, row)
                elif isinstance(row, episodes.ChartEpisode):
                    self._node(item, row.label, row)
                else:
                    self._node(item, self._label(row), row)
            if not rows or problems:
                reason = " ".join(problems) or "No results returned. Refresh to check again."
                self._node(item, reason)
                self._say(reason)
            else:
                self._say(f"{len(rows)} results.")

        def failed(_op: str, exc: BaseException) -> None:
            if revision == self._revision:
                self.tree.DeleteChildren(item)
                self.tree.SetItemData(item, data)
                from quill.core.error_codes import user_facing_message

                reason = user_facing_message(exc)
                self._node(item, reason)
                self._say(reason)

        self._task_manager.submit("cast-discovery", work, on_success=ready, on_failure=failed)

    def refresh(self) -> None:
        """Update Following labels without rebuilding the user's expanded tree."""
        root = self.tree.GetRootItem()
        if not root.IsOk():
            return
        pending = [root]
        while pending:
            parent = pending.pop()
            item, cookie = self.tree.GetFirstChild(parent)
            while item.IsOk():
                row = self.tree.GetItemData(item)
                if isinstance(row, discovery.DiscoveryShow):
                    label = self._label(row)
                    if self.tree.GetItemText(item) != label:
                        self.tree.SetItemText(item, label)
                pending.append(item)
                item, cookie = self.tree.GetNextChild(parent, cookie)

    def _label(self, row: discovery.DiscoveryShow) -> str:
        result = row.result
        followed = result.feed_url and self._owner._library.find_show_by_feed_url(result.feed_url)
        return f"{result.display_name}, {row.source}" + (", Following" if followed else "")

    def _go_to_playing_item(self) -> None:
        """Select the currently playing discovery show if it is still visible."""
        controller = getattr(self._owner, "_podcast_controller", None)
        state = getattr(controller, "state", None)
        show_id = str(getattr(state, "show_id", "") or "")
        if not show_id:
            self._say("Nothing is playing.")
            return
        root = self.tree.GetRootItem()
        pending = [root] if root.IsOk() else []
        while pending:
            item = pending.pop()
            data = self.tree.GetItemData(item)
            if isinstance(data, discovery.DiscoveryShow):
                feed = str(getattr(data.result, "feed_url", "") or "")
                show = self._owner._library.find_show_by_feed_url(feed)
                if show is not None and show.id == show_id:
                    self.tree.SelectItem(item)
                    self.tree.EnsureVisible(item)
                    self.tree.SetFocus()
                    self._say("The playing item is selected.")
                    return
            child, cookie = self.tree.GetFirstChild(item)
            while child.IsOk():
                pending.append(child)
                child, cookie = self.tree.GetNextChild(item, cookie)
        self._say("The playing item is no longer in these results.")

    def _activate(self, item: Any) -> None:
        data = self.tree.GetItemData(item)
        if isinstance(data, discovery.DiscoveryShow):
            self._open_show(item, data, follow=False)
        elif isinstance(data, episodes.ChartEpisode):
            self._episode_action(data, enqueue=False)
        elif self.tree.ItemHasChildren(item):
            self.tree.Expand(item)

    def _menu(self, item: Any) -> None:
        if not item.IsOk():
            return
        data = self.tree.GetItemData(item)
        if isinstance(data, episodes.ChartEpisode):
            self.tree.SelectItem(item)
            self._episode_menu(data)
            return
        if not isinstance(data, discovery.DiscoveryShow):
            return
        self.tree.SelectItem(item)
        menu = wx.Menu()
        try:
            for title, follow in (("&Preview...", False), ("&Follow", True)):
                action = menu.Append(wx.ID_ANY, title)
                menu.Bind(
                    wx.EVT_MENU,
                    lambda _e, requested=follow: self._open_show(item, data, follow=requested),
                    action,
                )
            recommended = menu.Append(wx.ID_ANY, "&Recommended by This Show")
            menu.Bind(wx.EVT_MENU, lambda _e: self._recommend(item, data), recommended)
            keep = menu.AppendCheckItem(wx.ID_ANY, "Keep Results &Open")
            keep.Check(bool(getattr(self._audition_state, "keep_results_open", True)))
            menu.Bind(
                wx.EVT_MENU,
                lambda event: setattr(
                    self._audition_state,
                    "keep_results_open",
                    event.IsChecked(),
                ),
                keep,
            )
            go_playing = menu.Append(wx.ID_ANY, "Go to &Playing Item")
            menu.Bind(wx.EVT_MENU, lambda _e: self._go_to_playing_item(), go_playing)
            self.tree.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _open_episode(self, row: episodes.ChartEpisode) -> None:
        if self._safe_mode:
            self._say("Podcast discovery is disabled in Safe Mode.")
        elif not webbrowser.open(row.page_url):
            self._say("The episode could not be opened in Apple Podcasts.")

    def _episode_menu(self, row: episodes.ChartEpisode) -> None:
        menu = wx.Menu()
        try:
            for title, queue in (("&Play in Cast", False), ("Add to Play &Queue", True)):
                action = menu.Append(wx.ID_ANY, title)
                menu.Bind(
                    wx.EVT_MENU,
                    lambda _e, enqueue=queue: self._episode_action(row, enqueue),
                    action,
                )
            transcribe = menu.Append(wx.ID_ANY, "Transcribe &Episode...")
            menu.Bind(
                wx.EVT_MENU,
                lambda _e: self._episode_action(row, False, transcribe=True),
                transcribe,
            )
            copy = menu.Append(wx.ID_ANY, "&Copy QUILL Cast Link")
            country = apple.DEFAULT_STOREFRONTS[self.country.GetSelection()][0]
            menu.Bind(
                wx.EVT_MENU,
                lambda _e: copy_episode_link(country, row.show_id, row.episode_id, say=self._say),
                copy,
            )
            action = menu.Append(wx.ID_ANY, "&Open Episode in Apple Podcasts")
            menu.Bind(wx.EVT_MENU, lambda _e: self._open_episode(row), action)
            self.tree.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _episode_action(
        self, row: episodes.ChartEpisode, enqueue: bool, *, transcribe: bool = False
    ) -> None:
        revision = self._revision
        country = apple.DEFAULT_STOREFRONTS[self.country.GetSelection()][0]
        self._say("Checking the exact episode against the publisher's feed…")
        if not enqueue:
            self._play_request += 1
        play_request = self._play_request

        def current() -> bool:
            return revision == self._revision and (enqueue or play_request == self._play_request)

        def ready(_op: str, value: Any) -> None:
            if not current():
                return
            if not value:
                self._say("Cast could not verify this exact episode. Open it in Apple Podcasts.")
                return
            feed, title, episode = value
            if transcribe:
                from quill.ui.podcasts.episode_transcribe import browse

                browse(self._host, feed, title, episode)
            else:
                act_on_browse_episode(
                    self._host, feed, title, episode, enqueue=enqueue, say=self._say
                )

        def failed(_op: str, _error: BaseException) -> None:
            if current():
                self._say("Cast could not verify this exact episode. Open it in Apple Podcasts.")

        self._task_manager.submit(
            "cast-discovery-episode",
            lambda **_kw: episodes.resolve_episode(row, country, safe_mode=self._safe_mode),
            on_success=ready,
            on_failure=failed,
        )

    def _recommend(self, item: Any, row: discovery.DiscoveryShow) -> None:
        from quill.core.podcasts import feed_reader

        revision = self._revision
        self._say("Looking for creator recommendations…")

        def work(**_kw: Any) -> list[discovery.DiscoveryShow]:
            safe = self._safe_mode
            source = discovery.resolve_show(row, safe_mode=safe)
            feed = feed_reader.fetch_and_parse_feed(source.feed_url, safe_mode=safe)
            seen = {discovery.feed_identity(source.feed_url)}
            results = []
            for url in feed.tags.podroll[:5]:
                identity = discovery.feed_identity(url)
                if not identity or identity in seen:
                    continue
                seen.add(identity)
                try:
                    candidate = feed_reader.fetch_and_parse_feed(url, safe_mode=safe)
                except feed_reader.FeedReaderError:
                    continue
                if candidate.title:
                    results.append(
                        discovery.DiscoveryShow(
                            PodcastSearchResult(candidate.title, url),
                            f"Recommended by {source.title}",
                        )
                    )
            return results

        def ready(_op: str, items: list[discovery.DiscoveryShow]) -> None:
            if revision != self._revision:
                return
            self.tree.DeleteChildren(item)
            for found in items:
                self._node(item, self._label(found), found)
            if items:
                self.tree.Expand(item)
                self._say(f"{len(items)} creator recommendations found.")
            else:
                self._say("No creator recommendations could be opened for this show.")

        def failed(_op: str, _error: BaseException) -> None:
            if revision == self._revision:
                self._say("The publisher's recommendations could not be checked.")

        self._task_manager.submit(
            "cast-discovery-recommendations", work, on_success=ready, on_failure=failed
        )

    def _open_show(self, item: Any, row: discovery.DiscoveryShow, *, follow: bool) -> None:
        if self._opening:
            self._say("Still opening the previous podcast.")
            return
        self._opening = True
        revision = self._revision
        self._say(f"Opening {row.result.title}…")

        def ready(_op: str, result: PodcastSearchResult) -> None:
            if revision != self._revision:
                return
            self._opening = False
            updated = discovery.DiscoveryShow(result, row.source)
            self.tree.SetItemData(item, updated)
            self.tree.SetItemText(item, self._label(updated))
            if follow:
                self._subscribe_to_feed(result.feed_url, title_hint=result.title)
            else:
                from quill.ui.podcasts.episode_transcribe import browse

                preview_search_result(
                    self,
                    result,
                    -1,
                    episode_action=preview_action(
                        self._host, result.feed_url, result.title, self._say
                    ),
                    transcribe_action=lambda episode: browse(
                        self._host, result.feed_url, result.title, episode
                    ),
                )

        def failed(_op: str, exc: BaseException) -> None:
            if revision == self._revision:
                self._opening = False
                from quill.core.error_codes import user_facing_message

                self._say(user_facing_message(exc))

        self._task_manager.submit(
            "cast-discovery-show",
            lambda **_kw: discovery.resolve_show(row, safe_mode=self._safe_mode),
            on_success=ready,
            on_failure=failed,
        )

    def _subscribe_to_feed(self, feed_url: str, *, title_hint: str = "", **_kw: Any) -> None:
        self._owner._subscribe_to_feed(feed_url, title_hint=title_hint)


def open_discovery(owner: Any) -> None:
    from quill.ui.podcasts.peer_window import open_peer

    open_peer(owner._host, "_podcast_discovery_window", lambda host: DiscoveryWindow(host, owner))


def add_browse_button(owner: Any, panel: Any, buttons: Any) -> None:
    if not callable(getattr(owner._host, "_cast_area_enabled", None)):
        return
    browse = wx.Button(panel, label="&Browse Podcasts...")
    browse.SetHelpText("Explore podcast charts, categories and trending shows.")
    browse.Bind(wx.EVT_BUTTON, lambda _e: open_discovery(owner))
    buttons.Add(browse, 0, wx.RIGHT, 6)
