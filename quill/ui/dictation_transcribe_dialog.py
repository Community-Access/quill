"""Transcribe a Recording: choose the recording, model and transcription options.

Shared by QUILL and QUILL Lite (Tools > Dictation in QUILL Lite, Tools >
Speech > Live Dictation in QUILL, Shift+F5 in both). One small window:

* **Recording** -- typed, chosen with Browse (several at once queue one after
  another), or dropped on the window.
* **Speech model** -- every engine this computer has, most accurate first and
  the most accurate local one chosen (:mod:`~quill.core.windows_dictation.file_models`),
  plus any configured Gemini, OpenAI and Azure recording models.
  Add a Cloud Service opens the shared setup. The description
  explains the model and estimates the time or charge.
* **Language**, **timestamps**, spoken commands, **translation into English**
  with a multilingual Whisper (dict.md D-26) and **Find speakers**. The
  transcript waits in Notifications until its notification is activated.

While a transcription runs, **Stop Transcribing** stops it and anything
waiting. The work is :mod:`quill.ui.windows_dictation_transcribe`'s.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import wx

from quill.core.transcription.recording_output import RecordingOutput
from quill.core.windows_dictation.cloud_file_consent import source_identity
from quill.core.windows_dictation.file_models import (
    FileModel,
    estimate_sentence,
)
from quill.core.windows_dictation.speech_language import SPEECH_LANGUAGES
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dictation_transcribe_cloud import TranscribeCloudRows
from quill.ui.dpi import dip_size
from quill.ui.transcribe_find_speakers import FindSpeakersOption
from quill.ui.transcribe_local_models import RecordingModels
from quill.ui.transcribe_options import OutputChoice, configure

__all__ = ["STOP_TRANSCRIBING", "TranscribeChoice", "TranscribeFileDialog", "job_for"]

#: What Stop Transcribing ends the window with.
STOP_TRANSCRIBING = 5811

_PAD = 8


@dataclass(frozen=True, slots=True)
class TranscribeChoice:
    """Everything the window asked, read after OK."""

    paths: tuple[Path, ...]
    model: FileModel
    language: str
    timestamps: bool
    obey_commands: bool
    #: Into English instead of the words said (multilingual Whisper only).
    translate: bool = False
    #: Find who spoke when, after the words (transcribe_find_speakers.py).
    find_speakers: bool = False
    speaker_count: int = 0
    destination: str = "new"
    output: RecordingOutput | None = None
    # Only the measurements for this selection. Never put them in a queue receipt.
    lengths: tuple[tuple[Path, float], ...] = ()
    sources: tuple[tuple[Path, tuple[int, ...]], ...] = ()
    after_download: str = ""


def job_for(
    choice: TranscribeChoice, path: Path, preferences: Any, keywords: tuple[str, ...] = ()
) -> Any:
    """The job the queue runs for *path*; Try the First Minute runs the same one."""
    from quill.core.windows_dictation.file_transcribe import FileJob

    return FileJob(
        path=path,
        model=choice.model.id,
        output=getattr(choice, "output", None),
        destination=getattr(choice, "destination", "new"),
        language=choice.language,
        timestamps=choice.timestamps,
        obey_commands=choice.obey_commands,
        translate=choice.translate,
        find_speakers=choice.find_speakers,
        speaker_count=getattr(choice, "speaker_count", 0) if choice.find_speakers else 0,
        remove_fillers=preferences.remove_fillers,
        dash=preferences.dash,
        keywords=keywords,
    )


class _Drop(wx.FileDropTarget):
    """A recording dropped on the window fills the Recording box."""

    def __init__(self, dialog: TranscribeFileDialog) -> None:
        super().__init__()
        self._dialog = dialog

    def OnDropFiles(self, _x: int, _y: int, filenames: Sequence[str]) -> bool:  # noqa: N802
        self._dialog.set_paths([Path(name) for name in filenames])
        return True


class TranscribeFileDialog(TranscribeCloudRows, wx.Dialog):
    """Ask what to transcribe and how. Read with :meth:`choice` after OK."""

    def __init__(
        self,
        parent: Any,
        *,
        language: str = "en",
        paths: Sequence[Path] = (),
        running: str = "",
        weak: bool | None = None,
        load_openai: bool = True,
        warn: Callable[[str], None] | None = None,
        sample_job: Callable[[TranscribeChoice, Path], Any] | None = None,
        announce: Callable[[str], None] | None = None,
        find_speakers: bool = False,
        speaker_count: int = 0,
        result: OutputChoice | None = None,
        purpose: str = "",
        setup_cloud: Callable[[Any], None] | None = None,
        saved_model: str = "",
        safe_mode: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__(parent, title="Transcribe a Recording")
        self.purpose = purpose
        self.result = result or OutputChoice.defaults("QUILL")
        self._fixed = self.result.output.episode is not None or purpose in (
            "wordpress",
            "radio",
            "radio-safe",
        )
        self._paths: list[Path] = [Path(path) for path in paths]
        self._openai: list[str] = []
        from quill.core.windows_dictation.cloud_files import safe_mode_on

        self.local = RecordingModels(self, saved_model, announce, safe_mode or safe_mode_on)
        load_openai = (
            load_openai and purpose not in ("offline", "wordpress") and not self.local.safe_mode()
        )
        self._init_cloud(setup_cloud, load_openai, self.local.safe_mode)
        self._models: list[FileModel] = []
        self._model_scan_pending = True
        # Recording lengths are read on a worker (the container is parsed, a network
        # path may block) and kept: path -> (is a file, seconds). #3691
        self._durations: dict[Path, tuple[bool, float]] = {}
        self._sources: dict[Path, tuple[int, ...]] = {}
        self._measuring: set[Path] = set()
        self._typing: Any = None
        self._model_scan_error = ""
        self._selected_model_id: str | None = None
        self._weak = _weak_computer() if weak is None else weak
        self._warn = warn
        self.chosen: TranscribeChoice | None = None
        self.first_minute: Any = None
        root = wx.BoxSizer(wx.VERTICAL)

        if running:
            running_label = wx.StaticText(self, label="Transcribing now:")
            self.running = wx.TextCtrl(
                self, value=running, style=wx.TE_READONLY | wx.TE_MULTILINE | wx.TE_NO_VSCROLL
            )
            self.running.SetName("Transcribing now")
            self.running.SetHelpText(
                "What is being transcribed at the moment, how far it has got, and how "
                "many recordings are waiting after it."
            )
            stop = wx.Button(self, STOP_TRANSCRIBING, label="&Stop Transcribing")
            stop.SetHelpText(
                "Stops the transcription that is running and cancels any recordings "
                "waiting after it. The outcomes remain in Notifications; nothing is "
                "written into a document."
            )
            stop.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(STOP_TRANSCRIBING))
            root.Add(running_label, 0, wx.LEFT | wx.TOP, _PAD)
            root.Add(self.running, 0, wx.EXPAND | wx.ALL, _PAD)
            root.Add(stop, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        file_label = wx.StaticText(self, label="&Recording:")
        self.file = wx.TextCtrl(self)
        self.file.SetHelpText(
            "The recording to turn into text: MP3, M4A, AAC, WAV, Ogg, Opus, FLAC or "
            "WMA. Type its full path, choose it with Browse, or drop the file on this "
            "window. Choosing several with Browse transcribes them one after another."
        )
        browse = wx.Button(self, label="&Browse...")
        browse.SetHelpText(
            "Opens the file picker. Hold Ctrl to choose several recordings; they are "
            "transcribed one after another with the same choices."
        )
        browse.Bind(wx.EVT_BUTTON, self._on_browse)
        browse.Show(not self._fixed)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self.file, 1, wx.EXPAND | wx.RIGHT, _PAD)
        row.Add(browse, 0)
        root.Add(file_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(row, 0, wx.EXPAND | wx.ALL, _PAD)

        language_label = wx.StaticText(self, label="&Language spoken in the recording:")
        self._languages = [value for value, _label in SPEECH_LANGUAGES]
        self.language = wx.Choice(
            self, choices=[label.split(" (", 1)[0] for _v, label in SPEECH_LANGUAGES]
        )
        if language not in self._languages:
            self._languages.append("")
            self.language.Append("Unsupported language. Choose English or Spanish.")
            language = ""
        self.language.SetSelection(self._languages.index(language))
        self.language.SetHelpText(
            "English or Spanish. The model list shows only the models that know the "
            "language chosen here."
        )
        self.language.Bind(wx.EVT_CHOICE, lambda _e: self._fill_models())
        root.Add(language_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.language, 0, wx.EXPAND | wx.ALL, _PAD)

        model_label = wx.StaticText(self, label="Speech &model:")
        self.model = wx.Choice(self)
        self.model.SetName("Speech model")
        self.model.SetHelpText(
            "Choose a model for the language of the recording. The recommended "
            "model runs on this computer. Use Get More Models to browse local models. "
            "Add a Cloud Service opens setup. If this window offers Google Gemini, "
            "OpenAI or Microsoft Azure, you must select a cloud model and approve "
            "each recording before any audio is sent. Try the First Minute uses "
            "a local model only."
        )
        self.model.Bind(wx.EVT_CHOICE, self._on_model_choice)
        about_label = wx.StaticText(self, label="&About this model and this recording:")
        self.about = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE, size=dip_size(self, -1, 90)
        )
        self.about.SetName("About this model and this recording")
        self.about.SetHelpText(
            "What the chosen model is good for, how long the recording is, and about "
            "how long transcribing it should take on this computer."
        )
        root.Add(model_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.model, 0, wx.EXPAND | wx.ALL, _PAD)
        model_buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.local.add_button(model_buttons, _PAD)
        self._add_cloud_button(model_buttons, _PAD)
        root.Add(model_buttons, 0, wx.EXPAND)
        root.Add(about_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.about, 0, wx.EXPAND | wx.ALL, _PAD)
        if sample_job is not None:  # FUX-11: hear the job before committing an hour to it
            from quill.ui.transcribe_first_minute import FirstMinute

            self.first_minute = FirstMinute(self, root, sample_job, announce)

        self.output = wx.StaticText(
            self,
            label=(
                "Completed transcripts appear in Notifications and open only when you choose one."
            ),
        )
        self.output.SetHelpText(
            "The editor stays where it is while transcription runs. Open Notifications "
            "and activate the completed result when you are ready to read it."
        )
        root.Add(self.output, 0, wx.EXPAND | wx.ALL, _PAD)

        self.timestamps = wx.CheckBox(self, label="Add &timestamps")
        self.timestamps.SetValue(False)  # off unless the person checks it (owner, 2026-10-05)
        self.timestamps.SetHelpText(
            "Off unless you check it. Start paragraphs in the private text copy with times. "
            "For times in the document or reader, use Output and Sections."
        )
        self.obey = wx.CheckBox(self, label="&Obey spoken punctuation and commands")
        self.obey.SetHelpText(
            "Off by default: in a recording, somebody who says new paragraph or comma "
            "usually means the words. Turn it on for a recording you dictated on "
            "purpose, and comma, period, new line, new paragraph and scratch that work "
            "as they do in dictation. Commands that move the cursor are ignored."
        )
        self.translate = wx.CheckBox(self, label="Translate into &English")
        self.translate.SetHelpText(
            "Off unless you check it. Writes the recording in English instead of the "
            "language spoken. It needs a recording in a language other than English and "
            "a model that translates: the built-in Whisper, or a multilingual Whisper "
            "you downloaded. With any other model this box is unavailable."
        )
        root.Add(self.timestamps, 0, wx.ALL, _PAD)
        root.Add(self.obey, 0, wx.ALL, _PAD)
        root.Add(self.translate, 0, wx.ALL, _PAD)
        for box in (self.timestamps, self.obey, self.translate):
            box.Bind(wx.EVT_CHECKBOX, lambda _e: self._describe())
        self.speakers = FindSpeakersOption(
            self,
            root,
            value=find_speakers,
            count=speaker_count,
            announce=announce,
            on_change=self._describe,
        )

        configure(self, root, self.result)
        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        ok = self.FindWindowById(wx.ID_OK, self)
        if ok is not None:
            ok.SetLabel("Transcribe")
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        if not self._fixed:
            self.file.Bind(wx.EVT_TEXT, self._on_typed)
            self.SetDropTarget(_Drop(self))
            self.file.SetDropTarget(_Drop(self))
        self._show_paths()
        self._fill_models()
        self.SetSizerAndFit(root)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.file.SetFocus()
        self.local.scan()
        if load_openai:
            self._load_cloud(online=purpose != "radio")

    # -- the recording ---------------------------------------------------------- #

    def set_paths(self, paths: Sequence[Path]) -> None:
        if self._fixed:
            return
        self._paths = [Path(path) for path in paths if str(path).strip()]
        self._show_paths()
        self._describe()

    def _installed_models_failed(self, error: BaseException) -> None:
        if not self:
            return
        self._model_scan_pending = False
        self._model_scan_error = str(error) or error.__class__.__name__
        self._fill_models()
        self.local.say(self.local.message)

    def _show_paths(self) -> None:
        if len(self._paths) > 1:
            text = f"{len(self._paths)} recordings: " + "; ".join(path.name for path in self._paths)
        else:
            text = str(self._paths[0]) if self._paths else ""
        self.file.ChangeValue(text)

    def _on_typed(self, event: Any) -> None:
        event.Skip()
        typed = self.file.GetValue().strip().strip('"')
        self._paths = [Path(typed)] if typed else []
        # Wait for a pause in typing before looking at the disk for the new path.
        if self._typing is not None:
            self._typing.Stop()
        self._typing = wx.CallLater(350, self._typed_pause)

    def _typed_pause(self) -> None:
        if self:
            self._describe()

    def _measure(self, paths: Sequence[Path]) -> None:
        """Read the length of each of *paths* on a worker, then describe again."""
        todo = [path for path in paths if path not in self._measuring]
        if not todo:
            return
        self._measuring.update(todo)
        from quill.ui.update_download import thread_submit

        def work(**_kwargs: Any) -> list[tuple[Path, bool, float, tuple[int, ...]]]:
            from quill.core.windows_dictation.audio_file import duration_of

            found: list[tuple[Path, bool, float, tuple[int, ...]]] = []
            for path in todo:
                try:
                    source = source_identity(path)
                    ok = path.is_file() and bool(source)
                    found.append((path, ok, duration_of(path) if ok else 0.0, source))
                except OSError:
                    found.append((path, False, 0.0, ()))
            return found

        def done(_name: str, result: Any) -> None:
            wx.CallAfter(self._measured, list(result))

        def failed(_name: str, _error: BaseException) -> None:
            wx.CallAfter(self._measured, [(path, False, 0.0, ()) for path in todo])

        thread_submit("quill-transcribe-durations", work, on_success=done, on_failure=failed)

    def _measured(self, found: list[tuple[Path, bool, float, tuple[int, ...]]]) -> None:
        for path, is_file, seconds, source in found:
            self._sources[path] = source
            self._durations[path] = (is_file, seconds)
            self._measuring.discard(path)
        if self:
            self._describe()

    def _on_browse(self, _event: Any) -> None:
        from quill.core.windows_dictation.audio_file import file_filter

        with wx.FileDialog(
            self,
            "Choose recordings to transcribe",
            wildcard=file_filter(video=self.purpose == "offline"),
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | wx.FD_MULTIPLE,
        ) as picker:
            if show_modal_dialog(picker, "Choose recordings to transcribe") != wx.ID_OK:
                return
            self.set_paths([Path(name) for name in picker.GetPaths()])
        self.file.SetFocus()

    # -- the models --------------------------------------------------------------- #

    def _language(self) -> str:
        return self._languages[max(0, self.language.GetSelection())]

    def _fill_models(self) -> None:
        self.local.fill()

    def _on_model_choice(self, _event: Any) -> None:
        selected = self.selected_model()
        self.local.wait_for_choice = False
        self._selected_model_id = selected.id if selected is not None else None
        self._describe()

    def selected_model(self) -> FileModel | None:
        row = self.model.GetSelection() if self._models else wx.NOT_FOUND
        return self._models[row] if 0 <= row < len(self._models) else None

    def _can_translate(self) -> bool:
        model = self.selected_model()
        return model is not None and model.translates and self._language() != "en"

    def refresh_about(self, extra: Sequence[str] = ()) -> None:
        """Rewrite the details box, with *extra* lines after it."""
        self._describe()
        if extra:
            self._set_about("\n".join([self.about.GetValue(), *extra]))

    def _describe(self) -> None:
        if getattr(self, "translate", None) is not None:
            can = self._can_translate()
            self.translate.Enable(can)
            if not can:
                self.translate.SetValue(False)
        unknown = [path for path in self._paths if path not in self._durations]
        if unknown:
            self._measure(unknown)
        model = self.selected_model()
        if model is None:
            self._set_about(self.local.message or "Choose a speech model.")
            return
        if getattr(self, "speakers", None) is not None:
            self.speakers.for_model(model.id)
        lines = [model.description, *self.result.details(self.purpose)]
        if self.local.message:
            lines.append(self.local.message)
        if unknown:
            lines.append("Working out how long this takes...")
        elif len(self._paths) == 1 and self._durations[self._paths[0]][0]:
            lines.append(estimate_sentence(model, self.total_seconds(), weak=self._weak))
        elif len(self._paths) > 1:
            lengths = [self._durations[path][1] for path in self._paths]
            total = sum(lengths) if all(value > 0 for value in lengths) else 0.0
            lines.append(estimate_sentence(model, total, weak=self._weak))
        if not unknown and getattr(self, "speakers", None) is not None:
            lines.extend(self.speakers.estimate_lines(self.total_seconds()))
        if getattr(self, "first_minute", None) is not None:
            lines.extend(self.first_minute.lines())
        self._set_about("\n".join(lines))

    def _set_about(self, text: str) -> None:
        """Rewrite the details box without losing the reader's place in it."""
        if self.about.GetValue() == text:
            return
        keep = self.about.GetInsertionPoint() if self.about.HasFocus() else None
        self.about.SetValue(text)
        if keep is not None:
            self.about.SetInsertionPoint(min(keep, self.about.GetLastPosition()))

    # -- reading it back ----------------------------------------------------------- #

    def _on_ok(self, event: Any) -> None:
        if self.chosen is not None or self.local.busy:
            return
        problem = self._problem()
        selected = self.selected_model()
        if not problem and selected and not selected.cloud:
            from quill.core.windows_dictation import recording_models as local

            if not local.present(selected.id, self._language()) or local.runtime()[0]:
                problem = (
                    "This speech model is no longer ready. Checking the available models again."
                )
                self.local.scan()
        if not problem and selected and selected.cloud:
            if self.local.safe_mode() or self.purpose in ("offline", "wordpress"):
                problem = "Cloud models are unavailable in this mode. No audio was sent."
            elif any(
                path not in self._durations
                or (self._sources.get(path) and self._sources[path] != source_identity(path))
                for path in self._paths
            ):
                self._measure(self._paths)
                problem = (
                    "Checking the recording length for the cost estimate. "
                    "Choose Transcribe again shortly."
                )
        if problem:
            if self._warn is not None:
                self._warn(problem)
            else:
                from quill.ui.dialog_contract import show_message_box

                show_message_box(problem, "Transcribe a Recording", wx.OK | wx.ICON_WARNING, self)
            if selected is None and self.local.button.IsEnabled() and self._paths:
                self.local.button.SetFocus()
            else:
                (self.model if "model" in problem else self.file).SetFocus()
            return
        self.chosen = self.current_choice()
        assert self.chosen is not None
        if event is None:
            where = self.chosen.destination
            subject = where if where in ("episode", "chapter") else "recording"
            self.chosen = replace(self.chosen, after_download=subject)
            self.EndModal(wx.ID_OK)
        else:
            event.Skip()

    def _problem(self) -> str:
        if not self._paths:
            return "Choose a recording to transcribe first: type its path, or use Browse."
        missing = [path.name or str(path) for path in self._paths if not path.is_file()]
        if missing:
            return f"{missing[0]} was not found. Check the path, or choose it with Browse."
        if self.selected_model() is None:
            return self.local.message or "Choose a speech model."
        return ""

    def choice(self) -> TranscribeChoice | None:
        return self.chosen

    def current_choice(self) -> TranscribeChoice | None:
        """What OK would choose now, without choosing it (for a sample)."""
        model = self.selected_model()
        if model is None:
            return None
        return TranscribeChoice(
            paths=tuple(self._paths),
            model=model,
            language=self._language(),
            timestamps=self.timestamps.GetValue(),
            obey_commands=self.obey.GetValue(),
            translate=self._can_translate() and self.translate.GetValue(),
            find_speakers=self.speakers.value,
            speaker_count=self.speakers.speaker_count,
            destination=self.result.destination,
            output=self.result.output,
            sources=tuple((path, self._sources.get(path, ())) for path in self._paths),
            lengths=tuple(
                (path, self._durations.get(path, (False, 0.0))[1]) for path in self._paths
            ),
        )

    def sample_problem(self) -> str:
        """Why the first minute cannot be tried now, or ""."""
        problem = self._problem()
        if problem:
            return problem
        model = self.selected_model()
        if model is not None and model.cloud:
            return (
                "Choose a model on this computer to try the first minute. "
                "No audio was sent. Cloud transcription may use credit."
            )
        return ""

    def total_seconds(self) -> float:
        """The length of every recording chosen, from their headers."""
        from quill.core.windows_dictation.audio_file import duration_of

        total = 0.0
        for path in self._paths:
            known = self._durations.get(path)
            if known is not None:
                total += known[1]
            elif path.is_file():  # asked for by a button press, not by typing
                total += duration_of(path)
        return self.result.duration(total)


def _weak_computer() -> bool:
    """The two-second check's hardware answer, without timing a model."""
    try:
        from quill.core.windows_dictation.speed_check import run

        return run(timer=lambda: None).weak
    except Exception:  # noqa: BLE001 - assume the modest computer
        return True
