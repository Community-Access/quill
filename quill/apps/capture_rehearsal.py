"""Private, temporary audio rehearsal controls for QUILL Capture (#4163).

All commands run on the UI thread. The monitor owns the inputs and output.
A menu command and its corresponding visible button use the same handler.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from typing import Any

import wx

from quill.core.capture_app_list import db_to_percent
from quill.core.demo_recording import SoundSource
from quill.core.quick_capture import build_plan
from quill.ui.spin_value import spin_value


@dataclass(frozen=True)
class _Mix:
    sources: tuple[SoundSource, ...]
    pan: Any

    def routes(self):
        # A level, position or effect edit is safe to audition. An input
        # identity, device or track change requires a new review.
        return tuple(
            replace(source, level_db=0.0, enabled=True, pan=0, processing=None, filters=())
            for source in self.sources
        )


def _monitor(callback):
    from quill.platform.windows.capture_monitor import CaptureMonitor

    return CaptureMonitor(callback)


class CaptureRehearsal:
    """A controller kept by the Capture frame, independent of recording transport."""

    def __init__(self, host, panel, label, place, button):
        self.host = host
        self.monitor = None
        self._mode = ""
        self._sample = ""
        self._sample_id = ""
        self._current = self._previous = None
        self._comparing = self._restoring = self._prompting = False
        self._enabled = True
        self._generation = 0
        self._commands = []
        self._controls = []

        def command(key, title, action, help_text):
            control = button(title.split("\t")[0].replace("&", ""), action, help_text)
            self._commands.append((key, title, action, control))
            self._controls.append(control)

        command(
            "stereo_position",
            "&Advanced stereo position…",
            self.stereo_position,
            "Place each sound source or track in the stereo field.",
        )
        command(
            "test_source",
            "&Test this source",
            self.test_source,
            "Play a test chime at the selected app's recording level and stereo position. "
            "This does not capture the app or prove that it is playing.",
        )
        command(
            "back_to_sources",
            "&Back to sources",
            lambda: host._reveal(host.app_audio),
            "Return to the selected row in Application audio.",
        )
        command(
            "play_from_start",
            "&Play from beginning",
            self.restart,
            "Restart the sample or captured excerpt. Capture cannot rewind a live app.",
        )
        command(
            "stop_rehearsal",
            "&Stop rehearsal\tCtrl+Shift+F8",
            self.stop,
            "Stop rehearsal playback or monitoring. Escape also stops rehearsal.",
        )
        samples = ["Live sources", "Music sample", "Speech sample", "Music and speech samples"]
        self.kind = wx.Choice(host._caption("Rehearsal audio"), choices=samples)
        self.kind.SetHelpText(
            "Monitor approved inputs or play original offline samples instead. "
            "The combined option uses speech for the microphone and music for other sources."
        )
        host._labelled(self.kind)
        self.kind.SetSelection(0)
        self.loop = wx.CheckBox(panel, label="Loop samples until stopped")
        place(self.loop)
        self.loop.SetHelpText("Off plays once. Changes take effect on the next sample playback.")
        self.mono = wx.CheckBox(panel, label="Check rehearsal in mono")
        place(self.mono)
        self.mono.SetHelpText(
            "Check the rehearsal through both ears without changing the recording."
        )
        caption = wx.StaticText(panel, label="Rehearsal volume, percent")
        self.volume = wx.SpinCtrl(panel, max=100, initial=50)
        self.volume.SetHelpText(
            "How loud the rehearsal plays in your headphones, within the rehearsal volume "
            "cap. Recording levels are unchanged."
        )
        host._captioned(caption, self.volume)
        self._controls.extend((self.kind, self.loop, self.mono, self.volume))
        command(
            "rehearse_mix",
            "&Rehearse the mix\tCtrl+F8",
            self.rehearse,
            "Hear approved inputs live on headphones or play the chosen samples.",
        )
        command(
            "capture_mix",
            "Capture a re&hearsal",
            self.capture,
            "Capture five seconds of approved sound, then play it on headphones. "
            "Use Play from beginning to hear the same excerpt again.",
        )
        command(
            "compare_mix",
            "&Compare with previous settings",
            self.compare,
            "Toggle between current and previous levels and stereo positions without editing them.",
        )
        command(
            "undo_mix",
            "&Undo last adjustment",
            self.undo,
            "Restore the last recording level or stereo position adjustment.",
        )
        command(
            "discard_mix",
            "&Discard captured audio",
            self.discard,
            "Stop rehearsal and forget the temporary five-second excerpt.",
        )
        self.mono.Bind(wx.EVT_CHECKBOX, self._playback_changed)
        self.volume.Bind(wx.EVT_SPINCTRL, self._playback_changed)
        self.volume.Bind(wx.EVT_TEXT, self._playback_changed)
        host.frame.Bind(wx.EVT_CHAR_HOOK, self._key)

    def stereo_position(self):
        from quill.apps.capture_pan import edit_pan

        if not self._enabled:
            return
        host = self.host
        try:
            request = replace(
                host._request(), mode="audio", pair=None, pair_requested=False, group=None, pan=None
            )
            sources = build_plan(request, recorder_pid=os.getpid()).enabled_sources()
        except ValueError as error:
            host._set_message(str(error))
            return
        result = edit_pan(host.frame, sources, host._capture_pan, announce=host._announce)
        if result is not None:
            host._capture_pan = result
            host._show_selection()

    def menu_rows(self):
        return tuple(self._commands)

    def visibility(self):
        """Rehearsal-only buttons are hidden unless they apply (owner, 2026-12-14)."""
        by = {key: control for key, _title, _action, control in self._commands}
        playing = self.monitor is not None and self.monitor.active
        adjusted = self._previous is not None and playing
        return (
            (by["stop_rehearsal"], playing),
            (by["play_from_start"], self._mode in ("replay", "samples")),
            (by["compare_mix"], adjusted),
            (by["undo_mix"], adjusted),
            (by["discard_mix"], self._mode == "replay"),
        )

    def fallback(self, lost):
        """Where focus goes when a rehearsal-only button it was on is hidden:
        Rehearse the mix, on the same tab."""
        by = {key: control for key, _title, _action, control in self._commands}
        hidden = ("stop_rehearsal", "play_from_start", "compare_mix", "undo_mix", "discard_mix")
        if lost is not None and any(by[key] is lost for key in hidden):
            return by["rehearse_mix"]
        return None

    def _shown(self):
        follow = getattr(self.host, "_mode_visibility", None)
        if follow is not None and hasattr(self.host, "pages"):
            follow()

    def enable(self, enabled):
        self._enabled = enabled
        for control in self._controls:
            control.Enable(enabled)
        if not enabled and self.monitor is not None:
            self.before_take()

    def _idle(self):
        h = self.host
        return self._enabled and not (
            h._session is not None
            or h._busy
            or h._record_starting
            or h._broadcasting()
            or self._prompting
            or getattr(h, "_devices_closed", False)
        )

    def _key(self, event):
        if (
            self.monitor is not None
            and self.monitor.active
            and not self._prompting
            and event.GetKeyCode() == wx.WXK_ESCAPE
            and not event.HasAnyModifiers()
            and self.host.frame.IsActive()
            and not isinstance(wx.Window.FindFocus(), (wx.ComboBox, wx.Choice))
        ):
            self.stop()
            return
        event.Skip()

    def _mix(self, request):
        if request.mode == "video":
            raise ValueError("Choose a recording mode with sound.")
        # No screen, window or camera is opened for an audio audition.
        audio = replace(request, mode="audio", pair=None, pair_requested=False, group=None)
        sources = build_plan(audio, recorder_pid=os.getpid()).sources
        muted = getattr(self.host, "_capture_muted", set())
        pan = getattr(self.host, "_capture_pan", None)
        if pan is not None and getattr(request, "pan", None) is None:
            from quill.core.demo_pan import apply_pan

            sources = apply_pan(sources, pan)
        return _Mix(
            tuple(replace(s, enabled=False) if s.source_id in muted else s for s in sources), pan
        )

    def _focused(self):
        index = self.host._focused_app()
        if index is None:
            return None
        return self.host._app_rows[index].source

    def _sample_mix(self, request, sample, source_id):
        try:
            approved = self._mix(request)
        except ValueError:
            approved = _Mix((), getattr(self.host, "_capture_pan", None))
        if not source_id:
            # Avoid playing the same sample multiple times. A missing role
            # uses a virtual source only. No recording devices open in samples mode.
            speech = next((s for s in approved.sources if s.kind == "microphone"), None)
            music = next((s for s in approved.sources if s.kind != "microphone"), None)
            if sample == "both":
                return _Mix(
                    (
                        speech or SoundSource("microphone", "Speech sample", "sample-speech", True),
                        music or SoundSource("application", "Music sample", "sample-music", True),
                    ),
                    approved.pan,
                )
            source = (speech or music) if sample == "speech" else (music or speech)
            if source is None:
                source = SoundSource("application", "Offline sample", "sample", True)
            return _Mix((source,), approved.pan)
        for source in approved.sources:
            if source.source_id == source_id:
                return _Mix((replace(source, enabled=True),), approved.pan)
        source = self._focused()
        if not source or source.source_id != source_id:
            raise ValueError("Select a source to test again.")
        sources = (replace(source, enabled=True),)
        if approved.pan is not None:
            from quill.core.demo_pan import apply_pan

            sources = apply_pan(sources, approved.pan)
        return _Mix(sources, approved.pan)

    def _read(self, request):
        if request.mode == "video":
            raise ValueError("Choose a recording mode with sound.")
        if self._mode == "samples":
            return self._sample_mix(request, self._sample, self._sample_id)
        return self._mix(request)

    def _options(self):
        return {"mono": self.mono.GetValue(), "volume": spin_value(self.volume)}

    def _playback_changed(self, _event):
        if self._current is not None and self.monitor is not None and self.monitor.active:
            self._update(self._previous if self._comparing else self._current)

    def _update(self, mix):
        try:
            self.monitor.update(mix.sources, **self._options())
        except (OSError, RuntimeError, ValueError):
            self.before_take()
            self.host._announce("Rehearsal stopped. Check the sources and headphones.")
            return False
        return True

    def changed(self, request):
        """Called by Capture's selection handler, including typed recording levels."""
        if self._restoring or self._current is None:
            return
        try:
            new = self._read(request)
        except ValueError:
            new = None
        old = self._current
        if new == old:
            return
        if not new or new.routes() != old.routes():
            self.before_take()
            self.host._announce("Sources changed. Start a new rehearsal.")
            return
        mute_changed = any(
            a.enabled != b.enabled for a, b in zip(old.sources, new.sources, strict=True)
        )
        if mute_changed and self._mode != "live":
            self.before_take()
            self.host._announce("Mute changed. Start a new rehearsal.")
            return
        self._previous = None if mute_changed else old
        self._current = new
        self._comparing = False
        if self.monitor.active:
            self._update(new)
        self._shown()

    def _deliver(self, generation, event, message):
        if generation != self._generation or self._current is None or not self._idle():
            return
        if event == "error":
            self.before_take()
        if message:
            self.host._announce(message)
        if event == "captured" and self._mode == "capture":
            self._mode = "replay"
            self._play(self._current)
        self._shown()

    def _still_approved(self):
        try:
            if self._current and self._read(self.host._request()) == self._current:
                return True
        except ValueError:
            pass
        self.before_take()
        self.host._announce("Sources changed. Start a new rehearsal.")
        return False

    def _play(self, mix):
        if not self._idle() or not mix or not self._still_approved():
            return False
        try:
            options = self._options()
            if self._mode == "samples":
                kind = self._sample
                options["samples"] = {
                    s.source_id: ("speech" if s.kind == "microphone" else "music")
                    if kind == "both"
                    else kind
                    for s in mix.sources
                }
                options["loop"] = kind != "test" and self.loop.GetValue()
            self.monitor.start(self._mode, mix.sources, headphones_confirmed=True, **options)
            return True
        except (OSError, RuntimeError, ValueError, ImportError):
            self.before_take()
            self.host._announce("Could not start rehearsal. Check the sources and headphones.")
            return False

    def _confirm(self, mode, mix):
        if not self._idle():
            return False
        names = ", ".join(s.label for s in mix.sources if s.enabled)
        what = {
            "samples": "Play test sounds only. No live input is captured.",
            "capture": "Capture five seconds of these sources and play it back. "
            "The excerpt is temporary. Discard it when finished.",
            "live": "Monitor these approved inputs live.",
            "replay": "Play the temporary five-second excerpt.",
        }[mode]
        if self._mode == "replay" and mode != "replay":
            what += " Starting this rehearsal will discard the previous excerpt."
        self._prompting = True
        try:
            answer = self.host._show_message_box(
                f"{what}\n{names}\n\nUse private headphones. Speakers can feed back into an open "
                "microphone. System sound may include private speech and notifications. "
                "Are your headphones connected and selected for playback?",
                "Rehearse on headphones?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
        finally:
            self._prompting = False
        return answer == wx.YES and self._idle()

    def _start(self, mode, sample="", source_id=""):
        if not self._idle():
            self.host._announce("Stop recording or broadcasting before rehearsing.")
            return
        try:
            request = self.host._request()
            if request.mode == "video":
                raise ValueError("Choose a recording mode with sound.")
            mix = (
                self._sample_mix(request, sample, source_id)
                if mode == "samples"
                else self._mix(request)
            )
            if not any(s.enabled for s in mix.sources):
                raise ValueError("Unmute a source to rehearse.")
            if self._mode == "replay" and self.monitor.active:
                if not self.monitor.stop():
                    self.host._announce("Wait for rehearsal to stop.")
                    return
            elif self._mode != "replay" and self.monitor is not None and not self.before_take():
                return
            getattr(self.host, "_stop_hearing", lambda: False)()  # one monitor at a time
            if not self._confirm(mode, mix) or not self.before_take():
                return
            self._mode, self._sample, self._sample_id = mode, sample, source_id
            generation = self._generation
            self.monitor = _monitor(
                lambda event, message: wx.CallAfter(self._deliver, generation, event, message)
            )
        except ValueError as error:
            self.host._announce(str(error))
            return
        except (OSError, RuntimeError, ImportError):
            self.host._announce("Audio rehearsal is unavailable. Check the audio devices.")
            return
        self._current = mix
        if mode == "samples":
            label = {
                "test": "Test sound",
                "music": "Music sample",
                "speech": "Speech sample",
                "both": "Music and speech samples",
            }[sample]
            self.host._announce(f"{label}, not app audio.")
        self._play(mix)
        self._shown()

    def test_source(self):
        source = self._focused()
        if source is None:
            if not self.host._request().microphone:
                self.host._announce("Select an app or include a microphone to test.")
                return
            self._start("samples", "test", "microphone")
        else:
            self._start("samples", "test", source.source_id)

    def rehearse(self):
        choice = self.kind.GetSelection()
        if choice == 0:
            self._start("live")
        elif 1 <= choice <= 3:
            self._start("samples", ("music", "speech", "both")[choice - 1])

    def capture(self):
        self._start("capture")

    def restart(self):
        if self._mode not in ("replay", "samples") or self._current is None:
            self.host._announce(
                "Capture a rehearsal or choose a sample first. Live apps cannot rewind."
            )
            return
        if self._restart(self._current):
            self._comparing = False

    def _restart(self, mix):
        if not self._idle() or not self._still_approved():
            return False
        if not self.monitor.active:
            return self._confirm(self._mode, mix) and self._play(mix)
        if not self._update(mix):
            return False
        try:
            self.monitor.restart()
        except (OSError, RuntimeError, ValueError):
            self.before_take()
            self.host._announce("Could not restart rehearsal.")
            return False
        return True

    def compare(self):
        if not self._previous or self._mode == "capture" or not self._idle():
            self.host._announce(
                "Adjust a recording level or stereo position during rehearsal first."
            )
            return
        mix = self._current if self._comparing else self._previous
        if self._mode == "live":
            if not self.monitor.active:
                self.host._announce("Start live rehearsal again.")
                return
            if not self._still_approved() or not self._update(mix):
                return
        elif not self._restart(mix):
            return
        self._comparing = not self._comparing
        self.host._announce("Previous settings." if self._comparing else "Current settings.")

    def undo(self):
        if not self._previous or not self._idle():
            self.host._announce("There is no rehearsal adjustment to undo.")
            return
        previous = self._previous
        if not self._still_approved():
            return
        host = self.host
        levels = {s.source_id: s.level_db for s in previous.sources}
        self._restoring = True
        try:
            for index, row in enumerate(host._app_rows):
                key = row.source.source_id
                if key in levels and levels[key] != row.source.level_db:
                    host._app_rows[index] = replace(
                        row, source=replace(row.source, level_db=levels[key])
                    )
                    if index in host._app_view:
                        host.app_audio.SetItem(
                            host._app_view.index(index), 2, host._cells(index)[2]
                        )
            current = {s.source_id: s.level_db for s in self._current.sources}
            if levels.get("microphone") != current.get("microphone"):
                host.mic_level.SetValue(db_to_percent(levels["microphone"]))
            host._capture_pan = previous.pan
            host._show_app_level()
            host._show_selection()
        finally:
            self._restoring = False
        self._previous = None
        self._current = previous
        self._comparing = False
        if not self.monitor.active or self._update(previous):
            host._announce("Last rehearsal adjustment undone.")
        self._shown()

    def stop(self):
        if self.monitor is None:
            return
        if self._mode in ("capture", "live"):
            stopped = self.before_take()
        else:
            try:
                stopped = self.monitor.stop()
            except (OSError, RuntimeError):
                stopped = self.before_take()
        if stopped:
            self.host._announce("Rehearsal stopped.")
        else:
            self.host._announce("Stopping rehearsal. Wait before recording.")
        self._shown()

    def discard(self):
        if self.before_take():
            self.host._announce("Rehearsal audio discarded.")

    def before_take(self):
        """Fail closed while a worker can still emit audio. Also used on exit."""
        if self._prompting:
            return False
        self._generation += 1
        self._current = self._previous = None
        self._mode = self._sample = self._sample_id = ""
        self._comparing = False
        try:
            if self.monitor is None or self.monitor.discard():
                self.monitor = None
                self._shown()
                return True
        except (OSError, RuntimeError):
            pass
        self.host._announce("Wait for rehearsal to stop before recording or closing.")
        return False
