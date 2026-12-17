"""Recover a local recording model without replacing the recording dialog."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

import wx

from quill.core.windows_dictation import recording_models as local
from quill.core.windows_dictation.file_models import default_model, file_models
from quill.core.windows_dictation.model_catalog import DownloadableModel, downloadable, megabytes
from quill.core.windows_dictation.speech_language import speech_language_label
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.dictation_model_advice import RecordingOffer


def _speech_models(
    parent: Any,
    offer: RecordingOffer,
    say: Callable[[str], None],
) -> DownloadableModel | None:
    from quill.ui.dictation_models_dialog import SpeechModelsDialog

    selection = offer.recommended.id if offer.recommended else ""
    dialog = SpeechModelsDialog(
        parent, say, language=parent._language(), recording=offer, select=selection
    )
    try:
        if show_modal_dialog(dialog, "Speech Models") == wx.ID_OK:
            return next((m for m in offer.models if m.id == dialog.chosen), None)
        return None
    finally:
        dialog.Destroy()


def _request(dialog: Any) -> tuple[Any, ...]:
    """Do not start changed files or options after a long modal download."""
    if len(dialog._paths) != 1 or dialog._model_scan_pending:
        return ()
    try:
        path = dialog._paths[0]
        stat = path.stat()
        if not path.is_file():
            return ()
    except OSError:
        return ()
    return (
        path,
        stat.st_ino,
        stat.st_size,
        stat.st_mtime_ns,
        dialog._language(),
        dialog.result,
        dialog.timestamps.GetValue(),
        dialog.obey.GetValue(),
        dialog.translate.GetValue(),
        dialog.speakers.value,
        dialog.speakers.speaker_count,
        dialog._selected_model_id,
    )


class RecordingModels:
    """Keep discovery, download, and consent separate. Only the owner queues a job."""

    def __init__(
        self,
        dialog: Any,
        saved: str,
        announce: Callable[[str], None] | None,
        safe_mode: Callable[[], bool],
    ) -> None:
        self.dialog = dialog
        self.saved = downloadable(saved)
        self.say = announce or (lambda _message: None)
        self.safe_mode = safe_mode
        self.inventory = local.Inventory({}, ())
        self.offer: DownloadableModel | None = None
        self.wait_for_choice = False
        self.busy = False
        self.revision = 0
        self.message = ""

    def add_button(self, root: Any, pad: int) -> None:
        self.button = wx.Button(self.dialog, label="Get More Mo&dels...")
        self.button.SetHelpText(
            "Open Speech Models to browse compatible models, sizes, sources and licences. "
            "Download keeps your selection. Use for Recording selects a model. Download and "
            "Transcribe also starts this job. All three keep your audio on this computer."
        )
        self.button.Bind(wx.EVT_BUTTON, lambda _event: self.download())
        root.Add(self.button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, pad)

    def scan(self) -> None:
        from quill.ui.update_download import thread_submit

        self.revision += 1
        revision = self.revision
        self.dialog._model_scan_pending = True

        def work(**_kwargs: Any) -> local.Inventory:
            return local.inventory()

        def finish(result: local.Inventory | None, error: BaseException | None) -> None:
            if not self.dialog or self.revision != revision:
                return
            if error is not None:
                self.inventory = local.Inventory({}, ())
                self.dialog._installed_models_failed(error)
                return
            assert result is not None
            self.inventory = result
            self.dialog._model_scan_pending = False
            self.dialog._model_scan_error = ""
            self.fill()
            if self.message:
                self.say(self.message)

        thread_submit(
            "quill-transcribe-installed-models",
            work,
            on_success=lambda _name, answer: wx.CallAfter(finish, answer, None),
            on_failure=lambda _name, error: wx.CallAfter(finish, None, error),
        )

    def fill(self) -> None:
        dialog = self.dialog
        language = dialog._language()
        offline = self.safe_mode() or dialog.purpose in ("offline", "wordpress")
        blocked = bool(self.inventory.problem or dialog._model_scan_error)
        can_segment = not (blocked or dialog._model_scan_pending)
        dialog._models = (
            file_models(
                language,
                dialog._openai if can_segment and not offline and not dialog._openai_off else (),
                installed=self.inventory.installed,
                built_in=self.inventory.built_in.get(language, ()),
                cloud=() if offline else dialog._cloud,
            )
            if language
            else []
        )
        dialog.model.Set([model.label for model in dialog._models])
        ids = [model.id for model in dialog._models]
        preferred = dialog._selected_model_id
        fallback = default_model(dialog._models)
        target = (
            preferred
            if preferred in ids
            else (fallback.id if fallback and not self.wait_for_choice else None)
        )
        # wx can select the first row on Set. It may be a cloud service.
        if ids:
            dialog.model.SetSelection(ids.index(target) if target else wx.NOT_FOUND)
        saved = self.saved if self.saved and language in self.saved.languages else None
        self.offer = self.inventory.download(language, saved.id if saved else "")
        self.button.Enable(not dialog._model_scan_pending)
        if hasattr(dialog, "add_cloud"):
            dialog.add_cloud.Enable(not offline)
        self.message = self._guidance(language, saved, fallback is not None)
        dialog._describe()

    def _guidance(self, language: str, saved: DownloadableModel | None, has_local: bool) -> str:
        dialog = self.dialog
        if not language:
            return "Unsupported recording language. Choose English or Spanish."
        if dialog._model_scan_pending:
            return "Checking local speech models and the voice detector..."
        if dialog._model_scan_error:
            return f"Could not check downloaded speech models. {dialog._model_scan_error}"
        if self.inventory.problem:
            base = self.inventory.problem + " OpenAI also needs the local voice detector."
        elif not has_local:
            base = "No local speech model is installed for this language."
        elif saved and saved not in self.inventory.installed:
            base = f"{saved.name} is missing. Another local model is available."
        else:
            return "Safe Mode blocks downloads and cloud transcription." if self.safe_mode() else ""
        if self.safe_mode():
            return base + " Safe Mode blocks downloads and cloud transcription."
        if self.offer:
            base += (
                f" Get More Models offers {self.offer.name} "
                f"({megabytes(self.offer.download_bytes)}) without sending audio."
            )
        elif not self.inventory.problem:
            base += " No compatible download is available. Repair the local speech runtime."
        if dialog._setup_cloud is not None:
            base += (
                " Choose a configured cloud model in Speech model, or choose Add a Cloud "
                "Service to set up your own provider key. You will be asked before sending audio."
            )
        return base

    def download(self) -> None:
        dialog = self.dialog
        if self.busy or dialog._model_scan_pending or dialog.chosen is not None:
            return
        models = self.inventory.catalogue(dialog._language())
        if not models:
            self.say(self.message or "No matching local model is available for this language.")
            dialog.about.SetFocus()
            if dialog._model_scan_error:
                self.scan()
            return
        initial = _request(dialog)
        title = ""
        if initial:
            episode = dialog.result.output.episode
            title = episode.title if episode else dialog._paths[0].name
            if episode and episode.start_ms is not None:
                title = f"the chapter {title} of {dialog._paths[0].name}"
        subject = dialog.result.destination
        if subject not in ("chapter", "episode"):
            subject = "recording" if len(dialog._paths) == 1 else ""
        offer = RecordingOffer(
            models=models,
            recommended=self.offer,
            title=title,
            subject=subject,
            language=speech_language_label(dialog._language()).split(" (")[0],
            preferred=bool(self.saved and self.saved == self.offer),
            safe_mode=self.safe_mode,
            translating=dialog.translate.GetValue(),
        )
        self.busy = True
        try:
            model = _speech_models(dialog, offer, self.say)
        finally:
            self.busy = False
        if not dialog:
            return
        if model is None:
            (dialog.model if offer.failed and dialog._models else self.button).SetFocus()
            return
        from quill.ui.transcription_notify import finish_dialog_download

        if not local.present(model.id, dialog._language()) or local.runtime()[0]:
            self.scan()
            said = offer.failure(model, "The model could not be verified")
            finish_dialog_download(model, ValueError(said), offer.item_id, said, self.say)
            self.button.SetFocus()
            return
        unchanged = bool(initial and initial == _request(dialog))
        if model not in self.inventory.installed:
            self.inventory = replace(self.inventory, installed=(*self.inventory.installed, model))
        if offer.use or (offer.start and unchanged):
            dialog._selected_model_id = model.id
            self.wait_for_choice = False
        elif current := dialog.selected_model():
            dialog._selected_model_id = current.id
        else:
            dialog._selected_model_id = None
            self.wait_for_choice = True
        self.fill()
        dialog.model.SetFocus()
        selected = dialog.selected_model()
        if (
            offer.start
            and unchanged
            and selected
            and selected.id == model.id
            and not self.safe_mode()
            and dialog.IsModal()
        ):
            dialog._on_ok(None)
        if offer.use:
            self.say(f"{model.name} selected. Choose Transcribe when ready.")
        else:
            # The queue owns the single announcement when the job starts.
            finish_dialog_download(
                model,
                None,
                offer.item_id,
                f"Model ready. {offer.kept()}",
                self.say,
                quiet=bool(dialog.chosen),
            )
