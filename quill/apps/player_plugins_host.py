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
    ChainSlot,
    PluginSettings,
    plugin_root,
    trust_verdict,
    with_trusted,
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

    # -- what the chain dialog asks of the Player ----------------------------------

    def plugin_chain_rows(self) -> list[str]:
        settings = self._plugin_settings()
        rows = []
        for slot in settings.chain:
            words = slot.words
            if slot.path in settings.needs_attention:
                words += ", stopped working last time"
            rows.append(words)
        return rows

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
        settings = self._plugin_settings()
        check = trust_verdict(picked, settings)  # raises with a plain reason
        slot = ChainSlot(path=str(picked), name=picked.stem)
        chain = list(settings.chain)
        index = len(chain) if at is None else max(0, min(at, len(chain)))
        chain.insert(index, slot)
        self._save_plugin_settings(replace(with_trusted(settings, [check]), chain=tuple(chain)))
        self._apply_plugin_chain()
        return index

    def remove_from_chain(self, index: int) -> None:
        settings = self._plugin_settings()
        chain = list(settings.chain)
        if 0 <= index < len(chain):
            chain.pop(index)
            self._save_plugin_settings(replace(settings, chain=tuple(chain)))
            self._apply_plugin_chain()

    def move_in_chain(self, index: int, delta: int) -> int:
        settings = self._plugin_settings()
        chain = list(settings.chain)
        target = index + delta
        if not (0 <= index < len(chain) and 0 <= target < len(chain)):
            return index
        chain[index], chain[target] = chain[target], chain[index]
        self._save_plugin_settings(replace(settings, chain=tuple(chain)))
        self._apply_plugin_chain()
        return target

    def toggle_bypass(self, index: int) -> bool:
        """Bypass or restore one plugin; returns True when it is now bypassed."""
        settings = self._plugin_settings()
        chain = list(settings.chain)
        if not 0 <= index < len(chain):
            return False
        slot = replace(chain[index], bypass=not chain[index].bypass)
        chain[index] = slot
        attention = tuple(p for p in settings.needs_attention if p != slot.path)
        self._save_plugin_settings(replace(settings, chain=tuple(chain), needs_attention=attention))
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
            self.frame,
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
        settings = self._plugin_settings()
        if str(folder) not in settings.folders:
            self._save_plugin_settings(replace(settings, folders=(*settings.folders, str(folder))))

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

    def offer_to_chain(self, installed: list[Path]) -> None:
        """After an install: ask to add what arrived to the chain, then turn plugins on."""
        if not installed:
            return
        import wx

        names = ", ".join(p.stem for p in installed)
        with wx.MessageDialog(
            self.frame,
            f"Add {names} to the plugin chain? Each is native code from its author, and "
            "runs with your permissions.",
            "Add to Plugin Chain",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Add to Plugin Chain")  # type: ignore[attr-defined]
        if answer != wx.ID_YES:
            return
        added = 0
        for path in installed:
            try:
                self.add_to_chain(path)
                added += 1
            except (PluginBundleError, OSError) as error:
                self._announce(f"{path.stem} could not be added: {plain(error)}")
        if added and not self._plugin_settings().enabled:
            self._plugins_on()
        elif added:
            self._announce(f"Added to the chain: {added}.")
