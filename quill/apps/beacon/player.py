"""Built-in accessible media player (PRD 11.5, 11.6, Phase 3).

A small wx frame with a chapter list, a transcript view, and time-point
capture. Keyboard-first: Space play/pause, the skip buttons, Add Time Point,
and Ctrl+Shift+Period and Ctrl+Shift+Comma for the next and previous chapter --
Quill Radio's chapter keys, from anywhere in the window (FUX-14, 2026-11-23;
the N/P this docstring promised were never bound, and plain letters would have
taken type-ahead from the chapter list). Every control has an accessible name;
the status line announces chapter and time (PRD 18.4, A11Y-013).

Playback goes through the family's shared audio layer
(:mod:`quill.ui.audio.audio_engine`) -- the same ``AudioEngine`` protocol
Radio, Cast, and Audio Studio use, with the default wx.media/WMP backend and
the opt-in libmpv backend (gapless, exact seeking, output-device routing) for
free. The UI is built so it constructs and runs even when no backend is
available (it announces "media backend unavailable" rather than crashing).
"""

from __future__ import annotations

import wx

from quill.apps.beacon import capture, media
from quill.apps.beacon.announce import Announcer
from quill.core.structure_landing import describe_boundary, describe_landing
from quill.ui.audio.audio_engine import AudioEngine, create_engine
from quill.ui.dpi import dip_size

#: Previous Chapter more than this far into a chapter restarts it, as in Radio,
#: Cast and the Media Player.
_CHAPTER_RESTART_MS = 3000


def chapter_step_target(starts: list[int], position_ms: int, direction: int) -> int | None:
    """The chapter index Next (1) or Previous (-1) goes to, or None past an end.

    Previous restarts the chapter the playhead is in, unless it is within the
    first three seconds of it, when it goes to the one before -- or, in the
    first chapter, says it is the first rather than replaying it.
    """
    current = -1
    for index, start in enumerate(starts):
        if start <= position_ms:
            current = index
    if direction > 0:
        return current + 1 if current + 1 < len(starts) else None
    if current < 0:
        return 0 if starts else None
    if position_ms - starts[current] > _CHAPTER_RESTART_MS:
        return current
    return current - 1 if current > 0 else None


def chapter_key_direction(key_code: int, *, ctrl: bool, shift: bool, alt: bool) -> int:
    """1 for Ctrl+Shift+Period, -1 for Ctrl+Shift+Comma, 0 for anything else.

    Shifted, the period and comma keys report ``>`` and ``<`` on some layouts,
    so both spellings count.
    """
    if not (ctrl and shift) or alt:
        return 0
    if key_code in (ord("."), ord(">")):
        return 1
    if key_code in (ord(","), ord("<")):
        return -1
    return 0


def space_plays(key_code: int, *, ctrl: bool, shift: bool, alt: bool, focus: object) -> bool:
    """Whether a plain Space is the window's play/pause key (#3212).

    "Press Space to play" is said with focus on the chapter list, where Space
    did nothing. It plays from anywhere except where Space already means
    something: a button or check box presses, an editable field types.
    """
    if key_code != wx.WXK_SPACE or ctrl or shift or alt:
        return False
    if isinstance(focus, (wx.AnyButton, wx.CheckBox, wx.RadioButton)):
        return False
    if isinstance(focus, wx.TextCtrl) and focus.IsEditable():
        return False
    return True


def _name(ctrl: wx.Control, name: str) -> None:
    ctrl.SetName(name)


class PlayerFrame(wx.Frame):
    """Accessible player for one episode beacon."""

    def __init__(self, parent, store, beacon_id: str):
        super().__init__(parent, title="QuillBeacon Player", size=dip_size(parent, 640, 560))
        self.store = store
        self.beacon_id = beacon_id
        self.beacon = store.get_beacon(beacon_id)
        self.resource = store.get_resource(self.beacon.resource_id) if self.beacon else None
        self.announcer = Announcer(self)
        self.chapters: list = []
        self._skip_ms = 15000
        # The forward button says 30 seconds, and skipped 15 until 2026-11-23.
        self._forward_ms = 30000
        self.engine: AudioEngine | None = None
        self._length_ms = 0
        self._timer = wx.Timer(self)

        self._build()
        # F1 context help (GATE-BEACON-HELP): a frame is wrapped by no
        # dialog-contract show path, so it binds the family hook itself.
        from quill.ui.app_context_help import install as _install_f1

        _install_f1(self)
        self._load_chapters()
        self._refresh_chapter_list()
        self.Bind(wx.EVT_TIMER, self._on_timer)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self._timer.Start(500)
        self.announcer.say("Player ready. Press Space to play.", "normal")

    def _build(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        self.title_lbl = wx.StaticText(self, label="Episode")
        self.title_lbl.SetLabel(self.beacon.title if self.beacon else "")
        _name(self.title_lbl, "Now playing episode title")
        root.Add(self.title_lbl, 0, wx.ALL, 8)

        # Playback goes through the shared audio engine (a hidden control --
        # audio only). It resolves libmpv when available, else wx.media/WMP,
        # and reports readiness via _on_loaded (which seeks to a saved point).
        self.engine = create_engine(
            self,
            on_loaded=self._on_loaded,
            on_finished=self._on_finished,
            on_error=self._on_error,
        )
        if self.engine is None:
            self.status = wx.StaticText(self, label="Media backend unavailable.")
            _name(self.status, "Media backend unavailable")
            root.Add(self.status, 0, wx.ALL, 8)
        else:
            url = self.resource.primary_uri if self.resource else ""
            if url:
                self.engine.load(url)

        # Transport
        transport = wx.BoxSizer(wx.HORIZONTAL)
        self.play_btn = wx.Button(self, label="&Play")
        _name(self.play_btn, "Play or pause")
        self.play_btn.SetHelpText(
            "Play the episode, or pause it if it is playing. The change is announced."
        )
        self.back_btn = wx.Button(self, label="<< &15s")
        _name(self.back_btn, "Skip back 15 seconds")
        self.back_btn.SetHelpText("Jump back 15 seconds and announce the new position.")
        self.fwd_btn = wx.Button(self, label="&30s >>")
        _name(self.fwd_btn, "Skip forward 30 seconds")
        self.fwd_btn.SetHelpText("Jump forward 30 seconds and announce the new position.")
        self.add_point_btn = wx.Button(self, label="&Add Time Point")
        _name(self.add_point_btn, "Add a time-point bookmark at the current position")
        self.add_point_btn.SetHelpText(
            "Save a time-point bookmark at the current position, tagged "
            "timepoint and filed under the current chapter when there is "
            "one. It appears in the main bookmarks list."
        )
        for b, h in (
            (self.play_btn, self._on_play),
            (self.back_btn, self._on_back),
            (self.fwd_btn, self._on_fwd),
            (self.add_point_btn, self._on_add_point),
        ):
            b.Bind(wx.EVT_BUTTON, h)
            transport.Add(b, 0, wx.RIGHT, 6)
        root.Add(transport, 0, wx.ALL, 8)

        # Status line (time / duration / chapter)
        self.time_lbl = wx.StaticText(self, label="0:00 / 0:00")
        _name(self.time_lbl, "Current time and duration")
        root.Add(self.time_lbl, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Chapters
        ch_lbl = wx.StaticText(self, label="&Chapters")
        root.Add(ch_lbl, 0, wx.LEFT | wx.RIGHT, 8)
        self.chapter_list = wx.ListBox(self, style=wx.LB_SINGLE)
        _name(self.chapter_list, "Chapters")
        self.chapter_list.SetHelpText(
            "The episode's chapters with their start times, when the feed "
            "supplies them. Selecting a chapter jumps playback to its "
            "start. From anywhere in the window, Ctrl+Shift+Period goes to "
            "the next chapter and Ctrl+Shift+Comma to the previous one."
        )
        self.chapter_list.Bind(wx.EVT_LISTBOX, self._on_chapter_select)
        root.Add(self.chapter_list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        # Transcript
        tr_lbl = wx.StaticText(self, label="&Transcript")
        root.Add(tr_lbl, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.transcript = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        _name(self.transcript, "Episode transcript")
        self.transcript.SetHelpText(
            "The episode's transcript as read-only text, when one is available. Empty otherwise."
        )
        root.Add(self.transcript, 1, wx.EXPAND | wx.ALL, 8)

        self.SetSizer(root)
        self.chapter_list.SetFocus()

    def _load_chapters(self) -> None:
        """Show saved chapters now; fetch missing ones off the UI thread (#3207).

        The fetch used to run here, in the constructor, so a slow chapters
        server froze the window before it was even shown, and a failure was
        swallowed in silence. Now the window opens at once and the result --
        or the reason there is none -- arrives through ``wx.CallAfter``.
        """
        if not self.resource:
            return
        self.chapters = self.store.chapters_for(self.resource.resource_id)
        url = "" if self.chapters else (self.resource.metadata or {}).get("chapters_url", "")
        if not url:
            return
        from quill.ui.update_download import thread_submit

        resource_id = self.resource.resource_id

        def work(**_kwargs):
            from quill.apps.beacon import feeds

            return feeds.fetch_chapters(url, resource_id)

        thread_submit(
            "beacon-chapters",
            work,
            on_success=lambda _name, found: wx.CallAfter(self._chapters_arrived, found),
            on_failure=lambda _name, error: wx.CallAfter(self._chapters_failed, error),
        )

    def _chapters_arrived(self, found) -> None:
        if not self or self.chapters:  # closed meanwhile, or saved chapters already shown
            return
        self.chapters = list(found or [])
        for ch in self.chapters:
            self.store.put_chapter(ch)
        self._refresh_chapter_list()
        if self.chapters:
            count = len(self.chapters)
            self.announcer.say(f"{count} chapter{'' if count == 1 else 's'} loaded.", "normal")

    def _chapters_failed(self, _error) -> None:
        if not self:  # the window closed before the answer came back
            return
        self.announcer.say("Could not load this episode's chapters.", problem="error")

    def _refresh_chapter_list(self) -> None:
        self.chapter_list.Clear()
        for ch in self.chapters:
            self.chapter_list.Append(f"{media.fmt_time(ch.start_ms)}  {ch.title}", ch)

    # -- transport ------------------------------------------------------------

    def _on_play(self, _e=None) -> None:
        if not self.engine:
            self.announcer.say("Media backend unavailable", problem="error")
            return
        if self.engine.is_playing():
            self.engine.pause()
            self.announcer.say("Paused")
        else:
            self.engine.play()
            self.announcer.say("Playing")

    def _on_back(self, _e=None) -> None:
        self._seek_delta(-self._skip_ms)

    def _on_fwd(self, _e=None) -> None:
        self._seek_delta(self._forward_ms)

    def _on_char_hook(self, event) -> None:
        direction = chapter_key_direction(
            event.GetKeyCode(),
            ctrl=event.ControlDown(),
            shift=event.ShiftDown(),
            alt=event.AltDown(),
        )
        if direction:
            self._step_chapter(direction)
            return
        if space_plays(
            event.GetKeyCode(),
            ctrl=event.ControlDown(),
            shift=event.ShiftDown(),
            alt=event.AltDown(),
            focus=wx.Window.FindFocus(),
        ):
            self._on_play()
            return
        event.Skip()

    def _step_chapter(self, direction: int) -> None:
        """Next or Previous Chapter, said once with its place (FUX-14)."""
        if not self.engine:
            self.announcer.say("Media backend unavailable", problem="error")
            return
        if not self.chapters:
            self.announcer.say("This episode has no chapters.")
            return
        target = chapter_step_target(
            [ch.start_ms for ch in self.chapters], self.engine.position_ms(), direction
        )
        if target is None:
            self.announcer.say(describe_boundary("chapter", forward=direction > 0))
            return
        chapter = self.chapters[target]
        self.engine.seek(chapter.start_ms)
        if self.chapter_list.GetSelection() != target:
            self.chapter_list.SetSelection(target)
            if self.chapter_list.HasFocus():
                return  # the reader says the row the list moved to; once is enough
        self.announcer.say(describe_landing("chapter", chapter.title, target, len(self.chapters)))

    def _seek_delta(self, delta_ms: int) -> None:
        if not self.engine:
            return
        pos = self.engine.position_ms() + delta_ms
        length = self.engine.length_ms() or self._length_ms
        pos = max(0, min(pos, length) if length else pos)  # unknown length: do not clamp to 0
        self.engine.seek(pos)
        self.announcer.say(media.fmt_time(pos), "verbose")

    def _on_chapter_select(self, _e) -> None:
        sel = self.chapter_list.GetSelection()
        if sel < 0 or not self.engine:
            return
        ch = self.chapter_list.GetClientData(sel)
        self.engine.seek(ch.start_ms)
        self.announcer.say(f"Chapter: {ch.title}, {media.fmt_time(ch.start_ms)}")

    def _on_add_point(self, _e=None) -> None:
        if not self.resource:
            return
        pos = self.engine.position_ms() if self.engine else 0
        ch = self._chapter_at(pos)
        beacon, res = capture.capture(
            self.resource.primary_uri,
            title=f"Time point at {media.fmt_time(pos)}",
            tags=["timepoint", "podcast"],
            capture_source="player",
            media_start_ms=pos,
        )
        res.type = "timePoint"
        res.canonical_id = f"{self.resource.canonical_id}@{pos}"
        if ch:
            beacon.collections = [ch.title] if ch.title else []
        self.store.put_beacon(beacon, resource=res)
        self.announcer.say(f"Time point saved at {media.fmt_time(pos)}")

    def _chapter_at(self, ms: int):
        last = None
        for ch in self.chapters:
            if ch.start_ms <= ms:
                last = ch
            else:
                break
        return last

    def _on_timer(self, _e) -> None:
        if not self.engine:
            return
        pos = self.engine.position_ms()
        length = self.engine.length_ms() or self._length_ms
        self.time_lbl.SetLabel(f"{media.fmt_time(pos)} / {media.fmt_time(length)}")

    def _on_loaded(self, length_ms: int) -> None:
        """The shared engine reports readiness; seek to any saved time point."""
        self._length_ms = length_ms
        if self.engine and self.beacon and self.beacon.locations:
            start = self.beacon.locations[0].media_start_ms
            if start:
                self.engine.seek(start)
                self.announcer.say(f"Resumed at {media.fmt_time(start)}", "normal")

    def _on_finished(self) -> None:
        self.announcer.say("Finished", "normal")

    def _on_error(self, message: str) -> None:
        self.announcer.say(message, "normal")

    def _on_close(self, _e) -> None:
        self._timer.Stop()
        if self.engine:
            self.engine.close()
        self.Destroy()
