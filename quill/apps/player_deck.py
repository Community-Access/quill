"""QUILL Player's Deck and the commands that act on it (player.md sections 3 to 5).

The Deck itself is a self-contained window (:mod:`quill.ui.media.player_deck`);
this mixin builds it into the main window and answers what its keys ask for:
the jumps (Home, End, the top-row digits), Where Am I? on Enter, the total
length on Shift+T, and the File menu's new rows -- Open Location (Ctrl+L),
File Info (Alt+3) -- plus the two View toggles, the Playlist (Alt+E) and the
equalizer and effects (Alt+G), and Help > Winamp Keys.

Every key says one short result, through the announcement service, and never
what the screen reader already says (GATE-13): focus arriving on the Deck is
read by the reader, so the Player is silent then.

Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["DECK_HELP", "PlayerDeckMixin"]

DECK_HELP = (
    "The Deck: the player's controls, and where focus starts. It holds no text "
    "to read: its name is what is playing, and Enter says where you are. Left "
    "and Right seek (5 seconds unless Preferences says otherwise), Shift with "
    "them 30 seconds, and Ctrl with them the long jump (5 minutes unless "
    "Preferences says otherwise); Up and Down change the volume and say only "
    "the new volume; Home goes to the start of the track and End to its end; "
    "the digits 0 to 9 jump to that tenth of it; Space plays and pauses. X "
    "plays, and restarts what is playing; C pauses, V stops and Shift+V fades "
    "out and then stops; Z and B are the previous and next track. The arrows, "
    "Home and End work all over the window except in a list, a slider or "
    "text, which need them. Escape comes back here from anywhere in the "
    "window, and so does Ctrl+Alt+P (View, Go to the Deck), even from text. "
    "F6 reads the status bar: the title, the state and the position. "
    "Help > Winamp Keys lists every key."
)


class PlayerDeckMixin:
    """The Deck, its jumps and reports, and the window-level toggles."""

    frame: Any
    _player: Any
    _deck: Any = None
    _say: Any

    # -- building ---------------------------------------------------------

    def _build_deck(self, parent: Any, sizer: Any) -> None:
        import wx

        from quill.ui.media.player_deck import PlayerDeck

        self._deck = PlayerDeck(parent, describe=self._deck_describe, progress=self._deck_progress)
        self._deck.SetHelpText(DECK_HELP)
        sizer.Add(self._deck, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

    def _deck_has_focus(self) -> bool:
        import wx

        deck = self._deck
        try:
            return deck is not None and wx.Window.FindFocus() is deck
        except Exception:  # noqa: BLE001 - no focus is not the Deck
            return False

    def _focus_deck(self) -> None:
        if self._deck is not None:
            self._deck.SetFocus()

    def _deck_title(self) -> str:
        now_playing = getattr(self, "_now_playing", None)
        title = now_playing.GetValue().strip() if now_playing is not None else ""
        from quill.apps.player_first_task import NOW_PLAYING_EMPTY

        return "" if title == NOW_PLAYING_EMPTY else title

    def _deck_describe(self) -> tuple[str, str]:
        """(name, value) for the screen reader: what is playing, and no value.

        The value is empty on purpose (owner, 2026-12-23). A slider's value is
        what a screen reader reads again after an arrow key, so a position
        there was read over "Volume 80" on every Up and Down. Where you are
        is Enter's answer and the status bar's (F6), never the Deck's.
        """
        if not self._player.has_media():
            from quill.apps.player_first_task import NOTHING_OPEN

            return f"Deck. {NOTHING_OPEN}", ""
        name = self._deck_title() or "Deck"
        chapters = getattr(self, "_chapters", [])
        if chapters:
            chapter = self._chapter_title_at(self._player.playhead_ms())
            if chapter and chapter != name:
                name = f"{name}, {chapter}"
        return name, ""

    def _deck_progress(self) -> float:
        """How far through the item, 0 to 1: the Deck draws it as a bar."""
        length = self._player.length_ms() if self._player.has_media() else 0
        if length <= 0:
            return 0.0
        return max(0.0, min(1.0, self._player.playhead_ms() / length))

    def _refresh_deck(self) -> None:
        if self._deck is not None:
            self._deck.refresh_face()

    # -- the Deck's own keys ------------------------------------------------

    def _deck_jump(self, target_ms: int, prefix: str = "") -> None:
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        length = self._player.length_ms()
        target = max(0, int(target_ms))
        if length > 0:
            target = min(length, target)
        self._player.seek_to(target, announce=False)
        text = self._winamp_position_text(target)
        self._say("jump", f"{prefix}{text}" if prefix else text)

    def _deck_to_start(self) -> None:
        self._deck_jump(0, "Start, ")

    def _deck_to_end(self) -> None:
        """End: the end of the track, as the Position slider's End is."""
        self._deck_jump(self._player.length_ms(), "End, ")

    def _deck_percent(self, percent: int) -> None:
        length = self._player.length_ms()
        if self._player.has_media() and length <= 0:
            self._announce("This item's length is not known yet.")
            return
        self._deck_jump(length * percent // 100, f"{percent} percent, ")

    def _deck_total_length(self) -> None:
        from quill.core.media import format_spoken

        length = self._player.length_ms() if self._player.has_media() else 0
        if length <= 0:
            self._announce("The length is not known.")
            return
        self._announce(f"Total length {format_spoken(length)}")

    def _open_checked_chapters(self) -> None:
        from quill.ui.media.checked_chapters_dialog import supported

        if not supported():
            self._announce("Checked chapters require wxPython 4.4 or newer.")
            return
        from quill.apps.player_checked_chapters import open_picker

        open_picker(self)

    def _deck_chapter(self, direction: int) -> None:
        if not getattr(self, "_chapters", []):
            self._announce("This item has no chapters.")
            return
        if direction > 0:
            self._player.next_chapter()
        else:
            self._player.previous_chapter()

    def _deck_where_am_i(self) -> None:
        """Enter on the Deck: everything at once, in words."""
        from quill.core.media import format_spoken

        if not self._player.has_media():
            self._announce("Nothing is open.")
            return
        parts = [self._deck_title() or "Untitled"]
        tracks, row = len(getattr(self, "_playlist", [])), getattr(self, "_playlist_index", -1)
        if tracks > 1 and 0 <= row < tracks:
            parts.append(f"Track {row + 1} of {tracks}")
        chapters = getattr(self, "_chapters", [])
        index = self._player.current_chapter_index() if chapters else -1
        if 0 <= index < len(chapters):
            parts.append(f"Chapter {index + 1} of {len(chapters)}: {chapters[index].title}")
        position = self._player.playhead_ms()
        length = self._player.length_ms()
        if length > 0:
            left = format_spoken(max(0, length - position))
            parts.append(f"{format_spoken(position)} of {format_spoken(length)}, {left} left")
        else:
            parts.append(format_spoken(position))
        parts.append("Playing" if self._player.is_playing() else "Paused")
        rate = getattr(self._player, "_rate", None)
        if rate is not None and rate.GetStringSelection():
            parts.append(f"Speed {rate.GetStringSelection()}")
        parts.append(f"Volume {self._player.volume()}")
        self._announce(". ".join(parts))

    # -- File: Open Location (Ctrl+L) and File Info (Alt+3) ----------------

    def _on_open_location(self, _event: Any = None) -> None:
        """Ctrl+L, as in Winamp: play a web address. A link on the clipboard
        is in the box already, so Ctrl+L then Enter plays what was just sent."""
        import wx

        from quill.apps.player_address import is_web_address

        dialog = wx.TextEntryDialog(
            self.frame, "Web address of a file or stream (https):", "Open Location"
        )
        dialog.SetValue(_clipboard_address(is_web_address))
        try:
            if self._show_modal_dialog(dialog, "Open Location") != wx.ID_OK:
                return
            url = dialog.GetValue().strip()
        finally:
            dialog.Destroy()
        if not url:
            return
        if self._open_address(url):
            from quill.apps.player_address import title_for_address

            self._replace_playlist([(title_for_address(url), ("load", url))], whole_book=False)

    def _file_info_text(self) -> str:
        from quill.core.media.player_info import PlayerInfo, player_info_lines

        player = self._player
        book_path = getattr(self, "_book_path", None)
        key = str(getattr(self, "_book_key", "") or "")
        info = PlayerInfo(
            title=self._deck_title(),
            position_ms=player.playhead_ms() if player.has_media() else 0,
            duration_ms=player.length_ms() if player.has_media() else 0,
            streaming="://" in key,
        )
        lines = player_info_lines(info) if player.has_media() else ["Nothing is open."]
        if book_path:
            lines.extend(_file_lines(Path(book_path)))
            lines.extend(_audio_lines(Path(book_path)))  # bit rate, sample rate, channels
        elif "://" in key:
            lines.append(f"Address: {key}")
        chapters = getattr(self, "_chapters", [])
        if chapters:
            lines.append(f"Chapters: {len(chapters)}")
        lines.append(f"Effects: {self._effects_summary()}")
        lines.append(f"Engine: {'libmpv' if player.supports_dsp() else 'wx.media'}")
        return "\n".join(lines)

    def _effects_summary(self) -> str:
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return "none"
        settings = panel.settings()
        on = []
        if any(abs(gain) > 0.01 for gain in settings.equalizer.gains):
            on.append("equalizer")
        if settings.boost_db:
            on.append(f"volume boost {settings.boost_db:g} dB")
        if settings.normalize:
            on.append("normalize loudness")
        if settings.skip_silence:
            on.append("skip silence")
        if settings.balance:
            from quill.core.media.readouts import balance_text

            on.append(f"balance {balance_text(settings.balance)}")
        if settings.mono:
            on.append("mono")
        return ", ".join(on) or "none"

    def _on_file_info(self, _event: Any = None) -> None:
        """Alt+3, as in Winamp: what is playing, as text you can review and copy."""
        self._show_report("File Info", self._file_info_text(), "File &information:")

    def _on_winamp_keys(self, _event: Any = None) -> None:
        """Help > Winamp Keys: the whole key map, made from the map itself."""
        from quill.ui.radio.winamp_keys import player_keymap_rows

        text = "\n".join(f"{key}: {label}" for key, label in player_keymap_rows())
        self._show_report("Winamp Keys", text, "&Keys:")

    def _show_report(self, title: str, text: str, label: str) -> None:
        from quill.ui.media.player_info_dialog import PlayerInfoDialog

        dialog = PlayerInfoDialog(self.frame, None, title=title, text=text, field_label=label)
        try:
            self._show_modal_dialog(dialog.dialog, title)
        finally:
            dialog.close()

    # -- View: the Playlist (Alt+E) and the effects (Alt+G) ---------------

    def _on_toggle_playlist(self, _event: Any = None) -> None:
        """Alt+E, as in Winamp, and the ring's way to the Playlist (player.md 10.3).

        Hidden: show it and go there. Shown, with focus elsewhere: go there.
        Shown, with focus in it: hide it and go back to the Deck.
        """
        view = getattr(self, "_playlist_view", None)
        if view is None:
            return
        import wx

        if view.IsShown() and wx.Window.FindFocus() is view:
            # Said before focus moves, so the Deck's own name follows it
            # rather than cutting it off.
            self._announce("Playlist hidden")
            self._set_playlist_shown(False)
            self._focus_deck()
            return
        # wx flips a check row before its handler runs; this branch may leave
        # the Playlist shown, so the mark is set from the truth either way.
        self._set_playlist_shown(True)
        if view.GetItemCount() and view.GetFocusedItem() < 0:
            visible = self._playlist_visible
            view.Focus(
                visible.index(self._playlist_index) if self._playlist_index in visible else 0
            )
        view.SetFocus()

    def _set_playlist_shown(self, shown: bool) -> None:
        from quill.apps.player_layout import PLAYLIST_SHOWN_KEY, remember_pane

        view = self._playlist_view
        view.Show(shown)
        remember_pane(PLAYLIST_SHOWN_KEY, shown)  # stays as you leave it
        item_id = getattr(self, "_playlist_toggle_id", None)
        bar = self.frame.GetMenuBar()
        if item_id is not None and bar is not None:
            bar.Check(int(item_id), shown)
        self._main_panel.Layout()

    def _on_toggle_effects(self, _event: Any = None) -> None:
        """Alt+G: the equalizer and effects (the Audio page), or back to the Deck."""
        import wx

        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        focused = wx.Window.FindFocus()
        if focused is not None and (focused is panel or panel.IsDescendant(focused)):
            self._focus_deck()
            return
        # Shows the tabs when they are hidden (and ends Compact mode), then the
        # Audio page; focus landing on the preset says where we are.
        self._show_tabs_for(panel)  # type: ignore[attr-defined]
        panel._preset.SetFocus()


def _clipboard_address(is_web_address: Any) -> str:
    """An https address on the clipboard, or ""."""
    import wx

    clipboard = wx.TheClipboard
    if not clipboard.Open():
        return ""
    try:
        data = wx.TextDataObject()
        if not clipboard.GetData(data):
            return ""
        text = data.GetText().strip()
    finally:
        clipboard.Close()
    return text if is_web_address(text) and text.lower().startswith("https://") else ""


def _file_lines(path: Path) -> list[str]:
    """The file's own facts: where it is, its kind and size, and its tags."""
    from quill.core.podcasts.local_tags import read_tags

    lines = [f"File: {path.name}", f"Folder: {path.parent}"]
    suffix = path.suffix.lstrip(".").upper()
    if suffix:
        lines.append(f"Format: {suffix}")
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    if size:
        lines.append(f"Size: {size / 1_048_576:.1f} MB")
    tags = read_tags(path)
    if tags.title:
        lines.append(f"Tag title: {tags.title}")
    if tags.artist:
        lines.append(f"Artist: {tags.artist}")
    if tags.album:
        lines.append(f"Album: {tags.album}")
    return lines


def _audio_lines(path: Path) -> list[str]:
    """File Info's bit rate, sample rate and channels, when the file says."""
    from quill.core.media.audio_facts import fact_lines, read_audio_facts

    try:
        return fact_lines(read_audio_facts(path))
    except Exception:  # noqa: BLE001 - a file mutagen cannot read still has its other facts
        return []
