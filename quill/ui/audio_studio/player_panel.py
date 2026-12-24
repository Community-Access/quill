"""The Audio Studio's chapter-aware player panel.

Ported from ChapterForge's PlayerPanel (MIT) onto QUILL's engine: transport,
chapters, and position and volume sliders with spoken names of their own
(neither has a label, so Windows would name both after "Speed:").

``labels`` lets a host give the buttons other access keys, by button name
(``player.play``, ``player.pause``, ``player.mute``, ``player.unmute`` and the
rest), because the panel's letters must not take a letter from the host's own
menu bar (GATE-15): the QUILL Player's are in
:mod:`quill.ui.media.player_access_keys`.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping

import wx

from quill.core.audio_studio.book_prefs import BookPrefs
from quill.core.i18n import _
from quill.core.media.speed_scale import list_speeds
from quill.core.speech.chapter_io import format_timestamp
from quill.core.speech.chapters import Chapter
from quill.ui.audio.audio_engine import AudioEngine, create_engine
from quill.ui.audio_studio.pages_base import set_accessible_name
from quill.ui.audio_studio.player_speed import PLAYBACK_RATES, PlayerSpeedMixin
from quill.ui.audio_studio.player_volume import PlayerVolumeMixin
from quill.ui.media.output_device_mixin import OutputDeviceMixin
from quill.ui.slider_keys import bind_up_means_more
from quill.ui.spoken_name import set_spoken_name

_log = logging.getLogger(__name__)

_TICK_MS = 500  # position slider refresh cadence

__all__ = ["PLAYBACK_RATES", "PlayerPanel"]  # the speeds: quill.ui.audio_studio.player_speed


def _rate_label(rate: float) -> str:
    """``1.5`` -> ``1.5x``, ``2.0`` -> ``2x``. Read aloud, so no stray zero."""
    return f"{float(rate):g}x"


class PlayerPanel(OutputDeviceMixin, PlayerVolumeMixin, PlayerSpeedMixin, wx.Panel):
    """Chapter-aware transport controls over one loaded audio file."""

    def __init__(
        self,
        parent: wx.Window,
        *,
        announce: Callable[[str], None] | None = None,
        skip_step_ms: int = 10_000,
        on_volume: Callable[[int], None] | None = None,
        on_mute: Callable[[bool], None] | None = None,
        on_finished: Callable[[], None] | None = None,
        on_tick: Callable[[], None] | None = None,
        output_device: str = "",
        labels: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(parent)
        self.SetName(_("Player"))
        self._labels = dict(labels or {})
        self._announce_fn = announce
        self._on_volume_cb = on_volume
        self._on_mute_cb = on_mute
        self._on_finished_cb = on_finished
        # Called on every playback tick. The Chapter Workbench uses it to stop
        # a chapter preview at the chapter's end, which is why previewing
        # costs no second wx.Timer.
        self._on_tick_cb = on_tick
        self._skip_step_ms = max(1_000, int(skip_step_ms))
        self._chapters: list[Chapter] = []
        self._length_ms = 0
        self._loaded = False
        self._announced_chapter = -1
        self._muted = False
        self._pre_mute_volume = 100
        #: The sound card this panel plays through ("" = whatever Windows
        #: gives the app). Handed to the engine at construction so the
        #: first book of a session already plays where the last one did.
        self._output_device = (output_device or "").strip()
        self._engine: AudioEngine | None = create_engine(
            self,
            on_loaded=self._on_engine_loaded,
            on_finished=self._on_engine_finished,
            on_error=self._on_engine_error,
            audio_device=self._output_device,
        )

        sizer = wx.BoxSizer(wx.VERTICAL)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._play_btn = self._button(
            row,
            _("&Play"),
            self._on_play_pause,
            "player.play",
            help_text=(
                "Starts playback, or pauses it in place; the label follows the "
                "state. The system Play/Pause media key does the same while a "
                "book is open."
            ),
        )
        self._stop_btn = self._button(
            row,
            _("S&top"),
            self._on_stop,
            "player.stop",
            help_text="Stops playback where it is; Play picks up from the same position.",
        )
        self._prev_btn = self._button(
            row,
            _("Pre&vious chapter"),
            self._on_prev,
            "player.prev",
            help_text=(
                "Jumps to the start of the previous chapter -- or of this one, "
                "when more than a few seconds of it have already played."
            ),
        )
        self._next_btn = self._button(
            row,
            _("Ne&xt chapter"),
            self._on_next,
            "player.next",
            help_text="Jumps to the start of the next chapter and says which one it is.",
        )
        self._rew_btn = self._button(
            row,
            _("Re&wind"),
            self._on_rewind,
            "player.rewind",
            help_text="Skips back ten seconds and announces the new position.",
        )
        self._fwd_btn = self._button(
            row,
            _("&Forward"),
            self._on_forward,
            "player.forward",
            help_text="Skips ahead ten seconds and announces the new position.",
        )
        self._where_btn = self._button(
            row,
            _("Where am &I?"),
            self._on_where_am_i,
            "player.where_am_i",
            help_text=(
                "Speaks the audible glance: which chapter of how many, how far "
                "into it and how much of it is left, and the position and time "
                "remaining in the whole book. Playback keeps going."
            ),
        )
        row.Add(wx.StaticText(self, label=_("Spee&d:")), 0, wx.ALIGN_CENTER_VERTICAL)
        from quill.ui.speed_prefs import fastest

        #: The speeds this choice lists, in order: the scale up to the family's
        #: Fastest speed, read once when the panel is built.
        self._rates: tuple[float, ...] = list_speeds(fastest())
        self._rate = wx.Choice(self, choices=[_rate_label(r) for r in self._rates])
        set_spoken_name(self._rate, _("Playback speed"))
        self._rate.SetHelpText(
            "How fast the book plays without changing pitch: quarter steps from "
            "0.25x to 5x, then whole numbers up to your Fastest speed (Preferences, "
            "Fastest Speed...); 1x is as recorded. Faster gets you through a "
            "long book; slower makes a fast reader followable, and 0.75x is the "
            "one to use when you are listening for exactly where a sentence "
            "starts. Listening only -- the file is not changed."
        )
        self._rate.SetSelection(self._rates.index(1.0))
        self._rate.Bind(wx.EVT_CHOICE, lambda _e: self._on_rate())
        row.Add(self._rate, 0, wx.LEFT, 6)
        sizer.Add(row, 0, wx.LEFT | wx.TOP, 8)

        slider_row = wx.BoxSizer(wx.HORIZONTAL)
        self._position = wx.Slider(self, minValue=0, maxValue=1000)
        set_accessible_name(self._position, _("Position"))
        set_spoken_name(self._position, _("Position"))
        self._position.SetHelpText(
            "The playhead's position in the whole book, in milliseconds; "
            "moving it seeks there. The arrow keys nudge it, and the status "
            "line below speaks the position in human time."
        )
        self._position.Bind(wx.EVT_SLIDER, self._on_slider)
        # The tick leaves a focused slider alone, so arriving on it catches up.
        self._position.Bind(wx.EVT_SET_FOCUS, self._on_position_focus)
        # Up is forward (family rule, 2026-09-28); Home is the start and End the
        # end of the track, because a position is a timeline, not a level.
        bind_up_means_more(self._position, timeline=True)
        slider_row.Add(self._position, 3, wx.EXPAND | wx.RIGHT, 8)
        self._volume = wx.Slider(self, value=100, minValue=0, maxValue=100)
        set_accessible_name(self._volume, _("Volume"))
        set_spoken_name(self._volume, _("Volume"))
        self._volume.SetHelpText(
            "This book's playback volume, 0 to 100 percent, remembered per "
            "book. Home is 0 and End 100 percent. Moving it lifts mute; the "
            "system volume is untouched."
        )
        self._volume.Bind(wx.EVT_SLIDER, self._on_volume)
        bind_up_means_more(self._volume, home_is_lowest=True)  # Up louder; Home is 0
        slider_row.Add(self._volume, 1, wx.EXPAND)
        self._mute_btn = wx.Button(self, label=self._mute_label(False), name="player.mute")
        self._mute_btn.SetHelpText(
            "Silences playback without stopping it; pressing again restores "
            "the volume that was set before the mute. The mute state is "
            "remembered per book."
        )
        self._mute_btn.Bind(wx.EVT_BUTTON, lambda _e: self.toggle_mute())
        slider_row.Add(self._mute_btn, 0, wx.LEFT, 6)
        sizer.Add(slider_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

        self._status = wx.StaticText(self, label=_("No file loaded."), name="player.status")
        sizer.Add(self._status, 0, wx.ALL, 8)
        self.SetSizer(sizer)

        self._timer = wx.Timer(self)
        self._bind_clocks(self._on_tick)  # the tick, and both clocks stop on destroy
        self._sync_enabled()

    # -- public API -------------------------------------------------------------

    def load(
        self,
        path: str,
        chapters: list[Chapter],
        *,
        resume_ms: int = 0,
        book_prefs: BookPrefs | None = None,
        autoplay: bool = False,
    ) -> bool:
        """Begin loading *path*; chapter navigation uses *chapters*.

        A positive *resume_ms* parks the playhead there once loading finishes
        (paused) — the remembered listening position. When *book_prefs* is
        supplied, the remembered per-book volume (and mute state) is applied
        before the first play; an unset volume (``-1``) falls back to 100%.
        With *autoplay*, playback starts as soon as loading finishes (used to
        auto-advance to the next track in a multi-file book).
        """
        self._chapters = list(chapters)
        self._loaded = False
        self._announced_chapter = -1
        self._resume_ms = max(0, int(resume_ms))
        self._autoplay = autoplay
        if self._engine is None:
            return False
        self._apply_book_prefs(book_prefs)
        self._status.SetLabel(_("Loading {name}...").format(name=path))
        return self._engine.load(path)

    def set_chapters(self, chapters: list[Chapter]) -> None:
        """Adopt an edited chapter list without reloading the audio."""
        self._chapters = list(chapters)
        self._announced_chapter = -1

    def playhead_ms(self) -> int:
        """The current position — the anchor for split-at-playhead and retiming."""
        return self._engine.position_ms() if self._engine is not None else 0

    def length_ms(self) -> int:
        """Total media length in ms (0 until the file has loaded)."""
        return self._engine.length_ms() if self._engine is not None else 0

    def play(self) -> None:
        """Start (or resume) playback."""
        if self._engine is not None and self._loaded:
            self._engine.play()
            self._sync_play_label()
            self._timer.Start(_TICK_MS)

    def toggle(self) -> None:
        """Toggle play/pause (used by the mini-player)."""
        if self.is_playing():
            self.pause()
        else:
            self.play()

    def pause(self) -> None:
        """Pause playback, keeping the position (used by the sleep timer)."""
        if self._engine is not None and self._loaded:
            self._engine.pause()
            self._sync_play_label()

    def stop(self) -> None:
        """Stop playback and the position timer."""
        if self._engine is not None:
            self._engine.stop()
        self._timer.Stop()
        self._sync_play_label()

    def is_playing(self) -> bool:
        """True when audio is currently playing."""
        return self._engine is not None and self._engine.is_playing()

    def supports_dsp(self) -> bool:
        """True when the active engine can apply audio filters (libmpv only)."""
        return self._engine is not None and hasattr(self._engine, "set_audio_filters")

    def apply_audio_filters(self, filters: list[str]) -> bool:
        """Apply a DSP filter chain to the engine; returns False if unsupported.

        ``filters`` (:func:`quill.core.media.build_audio_filters`) reach libmpv as
        one graph; on ``wx.media`` this returns ``False`` so the caller says why.
        """
        if not self.supports_dsp():
            return False
        from quill.core.media.dsp import lavfi_chain  # one graph: libmpv refuses pan bare

        self._engine.set_audio_filters(lavfi_chain(filters))  # type: ignore[union-attr]
        return True

    def seek_to(self, ms: int, *, announce: bool = True) -> None:
        """Seek to an absolute position in ms (used by 'Go to Position').

        *announce* False is for a caller that says the landing itself -- the
        Player's arrow keys say elapsed or remaining, and a bookmark says its
        note -- so the move is spoken once, not twice (FUX-14 audit).
        """
        if self._engine is None or not self._loaded:
            return
        target = max(0, int(ms))
        self._engine.seek(target, resume=False)
        if announce:
            self._announce(format_timestamp(target))

    def current_chapter_index(self) -> int:
        """The chapter the playhead is in (-1 when no chapters loaded)."""
        return self._chapter_at(self.playhead_ms())

    def play_chapter(self, index: int) -> None:
        """Jump to chapter *index* and play it."""
        if self._engine is None or not (0 <= index < len(self._chapters)):
            return
        chapter = self._chapters[index]
        self._engine.seek(chapter.start_ms, resume=True)
        # Asked for, so always said -- even when it is the chapter already
        # latched (Previous restarting this one, or Previous on chapter 1),
        # which the playback latch below used to swallow in silence.
        self._announce_chapter(index, asked=True)
        self._sync_play_label()
        self._timer.Start(_TICK_MS)

    def shutdown(self) -> None:
        """Stop the timer and release the file (call before the dialog closes)."""
        self._timer.Stop()
        if self._engine is not None:
            self._engine.close()

    def has_media(self) -> bool:
        return self._loaded

    # -- helpers ----------------------------------------------------------------

    def _button(
        self,
        row: wx.BoxSizer,
        label: str,
        handler: Callable[[], None],
        name: str,
        *,
        help_text: str = "",
    ) -> wx.Button:
        btn = wx.Button(self, label=self._labels.get(name, label), name=name)
        if help_text:
            btn.SetHelpText(help_text)
        btn.Bind(wx.EVT_BUTTON, lambda _e: handler())
        row.Add(btn, 0, wx.RIGHT, 6)
        return btn

    def _announce(self, text: str) -> None:
        if self._announce_fn is not None:
            self._announce_fn(text)

    def _chapter_at(self, ms: int) -> int:
        for i, c in enumerate(self._chapters):
            if c.start_ms <= ms < c.end_ms:
                return i
        return len(self._chapters) - 1 if self._chapters else -1

    def _announce_chapter(self, index: int, *, asked: bool = False) -> None:
        """Say a chapter once: on a jump the person asked for (*asked*), or when
        playback crosses into a new one -- never again for the same crossing."""
        if not 0 <= index < len(self._chapters):
            return
        if index == self._announced_chapter and not asked:
            return
        self._announced_chapter = index
        c = self._chapters[index]
        # The family's landing sentence (FUX-14): name, place, and how long the
        # chapter runs in words -- "4:05" read as a position or a time of day.
        from quill.core.media import format_spoken
        from quill.core.structure_landing import describe_landing

        self._announce(
            describe_landing(
                "chapter",
                c.title,
                index,
                len(self._chapters),
                detail=f"{format_spoken(c.duration_ms)} long",
            )
        )

    def _sync_enabled(self) -> None:
        on = self._loaded and self._engine is not None
        for btn in (
            self._play_btn,
            self._stop_btn,
            self._prev_btn,
            self._next_btn,
            self._rew_btn,
            self._fwd_btn,
            self._where_btn,
        ):
            btn.Enable(on)
        self._position.Enable(on)
        self._rate.Enable(on)

    def _sync_play_label(self) -> None:
        playing = self._engine is not None and self._engine.is_playing()
        if playing:
            label = self._labels.get("player.pause", _("&Pause"))
        else:
            label = self._labels.get("player.play", _("&Play"))
        # Only on a change: this runs on every tick, and relabelling a focused
        # button twice a second is a name change the screen reader may speak.
        if self._play_btn.GetLabel() != label:
            self._play_btn.SetLabel(label)

    def _mute_label(self, muted: bool) -> str:
        if muted:
            return self._labels.get("player.unmute", _("Un&mute"))
        return self._labels.get("player.mute", _("M&ute"))

    def _update_status(self) -> None:
        pos = self.playhead_ms()
        idx = self._chapter_at(pos)
        chapter = (
            _("Chapter {num}: {title}").format(num=idx + 1, title=self._chapters[idx].title)
            if idx >= 0
            else _("No chapters")
        )
        text = _("{chapter} — {pos} of {total}").format(
            chapter=chapter,
            pos=format_timestamp(pos),
            total=format_timestamp(self._length_ms),
        )
        if self._status.GetLabel() != text:  # twice a second; most ticks change nothing
            self._status.SetLabel(text)

    # -- engine callbacks ---------------------------------------------------------

    def output_engine(self) -> object:
        """The engine playing (OutputDeviceMixin)."""
        return self._engine

    def _on_engine_loaded(self, length_ms: int) -> None:
        self._loaded = True
        self._length_ms = length_ms
        if self._chapters and length_ms > 0:
            from quill.core.speech.chapters import clamp_chapters

            self._chapters = clamp_chapters(self._chapters, length_ms)
        self._position.SetRange(0, max(1, length_ms))
        self._position.SetLineSize(5_000)  # an arrow key was 1 ms: now 5 s,
        self._position.SetPageSize(60_000)  # and Page Up/Down a minute
        self._sync_enabled()
        resume = getattr(self, "_resume_ms", 0)
        if 0 < resume < length_ms and self._engine is not None:
            self._engine.seek(resume, resume=False)
            self._position.SetValue(resume)
            self._announce(
                _("Resuming where you left off, at {pos}").format(pos=format_timestamp(resume))
            )
        elif self._chapters:
            self._announce(
                _("Loaded: {count} chapters, {total}").format(
                    count=len(self._chapters), total=format_timestamp(length_ms)
                )
            )
        else:  # one file with no chapters is a file, not a book of none
            self._announce(_("Loaded, {total}").format(total=format_timestamp(length_ms)))
        self._update_status()
        self._timer.Start(_TICK_MS)
        if getattr(self, "_autoplay", False):
            self.play()

    def _on_engine_finished(self) -> None:
        self._sync_play_label()
        self._announce(_("End of book") if self._chapters else _("End of file"))
        if self._on_finished_cb is not None:
            self._on_finished_cb()

    def _on_engine_error(self, message: str) -> None:
        self._status.SetLabel(message)
        self._announce(message)

    # -- transport ---------------------------------------------------------------

    def play_pause(self) -> None:
        """Toggle play/pause (the media-key and host-facing transport entry)."""
        if self._engine is None:
            return
        if self._engine.is_playing():
            self._engine.pause()
        else:
            self._engine.play()
            self._timer.Start(_TICK_MS)
        self._sync_play_label()

    def stop_playback(self) -> None:
        """Stop and reset the announced-chapter tracker (host-facing)."""
        if self._engine is not None:
            self._engine.stop()
            self._announced_chapter = -1
            self._sync_play_label()
            self._update_status()

    def next_chapter(self) -> None:
        """Jump to the next chapter, or announce at the last."""
        idx = self._chapter_at(self.playhead_ms())
        if idx + 1 < len(self._chapters):
            self.play_chapter(idx + 1)
        else:
            self._announce(_("This is the last chapter"))

    def previous_chapter(self) -> None:
        """Jump to the previous chapter (first-seconds rule applies)."""
        idx = self._chapter_at(self.playhead_ms())
        # Within the first seconds of a chapter, previous means the one before.
        if idx >= 0 and self.playhead_ms() - self._chapters[idx].start_ms < 3_000:
            if idx == 0:
                # Not a replay of chapter 1 said as if it moved (FUX-14).
                from quill.core.structure_landing import describe_boundary

                self._announce(describe_boundary("chapter", forward=False))
                return
            idx -= 1
        self.play_chapter(max(0, idx))

    def apply_book_prefs(self, book_prefs: BookPrefs | None) -> None:
        """Apply remembered per-book volume + mute (host-facing wrapper)."""
        self._apply_book_prefs(book_prefs)

    def _on_play_pause(self) -> None:
        self.play_pause()

    def _on_stop(self) -> None:
        self.stop_playback()

    def _on_prev(self) -> None:
        self.previous_chapter()

    def _on_next(self) -> None:
        self.next_chapter()

    def _on_where_am_i(self) -> None:
        """Speak book, chapter, position, and remaining time — the audible glance."""
        if not self._loaded:
            self._announce(_("No file loaded."))
            return
        pos = self.playhead_ms()
        idx = self._chapter_at(pos)
        parts: list[str] = []
        if idx >= 0:
            c = self._chapters[idx]
            parts.append(
                _("Chapter {num} of {total}: {title}").format(
                    num=idx + 1, total=len(self._chapters), title=c.title
                )
            )
            parts.append(
                _("{elapsed} into the chapter, {left} left in it").format(
                    elapsed=format_timestamp(pos - c.start_ms),
                    left=format_timestamp(max(0, c.end_ms - pos)),
                )
            )
        whole = _("{pos} of {total} in the book, {left} remaining")
        if not self._chapters:
            whole = _("{pos} of {total} in the file, {left} remaining")
        parts.append(
            whole.format(
                pos=format_timestamp(pos),
                total=format_timestamp(self._length_ms),
                left=format_timestamp(max(0, self._length_ms - pos)),
            )
        )
        self._announce(". ".join(parts))

    def _on_rewind(self) -> None:
        self._skip(-self._skip_step_ms)

    def _on_forward(self) -> None:
        self._skip(self._skip_step_ms)

    def _skip(self, delta_ms: int) -> None:
        if self._engine is None or not self._loaded:
            return
        target = max(0, min(self._length_ms, self.playhead_ms() + delta_ms))
        self._engine.seek(target)
        self._announce(format_timestamp(target))
        self._update_status()

    def _on_position_focus(self, event: wx.FocusEvent) -> None:
        if self._loaded:
            self._position.SetValue(min(self.playhead_ms(), self._position.GetMax()))
        event.Skip()

    def _on_slider(self, _evt: wx.Event) -> None:
        if self._engine is not None and self._loaded:
            self._engine.seek(self._position.GetValue())
            self._update_status()

    def _apply_book_prefs(self, book_prefs: BookPrefs | None) -> None:
        """Apply per-book volume + mute; with none (a next track), keep them as they are."""
        if book_prefs is None:
            vp, muted = int(self._volume.GetValue()), self._muted
        else:
            vp = book_prefs.volume_percent if book_prefs.volume_percent >= 0 else 100
            muted = bool(book_prefs.muted)
        self._volume.SetValue(vp)
        self._pre_mute_volume = vp
        self._muted = muted
        self._mute_btn.SetLabel(self._mute_label(muted))
        if self._engine is not None:
            self._engine.set_volume(0 if muted else vp)

    def _on_tick(self) -> None:
        if not self._loaded:
            return
        pos = self.playhead_ms()
        # Don't fight the user mid-drag; only follow during playback -- and not
        # while the slider has focus, where every move is a value change the
        # screen reader speaks, twice a second (owner report, 2026-12-23).
        if self._engine is not None and self._engine.is_playing():
            if not self._position.HasFocus():
                self._position.SetValue(min(pos, self._position.GetMax()))
            self._announce_chapter(self._chapter_at(pos))
        self._update_status()
        self._sync_play_label()
        if self._on_tick_cb is not None:
            self._on_tick_cb()
