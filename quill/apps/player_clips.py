"""Keep a passage with the Deck's brackets. Preview is scoped to a single load."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.core.media.clips import Clip
    from quill.core.media.player_clips import PlayerMarks


@dataclass(slots=True)
class _Preview:
    item: Any
    start: int
    end: int
    back: int
    deadline: float
    landed: bool = False


class PlayerClipMixin:
    _marks: PlayerMarks | None = None
    _clip_preview: _Preview | None = None
    _clip_clock: Any = None
    _making_clip = False

    def _clip_menu(self, parent: Any) -> None:
        import wx

        menu = wx.Menu()

        def add(label: str, run: Any) -> None:
            item = wx.NewIdRef()
            menu.Append(item, label)
            self._keep_menu_ids(item)
            self.frame.Bind(wx.EVT_MENU, lambda _e: run(), id=item)

        add("Mark &Start", lambda: self._mark_clip("start"))
        add("Mark &End", lambda: self._mark_clip("end"))
        add("&Preview Clip", self._play_clip)
        add("&Make Clip...\tCtrl+Alt+Shift+M", self._make_clip)
        add("&Clips...\tAlt+Shift+C", self._list_clips)
        parent.AppendSubMenu(menu, "Cli&ps")

    def _clip_keys(self, event: Any, code: int, ctrl: bool, shift: bool, alt: bool) -> bool:
        if ctrl and alt and shift and code == ord("M"):
            self._make_clip()
            return True
        if alt and shift and not ctrl and code == ord("C"):
            self._list_clips()
            return True
        char = getattr(event, "GetUnicodeKey", lambda: 0)()
        if char not in (91, 93):
            char = code
        bracket = char in (91, 93)
        if shift or (not bracket and code != ord("P")):
            return False
        if not self._winamp_on_deck() or self._winamp_focus_is_text_entry():
            return False
        if bracket and (not ctrl or alt):
            # On AltGr layouts Ctrl+Alt types the bracket itself.
            edge = "start" if char == 91 else "end"
            self._mark_clip(edge, nudge=alt and not ctrl)
            return True
        if not (ctrl or alt):
            self._play_clip()
            return True
        return False

    def _current_marks(self) -> PlayerMarks:
        from quill.core.media.player_clips import PlayerMarks

        panel = self._player
        item = getattr(panel, "item", None)
        if not item or not item.local or not panel.has_media() or panel.awaiting_audio:
            raise ValueError("Play a local file before marking or opening clips.")
        path = Path(item.path)
        duration = panel.length_ms()
        if self._marks is None or self._marks.path != path or self._marks.duration != duration:
            self._marks = PlayerMarks(path, duration)
        return self._marks

    def _mark_clip(self, edge: str, *, nudge: bool = False) -> None:
        try:
            state = self._current_marks()
            if nudge:
                text = state.move(edge, -250 if edge == "start" else 250)
            else:
                text = state.mark(edge, self._player.playhead_ms())
        except ValueError as exc:
            text = str(exc)
        self._announce(text)

    def _play_clip(self, clip: Clip | None = None) -> None:
        from quill.core.media.player_chapters import time_words

        if self._clip_preview:
            self._finish_clip("Preview stopped.")
            if clip is None:
                return
        try:
            state = self._current_marks()
            part = state.range_for(clip or state.selection())
        except ValueError as error:
            self._announce(str(error))
            return
        panel = self._player
        self._save_resume()
        now = _Preview(panel.item, part.start_ms, part.end_ms, panel.playhead_ms(), monotonic() + 2)
        panel.seek_to(part.start_ms, announce=False)
        panel.play()
        self._clip_preview = now
        self._announce(f"Previewing {part.label}, {time_words(part.duration_ms)}.")
        self._schedule_clip(now, 20)

    def _schedule_clip(self, preview: _Preview, ms: int) -> None:
        import wx

        try:
            self._clip_clock = wx.CallLater(ms, self._check_clip, preview)
            if self._clip_clock.IsRunning() is False:
                self._finish_clip("The preview clock did not start. Returned to your position.")
        except RuntimeError:
            self._finish_clip("Preview stopped. Returned to your position.")

    def _check_clip(self, preview: _Preview) -> None:
        if self._clip_preview is not preview:
            return
        self._clip_clock = None
        panel = self._player
        if panel.item is not preview.item or not panel.has_media():
            self._drop_clip()
            return
        here = panel.playhead_ms()
        if preview.start <= here < preview.end:
            preview.landed = True
        if not preview.landed:
            # An async seek may still report the place we just left.
            if monotonic() >= preview.deadline:
                self._finish_clip("Could not reach the clip. Returned to your position.")
                return
        elif here >= preview.end:
            self._finish_clip()
            return
        speed = max(0.1, panel.current_speed())
        self._schedule_clip(preview, max(8, min(50, round((preview.end - here) / speed))))

    def _drop_clip(self) -> None:
        self._clip_preview = None
        if self._clip_clock is not None:
            self._clip_clock.Stop()
            self._clip_clock = None

    def _finish_clip(self, message: str = "End of clip. Returned to your position.") -> None:
        preview = self._clip_preview
        self._drop_clip()
        if preview and self._player.item is preview.item:
            self._player.pause()
            self._player.seek_to(preview.back, announce=False)
            self._announce(message)

    def _make_clip(self) -> None:
        import wx

        from quill.core.media.player_clip_export import make_clip
        from quill.core.media.player_clips import PlayerClips
        from quill.core.paths import app_data_dir

        if self._making_clip:
            self._announce("A clip is already being saved.")
            return
        try:
            state = self._current_marks()
            state.selection()
        except ValueError as error:
            self._announce(str(error))
            return
        source = state.path
        item = self._player.item
        suffix = source.suffix
        with wx.FileDialog(
            self.frame,
            "Make Clip",
            defaultDir=str(source.parent),
            defaultFile=f"{source.stem} clip{suffix}",
            wildcard=f"Same format (*{suffix})|*{suffix}",
            style=wx.FD_SAVE,
        ) as dialog:
            if self._show_modal_dialog(dialog, "Make Clip") != wx.ID_OK:
                self._announce("Clip save cancelled.")
                return
            path = Path(dialog.GetPath())
        if self._player.item is not item:
            self._announce("The track changed. Mark the new clip first.")
            return
        if not path.suffix:
            path = path.with_suffix(suffix)
        try:
            clip = state.selection(path.stem)
            audio = self._clip_track()
        except (OSError, RuntimeError, ValueError) as error:
            self._announce(str(error))
            return
        library = PlayerClips(app_data_dir())
        self._making_clip = True
        self._announce(f"Saving {path.name}.")

        def saved(_op: Any, result: Any) -> None:
            self._making_clip = False
            self._announce(result.message())

        def failed(_op: Any, error: BaseException) -> None:
            self._making_clip = False
            self._announce(f"Could not save the clip. {error}")

        try:
            self._task_manager.submit(
                "player-make-clip",
                lambda **_: make_clip(state, clip, path, library, audio=audio),
                on_success=saved,
                on_failure=failed,
                safe_to_cancel=False,
            )
        except RuntimeError as error:
            failed(None, error)

    def _clip_track(self) -> int:
        from quill.core.media.player_tracks import clip_index

        return clip_index(getattr(self._player._engine, "_mpv", None))

    def _list_clips(self) -> None:
        import wx

        from quill.core.media.player_clips import PlayerClips
        from quill.core.paths import app_data_dir
        from quill.ui.media.player_clips_dialog import PlayerClipsDialog

        try:
            path = self._current_marks().path
            shelf = PlayerClips(app_data_dir())
            rows = shelf.for_file(path)
        except (OSError, ValueError) as error:
            self._announce(str(error))
            return
        if not rows:
            self._announce("No clips for this file. Mark a passage and choose Make Clip.")
            return
        with PlayerClipsDialog(self, path, shelf, rows) as dialog:
            if self._show_modal_dialog(dialog, "Clips") == wx.ID_OK:
                selected = dialog.selected()
                if selected:
                    self._play_clip(selected)
