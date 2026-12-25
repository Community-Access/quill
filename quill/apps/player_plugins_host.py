"""What QUILL Player's plugin windows ask of it: the chain, settings, installing.

The other half of :mod:`quill.apps.player_plugins` (split for GATE-11). The
Plugin Chain, plugin settings and Get Plugins windows hold no state of their
own; they call these methods, which keep ``player-plugins.json`` and tell the
running helper. Everything said goes through ``_announce`` (GATE-BRAILLE).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.media.plugin_host.errors import PluginBundleError, PluginHostError, plain
from quill.core.media.plugin_host.library import (
    PluginSettings,
    chain_add,
    chain_bypass,
    chain_move,
    chain_remove,
    chain_rows,
    plugin_root,
    with_folder,
)
from quill.core.media.plugin_host.router import PluginRoute

__all__ = ["PlayerPluginHostMixin"]


class PlayerPluginHostMixin:
    """The chain dialog's and the directory dialog's view of the Player."""

    frame: Any
    _announce: Any
    _plugin_route: PluginRoute | None = None
    _plugin_installing = False

    # Supplied by PlayerPluginsMixin.
    _plugin_settings: Callable[[], PluginSettings]
    _save_plugin_settings: Callable[[PluginSettings], None]
    _apply_plugin_chain: Callable[[], None]
    _plugins_on: Callable[[], bool]
    _plugins_off: Callable[[], None]
    _run_plugin_work: Callable[[Callable[[], None]], None]

    # -- whose window a question belongs to ---------------------------------------

    def _plugin_dialog_parent(self, explicit: Any = None) -> Any:
        """The window a plugin question or window should belong to: the one in front.

        The plugin windows are modal, and a box raised while one is open --
        "Add Surge XT Effects to the plugin chain?" after a download, the consent
        question, the trust question -- used to be owned by the disabled main
        window behind it. On wxMSW that box can open behind the dialog, take
        keystrokes meant for it, and hand focus back to the wrong window (Jeff,
        2026-12-24: the answer never took effect). *explicit* wins; then the
        innermost dialog shown through ``_show_modal_dialog``; then the active
        dialog (Preferences shows itself without that funnel); then the frame.
        """
        import wx

        if explicit is not None:
            return explicit
        from quill.ui import modal_stack

        top = modal_stack.stack_of(self).top()
        if top is not None and top.IsShown():
            return top
        try:
            active = wx.GetActiveWindow()
        except Exception:  # noqa: BLE001 - the frame, then
            active = None
        if isinstance(active, wx.Dialog) and active.IsShown():
            return active
        return self.frame

    # -- what the chain dialog asks of the Player ----------------------------------

    def plugin_chain_rows(self) -> list[str]:
        return chain_rows(self._plugin_settings())

    def plugins_enabled(self) -> bool:
        return self._plugin_settings().enabled

    def set_plugins_enabled(self, on: bool) -> bool:
        """The chain dialog's Use plugins box; True when the state is now *on*."""
        if on == self._plugin_settings().enabled:
            return True
        if on:
            return self._plugins_on()
        self._plugins_off()
        return True

    def installed_plugins(self) -> list[Path]:
        from quill.core.media.plugin_host.library import find_plugins

        return find_plugins(self._plugin_settings().folders)

    def add_to_chain(self, picked: Path, *, at: int | None = None) -> int:
        """Add *picked* to the chain (recording its hash: the listener chose it)."""
        settings, index = chain_add(self._plugin_settings(), picked, at=at)
        self._save_plugin_settings(settings)
        self._apply_plugin_chain()
        return index

    def remove_from_chain(self, index: int) -> None:
        before = self._plugin_settings()
        after = chain_remove(before, index)
        if after is not before:
            self._save_plugin_settings(after)
            self._apply_plugin_chain()

    def move_in_chain(self, index: int, delta: int) -> int:
        settings, moved = chain_move(self._plugin_settings(), index, delta)
        if moved != index:
            self._save_plugin_settings(settings)
            self._apply_plugin_chain()
        return moved

    def toggle_bypass(self, index: int) -> bool:
        """Bypass or restore one plugin; returns True when it is now bypassed."""
        before = self._plugin_settings()
        settings = chain_bypass(before, index)
        if settings is before:
            return False
        self._save_plugin_settings(settings)
        slot = settings.chain[index]
        session = self._plugin_session()
        running = self._running_slot(index)
        if session is not None and running is not None and slot.path not in self._route_attention():
            try:
                session.send("bypass", slot=running, on=slot.bypass)
            except PluginHostError:
                pass
        else:
            self._apply_plugin_chain()
        return slot.bypass

    def _route_attention(self) -> set[str]:
        route = self._plugin_route
        return route.needs_attention if route is not None else set()

    def _plugin_session(self) -> Any:
        route = self._plugin_route
        return route.session if route is not None else None

    def _running_slot(self, index: int) -> int | None:
        """Where chain row *index* sits in the helper's chain (rows left out are skipped)."""
        route = self._plugin_route
        settings = self._plugin_settings()
        if route is None or route.helper is None or not 0 <= index < len(settings.chain):
            return None
        wanted = settings.chain[index]
        position = 0
        for row, slot in enumerate(settings.chain):
            loaded = any(c.path == slot.path for c in route.chain)
            if row == index:
                return position if loaded else None
            if loaded and slot is not wanted:
                position += 1
        return None

    def edit_plugin(self, index: int) -> None:
        """The chain dialog's Settings button: the plugin's parameters, in words."""
        settings = self._plugin_settings()
        if not 0 <= index < len(settings.chain):
            return
        slot = settings.chain[index]
        running = self._running_slot(index)
        session = self._plugin_session()
        if running is None or session is None:
            self._announce(
                f"Turn plugins on, with something playing or opened, to change "
                f"{slot.name}'s settings."
            )
            return
        from quill.core.media.plugin_host.params import ParameterEditorModel
        from quill.core.media.plugin_host.remote import HelperParameterSource
        from quill.ui.media.plugin_params_dialog import PluginParamsDialog

        source = HelperParameterSource(session, running)
        try:
            model = ParameterEditorModel(slot.name, source)
        except PluginHostError as error:
            self._announce(f"{slot.name}'s settings could not be read: {plain(error)}")
            return
        dialog = PluginParamsDialog(
            self._plugin_dialog_parent(),
            model,
            source,
            announce=self._announce,
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )
        try:
            import wx

            answer = self._show_modal_dialog(dialog, f"{slot.name} Settings")  # type: ignore[attr-defined]
            if answer == wx.ID_OK:
                self._keep_plugin_values(index, model.snapshot(), dialog.state_b64())
            else:
                model.revert()
        finally:
            dialog.Destroy()

    def _keep_plugin_values(self, index: int, values: dict[str, float], state: str) -> None:
        settings = self._plugin_settings()
        chain = list(settings.chain)
        if 0 <= index < len(chain):
            chain[index] = replace(chain[index], params=values, state=state or chain[index].state)
            self._save_plugin_settings(replace(settings, chain=tuple(chain)))

    def add_plugin_folder(self, folder: Path) -> None:
        self._save_plugin_settings(with_folder(self._plugin_settings(), folder))

    def plugin_device_words(self) -> str:
        """Where plugins are heard, for the chain window and Preferences > Plugins."""
        if not self._plugin_settings().enabled:
            return "Plugins are off."
        route = self._plugin_route
        device = route.device_name if route is not None and route.helper is not None else ""
        if device:
            return f"Plugins are playing on {device}."
        return "Plugins are on; they start with the next thing you play."

    # -- the plugin support download (a copy without pedalboard and PyAV) ----------

    def _offer_plugin_support(self) -> None:
        """Ask to fetch pedalboard and PyAV, then turn plugins on; or say why not."""
        from quill.core.media.plugin_host.support import install_support, support_for_this_python

        package = support_for_this_python()
        if package is None or not package.published:
            self._announce(
                "Plugins need the plugin support download, which is not available for this "
                "copy of QUILL Player yet."
            )
            return
        if self._plugin_installing:
            self._announce("The plugin support download is already under way.")
            return
        import wx

        question = (
            f"Plugins need the plugin support download: pedalboard and PyAV, "
            f"{package.size_words} from {package.host}, QUILL's own release. Download and "
            "install it now? Player checks it against its checksum and keeps it in your own "
            "folder; nothing about you is sent."
        )
        with wx.MessageDialog(
            self._plugin_dialog_parent(),
            question,
            "Plugin Support",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
        ) as dialog:
            if self._show_modal_dialog(dialog, "Plugin Support") != wx.ID_YES:  # type: ignore[attr-defined]
                return
        self._plugin_installing = True
        self._announce("Downloading plugin support...")

        def work() -> None:
            try:
                install_support(package)
            except Exception as error:  # noqa: BLE001 - said, never raised
                wx.CallAfter(self._install_failed, "Plugin support", plain(error))
                return
            wx.CallAfter(self._support_arrived)

        self._run_plugin_work(work)

    def _support_arrived(self) -> None:
        self._plugin_installing = False
        self._announce("Plugin support installed.")
        if self._plugins_on():
            self._sync_plugin_toggle()  # type: ignore[attr-defined]

    # -- installing (the directory dialog) ---------------------------------------------

    def install_from_directory(self, entry: Any, on_done: Callable[[list[Path]], None]) -> None:
        """Download *entry* in the background (the dialog already asked), then *on_done*."""
        if self._plugin_installing:
            self._announce("A plugin is already being installed.")
            return
        if getattr(self, "_safe_mode", False):
            self._announce("Downloading plugins is off in Safe Mode.")
            return
        from quill.core.media.plugin_host.directory import install_entry

        self._plugin_installing = True
        self._announce(f"Downloading {entry.name}...")
        import wx

        def work() -> None:
            try:
                installed = install_entry(entry, plugin_root())
            except Exception as error:  # noqa: BLE001 - said, never raised
                failure = plain(error)
                wx.CallAfter(self._install_failed, entry.name, failure)
                return
            wx.CallAfter(self._install_done, entry.name, installed, on_done)

        self._run_plugin_work(work)

    def _install_failed(self, name: str, reason: str) -> None:
        self._plugin_installing = False
        self._announce(f"{name} was not installed. {reason}")

    def _install_done(
        self, name: str, installed: list[Path], on_done: Callable[[list[Path]], None]
    ) -> None:
        self._plugin_installing = False
        count = len(installed)
        self._announce(f"{name} installed: {count} plugin{'s' if count != 1 else ''}.")
        on_done(installed)

    def install_downloaded_plugin(self, picked: Path) -> list[Path]:
        from quill.core.media.plugin_host.directory import install_downloaded

        return install_downloaded(picked, plugin_root())

    def offer_to_chain(
        self,
        installed: list[Path],
        *,
        parent: Any = None,
        add: Callable[[Path], int] | None = None,
        turn_on: Callable[[], object] | None = None,
    ) -> None:
        """After an install: ask to add what arrived to the chain, then turn plugins on.

        *add* and *turn_on* default to the live chain; Preferences > Plugins
        passes its own, kept only on OK. *parent* is the window that asked (Get
        Plugins, Plugin Chain, Preferences); the question belongs to it, not to
        the main window behind it.
        """
        if not installed:
            return
        import wx

        names = ", ".join(p.stem for p in installed)
        with wx.MessageDialog(
            self._plugin_dialog_parent(parent),
            f"Add {names} to the plugin chain? Each is native code from its author, and "
            "runs with your permissions.",
            "Add to Plugin Chain",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Add to Plugin Chain")  # type: ignore[attr-defined]
        if answer != wx.ID_YES:
            return
        add = add or self.add_to_chain
        added = 0
        for path in installed:
            try:
                add(path)
                added += 1
            except (PluginBundleError, OSError) as error:
                self._announce(f"{path.stem} could not be added: {plain(error)}")
        if added and turn_on is not None:
            turn_on()
        elif added and not self._plugin_settings().enabled:
            self._plugins_on()
        elif added:
            self._announce(f"Added to the chain: {added}.")
