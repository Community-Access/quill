"""Preferences > Plugins: everything the Plugin Chain window does, kept on OK.

The page is built by the same :class:`~quill.ui.media.plugin_chain_dialog.ChainControls`
the Plugin Chain window (Ctrl+Alt+G) uses -- Use plugins, the chain with Add,
Remove, Move Up, Move Down, Bypass and Settings, Get Plugins, Add a Plugin I
Downloaded, Add a Plugin Folder, and where plugins are heard -- so there is one
implementation of those controls, not two.

What differs is when a change is kept. Preferences keeps nothing until OK, so
the page works on :class:`StagedPlugins`, a copy of the Player's plugin
settings changed through the same pure chain edits
(:mod:`quill.core.media.plugin_host.library`) the window uses; OK hands the copy
to the Player, Cancel drops it. Two things cannot wait for OK and say so in
their help: installing a plugin (a download or a copy is done when it is done;
what it adds to the chain is still staged) and a plugin's own Settings, which
edit the plugin that is playing and have their own OK and Cancel.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.apps.player_preference_pages import PlayerCategory, add_category
from quill.core.media.plugin_host.library import (
    PluginSettings,
    chain_add,
    chain_bypass,
    chain_move,
    chain_remove,
    chain_rows,
    with_folder,
)

__all__ = ["CATEGORY", "StagedPlugins", "build_page"]

HELP = (
    "Plugins: VST3 effects your sound plays through, after Player's own effects. "
    "Turn them on, put them in order, open a plugin's settings, and get more. "
    "Changes here are kept when you press OK; Sound > Plugins does the same at once."
)


class StagedPlugins:
    """The Player's plugin settings, copied, for a page that keeps them on OK."""

    def __init__(self, player: Any) -> None:
        self._player = player
        self._saved = player._plugin_settings()
        self.settings: PluginSettings = self._saved
        self.enabled = self._saved.enabled

    # -- what ChainControls asks -------------------------------------------------

    @property
    def _announce(self) -> Any:
        return self._player._announce

    @property
    def _show_modal_dialog(self) -> Any:
        return self._player._show_modal_dialog

    def _plugin_settings(self) -> PluginSettings:
        return self.settings

    def plugin_chain_rows(self) -> list[str]:
        return chain_rows(self.settings)

    def plugins_enabled(self) -> bool:
        return self.enabled

    def set_plugins_enabled(self, on: bool) -> bool:
        self.enabled = on  # the consent question, if any, is asked on OK
        return True

    def installed_plugins(self) -> list[Path]:
        from quill.core.media.plugin_host.library import find_plugins

        return find_plugins(self.settings.folders)

    def add_to_chain(self, picked: Path, *, at: int | None = None) -> int:
        self.settings, index = chain_add(self.settings, picked, at=at)
        return index

    def remove_from_chain(self, index: int) -> None:
        self.settings = chain_remove(self.settings, index)

    def move_in_chain(self, index: int, delta: int) -> int:
        self.settings, moved = chain_move(self.settings, index, delta)
        return moved

    def toggle_bypass(self, index: int) -> bool:
        self.settings = chain_bypass(self.settings, index)
        return 0 <= index < len(self.settings.chain) and self.settings.chain[index].bypass

    def add_plugin_folder(self, folder: Path) -> None:
        self.settings = with_folder(self.settings, folder)

    def plugin_device_words(self) -> str:
        return str(self._player.plugin_device_words())

    def edit_plugin(self, index: int) -> None:
        """A plugin's own settings edit the playing plugin, so the chain must match it."""
        if self.settings.chain != self._player._plugin_settings().chain:
            self._announce(
                "Press OK to keep your chain changes first; then open this plugin's settings."
            )
            return
        self._player.edit_plugin(index)
        # Its own OK kept new values; carry them, so this page's OK does not undo them.
        kept = self._player._plugin_settings()
        self._saved = kept
        self.settings = replace(self.settings, chain=kept.chain)

    def _on_get_plugins(self) -> None:
        self._player._on_get_plugins(host=self)

    def install_from_directory(self, entry: Any, on_done: Any) -> None:
        self._player.install_from_directory(entry, on_done)

    def install_downloaded_plugin(self, picked: Path) -> list[Path]:
        return list(self._player.install_downloaded_plugin(picked))

    def offer_to_chain(self, installed: list[Path], *, parent: Any = None) -> None:
        self._player.offer_to_chain(
            installed,
            parent=parent,
            add=self.add_to_chain,
            turn_on=lambda: self.set_plugins_enabled(True),
        )

    # -- OK ------------------------------------------------------------------------

    def keep(self) -> None:
        """OK: the copy becomes the Player's, and the helper hears the new chain."""
        player = self._player
        current = player._plugin_settings()
        if self.settings != self._saved:
            # Keep anything the Player changed meanwhile that this page never touched.
            merged = replace(self.settings, enabled=current.enabled, consented=current.consented)
            player._save_plugin_settings(merged)
            player._apply_plugin_chain()
        if self.enabled != player._plugin_settings().enabled:
            player.set_plugins_enabled(self.enabled)


def build_page(player: Any, page: Any, sizer: Any) -> Any:
    """Preferences > Plugins: the chain's controls over a staged copy; OK keeps it."""
    from quill.ui.media.plugin_chain_dialog import ChainControls

    staged = StagedPlugins(player)
    page.plugin_controls = ChainControls(page, sizer, staged)
    page.plugin_staged = staged
    return staged.keep


CATEGORY = PlayerCategory("Plugins", HELP, build_page, before="")
add_category(CATEGORY)
