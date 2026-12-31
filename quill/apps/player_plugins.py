"""QUILL Player's VST3 plugins: installing them, using them, and their settings.

``winamp.md`` Part 5, Phase 1. Three menu rows on Sound > Plugins, each with
its key:

* **Use Plugins** (Ctrl+Alt+Shift+U): plugins on or off. Off by default; with
  it off Player never starts the helper, and nothing about playback changes.
* **Plugin Chain...** (Ctrl+Alt+G, beside Alt+G's Equalizer and Effects): the
  chain -- add, remove, move up and down, bypass, and each plugin's settings
  (:mod:`quill.ui.media.plugin_chain_dialog`,
  :mod:`quill.ui.media.plugin_params_dialog`).
* **Get Plugins...** (Ctrl+Alt+Shift+G): the directory of free plugins, with
  Download and Install where the licence allows it, Open Download Page where it
  does not, and Add a Plugin I Downloaded
  (:mod:`quill.ui.media.plugin_directory_dialog`).

While plugins are on, Player's panel plays through
:class:`quill.core.media.plugin_host.router.PluginRoute` in place of its
libmpv engine; turning them off puts the libmpv engine straight back. Speed,
gapless playback and crossfade all stay inside the helper, so the plugins stay
in the sound (:mod:`quill.apps.player_plugins_following`). The
safety rules -- consent before the first load, the SHA-256 of every plugin
checked on load, plugins only from Player's own folder or one the listener
chose -- live in :mod:`quill.core.media.plugin_host.library`; this mixin only
asks the questions. Safe Mode turns plugins off, because they are native code.

What is said (GATE-13): only what the screen reader cannot know -- plugins on
or off from the key, an install's outcome, a plugin that stopped working. All
of it goes through ``_announce``, so it is brailled as well (GATE-BRAILLE).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.apps import player_plugins_prefs  # noqa: F401 - adds Preferences > Plugins
from quill.apps.player_plugins_following import PlayerPluginFollowingMixin
from quill.apps.player_plugins_host import PlayerPluginHostMixin
from quill.core.media.plugin_host.errors import PluginBundleError, plain
from quill.core.media.plugin_host.library import (
    CONSENT_TEXT,
    ChainSlot,
    PluginSettings,
    TrustCheck,
    TrustVerdict,
    load_settings,
    save_settings,
    trust_question,
    trust_verdict,
    with_trusted,
)
from quill.core.media.plugin_host.router import ChainEntry, PluginRoute

__all__ = ["PlayerPluginsMixin", "plugins_available"]

_log = logging.getLogger(__name__)
_TITLE = "Plugins"

#: The menu rows, their keys and handlers (the one place the keys are written).
PLUGIN_ROWS: tuple[tuple[str, str], ...] = (
    ("Use &Plugins\tCtrl+Alt+Shift+U", "toggle"),
    ("Plugin &Chain...\tCtrl+Alt+G", "chain"),
    ("&Get Plugins...\tCtrl+Alt+Shift+G", "directory"),
)


def plugins_available() -> str:
    """ "" when this copy can run plugins, or the sentence that says why not.

    pedalboard and PyAV come with the shared runtime, or with the plugin support
    download (:mod:`quill.core.media.plugin_host.support`) in the portable zip.
    """
    from quill.core.media.plugin_host.support import missing

    if missing():
        return "Plugins need the plugin support download, which this copy does not have yet."
    return ""


class PlayerPluginsMixin(PlayerPluginFollowingMixin, PlayerPluginHostMixin):
    """Sound > Plugins: the chain, the directory, and the helper engine."""

    frame: Any
    _announce: Any
    _player: Any
    _safe_mode: bool

    _plugin_route: PluginRoute | None = None
    _plugin_settings_cache: PluginSettings | None = None
    _plugin_toggle_item: Any = None
    _plugin_saved_callbacks: dict[str, Any] | None = None
    _plugin_installing = False

    # -- the menu ----------------------------------------------------------------

    def _append_plugin_rows(self, sound_menu: Any) -> None:
        import wx

        menu = wx.Menu()
        for label, action in PLUGIN_ROWS:
            ref = wx.NewIdRef()
            if action == "toggle":
                self._plugin_toggle_item = menu.AppendCheckItem(ref, label)
                self._plugin_toggle_item.Check(self._plugin_settings().enabled)
            else:
                menu.Append(ref, label)
            handler: Callable[[], None] = {
                "toggle": self._on_toggle_plugins,
                "chain": self._on_plugin_chain,
                "directory": self._on_get_plugins,
            }[action]
            self.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=ref)
            self._keep_menu_ids(ref)  # type: ignore[attr-defined]
        sound_menu.AppendSubMenu(menu, "Plu&gins")

    def _sync_plugin_toggle(self) -> None:
        item = self._plugin_toggle_item
        if item is not None:
            try:
                item.Check(self._plugin_settings().enabled)
            except RuntimeError:  # the menu is gone (closing)
                pass

    # -- settings ------------------------------------------------------------------

    def _plugin_settings(self) -> PluginSettings:
        if self._plugin_settings_cache is None:
            try:
                self._plugin_settings_cache = load_settings()
            except Exception:  # noqa: BLE001 - unreadable settings: everything off
                self._plugin_settings_cache = PluginSettings()
        return self._plugin_settings_cache

    def _save_plugin_settings(self, settings: PluginSettings) -> None:
        self._plugin_settings_cache = settings
        try:
            save_settings(settings)
        except OSError:
            _log.warning("Plugin settings could not be saved.", exc_info=True)

    # -- why plugins cannot run here ----------------------------------------------

    def _plugins_refusal(self) -> str:
        """ "" when plugins can run now, or the sentence that says why not."""
        if getattr(self, "_safe_mode", False):
            return "Plugins are off in Safe Mode."
        if getattr(self._player, "_checked_plan", None) is not None:
            return "Finish or cancel checked chapter playback before enabling Plugins."
        missing = plugins_available()
        if missing:
            return missing
        if self._mpv_engine() is None:
            return "Plugins need the libmpv playback engine, which is not in use."
        return ""

    def _mpv_engine(self) -> Any:
        engine = getattr(self._player, "_engine", None)
        if isinstance(engine, PluginRoute):
            return engine.direct
        try:
            from quill.ui.audio.mpv_engine import MpvAudioEngine
        except Exception:  # noqa: BLE001 - no libmpv binding at all
            return None
        return engine if isinstance(engine, MpvAudioEngine) else None

    # -- on and off ----------------------------------------------------------------

    def _on_toggle_plugins(self) -> None:
        """Ctrl+Alt+Shift+U: plugins on or off."""
        if self._plugin_settings().enabled:
            self._plugins_off()
            self._announce("Plugins off.")
            return
        if self._plugins_on():
            settings = self._plugin_settings()
            if settings.chain:
                self._announce("Plugins on.")
            else:
                self._announce("Plugins on. The chain is empty; Plugin Chain adds one.")
        self._sync_plugin_toggle()

    def _ask_consent(self) -> bool:
        """The native-code warning, once, before any plugin is loaded."""
        settings = self._plugin_settings()
        if settings.consented:
            return True
        import wx

        with wx.MessageDialog(
            self._plugin_dialog_parent(),
            CONSENT_TEXT,
            "Use Plugins",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Use Plugins")  # type: ignore[attr-defined]
        if answer != wx.ID_YES:
            return False
        self._save_plugin_settings(replace(settings, consented=True))
        return True

    def _plugins_on(self) -> bool:
        """Turn plugins on (asking first, once); True when they are now on."""
        if not getattr(self, "_safe_mode", False) and plugins_available():
            self._offer_plugin_support()  # turns plugins on when it arrives
            return False
        refusal = self._plugins_refusal()
        if refusal:
            self._announce(refusal)
            return False
        if not self._ask_consent():
            return False
        self._save_plugin_settings(replace(self._plugin_settings(), enabled=True))
        self._sync_plugin_toggle()
        self._start_plugin_chain(ask=True)
        return True

    def _plugins_off(self) -> None:
        self._save_plugin_settings(replace(self._plugin_settings(), enabled=False))
        self._uninstall_plugin_route()
        self._sync_plugin_toggle()

    def _restore_plugins_at_start(self) -> None:
        """At start: plugins come back on only if they were on, and only those
        already agreed to (a changed one waits for the chain dialog to ask)."""
        settings = self._plugin_settings()
        if not (settings.enabled and settings.consented) or self._plugins_refusal():
            return
        self._start_plugin_chain(ask=False)

    # -- the chain into the helper ---------------------------------------------------

    def _checked_chain(self, *, ask: bool) -> list[ChainEntry] | None:
        """The chain as the helper should load it, each plugin's hash checked.

        A plugin never agreed to, or changed since, is asked about when *ask*
        (else left out and said once). None when the listener said no.
        """
        settings = self._plugin_settings()
        checks: list[tuple[ChainSlot, TrustCheck]] = []
        for slot in settings.chain:
            try:
                checks.append((slot, trust_verdict(Path(slot.path), settings)))
            except (PluginBundleError, OSError) as error:
                self._announce(f"{slot.name} was left out: {plain(error)}")
        pending = [c for _slot, c in checks if c.verdict is not TrustVerdict.TRUSTED]
        if pending:
            if ask and self._ask_trust(pending):
                settings = with_trusted(settings, pending)
                self._save_plugin_settings(settings)
            else:
                if not ask:
                    names = ", ".join(c.binary.stem for c in pending)
                    self._announce(
                        f"{names} changed or is new, so it was left out. "
                        "Open Plugin Chain to load it."
                    )
                checks = [(s, c) for s, c in checks if c.verdict is TrustVerdict.TRUSTED]
        return [
            ChainEntry(
                path=slot.path,
                name=slot.name,
                params=dict(slot.params),
                sha256=check.sha256,
                bypass=slot.bypass,
                state=slot.state,
            )
            for slot, check in checks
        ]

    def _ask_trust(self, pending: list[TrustCheck]) -> bool:
        import wx

        with wx.MessageDialog(
            self._plugin_dialog_parent(),
            trust_question(pending),
            "Load Plugins",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Load Plugins")  # type: ignore[attr-defined]
        return bool(answer == wx.ID_YES)

    def _start_plugin_chain(self, *, ask: bool) -> None:
        chain = self._checked_chain(ask=ask) or []
        if not chain:
            return
        route = self._install_plugin_route()
        if route is None:
            return
        route.start(chain, device_name=self._plugin_device_name())

    def _plugin_device_name(self) -> str:
        """The sound card Player plays through, by the name WASAPI knows it ("" = default)."""
        mpv = self._mpv_engine()
        reader = getattr(mpv, "audio_device", None)
        return self._helper_device_for(str(reader() if callable(reader) else ""))

    @staticmethod
    def _helper_device_for(mpv_name: str) -> str:
        """libmpv's ``wasapi/{guid}`` -> the card's name, which the helper opens ("" = default)."""
        name = mpv_name.strip()
        if not name or name == "auto":
            return ""
        try:
            from quill.ui.audio.output_routing import cached_output_devices, list_output_devices

            devices = cached_output_devices() or list_output_devices()
        except Exception:  # noqa: BLE001 - the default device, then
            return ""
        return next((description for key, description in devices if key == name), "")

    def _install_plugin_route(self) -> PluginRoute | None:
        """Put the route in the panel's place of its libmpv engine (once)."""
        if self._plugin_route is not None:
            return self._plugin_route
        if getattr(self._player, "_checked_plan", None) is not None:
            self._announce("Finish or cancel checked chapter playback before starting Plugins.")
            return None
        mpv = self._mpv_engine()
        if mpv is None:
            return None
        import wx

        panel = self._player
        route = PluginRoute(
            direct=mpv,
            make_session=self._make_plugin_session,
            announce=self._announce,
            call_soon=wx.CallAfter,
            run_soon=self._run_plugin_work,
            on_loaded=panel._on_engine_loaded,
            on_finished=panel._on_engine_finished,
            on_error=panel._on_engine_error,
            on_lost=self._on_plugins_lost,
            device_for=self._helper_device_for,
            next_track=self._plugin_next_track,
            on_advanced=self._plugin_track_advanced,
        )
        self._plugin_saved_callbacks = {
            name: getattr(mpv, name) for name in ("_on_loaded", "_on_finished", "_on_error")
        }
        mpv._on_loaded = route.direct_loaded
        mpv._on_finished = route.direct_finished
        mpv._on_error = route.direct_error
        panel._engine = route
        self._plugin_route = route
        return route

    def _uninstall_plugin_route(self) -> None:
        route, self._plugin_route = self._plugin_route, None
        if route is None:
            return
        route.stop_plugins()  # libmpv is back on the item where the listener was
        mpv = route.direct
        for name, callback in (self._plugin_saved_callbacks or {}).items():
            setattr(mpv, name, callback)
        self._plugin_saved_callbacks = None
        if getattr(self._player, "_engine", None) is route:
            self._player._engine = mpv

    def _make_plugin_session(
        self, on_lost: Callable[[str], None], on_event: Callable[..., None], device: str
    ) -> Any:
        from quill.core.media.plugin_host.session import PluginHostSession, helper_argv

        try:
            from quill.core.media.plugin_host.launch import helper_python
        except ImportError:  # until the shipping change lands: this interpreter
            import sys

            def helper_python() -> str:
                return sys.executable

        extra = ["--device-name", device] if device else []
        return PluginHostSession(
            argv=helper_argv(python=helper_python(), extra=extra),
            on_lost=on_lost,
            on_event=on_event,
        )

    def _run_plugin_work(self, work: Callable[[], None]) -> None:
        threading.Thread(target=work, name="player-plugins", daemon=True).start()

    def _on_plugins_lost(self, _reason: str, paths: list[str]) -> None:
        """The helper died: those plugins need attention (they stay in the chain)."""
        settings = self._plugin_settings()
        attention = tuple(dict.fromkeys([*settings.needs_attention, *paths]))
        self._save_plugin_settings(replace(settings, needs_attention=attention))

    def _apply_plugin_chain(self) -> None:
        """The chain changed in the dialog: save it, and swap it in if it is running."""
        route = self._plugin_route
        settings = self._plugin_settings()
        if route is None or not settings.enabled:
            if settings.enabled:
                self._start_plugin_chain(ask=True)
            return
        if route.helper is None and not route.starting:
            self._start_plugin_chain(ask=True)
            return
        chain = self._checked_chain(ask=True)
        if chain is None:
            return
        route.needs_attention.clear()  # the listener has looked at the chain again

        def done(reason: str) -> None:
            if reason:
                self._announce(f"{reason.rstrip('.')}.")

        route.update_chain(chain, on_done=done)

    # -- the dialogs ---------------------------------------------------------------

    def _on_plugin_chain(self) -> None:
        """Ctrl+Alt+G: the plugin chain."""
        from quill.ui.media.plugin_chain_dialog import PluginChainDialog

        dialog = PluginChainDialog(self._plugin_dialog_parent(), self)
        try:
            self._show_modal_dialog(dialog, "Plugin Chain")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()

    def _on_get_plugins(self, host: Any = None) -> None:
        """Ctrl+Alt+Shift+G: the directory of free plugins (*host*: Preferences' copy)."""
        from quill.core.media.plugin_host.directory import load_bundled_directory
        from quill.core.media.plugin_host.errors import PluginDirectoryError
        from quill.ui.media.plugin_directory_dialog import PluginDirectoryDialog

        try:
            directory = load_bundled_directory()
        except PluginDirectoryError as error:
            self._announce(f"The plugin directory could not be read. {plain(error)}")
            return
        # From Preferences > Plugins the window belongs to Preferences, not the frame.
        dialog = PluginDirectoryDialog(self._plugin_dialog_parent(), host or self, directory)
        try:
            self._show_modal_dialog(dialog, "Get Plugins")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
