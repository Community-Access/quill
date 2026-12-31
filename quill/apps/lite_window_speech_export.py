"""Lazy native document-to-audio command for QUILL Lite."""

from __future__ import annotations


class DocumentSpeechExportMixin:
    def cmd_export_speech_audio(self) -> None:
        from pathlib import Path

        import wx

        from quill.apps.lite_speech_export_dialog import _TITLE, SpeechExportDialog
        from quill.core.ai.tts import TTSCancelledError
        from quill.core.speech.document_speech import CLOUD_ENGINES
        from quill.core.speech.editor_audio_export import export_editor_audio, prepare_editor_text
        from quill.ui.agent_presenting_output import presenting
        from quill.ui.dialog_contract import show_message_box, show_modal_dialog
        from quill.ui.editor_audio_progress import run_audio_job
        from quill.ui.richedit_editing import RICH
        from quill.ui.transcription_queue_host import safe_mode

        if presenting(self):
            self._announce("Exit Presenting before exporting document audio.")
            return
        selection = self.control.GetStringSelection()
        language = "plain" if self.editor.mode == RICH else self.document_language()
        text = prepare_editor_text(selection or self.control.GetValue(), language)
        if not text:
            self._announce("There is no readable text to export.")
            return
        label = f"{'Selected text' if selection else 'Current document'}: {len(text):,} characters"
        dialog = SpeechExportDialog(self, text, label)
        try:
            if show_modal_dialog(dialog, _TITLE) != wx.ID_OK or not dialog.go.IsEnabled():
                return
            spec = dialog.spec()
            text = dialog.spoken_text()
            fmt = dialog.format.GetStringSelection().lower()
            if not fmt or not text or not dialog.approve_cloud(text, spec):
                return
            dialog.remember_settings()
        finally:
            dialog.Destroy()
        source = self.path
        stem = source.stem if source else "Document"
        with wx.FileDialog(
            self,
            "Save speech audio",
            defaultFile=f"{stem}.{fmt}",
            wildcard=f"{fmt.upper()} audio (*.{fmt})|*.{fmt}",
            style=wx.FD_SAVE,
        ) as dlg:
            if show_modal_dialog(dlg, "Save speech audio") != wx.ID_OK:
                return
            target = Path(dlg.GetPath())
        if not target.suffix:
            target = target.with_suffix("." + fmt)
        if target.suffix.lower() != "." + fmt or (
            source is not None and target.resolve() == source.resolve()
        ):
            self._announce(
                "Choose a different audio file with the selected format. "
                "The original document is unchanged."
            )
            return
        overwrite = target.exists()
        if (
            overwrite
            and show_message_box(
                f"Replace {target.name} after the export succeeds?",
                _TITLE,
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                parent=self,
            )
            != wx.YES
        ):
            return
        if spec.engine in CLOUD_ENGINES and safe_mode(self):
            self._announce("Online speech is unavailable in Safe Mode.")
            return
        try:
            result = run_audio_job(
                self,
                "Generating speech audio",
                lambda cancel, progress: export_editor_audio(
                    text,
                    target,
                    spec,
                    cancel=cancel,
                    cloud_approved=spec.engine in CLOUD_ENGINES,
                    overwrite=overwrite,
                    progress=progress,
                ),
            )
        except TTSCancelledError:
            self._announce("Speech export cancelled.")
        except Exception:  # noqa: BLE001 - no provider response text, credentials or document in status
            self._announce(
                "Speech export failed. Your document and any previous audio file were preserved. "
                "Check the voice, format, account or destination."
            )
        else:
            self._announce(f"Speech audio saved to {result}.")
        self.control.SetFocus()
