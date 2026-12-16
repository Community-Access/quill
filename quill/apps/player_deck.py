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

from quill.apps.player_navigation import PlayerNavigationMixin
from quill.core.media.player_playlist import DEFAULT_BOOK_MINUTES, counts_as_book

__all__ = ["BOOK_MINUTES_KEY", "PlayerDeckMixin"]

#: The preference that decides what counts as a book (player.md 16.4).
BOOK_MINUTES_KEY = "book_minutes"

_DECK_HELP = (
    "The Deck: the player itself. Its name is what is playing and its value "
    "is where you are. Left and Right go back and forward 5 seconds, Shift "
    "with them 30; Up and Down change the volume; Home goes to the start and "
    "End to the last 10 seconds; the digits 0 to 9 jump to that tenth of the "
    "item; Space plays and pauses; Enter says where you are. X plays (and "
    "restarts a short track), C pauses, V stops, Z and B are the previous "
    "and next track. Shift+V fades for two seconds and stops. Ctrl+Left or "
    "Ctrl+Right skips by your chosen amount. "
    "Use Shift with a bracket to change it. Ctrl+Shift+T says the time left "
    "at this speed. Left and right brackets mark a clip. Alt with a bracket "
    "extends the range by a quarter second. P previews. Ctrl+Alt+Shift+M saves "
    "a new clip. Alt+Shift+C opens Clips. Press F1 again for the keyboard reference."
)


class PlayerDeckMixin(PlayerNavigationMixin):
    """The Deck, its jumps and reports, and the window-level toggles."""

    frame: Any
    _player: Any
    _deck: Any = None

    # -- building ---------------------------------------------------------

    def _build_deck(self, parent: Any, sizer: Any) -> None:
        import wx

        from quill.ui.media.player_deck import PlayerDeck

        self._deck = PlayerDeck(parent, describe=self._deck_describe)
        self._deck.SetHelpText(_DECK_HELP)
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
        """(name, value) for the screen reader: the item, and where it is."""
        if not self._player.has_media():
            return "Deck", "Nothing open"
        name = self._deck_title() or "Deck"
        chapters = getattr(self, "_chapters", [])
        if chapters:
            chapter = self._chapter_title_at(self._player.playhead_ms())
            if chapter and chapter != name:
                name = f"{name}, {chapter}"
        state = "playing" if self._player.is_playing() else "paused"
        return name, f"{self._winamp_position_text()}, {state}"

    def _refresh_deck(self) -> None:
        if self._deck is not None:
            self._deck.refresh_face()

    # -- the book rule (X restarts only what is short) --------------------

    def _book_minutes(self) -> int:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        raw = read_device_pref(MEDIA_PLAYER_PREFS, BOOK_MINUTES_KEY)
        try:
            return max(1, int(raw))
        except ValueError:
            return DEFAULT_BOOK_MINUTES

    def _set_book_minutes(self, minutes: int) -> None:
        """Preferences changed the book length: keep it, and say the new rule."""
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        save_device_pref(MEDIA_PLAYER_PREFS, BOOK_MINUTES_KEY, str(int(minutes)))
        self._skip_control_key = None
        self._announce(f"Items longer than {int(minutes)} minutes are books.")

    def _playing_a_book(self) -> bool:
        from quill.core.media.listening_item import ListeningItem

        item = getattr(self._player, "item", None)
        if isinstance(item, ListeningItem):
            return item.is_book(
                self._player.length_ms(),
                self._book_minutes(),
                chapters=bool(self._player._chapters),
            )
        book_path = getattr(self, "_book_path", None)
        return counts_as_book(
            length_ms=self._player.length_ms(),
            threshold_minutes=self._book_minutes(),
            has_chapters=bool(getattr(self, "_chapters", [])),
            suffix=Path(book_path).suffix if book_path else "",
            whole_book=bool(getattr(self, "_whole_book", False)),
        )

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
        text = self._winamp_position_text()
        self._announce(f"{prefix}{text}" if prefix else text)

    def _deck_to_start(self) -> None:
        self._deck_jump(0, "Start, ")

    def _deck_to_end(self) -> None:
        self._deck_jump(max(0, self._player.length_ms() - 10_000))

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
        tail = getattr(self, "_up_next_tail", lambda: "")()
        if tail:  # "Then: The Storm, and 3 more queued" (player.md 10.3)
            parts.append(tail)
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
        self._open_address(url)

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
        elif "://" in key:
            lines.append(f"Address: {key}")
        chapters = getattr(self, "_chapters", [])
        if chapters:
            lines.append(f"Chapters: {len(chapters)}")
        if getattr(self, "_sound_state", None) is not None:
            if sound := self._row_sound(self._sound_path()).status():
                lines.append(f"Remembered: {sound}")
            lines.append(f"Speed: {player.current_speed():g}x, volume {player.volume()}")
            if self._pitch:
                lines.append(f"Pitch: {self._pitch:+d} semitones")
        lines.append(f"Effects: {self._effects_summary()}")
        lines.append(f"Engine: {'libmpv' if player.supports_dsp() else 'wx.media'}")
        return "\n".join(lines)

    def _effects_summary(self) -> str:
        if getattr(self, "_sound_state", None) is not None:
            if not self._player.supports_dsp():
                return "unavailable on this playback engine"
            source = f" ({self._chain_source})" if self._chain_source else ""
            return self._live_chain.describe(getattr(self, "_plugin_labels", None)) + source
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return "none"
        settings = panel.settings()
        on = []
        if settings.equalizer is not None and not settings.equalizer.is_flat:
            on.append("equalizer")
        if settings.boost_db:
            on.append(f"volume boost {settings.boost_db:g} dB")
        if settings.normalize:
            on.append("normalize loudness")
        if settings.skip_silence:
            on.append("skip silence")
        return ", ".join(on) or "none"

    def _on_file_info(self, _event: Any = None) -> None:
        """Alt+3, as in Winamp: what is playing, as text you can review and copy."""
        self._show_track_report(self._file_info_text(), self._tag_target())

    def _show_track_report(self, text: str, target: Path | None) -> None:
        import wx

        from quill.core.speech.audio_tag_patch import FORMATS
        from quill.ui.media.player_info_dialog import PlayerInfoDialog

        if target is not None and target.suffix.lower() not in FORMATS:
            target = None
        report = PlayerInfoDialog(
            self.frame,
            None,
            title="File Info",
            text=text,
            field_label="File &information:",
            edit_tags=target is not None,
        )
        try:
            answer = self._show_modal_dialog(report.dialog, "File Info")
        finally:
            report.close()
        if target and answer == wx.ID_EDIT:
            self._edit_player_tags([target])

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
            playing = self._playlist_index
            view.Focus(playing if 0 <= playing < view.GetItemCount() else 0)
        view.SetFocus()

    def _set_playlist_shown(self, shown: bool) -> None:
        view = self._playlist_view
        view.Show(shown)
        item_id = getattr(self, "_playlist_toggle_id", None)
        bar = self.frame.GetMenuBar()
        if item_id is not None and bar is not None:
            bar.Check(int(item_id), shown)
        self._main_panel.Layout()

    def _on_toggle_effects(self, _event: Any = None) -> None:
        """Alt+G opens the ordered chain. The ten sliders remain on the Audio tab."""
        self._edit_effects(self._sound_path())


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
