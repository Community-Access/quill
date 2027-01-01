"""QSP sound notification manager for QUILL's UI layer.

Owns the :class:`~quill.platform.sound_player.SoundPlayer` singleton and
exposes :func:`post_sound` as a simple, thread-safe call site that any module
can use without importing wx or caring about the audio backend.

Lifecycle (called by MainFrame)
--------------------------------
1. ``init(settings)``            — load pack and configure player at startup.
2. ``on_settings_changed(settings)`` — reload if pack path or enabled flag changed.
3. ``load_indent_tone_pack(scale)``  — overlay indent tone WAVs over the primary pack.
4. ``shutdown()``                — drain and close the player at app exit.

Partial pack / overlay design
------------------------------
The sound system supports TWO layers:

* **Primary earcon pack** — the user's chosen QSP (default: bundled Ink pack).
  Provides earcons for editing, navigation, AI, etc.
* **Indent tone overlay** — one of four built-in partial packs
  (indent_pentatonic / indent_whole_tone / indent_diatonic / indent_chromatic).
  Provides ``indent_level_N_up`` and ``indent_level_N_down`` events.
  Loaded on top of the earcon pack; absent by default.

Because packs can be partial (they may define only a subset of known events),
the Sound Events dialog reads :func:`get_loaded_events` to show only toggles
for events that actually have a sound file in the loaded pack(s).

Usage from any module
----------------------
::

    from quill.core.sound_events import SoundEvent
    from quill.ui.sound_manager import post_sound

    post_sound(SoundEvent.ABBREVIATION_EXPANDED)
    post_sound("indent_level_3_up")  # fires only when indent tone pack loaded

``post_sound`` is a no-op when the manager is not yet initialised (e.g. in
headless tests or before ``init()`` is called).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading

    from quill.core.settings import Settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level singleton — set by init(), cleared by shutdown()
# ---------------------------------------------------------------------------

_manager: _SoundManager | None = None
#: The card this process's earcons go to and who hears about it, as last given
#: to :func:`set_output_device` -- re-applied when :func:`init` rebuilds.
_route: tuple[str, object] = ("", None)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def init(settings: Settings, *, load_in_background: bool = False) -> None:
    """Create (or replace) the manager and load the configured pack.

    With *load_in_background* the pack is read on a worker, so an app's window
    answers keys while its hundred-odd clips come off the disk. A cue posted
    before they arrive is silent.
    """
    global _manager
    if _manager is not None:
        _manager.shutdown()
    _manager = _SoundManager(settings, load_in_background=load_in_background)
    # A re-init keeps the card the app chose: settings know nothing about it,
    # so nobody else would put it back.
    if _route[0]:
        _manager.player.set_output_device(*_route)


def shutdown() -> None:
    """Drain and destroy the manager."""
    global _manager
    if _manager is not None:
        _manager.shutdown()
        _manager = None


def on_settings_changed(settings: Settings) -> None:
    """Reload the pack / reconfigure if relevant settings changed."""
    if _manager is not None:
        _manager.apply_settings(settings)


def post_sound(event_id: str) -> None:
    """Post an earcon for *event_id*.  Returns immediately; never raises.

    Safe to call from any thread and before :func:`init` is called.
    """
    if os.environ.get("QUILL_DICTATION_TRACE", "").strip() == "1":
        logger.info("dictation trace: sound %s", event_id)  # which earcon, and when
    if _manager is not None:
        _manager.play(event_id)


def post_sound_and_wait(event_id: str, timeout: float | None = None) -> None:
    """Play *event_id* and wait for it. Only for the app's goodbye.

    Every other cue returns at once because it comments on something in
    progress. This one is followed by the process ending, so returning
    immediately means the sound is cut off -- reported by ear, closing
    QUILL Lite.
    """
    if _manager is None or not _manager.enabled:
        return
    try:
        from quill.platform.sound_player import MAX_BLOCKING_SECONDS

        _manager.player.play_and_wait(
            str(event_id), MAX_BLOCKING_SECONDS if timeout is None else timeout
        )
    except Exception:  # noqa: BLE001 - a goodbye must never delay or break an exit
        return


def preview_file(path: object) -> bool:
    """Play a WAV file straight from disk. True when it actually played.

    For the Sound Scheme window, which previews files that are not in any pack
    yet -- the one the user has just browsed to, and the ones in a scheme they
    are considering. Never raises: a preview that fails must not take the window
    down with it, and the caller says so in words instead.
    """
    from pathlib import Path as _Path

    if _manager is None:
        return False
    try:
        data = _Path(str(path)).read_bytes()
    except OSError:
        return False
    try:
        _manager.player.preview_wav(data)
    except Exception:  # noqa: BLE001 - a preview is never worth an exception
        return False
    return True


def set_output_device(device: str, on_route: object = None) -> bool:
    """Route this process's earcons to sound card *device* ("" = system default).

    For a companion app whose sounds belong with its audio -- Quill Radio sends
    them to the radio's card. QUILL itself never calls this: its earcons are
    the editor's, and the editor has no card of its own. Returns whether the
    card is reachable now; False before :func:`init`.
    """
    global _route
    _route = (str(device or "").strip(), on_route)
    if _manager is None:
        return False
    try:
        return bool(_manager.player.set_output_device(*_route))
    except Exception:  # noqa: BLE001 - routing must never cost the app its sounds
        return False


def toggle_mute() -> bool:
    """Flip the mute state.  Returns the new state (True == muted)."""
    if _manager is not None:
        return _manager.player.toggle_mute()
    return False


def set_muted(muted: bool) -> bool:
    """Set the mute state and return the previous one (to restore it later).

    Studio's demonstration recorder mutes its own cues while it records the
    whole system mix, so they cannot reach the file (Studio PRD REC-007).
    """
    if _manager is None:
        return False
    previous = bool(_manager.player.muted)
    _manager.player.set_muted(muted)
    return previous


def is_active() -> bool:
    """Return True when the manager is initialised and sound is enabled."""
    return _manager is not None and _manager.enabled


def get_loaded_events() -> frozenset[str]:
    """Return the set of event IDs currently loaded across all active packs.

    Used by :class:`~quill.ui.sound_scheme_dialog.SoundSchemeDialog` to show
    only toggles for sounds that actually exist in the loaded pack(s). Returns
    an empty frozenset when no manager is initialised.
    """
    if _manager is not None:
        return _manager.get_loaded_events()
    return frozenset()


_feedback_mode = "sound"


def action_feedback_mode() -> str:
    """The person's ``action_feedback`` choice, as the manager last applied it.

    For surfaces that report results but hold no Settings of their own (the
    GitHub Workbench): "sound" until the manager has started, which is the
    setting's default.
    """
    return _feedback_mode


def has_sound_for(event_id: str) -> bool:
    """True when *event_id* would actually make a noise if posted right now.

    The question ``action_feedback`` has to ask before it decides a tone is
    enough: does this moment have a clip of its own in the loaded pack? A mode
    that chose "sound" for an event nothing can play would leave the user with no
    feedback at all, so the answer routes it back to words.

    Deliberately *not* consulted: the global mute and
    ``settings.sound_events_disabled``. Those are the user saying "not this
    noise", and turning them into speech would answer a request for quiet with a
    voice. A pack with no clip is an absence; a silenced event is a decision.
    """
    if not event_id:
        return False
    return str(event_id) in get_loaded_events()


def is_event_switched_off(event_id: str) -> bool:
    """True when *event_id* is switched off in Sound Scheme
    (``settings.sound_events_disabled``): loaded, and never played. For a
    preview that has to say why it made no sound."""
    if _manager is None:
        return False
    return str(event_id) in getattr(_manager.player, "_disabled", frozenset())


def load_indent_tone_pack(scale: str) -> None:
    """Overlay the bundled indent tone pack for *scale* over the primary pack.

    *scale* must be one of ``"pentatonic"``, ``"whole_tone"``, ``"diatonic"``,
    ``"chromatic"``. Silently does nothing if the manager is not yet initialised
    or the requested pack is not found.
    """
    if _manager is not None:
        _manager.load_indent_tone_pack(scale)


def register_quillin_sounds(
    quillin_id: str,
    directory: Path,
    sound_pack: str,
    sound_events: tuple[tuple[str, str], ...],
) -> None:
    """Merge a Quillin's QSP contribution into the active pack.

    Called once per Quillin at registration time.  A missing or broken
    sound_pack directory is silently ignored so Quillin load never fails on
    audio issues.
    """
    if _manager is None or not sound_pack:
        return
    _manager.register_quillin_sounds(quillin_id, directory, sound_pack, sound_events)


# ---------------------------------------------------------------------------
# Internal manager class
# ---------------------------------------------------------------------------


#: Seconds between keep-alive plays. Short enough that a device's power-down
#: timeout (typically 30-60 s) never elapses, long enough to cost nothing.
_KEEPALIVE_INTERVAL_SECONDS = 20.0


class _SoundManager:
    #: The worker reading the first pack, while there is one.
    _loading: threading.Thread | None = None
    _load_in_background: bool = False

    def __init__(self, settings: Settings, *, load_in_background: bool = False) -> None:
        import threading

        from quill.platform.sound_player import SoundPlayer

        self.player = SoundPlayer()
        self.enabled: bool = False
        #: The pack path currently loaded, or None for "nothing loaded yet".
        #:
        #: None rather than "", and that is the whole of a bug that made the
        #: entire earcon system silent for anybody on the **default** pack --
        #: which is to say almost everybody. ``apply_settings`` reloads only
        #: when the path has changed, this started life as "", and the default
        #: ``sound_pack_path`` is *also* "". So on the very first call the
        #: comparison was "" != "", the load was skipped, the player held zero
        #: events, and every ``post_sound`` in the product quietly did nothing.
        #: The one place it did not look broken was the spelling alert, which
        #: falls back to ``wx.Bell`` when the pack has no sound for the event --
        #: so it beeped instead, and the earcons were never missed loudly enough
        #: to be reported. A sentinel that cannot collide with a real value is
        #: the fix; ``test_sound_manager.py`` now asserts the first load happens.
        self._pack_path: str | None = None
        self._indent_scale: str = ""
        # Tracks event IDs contributed by the indent tone overlay so they can
        # be included in get_loaded_events() without re-reading disk.
        self._indent_event_ids: frozenset[str] = frozenset()
        # Soundcard keep-alive (audio identity, opt-in): a silent clip on a
        # timer so USB/Bluetooth devices never power down and clip the first
        # earcon after a pause. The thread exists only while enabled.
        self._keepalive_stop = threading.Event()
        self._keepalive_thread: threading.Thread | None = None
        self._load_in_background = load_in_background
        self.apply_settings(settings)
        self._load_in_background = False

    def apply_settings(self, settings: Settings) -> None:
        global _feedback_mode
        self._finish_loading()
        _feedback_mode = str(getattr(settings, "action_feedback", "sound") or "sound")
        self.enabled = bool(getattr(settings, "sound_enabled", True))
        new_pack_path = str(getattr(settings, "sound_pack_path", ""))
        volume = int(getattr(settings, "sound_volume", 80))
        events_disabled_raw = str(getattr(settings, "sound_events_disabled", ""))
        disabled = frozenset(e.strip() for e in events_disabled_raw.split(",") if e.strip())
        new_indent_scale = str(getattr(settings, "indent_tone_scale", ""))

        keepalive = bool(getattr(settings, "sound_keepalive_enabled", False))

        if not self.enabled:
            self.player.set_muted(True)
            self._set_keepalive(False)
            return

        self.player.set_muted(False)
        self._set_keepalive(keepalive)

        # Reload pack only when the path actually changed.
        if new_pack_path != self._pack_path:
            self._pack_path = new_pack_path
            if self._load_in_background:
                self._start_loading(new_pack_path, disabled, new_indent_scale)
                self._apply_volume(volume)
                return
            self._load_pack(new_pack_path, disabled)
            # Re-apply indent overlay after primary pack reload.
            if new_indent_scale:
                self.load_indent_tone_pack(new_indent_scale)
        else:
            self.player.set_disabled(disabled)

        # Switch the indent tone overlay when the chosen scale changes (including
        # turning it off, which clears the overlay).
        if new_indent_scale != self._indent_scale:
            self.load_indent_tone_pack(new_indent_scale)

        self._apply_volume(volume)

    def play(self, event_id: str) -> None:
        if self.enabled:
            self.player.play(event_id)

    def _set_keepalive(self, enabled: bool) -> None:
        """Start or stop the keep-alive loop to match the setting."""
        import threading

        if not enabled:
            self._keepalive_stop.set()
            self._keepalive_thread = None
            return
        if self._keepalive_thread is not None and self._keepalive_thread.is_alive():
            return
        self._keepalive_stop = threading.Event()
        stop = self._keepalive_stop

        def _loop() -> None:
            while not stop.wait(_KEEPALIVE_INTERVAL_SECONDS):
                try:
                    self.player.play("keepalive")
                except Exception:  # noqa: BLE001 - keep-alive must never surface
                    return

        self._keepalive_thread = threading.Thread(  # GATE-40-OK: opt-in keep-alive loop.
            target=_loop, daemon=True, name="quill-sound-keepalive"
        )
        self._keepalive_thread.start()

    def shutdown(self) -> None:
        self._keepalive_stop.set()
        self._finish_loading()
        self.player.shutdown()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _start_loading(self, pack_path: str, disabled: frozenset[str], scale: str) -> None:
        """Read the first pack, and its indent overlay, on a worker."""
        import threading

        self._indent_scale = scale

        def _load() -> None:
            try:
                self._load_pack(pack_path, disabled)
                if scale:
                    self._overlay_indent_tones(scale)
            except Exception:  # noqa: BLE001 - no sound is never a startup failure
                logger.exception("SoundManager: background sound pack load failed")

        self._loading = threading.Thread(  # GATE-40-OK: one bounded read at launch.
            target=_load, daemon=True, name="quill-sound-pack-load"
        )
        self._loading.start()

    def _finish_loading(self) -> None:
        """Wait for the first pack, so a later change is never overwritten by it."""
        loading, self._loading = self._loading, None
        if loading is not None:
            loading.join()

    def _load_pack(self, pack_path: str, disabled: frozenset[str]) -> None:
        from quill.core.sound_pack import (
            SoundPack,
            SoundPackError,
            load_sound_pack,
            resolve_sound_pack_path,
        )

        # Resolve "", a "bundled:<id>" reference, or a direct path. Using the
        # resolver (not a stored absolute path) means a bundled choice survives
        # a move/reinstall, and an empty setting falls back to QUILL's pack.
        path = resolve_sound_pack_path(pack_path)
        if path is None:
            logger.debug("SoundManager: no pack path and no bundled pack; earcons silent")
            self.player.load_pack(SoundPack(name="(none)", author="", description="", license=""))
            return
        try:
            pack = load_sound_pack(path)
            self.player.load_pack(pack, disabled=disabled)
        except SoundPackError as exc:
            logger.warning("SoundManager: failed to load pack %s: %s", path, exc)
            self.player.load_pack(SoundPack(name="(error)", author="", description="", license=""))

    def _apply_volume(self, volume: int) -> None:
        # sound_lib's set_volume takes float 0.0-1.0; SoundPlayer.set_volume
        # clamps and forwards to the backend, so sound_manager stays
        # backend-agnostic and does not reach into _backend._output.
        self.player.set_volume(volume / 100.0)

    def register_quillin_sounds(
        self,
        quillin_id: str,
        directory: Path,
        sound_pack: str,
        sound_events: tuple[tuple[str, str], ...],
    ) -> None:
        """Merge WAV bytes from a Quillin's sound_pack into the active player pack."""
        self._finish_loading()
        from quill.core.sound_pack import is_unsafe_path

        # A Quillin is sandboxed: every path it supplies must stay inside its own
        # bundle. Reject traversal/absolute segments before touching the disk so a
        # malicious manifest cannot point register_event() at a file outside the
        # extension directory. (The .qsp loader already guards this; the Quillin
        # API builds paths by hand, so it must guard too.)
        bundle_root = directory.resolve()
        if is_unsafe_path(sound_pack):
            logger.debug(
                "SoundManager: Quillin %s sound_pack path rejected (unsafe): %s",
                quillin_id,
                sound_pack,
            )
            return
        pack_dir = (directory / sound_pack).resolve()
        if not pack_dir.is_dir() or bundle_root not in (pack_dir, *pack_dir.parents):
            logger.debug(
                "SoundManager: Quillin %s sound_pack dir not found: %s", quillin_id, pack_dir
            )
            return
        for event_id, wav_name in sound_events:
            if is_unsafe_path(wav_name):
                logger.debug(
                    "SoundManager: Quillin %s WAV name rejected (unsafe): %s",
                    quillin_id,
                    wav_name,
                )
                continue
            wav_path = (pack_dir / wav_name).resolve()
            if bundle_root not in (wav_path, *wav_path.parents):
                continue
            if not wav_path.is_file():
                continue
            try:
                wav_bytes = wav_path.read_bytes()
                self.player.register_event(event_id, wav_bytes)
            except Exception as exc:  # noqa: BLE001
                logger.debug("SoundManager: Quillin %s sound %s: %s", quillin_id, wav_name, exc)

    def get_loaded_events(self) -> frozenset[str]:
        """Return all event IDs present in the player (primary + overlay packs)."""
        self._finish_loading()
        primary = frozenset(self.player.loaded_event_ids())
        return primary | self._indent_event_ids

    def load_indent_tone_pack(self, scale: str) -> None:
        """Overlay the bundled indent tone pack for *scale* onto the player.

        Registers each WAV in the pack as an individual event so the primary
        pack's earcons are preserved. The old overlay events are explicitly
        unregistered on every reload (including ``scale == ""``), so a switch
        between scales or turning the overlay off never leaves stale indent
        events in the player.
        """
        self._finish_loading()
        self._overlay_indent_tones(scale)

    def _overlay_indent_tones(self, scale: str) -> None:
        from quill.core.sound_pack import SoundPackError, load_sound_pack

        # Always drop the previous overlay's events, even when scale is empty
        # or the new pack fails to load — the previous events were registered
        # against this player and would otherwise leak into the next reload.
        if self._indent_event_ids:
            self.player.unregister_events(self._indent_event_ids)
            self._indent_event_ids = frozenset()

        self._indent_scale = scale
        if not scale:
            return

        pack_path = self._bundled_indent_path(scale)
        if pack_path is None:
            logger.debug("SoundManager: indent tone pack not found for scale %r", scale)
            return
        try:
            pack = load_sound_pack(pack_path)
        except SoundPackError as exc:
            logger.warning("SoundManager: failed to load indent pack %s: %s", pack_path, exc)
            return

        self._indent_event_ids = frozenset(pack.events.keys())
        for event_id, wav_bytes in pack.events.items():
            self.player.register_event(event_id, wav_bytes)
        logger.debug(
            "SoundManager: indent tone overlay loaded (%s, %d events)",
            scale,
            len(pack.events),
        )

    @staticmethod
    def _bundled_ink_path() -> Path | None:
        """Return the path to the bundled Ink pack, or None if not present."""
        try:
            import quill

            ink = Path(quill.__file__).parent / "assets" / "sound_packs" / "ink"
            return ink if ink.exists() else None
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _bundled_indent_path(scale: str) -> Path | None:
        """Return the path to the bundled indent tone pack for *scale*."""
        valid = {"pentatonic", "whole_tone", "diatonic", "chromatic"}
        if scale not in valid:
            return None
        try:
            import quill

            pack = Path(quill.__file__).parent / "assets" / "sound_packs" / f"indent_{scale}"
            return pack if pack.exists() else None
        except Exception:  # noqa: BLE001
            return None
