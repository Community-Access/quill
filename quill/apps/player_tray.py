"""QUILL Player's tray menu: what is playing, and the playback commands (1.0.0).

The shared tray menu (:meth:`quill.ui.app_shell.AppShellFrame._on_tray_right_click`)
opens with Show QUILL Player and closes with Exit QUILL Player. Between them the
Player now puts the transport, and above them all one disabled line that says
what is playing, state first, because that is why somebody opens the menu:
"Paused: Bravo, track 2 of 9". The tray icon's tooltip says the same, so arrowing
through the notification area may answer the question without the menu.

Every row runs the command the window's key and the media key run, and shows
that key, as the menu rule asks. The keys after the tab work in the Player
window, not in this menu or in other programs; each row's help says so. Access
keys are unique in the popup: S and E are the shell's Show and Exit.

**After the menu has gone, and a moment later.** When a tray menu closes, the
screen reader announces whatever gets focus back, and that speech cuts off
anything queued just before it. So the command runs about 300 ms after the
menu closes, and then says what it did, exactly as its key does. While one of
the Player's own dialogs is open, a row brings that dialog forward instead of
acting behind it.

The tray stays a convenience, never the only way: the window, its menus and the
media keys do all of this too.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["TRAY_DELAY_MS", "TRAY_ROWS", "PlayerTrayMixin"]

#: How long after the menu closes a row's command runs (see the module docs).
TRAY_DELAY_MS = 300

#: (label with its access key, the window's key, the handler's name, help).
TRAY_ROWS: tuple[tuple[str, str, str, str], ...] = (
    (
        "&Play or Pause",
        "C",
        "_tray_play_pause",
        "Does what C does in the Player window: plays or pauses, then says which.",
    ),
    ("S&top", "V", "_tray_stop", "Does what V does in the Player window: stops."),
    (
        "&Next Track",
        "B",
        "_tray_next",
        "Does what B does in the Player window: the next track, or the next chapter.",
    ),
    (
        "P&revious Track",
        "Z",
        "_tray_previous",
        "Does what Z does in the Player window: the previous track, or chapter.",
    ),
    (
        "&Faster",
        "Ctrl+Shift+Up",
        "_tray_faster",
        "Does what Ctrl+Shift+Up does in the Player window: faster by one speed step.",
    ),
    (
        "S&lower",
        "Ctrl+Shift+Down",
        "_tray_slower",
        "Does what Ctrl+Shift+Down does in the Player window: slower by one speed step.",
    ),
    (
        "&Mute or Unmute",
        "Ctrl+M",
        "_tray_mute",
        "Does what Ctrl+M does in the Player window: mutes, or brings the sound back.",
    ),
)


class PlayerTrayMixin:
    """Mixed into :class:`quill.apps.player.QuillMediaPlayerFrame`."""

    frame: Any
    _player: Any
    _tray_icon: Any

    # -- what is playing --------------------------------------------------------

    def _tray_status_text(self) -> str:
        """ "Paused: Bravo, track 2 of 9", "Playing: The Return, chapter 3 of 14"."""
        from quill.core.media.readouts import with_track_of

        facts = self._play_facts()  # type: ignore[attr-defined]
        if not facts.state:
            return "Nothing is loaded"
        if facts.chapter_count > 0 and facts.chapter_index >= 0:
            name = facts.chapter_title or facts.title or "Untitled"
            place = f"{name}, chapter {facts.chapter_index + 1} of {facts.chapter_count}"
        elif facts.track_count > 1 and facts.track_index >= 0:
            place = with_track_of(facts.title, facts.track_index, facts.track_count)
        else:
            place = facts.title or "Untitled"
        return f"{facts.state}: {place}"

    def _tray_tooltip_tick(self) -> None:
        """Keep the tray icon's tooltip saying what the menu's first line says."""
        icon = getattr(self, "_tray_icon", None)
        if icon is None:
            return
        text = f"QUILL Player. {self._tray_status_text()}"
        if len(text) > 127:  # Windows' limit for a tray tooltip; the menu has it all
            text = text[:126].rsplit(" ", 1)[0] + "\u2026"
        if text == getattr(self, "_tray_tooltip", ""):
            return
        self._tray_tooltip = text
        try:
            import wx

            art = getattr(self, "_app_icon", None) or wx.ArtProvider.GetIcon(
                wx.ART_INFORMATION, wx.ART_OTHER, (16, 16)
            )
            icon.SetIcon(art, text)
        except Exception:  # noqa: BLE001 - a tooltip must never break playback
            pass

    # -- the menu ------------------------------------------------------------------

    def _build_tray_menu(self, menu: Any) -> None:
        """What is playing at the top, then the transport between Show and Exit."""
        import wx

        from quill.ui.menu_lifetime import pin_menu

        status_id = wx.NewIdRef()
        # A title is not a mnemonic or an accelerator: "Simon & Garfunkel".
        label = self._tray_status_text().replace("&", "&&").replace("\t", " ")
        menu.Insert(0, status_id, label)
        menu.Enable(status_id, False)  # a readout, not a command
        menu.InsertSeparator(1)
        ids = [status_id]
        for label, key, handler, help_text in TRAY_ROWS:
            row_id = wx.NewIdRef()
            menu.Append(row_id, f"{label}\t{key}", help_text)
            menu.Bind(
                wx.EVT_MENU,
                lambda _e, name=handler: self._tray_later(getattr(self, name)),
                id=row_id,
            )
            ids.append(row_id)
        pin_menu(menu, *ids)  # released with the tray popup (#4468)

    def _tray_later(self, command: Callable[[], None]) -> None:
        import wx

        wx.CallLater(TRAY_DELAY_MS, lambda: self._tray_run(command))

    def _tray_run(self, command: Callable[[], None]) -> None:
        """Run a tray row's command, unless a Player dialog is open: then that comes forward."""
        from quill.ui.modal_stack import stack_of

        dialog = stack_of(self).top()
        if dialog is not None:
            restore = getattr(self, "_restore_from_tray", None)
            if callable(restore):
                restore()
            try:
                dialog.Raise()
            except Exception:  # noqa: BLE001 - a dialog going away needs nothing
                pass
            return
        command()

    # -- the rows' commands: the same ones the keys run --------------------------

    def _tray_play_pause(self) -> None:
        self._winamp_pause()  # type: ignore[attr-defined]

    def _tray_stop(self) -> None:
        self._winamp_stop()  # type: ignore[attr-defined]

    def _tray_next(self) -> None:
        self._winamp_step(1)  # type: ignore[attr-defined]

    def _tray_previous(self) -> None:
        self._winamp_step(-1)  # type: ignore[attr-defined]

    def _tray_faster(self) -> None:
        self._speed_step(1)  # type: ignore[attr-defined]

    def _tray_slower(self) -> None:
        self._speed_step(-1)  # type: ignore[attr-defined]

    def _tray_mute(self) -> None:
        player = getattr(self, "_player", None)
        if player is None or not player.has_media():
            self._announce("Nothing is playing.")  # type: ignore[attr-defined]
            return
        player.toggle_mute()
