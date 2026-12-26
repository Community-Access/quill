"""QUILL Player and the keyboard's media keys, and Windows' now-playing card.

Two settings the media config has always reserved
(:data:`quill.core.media.config.MEDIA_DEFAULTS`) and nothing read until 1.0.0:

* ``media_global_media_keys`` -- Play/Pause, Stop, Next and Previous on the
  keyboard drive the Player from anywhere, the tray included. The keys go
  through the family's one door,
  :meth:`quill.ui.app_shell.AppShellFrame._register_media_keys`, exactly as
  Radio, Cast and Studio claim them: ``RegisterHotKey``, so a key another app
  already holds stays theirs and the Player says nothing about it.
* ``media_smtc`` -- the card Windows shows on the volume flyout and the lock
  screen (System Media Transport Controls). The Player has filled it in since
  the card arrived (:mod:`quill.ui.media.now_playing_apps`); this lets a
  listener who does not want the book's title on the lock screen take it off.
  Only the card: SMTC's buttons stay off for every app in the family, because
  the media keys above already answer and two claimants make which one fires a
  matter of timing (:mod:`quill.ui.audio.now_playing`).

Both are saved in the Player's own small file beside its sound card
(:data:`~quill.ui.media.output_device_apps.MEDIA_PLAYER_PREFS`), and both are
on by default, as the config says. Kept out of :mod:`quill.apps.player`, which
is at its GATE-11 budget.
"""

from __future__ import annotations

from typing import Any

from quill.core.media.config import MEDIA_DEFAULTS

__all__ = [
    "MEDIA_KEYS_KEY",
    "NOW_PLAYING_CARD_KEY",
    "PlayerMediaKeysMixin",
    "pref_on",
    "save_pref",
]

#: The two settings, under the names the media config reserves.
MEDIA_KEYS_KEY = "media_global_media_keys"
NOW_PLAYING_CARD_KEY = "media_smtc"

_ON, _OFF = "on", "off"


def pref_on(key: str) -> bool:
    """Whether *key* is on; the config's default when it was never chosen."""
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

    raw = read_device_pref(MEDIA_PLAYER_PREFS, key).strip().lower()
    if raw in (_ON, "true", "1"):
        return True
    if raw in (_OFF, "false", "0"):
        return False
    return bool(MEDIA_DEFAULTS.get(key, True))


def save_pref(key: str, on: bool) -> bool:
    """Remember *key* for next time; a failed save is reported, never raised."""
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

    return save_device_pref(MEDIA_PLAYER_PREFS, key, _ON if on else _OFF)


class PlayerMediaKeysMixin:
    """The media keys and the now-playing card for the Player window."""

    _player: Any
    _announce: Any
    _register_media_keys: Any
    _unregister_media_keys: Any

    def _media_key_handlers(self) -> dict[str, Any]:
        """The same commands C, V, B and Z run, so a media key says the same."""
        return {
            "play_pause": self._winamp_pause,  # type: ignore[attr-defined]
            "stop": self._winamp_stop,  # type: ignore[attr-defined]
            "next": lambda: self._winamp_step(1),  # type: ignore[attr-defined]
            "previous": lambda: self._winamp_step(-1),  # type: ignore[attr-defined]
        }

    def _start_media_keys(self) -> None:
        """At launch: claim the media keys unless the listener turned them off."""
        if pref_on(MEDIA_KEYS_KEY):
            self._register_media_keys(self._media_key_handlers())

    def _set_media_keys_enabled(self, on: bool) -> None:
        """Preferences changed the media keys: save, claim or release, and say so."""
        save_pref(MEDIA_KEYS_KEY, on)
        if on:
            self._register_media_keys(self._media_key_handlers())
            self._announce("The keyboard's media keys control QUILL Player.")
        else:
            self._unregister_media_keys()
            self._announce("The keyboard's media keys are left to other apps.")

    def _now_playing_card_enabled(self) -> bool:
        """Read by :func:`quill.ui.media.now_playing_apps.refresh_player_card`."""
        return pref_on(NOW_PLAYING_CARD_KEY)

    def _set_now_playing_card_enabled(self, on: bool) -> None:
        """Preferences changed the card: save it, and take it down when off."""
        from quill.ui.media.now_playing_apps import clear_card, refresh_player_card

        save_pref(NOW_PLAYING_CARD_KEY, on)
        player = getattr(self, "_player", None)
        if on:
            title = getattr(self, "_deck_title", lambda: "")()
            if title:
                refresh_player_card(self, title=title)
            self._announce("Windows shows what QUILL Player is playing.")
            return
        if player is not None:
            clear_card(player.output_engine())
        self._announce("Windows no longer shows what QUILL Player is playing.")
