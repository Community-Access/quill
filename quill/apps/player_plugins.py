"""Companion-app Quillins on the Player. Only validated replies reach the engine."""

from __future__ import annotations

from typing import Any

from quill.apps.player_tools import PlayerToolsMixin
from quill.core.quillins.player import KINDS, PlayerContribution
from quill.ui.app_quillins import QuillinsAppMixin


class PlayerPluginsMixin(PlayerToolsMixin, QuillinsAppMixin):
    _plugins_closed = False
    _plugin_generation = 0

    def _start_plugins(self) -> None:
        self._plugin_filters: dict[str, str] = {}
        self._plugin_labels: dict[str, str] = {}
        self._init_app_quillins("player")
        self.commands.try_register(
            "tools.quillins_manager",
            "Manage Plugins...",
            self.open_quillins_manager,
            None,
            feature_id="core.app",
        )

    def _close_plugins(self) -> None:
        self._plugins_closed = True
        self._plugin_generation += 1
        if host := getattr(self, "_app_host", None):
            host.shutdown()

    def _quillin_list_label(self, item: Any) -> str:
        label = super()._quillin_list_label(item)
        if item.manifest and not item.errors:
            actions = dict.fromkeys(KINDS[row.kind] for row in item.manifest.contributes.player)
            if actions:
                label += ". Can " + ", ".join(actions)
        return label

    def _build_plugins_menu(self) -> Any:
        wx = self._wx
        menu = wx.Menu()

        self._player_plugin_keys: dict[int, str] = {}

        def add(title: str, callback: Any, identity: str = "") -> None:
            item = menu.Append(wx.ID_ANY, title)
            self._player_plugin_keys[item.GetId()] = identity
            menu.Bind(wx.EVT_MENU, lambda _evt: callback(), id=item.GetId())

        add("&Manage Plugins...", self.open_quillins_manager)
        if self._safe_mode:
            menu.Append(wx.ID_ANY, "Plugins are off in Safe Mode").Enable(False)
            return menu
        for command_id, title in self._quillin_menu_items:
            add(
                self._menu_label(title.replace("&", "&&"), command_id),
                lambda cid=command_id: self._app_host.run_command(cid),
                "command:" + command_id,
            )
        self._add_player_tools(add)
        add("Equalizer and &Effects...", self._on_toggle_effects)
        for row in self._active_plugins():
            if self._app_host.player_preferences(row):
                add(
                    row.display_name.replace("&", "&&") + " Settings...",
                    lambda key=row.id: self._plugin_settings(key),
                    "settings:" + row.id,
                )
        return menu

    def _reload_quillins_menu(self) -> None:
        if self._plugins_closed:
            return
        bar = self.frame.GetMenuBar()
        index = getattr(self, "_plugins_menu_index", -1) if bar else -1
        if index >= 0:
            old = bar.Replace(index, self._build_plugins_menu(), "Plugins (&J)")
            if old:
                old.Destroy()

    def _active_plugins(self) -> tuple[PlayerContribution, ...]:
        if self._plugins_closed or self._safe_mode or not self._app_host:
            return ()
        return self._app_host.player_entries()

    def _load_app_quillins(self) -> None:
        if self._plugins_closed:
            return
        super()._load_app_quillins()
        self._register_player_tools()
        self._resolve_effect_plugins()

    def _plugin_settings(self, key: str, editor: Any = None) -> None:
        from quill.ui.quillin_prefs_dialog import build_quillin_pref_dialog

        row = next((r for r in self._active_plugins() if r.id == key), None)
        manifest = self._app_host.player_preferences(row) if row else None
        if not manifest:
            self._announce("No settings for this plugin.")
            return

        def saved(message: str) -> None:
            self._announce(message)
            self._resolve_effect_plugins(editor)

        build_quillin_pref_dialog(editor or self.frame, manifest, saved)

    def _resolve_effect_plugins(self, editor: Any = None) -> None:
        """Called on discovery and settings changes. Never from a playback tick."""
        self._plugin_generation += 1
        generation = self._plugin_generation
        rows = tuple(r for r in self._active_plugins() if r.kind == "effect")
        self._plugin_labels = {r.id: r.display_name for r in rows}
        # Drop disabled or revoked effects immediately, even if another worker stalls.
        had = self._plugin_filters
        self._plugin_filters = {k: v for k, v in had.items() if k in self._plugin_labels}
        if had != self._plugin_filters:
            self._refresh_plugin_audio()
        if not rows:
            return
        host = self._app_host

        def receive(results: dict[str, str]) -> None:
            if self._plugins_closed or self._safe_mode or generation != self._plugin_generation:
                return
            self._plugin_filters = {k: v for k, v in results.items() if v}
            self._refresh_plugin_audio()
            if editor:
                editor._audition()
            failed = [r.display_name for r in rows if not self._plugin_filters.get(r.id)]
            if failed:
                self._announce("Effect unavailable. " + ", ".join(failed))

        def resolve() -> None:
            results = {}
            for row in rows:
                if generation != self._plugin_generation:
                    return
                results[row.id] = host.run_player_entry(row, {})
            self._wx.CallAfter(receive, results)

        self._run_quillin_in_background("Load Player effects", resolve)

    def _refresh_plugin_audio(self) -> None:
        if not any(row.key.startswith("ext.") for row in self._live_chain.rows):
            return
        if self._player.has_media() and not self._apply_chain(self._live_chain, self._pitch):
            self._player.apply_audio_filters([])
            self._announce("Player could not use those effects. Check the settings.")
