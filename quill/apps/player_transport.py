"""QUILL Player's Deck as home: the transport keys window-wide, and the way back.

The owner's report of 2026-12-23: the transport keys only worked on the Deck,
so tabbing to a button stranded them, and Tab was a long way back. The design,
chosen for being predictable rather than clever:

* **Focus starts on the Deck**, whether or not anything is open.
* **Escape goes back to the Deck** from anywhere in the window -- the
  Playlist, the tabs, the equalizer, a button. On the Deck itself Escape
  passes on, so it still does whatever it did before. An open drop-down keeps
  its own Escape, which closes it.
* **The transport keys work all over the window**: Left and Right seek,
  Shift with them 30 seconds, Ctrl with them the long jump, Up and Down change
  the volume, Home and End go to the start and end of the track. The one
  exception is a control that needs the key itself: text (typed or read with
  the caret), a drop-down, a list, a tree, a slider (the Position slider's Home
  and End already are the track's), a page tab or a radio button. There the key
  does what it always does, and Escape is one key away.

Also here, because they are the same "what the Deck says and shows" question:
the steps and the per-kind speech switches Preferences sets
(:mod:`quill.core.media.deck_settings`), the window title that follows the
track (owner report: B and Z left the title behind), and the chapter buttons,
which are hidden -- not just greyed -- while the item has no chapters.

Every sentence goes through :meth:`_say`, which goes through the announcement
service, so braille follows speech (GATE-BRAILLE).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.media import deck_settings as ds

__all__ = ["NEEDS_ITS_OWN_KEYS", "NowPlayingTitle", "PlayerTransportMixin", "deck_pref"]

#: wx classes that use the transport keys themselves: there, a key is theirs.
NEEDS_ITS_OWN_KEYS: tuple[str, ...] = (
    "TextCtrl",
    "SearchCtrl",
    "ComboBox",
    "Choice",
    "SpinCtrl",
    "SpinCtrlDouble",
    "ListBox",
    "CheckListBox",
    "ListCtrl",
    "TreeCtrl",
    "TreeListCtrl",
    "Slider",
    "Notebook",
    "RadioButton",
    "RadioBox",
)

#: CB_GETDROPPEDSTATE: a wx.Choice or wx.ComboBox is a Windows combo box.
_CB_GETDROPPEDSTATE = 0x0157

_TITLE = "QUILL Player"


def deck_pref(key: str) -> str:
    """One saved Player setting, as the saved string ("" when never saved)."""
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

    return read_device_pref(MEDIA_PLAYER_PREFS, key)


def save_deck_pref(key: str, value: str) -> None:
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

    if deck_pref(key) != value:
        save_device_pref(MEDIA_PLAYER_PREFS, key, value)


def _dropped_down(control: Any) -> bool:
    """Whether *control*'s list is open (so Escape is its own, to close it)."""
    try:
        import ctypes

        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        return bool(user32.SendMessageW(int(control.GetHandle()), _CB_GETDROPPEDSTATE, 0, 0))
    except Exception:  # noqa: BLE001 - not Windows, or no handle: not open
        return False


class NowPlayingTitle:
    """What is playing, as a value rather than a text field.

    Now Playing used to be a read-only text field after the transport row, and
    a field is something the arrow keys read through (owner, 2026-12-23). The
    title now lives where nothing arrows through it: the window title, the
    status bar's first field (F6) and the Deck's own name. This keeps the
    ``GetValue`` and ``SetValue`` every caller already uses, and tells its
    listeners when the title changes.
    """

    def __init__(self, value: str = "") -> None:
        self._value = value
        self._listeners: list[Callable[[str], None]] = []

    def GetValue(self) -> str:  # noqa: N802 - the wx.TextCtrl name it replaces
        return self._value

    def SetValue(self, value: str) -> None:  # noqa: N802 - as GetValue
        value = str(value)
        if value == self._value:
            return
        self._value = value
        for listener in list(self._listeners):
            listener(value)

    def subscribe(self, listener: Callable[[str], None]) -> None:
        self._listeners.append(listener)


class PlayerTransportMixin:
    """The Deck as home, its steps and speech, the title and the chapter buttons."""

    frame: Any
    _player: Any
    _announce: Any

    # -- the settings -------------------------------------------------------

    def _seek_step_ms(self) -> int:
        seconds = ds.choice_value(
            deck_pref(ds.SEEK_STEP_KEY), ds.SEEK_STEP_CHOICES, ds.DEFAULT_SEEK_STEP_SECONDS
        )
        return seconds * 1000

    def _long_jump_ms(self) -> int:
        seconds = ds.choice_value(
            deck_pref(ds.LONG_JUMP_KEY), ds.LONG_JUMP_CHOICES, ds.DEFAULT_LONG_JUMP_SECONDS
        )
        return seconds * 1000

    def _volume_step(self) -> int:
        return ds.choice_value(
            deck_pref(ds.VOLUME_STEP_KEY), ds.VOLUME_STEP_CHOICES, ds.DEFAULT_VOLUME_STEP
        )

    def _says(self, kind: str) -> bool:
        return ds.flag_value(deck_pref(ds.spoken_key(kind)), True)

    def _say(self, kind: str, text: str) -> None:
        """Say one key's result, unless Preferences turned that kind off."""
        if self._says(kind):
            self._announce(text)

    # -- the way back, and the keys window-wide ------------------------------

    def _on_winamp_char_hook(self, event: Any) -> None:
        import wx

        from quill.ui.radio.winamp_keys import normalize_player_key_code

        code = event.GetKeyCode()
        ctrl, shift, alt = bool(event.ControlDown()), bool(event.ShiftDown()), bool(event.AltDown())
        if ctrl and alt and shift and code == wx.WXK_F5:
            from quill.ui.media.checked_chapters_dialog import supported

            if supported():
                self._open_checked_chapters()
                return
        if code == getattr(wx, "WXK_ESCAPE", 27) and not (ctrl or shift or alt):
            if self._escape_to_deck():
                return
        run = self._window_transport_key(normalize_player_key_code(code, wx), ctrl, shift, alt)
        if run is not None and not self._focus_needs_its_keys():
            run()
            return
        super()._on_winamp_char_hook(event)  # type: ignore[misc]

    def _escape_to_deck(self) -> bool:
        """Escape: back to the Deck. False (pass it on) when already there."""
        import wx

        deck = getattr(self, "_deck", None)
        if deck is None or not deck.IsShown():
            return False
        focused = wx.Window.FindFocus()
        if focused is deck:
            return False
        if isinstance(focused, (wx.Choice, wx.ComboBox)) and _dropped_down(focused):
            return False  # its own Escape closes the list
        deck.SetFocus()
        return True

    def _window_transport_key(
        self, token: str, ctrl: bool, shift: bool, alt: bool
    ) -> Callable[[], None] | None:
        """What a transport key does anywhere in the window, or None."""
        if alt or not token:
            return None
        seek = getattr(self, "_winamp_seek", None)
        if token in ("LEFT", "RIGHT") and callable(seek):
            sign = -1 if token == "LEFT" else 1
            if ctrl and shift:
                return None
            if ctrl:
                return lambda: seek(sign * self._long_jump_ms())
            if shift:
                return lambda: seek(sign * 30_000)
            return lambda: seek(sign * self._seek_step_ms())
        if ctrl or shift:
            return None
        if token in ("UP", "DOWN"):
            return lambda: self._winamp_volume(up=token == "UP")  # type: ignore[attr-defined]
        if token == "HOME":
            return lambda: self._deck_to_start()  # type: ignore[attr-defined]
        if token == "END":
            return lambda: self._deck_to_end()  # type: ignore[attr-defined]
        return None

    def _focus_needs_its_keys(self) -> bool:
        """True when the focused control uses the transport keys itself."""
        import wx

        focused = wx.Window.FindFocus()
        if focused is None or focused is getattr(self, "_deck", None):
            return False
        kinds = tuple(
            kind
            for kind in (getattr(wx, name, None) for name in NEEDS_ITS_OWN_KEYS)
            if isinstance(kind, type)
        )
        return isinstance(focused, kinds)

    # -- the title follows the track ------------------------------------------

    def _on_title_changed(self, title: str) -> None:
        """Now Playing changed: the window title, the card and the Deck follow."""
        from quill.apps.player_first_task import NOW_PLAYING_EMPTY

        shown = "" if title in ("", NOW_PLAYING_EMPTY) else title
        try:
            self.frame.SetTitle(f"{shown} - {_TITLE}" if shown else _TITLE)
        except Exception:  # noqa: BLE001 - a frame going away keeps its title
            return
        if shown:
            from quill.ui.media.now_playing_apps import refresh_player_card

            refresh_player_card(self, title=shown)
        refresh = getattr(self, "_refresh_deck", None)
        if callable(refresh):
            refresh()

    # -- the chapter buttons: there only when there are chapters ---------------

    def _sync_chapter_buttons(self) -> None:
        """Show Previous and Next chapter only while the item has chapters."""
        import wx

        panel = getattr(self, "_player", None)
        buttons = [getattr(panel, name, None) for name in ("_prev_btn", "_next_btn")]
        buttons = [button for button in buttons if button is not None]
        if not buttons:
            return
        shown = bool(getattr(panel, "_chapters", []))
        if all(bool(button.IsShown()) == shown for button in buttons):
            return
        focused = wx.Window.FindFocus()
        for button in buttons:
            button.Show(shown)
        panel.Layout()
        main = getattr(self, "_main_panel", None)
        if main is not None:
            main.Layout()
        if not shown and focused in buttons:
            focus = getattr(self, "_focus_deck", None)
            if callable(focus):
                focus()  # focus never stays on a control that has gone
