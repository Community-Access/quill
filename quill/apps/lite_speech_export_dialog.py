"""Native document-to-audio export for QUILL Lite; no Audio Studio dependency."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import wx

from quill.apps import lite_speech_voice as voices
from quill.core.ai import cloud_tts
from quill.core.ai.tts import TTSCancelledError
from quill.core.release_assets import DownloadCancelled
from quill.core.speech.document_speech import CLOUD_ENGINES, SynthesisSpec
from quill.core.speech.editor_audio_export import (
    available_formats,
    document_preview_text,
    export_editor_audio,
    prepare_spoken_text,
)
from quill.core.speech.export_preferences import (
    ExportPreferences,
    defaults_from_family,
    family_speech_settings,
    project_dictionary_root,
)
from quill.ui.dialog_contract import (
    apply_modal_ids,
    set_accessible_name,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.editor_audio_progress import run_audio_job
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name
from quill.ui.transcription_queue_host import safe_mode
from quill.ui.voice_browser_settings import row_labels

_TITLE = "Export to Speech Audio"
_SAMPLE = "This is a sample of the selected voice in QUILL Lite."


class SpeechExportDialog(wx.Dialog):
    """Choose a voice, try a sample, and review the exact export settings."""

    def __init__(self, parent: Any, text: str, source_label: str) -> None:
        super().__init__(parent, title=_TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.owner = parent
        self.family_settings = family_speech_settings()
        self.local_settings = getattr(getattr(parent, "app", None), "settings", None)
        stored = getattr(self.local_settings, "speech_export_preferences", {})
        self.remembered = (
            ExportPreferences.from_dict(stored)
            if stored
            else defaults_from_family(self.family_settings)
        )
        self.project_dir = project_dictionary_root(getattr(parent, "path", None))
        self.text = text
        self.key = ""
        self.voice_rows: list[Any] = []
        self.custom_path: Path | None = None
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label=source_label), 0, wx.ALL, 8)
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        grid.AddGrowableCol(1, 1)

        grid.Add(wx.StaticText(self, label="&Engine:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.engine = wx.Choice(self, choices=[label for _id, label in voices.ENGINES])
        set_accessible_name(self.engine, "Engine")
        self.engine.SetHelpText("Choose an offline voice engine or an optional online provider.")
        self.engine.SetSelection(
            next(
                (
                    i
                    for i, (engine, _) in enumerate(voices.ENGINES)
                    if engine == self.remembered.engine
                ),
                0,
            )
        )
        grid.Add(self.engine, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="&Voice:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.voice = wx.Choice(self, choices=[])
        set_accessible_name(self.voice, "Voice")
        self.voice.SetHelpText(
            "Choose any voice in the selected engine. Download missing voices below."
        )
        grid.Add(self.voice, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="&Model:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.model = wx.Choice(self, choices=[])
        set_accessible_name(self.model, "Model")
        self.model.SetHelpText(
            "For online voices, select the provider model used for billing and synthesis."
        )
        grid.Add(self.model, 1, wx.EXPAND)

        grid.Add(
            wx.StaticText(self, label="&Rate (words per minute):"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        self.rate = wx.SpinCtrl(self, min=80, max=450, initial=180)
        set_accessible_name(self.rate, "Rate in words per minute")
        self.rate.SetHelpText(
            "Narration rate for system voices, eSpeak and DECtalk. "
            "Other engines use speed or their normal rate."
        )
        grid.Add(self.rate, 0)

        grid.Add(wx.StaticText(self, label="&Speed multiplier:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.speed = wx.SpinCtrlDouble(self, min=0.5, max=2.0, inc=0.05, initial=1.0)
        set_accessible_name(self.speed, "Speed multiplier")
        set_spoken_name(self.speed, "Speed multiplier")
        self.speed.SetHelpText("Neural voice pace. 1.0 is normal; Phonon supports 0.85 to 1.3.")
        grid.Add(self.speed, 0)

        grid.Add(wx.StaticText(self, label="Vol&ume (percent):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.volume = wx.SpinCtrl(self, min=0, max=100, initial=self.remembered.volume)
        set_accessible_name(self.volume, "Volume percent")
        self.volume.SetHelpText("Volume of audio from the Windows SAPI voice.")
        grid.Add(self.volume, 0)
        grid.Add(wx.StaticText(self, label="P&itch:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pitch = wx.SpinCtrl(self, min=0, max=100, initial=self.remembered.pitch)
        set_accessible_name(self.pitch, "Pitch")
        self.pitch.SetHelpText("Pitch of the eSpeak voice; 50 is the normal pitch.")
        grid.Add(self.pitch, 0)
        grid.Add(wx.StaticText(self, label="Sentence p&ause (ms):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pause = wx.SpinCtrl(self, min=0, max=2000, initial=self.remembered.sentence_pause)
        set_accessible_name(self.pause, "Sentence pause milliseconds")
        self.pause.SetHelpText("Extra silence between sentences for offline speech.")
        grid.Add(self.pause, 0)

        grid.Add(wx.StaticText(self, label="Output &format:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.format = wx.Choice(self, choices=[])
        set_accessible_name(self.format, "Output format")
        self.format.SetHelpText(
            "Available audio formats for this engine. FFmpeg enables additional formats."
        )
        grid.Add(self.format, 1, wx.EXPAND)
        root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
        self.cleanup = wx.CheckBox(self, label="Clean &typography for speech")
        self.cleanup.SetValue(self.remembered.cleanup)
        self.cleanup.SetHelpText(
            "Use QUILL's shared text cleanup options before synthesizing speech."
        )
        root.Add(self.cleanup, 0, wx.ALL, 6)
        self.pronunciations = wx.CheckBox(self, label="Use pronunciati&on dictionaries")
        self.pronunciations.SetValue(self.remembered.pronunciations)
        self.pronunciations.SetHelpText(
            "Use active shared and applicable project pronunciation dictionaries."
        )
        root.Add(self.pronunciations, 0, wx.ALL, 6)

        self.account = wx.Button(self, label="Set API &key...")
        self.account.SetHelpText(
            "Enter the chosen provider's API key securely, with optional family-wide saving."
        )
        self.load = wx.Button(self, label="&Load account voices")
        self.load.SetHelpText(
            "Ask ElevenLabs for your account's voice list. Does not send document text."
        )
        self.component = wx.Button(self, label="&Download voice or engine...")
        self.component.SetHelpText("Download a missing offline voice or engine after confirmation.")
        self.browse = wx.Button(self, label="&Browse for installed component...")
        self.browse.SetHelpText("Choose a licensed DECtalk DLL or a custom Piper ONNX model.")
        self.ffmpeg = wx.Button(self, label="Install FFmpe&g...")
        self.ffmpeg.SetHelpText("Download the optional encoder for MP3 and other audio formats.")
        self.preview = wx.Button(self, label="&Preview voice")
        self.preview.SetHelpText(
            "Play a short neutral sample using the chosen voice. "
            "Online previews need consent and may use credits."
        )
        self.document_preview = wx.Button(self, label="Preview docume&nt audio")
        self.document_preview.SetHelpText(
            "Hear a short part of the document or selected text using this voice and settings. "
            "No audio file is saved. Online previews may use credits."
        )
        for button, handler in (
            (self.account, self._account),
            (self.load, self._load),
            (self.component, self._download),
            (self.browse, self._browse),
            (self.ffmpeg, self._download_ffmpeg),
            (self.preview, self._preview),
            (self.document_preview, self._preview_document),
        ):
            button.Bind(wx.EVT_BUTTON, handler)
            root.Add(button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        self.status = wx.StaticText(self, label="Choose the voice and export format.")
        root.Add(self.status, 0, wx.ALL, 8)
        self.go = wx.Button(self, wx.ID_OK, "Save Audio...")
        self.go.SetHelpText("Review cloud use when applicable and choose where to save the audio.")
        close = wx.Button(self, wx.ID_CANCEL, "Cancel")
        close.SetHelpText("Close without exporting the document.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(self.go)
        buttons.AddButton(close)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(root)
        self.SetMinSize(self.FromDIP((480, 420)))
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.engine.Bind(wx.EVT_CHOICE, lambda _event: self._change_engine())
        self.voice.Bind(wx.EVT_CHOICE, lambda _event: self._update_voice())
        self._change_engine()
        self._restore_preferences()
        self.engine.SetFocus()

    def _restore_preferences(self) -> None:
        p = self.remembered
        if p.voice:
            selection = next(
                (idx for idx, row in enumerate(self.voice_rows) if row.id == p.voice),
                wx.NOT_FOUND,
            )
            self.voice.SetSelection(selection)
        if self.model.FindString(p.model) != wx.NOT_FOUND:
            self.model.SetStringSelection(p.model)
        if self.format.FindString(p.format.upper()) != wx.NOT_FOUND:
            self.format.SetStringSelection(p.format.upper())
        self.rate.SetValue(p.rate)
        self.speed.SetValue(p.speed_percent / 100)
        self._update_voice()

    def remember_settings(self) -> None:
        if self.local_settings is None:
            return
        prefs = ExportPreferences(
            engine=self.engine_id,
            voice=self.voice_id,
            model=self.model.GetStringSelection(),
            format=self.format.GetStringSelection().lower(),
            rate=spin_value(self.rate),
            speed_percent=round(spin_value(self.speed) * 100),
            volume=spin_value(self.volume),
            pitch=spin_value(self.pitch),
            sentence_pause=spin_value(self.pause),
            cleanup=self.cleanup.GetValue(),
            pronunciations=self.pronunciations.GetValue(),
        )
        self.local_settings.speech_export_preferences = prefs.to_dict()
        self.owner.app.save_settings()

    def spoken_text(self) -> str:
        return prepare_spoken_text(
            self.text,
            self.engine_id,
            cleanup=self.cleanup.GetValue(),
            pronunciations=self.pronunciations.GetValue(),
            family_settings=self.family_settings,
            project_dir=self.project_dir,
        )

    @property
    def engine_id(self) -> str:
        return voices.ENGINES[max(0, self.engine.GetSelection())][0]

    @property
    def voice_id(self) -> str:
        idx = self.voice.GetSelection()
        return str(self.voice_rows[idx].id) if 0 <= idx < len(self.voice_rows) else ""

    def _message(self, text: str, *, question: bool = False) -> int:
        style = (
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
            if question
            else wx.OK | wx.ICON_INFORMATION
        )
        return show_message_box(text, _TITLE, style, parent=self)

    def _run(self, title: str, work: Any) -> tuple[bool, Any]:
        try:
            return True, run_audio_job(self, title, work)
        except (TTSCancelledError, DownloadCancelled):
            self.status.SetLabel("Cancelled.")
        except Exception:  # noqa: BLE001 - avoid exposing document or API key in exception text
            self._message(
                "The audio operation failed. Check the selected voice, "
                "components or account and try again."
            )
        return False, None

    def _set_voices(self, rows: list[Any]) -> None:
        self.voice_rows = rows
        self.voice.Set(row_labels(self.engine_id, rows))
        if rows:
            self.voice.SetSelection(0)
        self._update_voice()

    def _change_engine(self) -> None:
        self.key = ""
        self.custom_path = None
        engine = self.engine_id
        online = engine in CLOUD_ENGINES
        self.volume.Enable(engine == "sapi5")
        self.pitch.Enable(engine == "espeak")
        self.pause.Enable(not online)
        if online and safe_mode(self.owner):
            self._set_voices([])
            self.model.Set([])
            self.model.Disable()
            self.account.Disable()
            self.load.Disable()
            self.browse.Disable()
            self.rate.Disable()
            self.speed.Disable()
            self._refresh_formats()
            self.status.SetLabel("Online speech is unavailable in Safe Mode.")
            return
        if online:
            try:
                self.key = voices.account_key(engine)
            except Exception:  # noqa: BLE001 - continue to explicit key entry
                pass
        self.model.Set(cloud_tts.models_for(engine) if online else [])
        if self.model.GetCount():
            self.model.SetSelection(0)
        self.model.Enable(online)
        self.account.Enable(online)
        self.load.Enable(engine == "elevenlabs")
        self.rate.Enable(engine in {"sapi5", "macos", "espeak", "dectalk"})
        self.speed.Enable(engine in {"kokoro", "phonon"})
        self.speed.SetRange(*((0.85, 1.3) if engine == "phonon" else (0.5, 2.0)))
        self.speed.SetValue(1.0)
        self.browse.Enable(engine in {"dectalk", "piper"})
        try:
            # No network call: cloud catalogue entries here are built-in.
            self._set_voices(voices.voice_options(engine))
        except Exception:  # noqa: BLE001 - discovery failure is not an app crash
            self._set_voices([])
        self._refresh_formats()

    def _update_voice(self) -> None:
        engine = self.engine_id
        try:
            ready = bool(self.voice_id) and voices.component_ready(
                engine, self.voice_id, self.custom_path
            )
        except Exception:  # noqa: BLE001 - optional engine discovery may fail
            ready = False
        if engine in CLOUD_ENGINES:
            ready = ready and bool(self.key) and not safe_mode(self.owner)
        self.go.Enable(ready)
        from quill.core.speech.voice_preview_assets import sample_path

        self.recorded_sample = (
            sample_path(engine, self.voice_id)
            if not ready and engine not in CLOUD_ENGINES
            else None
        )
        self.preview.Enable(ready or self.recorded_sample is not None)
        self.preview.SetLabel(
            "&Preview prerecorded voice sample" if self.recorded_sample else "&Preview voice"
        )
        self.document_preview.Enable(ready and bool(document_preview_text(self.text)))
        self.component.Enable(
            engine in {"kokoro", "phonon", "piper", "espeak"}
            and not ready
            and bool(self.voice_id)
            and not safe_mode(self.owner)
        )
        message = (
            "Ready to preview or save."
            if ready
            else "Choose an available voice, set its key, or install a component."
        )
        self.status.SetLabel(
            "Prerecorded voice sample available before downloading."
            if self.recorded_sample
            else (
                "Choose a voice or load your account voices to restore a saved custom voice."
                if engine == "elevenlabs" and not self.voice_id
                else message
            )
        )

    def _refresh_formats(self) -> None:
        from quill.core.speech.ffmpeg import ffmpeg_available

        installed = ffmpeg_available()
        selected = self.format.GetStringSelection()
        self.format.Set([
            fmt.upper() for fmt in available_formats(self.engine_id, ffmpeg=installed)
        ])
        if self.format.GetCount():
            if not self.format.SetStringSelection(selected):
                self.format.SetSelection(0)
        self.ffmpeg.Enable(not installed and not safe_mode(self.owner))

    def _account(self, _event: Any) -> None:
        if safe_mode(self.owner) or self.engine_id not in CLOUD_ENGINES:
            return
        engine = self.engine_id
        dlg = wx.PasswordEntryDialog(
            self, "Enter only the selected provider's API key.", "Speech API key"
        )
        try:
            if show_modal_dialog(dlg, "Speech API key") != wx.ID_OK:
                return
            key = dlg.GetValue().strip()
        finally:
            dlg.Destroy()
        if not key:
            return
        self.key = key
        if (
            self._message(
                "Save this key securely for the selected provider in the QUILL family?",
                question=True,
            )
            == wx.YES
        ):
            try:
                voices.save_account_key(engine, key)
            except Exception:  # noqa: BLE001
                self._message(
                    "The key could not be saved securely. It can still be used for this dialog."
                )
        self._update_voice()

    def _load(self, _event: Any) -> None:
        if self.engine_id != "elevenlabs" or not self.key or safe_mode(self.owner):
            self._message("Configure the ElevenLabs key first.")
            return
        if (
            self._message(
                "Load your ElevenLabs account voice names? No document text is sent.", question=True
            )
            != wx.YES
        ):
            return
        key = self.key
        ok, result = self._run(
            "Load ElevenLabs voices",
            lambda _cancel, _progress: voices.voice_options("elevenlabs", api_key=key),
        )
        if ok and result:
            wanted = self.voice_id or (
                self.remembered.voice if self.remembered.engine == "elevenlabs" else ""
            )
            self._set_voices(result)
            if wanted:
                self.voice.SetSelection(
                    next(
                        (idx for idx, row in enumerate(self.voice_rows) if row.id == wanted),
                        wx.NOT_FOUND,
                    )
                )
                self._update_voice()
        elif ok:
            self._message("No account voices were returned. Check the key and connection.")

    def _browse(self, _event: Any) -> None:
        engine = self.engine_id
        kind = (
            "ONNX model (*.onnx)|*.onnx"
            if engine == "piper"
            else "DECtalk runtime (DECtalk.dll)|DECtalk.dll"
        )
        with wx.FileDialog(
            self,
            "Choose installed speech component",
            wildcard=kind,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if show_modal_dialog(dlg, "Choose installed speech component") == wx.ID_OK:
                self.custom_path = Path(dlg.GetPath())
                self._update_voice()

    def _download(self, _event: Any) -> None:
        self._download_engine(self.engine_id, self.voice_id)

    def _download_ffmpeg(self, _event: Any) -> None:
        self._download_engine("ffmpeg", "")

    def _download_engine(self, engine: str, voice: str) -> None:
        if safe_mode(self.owner):
            return
        if (
            self._message(
                f"Download the {engine} component or voice using QUILL's existing "
                "public download service? No document text is sent.",
                question=True,
            )
            != wx.YES
        ):
            return
        custom_path = self.custom_path if engine == "piper" else None
        ok, _result = self._run(
            "Download speech component",
            lambda cancel, progress: voices.install_voice_component(
                engine, voice, cancel, progress, custom_path=custom_path
            ),
        )
        if ok:
            if engine != "ffmpeg":
                self._set_voices(voices.voice_options(engine))
                for idx, row in enumerate(self.voice_rows):
                    if row.id == voice:
                        self.voice.SetSelection(idx)
                        break
                self._update_voice()
            self._refresh_formats()

    def spec(self) -> SynthesisSpec:
        return voices.make_spec(
            self.engine_id,
            self.voice_id,
            rate=spin_value(self.rate),
            speed=spin_value(self.speed),
            model=self.model.GetStringSelection(),
            key=self.key,
            custom_path=self.custom_path,
            volume=spin_value(self.volume) / 100 if self.volume.IsEnabled() else 1.0,
            pitch=spin_value(self.pitch) if self.pitch.IsEnabled() else None,
            sentence_pause_ms=spin_value(self.pause) if self.pause.IsEnabled() else 0,
        )

    def approve_cloud(self, text: str, spec: SynthesisSpec) -> bool:
        if spec.engine not in CLOUD_ENGINES:
            return True
        if safe_mode(self.owner):
            return False
        label = cloud_tts.provider_label(spec.engine)
        cost = cloud_tts.format_cost(
            cloud_tts.estimate_cost_usd(spec.engine, spec.model, len(text))
        )
        return (
            self._message(
                f"Send {len(text):,} characters to {label} for the selected voice? "
                f"This uses your account's quota and may cost money. {cost}.",
                question=True,
            )
            == wx.YES
        )

    def _preview_document(self, _event: Any) -> None:
        if self.document_preview.IsEnabled():
            self._play_preview(document_preview_text(self.spoken_text()))

    def _preview(self, _event: Any) -> None:
        if not self.preview.IsEnabled():
            return
        if self.recorded_sample is not None:
            from quill.ui.voice_preview_playback import play_file_preview

            sample = self.recorded_sample
            self._run(
                "Playing prerecorded voice sample",
                lambda cancel, _progress: play_file_preview(sample, lambda: not cancel.is_set()),
            )
            return
        self._play_preview(_SAMPLE)

    def _play_preview(self, text: str) -> None:
        spec = self.spec()
        if not self.approve_cloud(text, spec):
            return

        def work(cancel: Any, progress: Any) -> None:
            from quill.ui.voice_preview_playback import play_file_preview

            with tempfile.TemporaryDirectory(prefix="quill-voice-preview-") as directory:
                suffix = ".mp3" if spec.engine == "elevenlabs" else ".wav"
                output = Path(directory) / ("sample" + suffix)
                export_editor_audio(
                    text, output, spec, cancel=cancel, cloud_approved=True, progress=progress
                )
                play_file_preview(output, lambda: not cancel.is_set())

        self._run("Preview speech voice", work)
