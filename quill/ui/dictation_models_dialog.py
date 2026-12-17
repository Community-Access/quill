"""Optional speech models shared by both editors and Transcribe.

A recommendation never downloads a model. The user confirms the source,
size, licence and destination. Metered-network checks, pinned hashes,
resumable downloads and removal use the shared model store.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable
from typing import Any

import wx

from quill.core.model_download_work import download_failure, download_with_progress, downloading
from quill.core.windows_dictation import model_advice, model_store, speed_check
from quill.core.windows_dictation.model_catalog import (
    CATALOGUE,
    DownloadableModel,
    downloadable,
    megabytes,
    offered,
)
from quill.core.windows_dictation.model_catalog_speakers import is_speaker_model, speaker_downloaded
from quill.ui import dictation_model_text as model_text
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_message_box
from quill.ui.dictation_model_advice import RecordingOffer, add_advice
from quill.ui.dictation_retired_speakers import is_retired, remove_retired
from quill.ui.dpi import dip_size

__all__ = ["SpeechModelsDialog", "offer_to_remove_replaced", "open_speech_models", "will_offer"]

_PAD = 8
_TINY_ROW = (
    "Whisper tiny, Lightweight: built in. Fastest and lightest, weakest accuracy; a "
    "VS Code alternative. Already installed."
)
#: Where the built-in Whisper tiny sits in the list: after the VS Code models.
_TINY_AFTER = "whisper_base"


class SpeechModelsDialog(wx.Dialog):
    """The optional speech models. :attr:`chosen` is set by Use for Dictation."""

    def __init__(
        self,
        parent: Any,
        announce: Callable[[str], None] | None = None,
        *,
        run_check: Callable[[], speed_check.SpeedCheck] | None = None,
        language: str = "en",
        select: str = "",
        recording: RecordingOffer | None = None,
    ) -> None:
        style = wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        if recording:
            style |= wx.MINIMIZE_BOX
        super().__init__(parent, title="Speech Models", style=style)
        self._recording = recording
        self._announce = announce or (lambda _text: None)
        self.chosen: str | None = None
        self._check: speed_check.SpeedCheck | None = None
        self._language = language
        self._recommendation: model_advice.Recommendation | None = None
        self._cancel = threading.Event()
        self._busy: DownloadableModel | None = None
        self._last_quarter = -1
        #: One entry per list row: a model, or None for the built-in tiny row.
        self._rows: list[DownloadableModel | None] = []
        if recording:
            self._rows.extend(recording.models)
        else:
            for model in CATALOGUE:
                if not offered(model, installed=model_store.installed(model)):
                    continue
                self._rows.append(model)
                if model.id == _TINY_AFTER:
                    self._rows.append(None)
            self._rows.extend(model_text.speaker_rows())

        root = wx.BoxSizer(wx.VERTICAL)
        if recording:
            recording.add_controls(self, root, _PAD)
        else:
            add_advice(self, root, _PAD)

        label = wx.StaticText(self, label="Speech &models:")
        self.models = wx.ListBox(self, choices=[self._row_text(row) for row in self._rows])
        self.models.SetName("Speech models")
        self.models.SetHelpText(
            "The optional speech models, the ones VS Code offers first and then the rest of "
            "the Whisper family. Each row says its tier (Lightweight, Balanced or High "
            "accuracy), what the model is good for, its size and whether it is on this "
            "computer. Details below say more. Speaker finding (Nemotron) is used only by Find "
            "speakers in Transcribe a Recording, never for dictation. A computer that ran a test "
            "build may also list Earlier speaker finding models: Find speakers no longer uses "
            "them, and Remove frees their space."
        )
        if recording:
            self.models.SetHelpText(
                "This model works with the selected language. Read Details, then choose Download."
            )
        self.models.Bind(wx.EVT_LISTBOX, lambda _e: self._show_details())
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.models, 1, wx.EXPAND | wx.ALL, _PAD)

        details_label = wx.StaticText(self, label="De&tails:")
        self.details = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.details.SetName("Details")
        self.details.SetHelpText(
            "About the chosen model: what it is better at, its languages, download and "
            "disk size, what computer suits it and whether this one should keep up, its "
            "published accuracy, its licence and where it is saved."
        )
        root.Add(details_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.details, 1, wx.EXPAND | wx.ALL, _PAD)

        progress_label = wx.StaticText(self, label="&Progress:")
        self.progress = wx.TextCtrl(self, style=wx.TE_READONLY)
        self.progress.SetName("Download progress")
        self.progress.SetHelpText(
            "How far the current download has got, or how it ended. "
            "Open a download notification to find the job in Progress. "
            "If it failed, check the details there and choose Retry."
        )
        self.gauge = wx.Gauge(self, range=100)
        self.gauge.SetName("Download progress")
        self.gauge.SetHelpText("How far the current download has got.")
        root.Add(progress_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.progress, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, _PAD)

        if recording:
            recording.add_start(self, root, _PAD)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.download = wx.Button(self, label="&Download...")
        self.download.SetHelpText(
            "Download the chosen model, after a question that names where it comes from, "
            "its size, its licence and where it will be saved. A download that was "
            "stopped carries on from where it stopped."
        )
        self.cancel_download = wx.Button(self, label="Cance&l Download")
        self.cancel_download.SetHelpText(
            "Stop the download. What has arrived is kept, so Download carries on later."
        )
        self.remove = wx.Button(self, label="&Remove")
        self.remove.SetHelpText("Delete the chosen model from this computer to free the space.")
        self.use = wx.Button(self, label="&Use for Dictation")
        self.use.SetHelpText(
            "Choose this downloaded model as the speech engine. Dictation Settings shows "
            "it chosen; press OK there to keep it."
        )
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close this window. A download in progress is stopped and kept.")
        for button in (self.download, self.cancel_download, self.remove, self.use, close):
            buttons.Add(button, 0, wx.RIGHT, _PAD)
        root.Add(buttons, 0, wx.ALL, _PAD)
        if recording:
            recording.controls(self, close)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 680, 720))
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.download.Bind(wx.EVT_BUTTON, self._on_download)
        self.cancel_download.Bind(wx.EVT_BUTTON, lambda _e: self._cancel.set())
        self.remove.Bind(wx.EVT_BUTTON, self._on_remove)
        self.use.Bind(wx.EVT_BUTTON, self._on_use)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
        ids = [row.id if row is not None and not is_retired(row) else "" for row in self._rows]
        self.models.SetSelection(ids.index(select) if select and select in ids else 0)
        if recording:
            self._check = speed_check.latest()
        self._show_details()
        if not recording:
            self._show_advice(speed_check.latest())
            self._start_check(run_check or speed_check.run)
        self.models.SetFocus()

    # -- the list ----------------------------------------------------------- #

    def _row_text(self, row: DownloadableModel | None) -> str:
        return _TINY_ROW if row is None else model_text.row_text(row)

    def selected(self) -> DownloadableModel | None:
        index = self.models.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _refresh(self) -> None:
        chosen = self.models.GetSelection()
        for index, row in enumerate(self._rows):
            text = self._row_text(row)
            if self.models.GetString(index) != text:
                self.models.SetString(index, text)
        # wxMSW's SetString re-inserts the row; put the selection back, quietly.
        if chosen != wx.NOT_FOUND and self.models.GetSelection() != chosen:
            self.models.SetSelection(chosen)
        self._show_details()

    def details_text(self, model: DownloadableModel) -> str:
        return model_text.details_text(model, self._check, checking=not self._recording)

    def _show_details(self) -> None:
        model = self.selected()
        if model is None:
            self.details.SetValue(_TINY_ROW + " It is the built-in Whisper engine.")
        else:
            self.details.SetValue(self.details_text(model))
        here = model is not None and model_text.complete(model)
        idle = self._busy is None
        elsewhere = model is not None and idle and downloading(str(model.id))  # Retry, or elsewhere
        allowed = (
            idle and model is not None and not here and not elsewhere and not is_retired(model)
        )
        if self._recording:
            allowed = self._recording.update_actions(self, model, allowed)
        self.download.Enable(allowed)
        self.cancel_download.Enable(not idle)
        partly = model is not None and model_text.status(model).startswith(("Partly", "Downloaded"))
        self.remove.Enable(idle and model is not None and (here or partly))
        self.use.Enable(idle and here and not is_speaker_model(model))

    # -- the two-second check ----------------------------------------------- #

    def _start_check(self, run_check: Callable[[], speed_check.SpeedCheck]) -> None:
        def work() -> None:
            result = run_check()
            wx.CallAfter(self._check_done, result)

        threading.Thread(  # GATE-40-OK: two-second speed check, result marshalled back
            target=work, name="quill-dictation-speed-check", daemon=True
        ).start()

    def _check_done(self, result: speed_check.SpeedCheck) -> None:
        if not self:
            return
        self._check = result
        self._show_details()
        self._show_advice(result)

    # -- the recommendation (D-22) ------------------------------------------ #

    def _show_advice(self, check: speed_check.SpeedCheck) -> None:
        """Write the recommendation for *check* and the chosen priority. Silent:
        the text is there to read, and a check finishing is not news."""
        priority = model_advice.PRIORITIES[max(0, self.priority.GetSelection())][0]
        advice = model_advice.recommend(check, self._language, priority=priority)
        self._recommendation = advice
        self.advice.SetValue(advice.details)
        self.show_recommended.Enable(self._recommended_row() is not None)
        # Enabled whenever there is advice, so Tab always reaches it; pressing it
        # when the model is not here says so rather than sitting greyed out.
        self.switch_recommended.Enable(bool(advice.model_id))

    def _recommended_row(self) -> int | None:
        advice = self._recommendation
        if advice is None:
            return None
        for index, row in enumerate(self._rows):
            row_id = "whisper" if row is None else row.id  # the built-in tiny row
            if row_id == advice.model_id:
                return index
        return None  # Moonshine, built in, has no row here

    def _on_priority(self, _event: Any) -> None:
        self._show_advice(self._check or speed_check.latest())
        if self._recommendation is not None:
            # The focus stays on the choice, so the new advice is news.
            self._announce(f"Recommended: {self._recommendation.name}.")

    def _on_show_recommended(self, _event: Any) -> None:
        index = self._recommended_row()
        if index is None:
            return
        self.models.SetSelection(index)
        self._show_details()
        self.models.SetFocus()  # the reader says the row it lands on

    def _on_switch_recommended(self, _event: Any) -> None:
        advice = self._recommendation
        if advice is None:
            return
        if self._busy is not None:  # closing would stop the download silently
            self._tell(
                "A model is downloading. Wait for it, or press Cancel Download first.",
                wx.ICON_INFORMATION,
            )
            return
        if not advice.built_in:
            model = downloadable(advice.model_id)
            if model is None or not model_store.installed(model):
                # Said before focus moves, so the box does not cut off the row.
                self._tell(
                    f"{advice.name} is not on this computer yet. Download it, then switch.",
                    wx.ICON_INFORMATION,
                )
                self._on_show_recommended(None)
                return
        self.chosen = advice.model_id
        self.EndModal(wx.ID_OK)

    # -- download ----------------------------------------------------------- #

    def confirmation(self, model: DownloadableModel) -> str:
        return model_text.confirmation(model, self._check)

    def _on_download(self, _event: Any, *, start: bool = False) -> None:
        model = self.selected()
        if model is None or self._busy is not None or model_text.complete(model):
            return
        if start and (not self._recording or not self._recording.can_start(model)):
            return
        if downloading(str(model.id)):  # Retry in the Progress window, or another app
            return self._tell(f"{model.name} is already downloading.", wx.ICON_INFORMATION)
        if os.environ.get("QUILL_SAFE_MODE") == "1" or (
            self._recording and self._recording.safe_mode()
        ):
            self._tell("Downloading speech models is turned off in Safe Mode.", wx.ICON_WARNING)
            return
        problem = model_store.free_space_problem(model)
        if problem:
            if self._recording:
                return self._recording.blocked(self, model, problem)
            return self._tell(problem, wx.ICON_WARNING)
        from quill.core.net_metered import METERED, connection_cost

        if connection_cost() == METERED and not self._ask(
            f"This connection is metered. {model.name} is {megabytes(model.download_bytes)}. "
            "Download it anyway?"
        ):
            return
        question = self.confirmation(model)
        if self._recording:
            question += "\n\n" + self._recording.action(start)
        if not self._ask(question):
            return
        if self._recording:
            if self._recording.safe_mode():
                return
            self._recording.start = start
        self._begin(model)

    def _begin(self, model: DownloadableModel) -> None:
        self._busy = model
        self._cancel.clear()
        self._last_quarter = -1
        self.gauge.SetValue(0)
        self.progress.SetValue(f"Downloading {model.name}...")
        # Move before disabling Download on Windows. Put the next focus on Cancel.
        self.models.SetFocus()
        self._show_details()
        self.cancel_download.SetFocus()
        self._announce(f"Downloading {model.name}.")

        def progress(fraction: float, _message: str) -> None:
            wx.CallAfter(self._on_progress, fraction)

        owner = getattr(self._announce, "__self__", None)

        def work() -> None:
            from quill.ui.model_transfer_progress import show_transfer

            item_id = ""

            def started(reporter: Any) -> None:
                nonlocal item_id
                item_id = reporter.item_id
                if owner is not None and hasattr(owner, "_announce"):
                    show_transfer(owner, reporter)

            try:
                download_with_progress(
                    model,
                    progress=progress,
                    should_cancel=self._cancel.is_set,
                    on_start=started,
                )
            except BaseException as error:  # noqa: BLE001 - reported as a sentence
                wx.CallAfter(self._finished, model, error, item_id)
                return
            wx.CallAfter(self._finished, model, None, item_id)

        threading.Thread(  # GATE-40-OK: user-started model download, results marshalled back
            target=work, name="quill-dictation-model-download", daemon=True
        ).start()

    def _on_progress(self, fraction: float) -> None:
        if not self or self._busy is None:
            return
        percent = int(fraction * 100)
        self.gauge.SetValue(percent)
        if not self.progress.HasFocus():
            self.progress.SetValue(f"Downloading {self._busy.name}: {percent} percent.")
        quarter = percent // 25
        if not self._recording and 0 < quarter < 4 and quarter != self._last_quarter:
            self._last_quarter = quarter
            from quill.ui.transcription_notify import app_in_front

            if app_in_front():
                self._announce(f"{percent} percent.")

    def _finished(
        self, model: DownloadableModel, error: BaseException | None, item_id: str = ""
    ) -> None:
        if not self:
            return
        from quill.core.release_assets import DownloadCancelled

        self._busy = None
        if self._recording:
            if self._cancel.is_set():
                error = DownloadCancelled()
            if error is None:
                self._recording.item_id = item_id
                self.chosen = model.id
                if self.IsModal():
                    self.EndModal(wx.ID_OK)
                return
            self._recording.start = False
        if error is None:
            self.gauge.SetValue(100)
            said = (
                speaker_downloaded(model)
                if is_speaker_model(model)
                else f"{model.name} is downloaded. Press Use for Dictation, or choose it in "
                "the Speech engine list."
            )
        elif isinstance(error, DownloadCancelled):
            said = (
                self._recording.stopped(model, model_store.installed(model))
                if self._recording
                else f"Download of {model.name} stopped. What arrived is kept; Download carries on."
            )
        else:
            reason = download_failure(error, model.name).rstrip(".")
            said = (
                self._recording.failure(model, reason) + " Details are in Progress."
                if self._recording
                else f"{reason}. Open Progress and choose Retry."
            )
        # Move only if the focused button will be disabled. Keep a reader's caret.
        on_cancel = self.cancel_download.HasFocus()
        if on_cancel:
            self.models.SetFocus()
        if not self.progress.HasFocus():
            self.progress.SetValue(said)
        self._refresh()
        if on_cancel and error is None and self.use.IsEnabled():
            self.use.SetFocus()
        if isinstance(error, DownloadCancelled):
            self._announce(said)
        else:
            from quill.ui.transcription_notify import finish_dialog_download

            finish_dialog_download(model, error, item_id, said, self._announce)
        if self._recording and on_cancel and self.download.IsEnabled():
            self.download.SetFocus()

    # -- remove and use ----------------------------------------------------- #

    def _on_remove(self, _event: Any) -> None:
        model = self.selected()
        if model is None or self._busy is not None:
            return
        if is_retired(model):
            return remove_retired(self, model)
        if not self._ask(
            f"Remove {model.name} from this computer? It frees {megabytes(model.disk_bytes)}, "
            "for QUILL and QUILL Lite alike. You can download it again later."
        ):
            return
        try:
            model_store.remove(model.id)
        except model_store.ModelDownloadError as error:
            self._tell(str(error.args[0]), wx.ICON_WARNING)
            return
        self.progress.SetValue(f"{model.name} was removed. {megabytes(model.disk_bytes)} freed.")
        self.models.SetFocus()  # Move before disabling Remove on Windows.
        self._refresh()
        self._announce(f"{model.name} removed.")

    def _on_use(self, _event: Any) -> None:
        model = self.selected()
        if (
            self._busy is None
            and model is not None
            and not is_speaker_model(model)
            and model_store.installed(model)
        ):
            if self._recording:
                self._recording.use = True
            self.chosen = model.id
            self.EndModal(wx.ID_OK)

    def _on_destroy(self, event: Any) -> None:
        if event.GetEventObject() is self:
            self._cancel.set()  # a download still running stops; its bytes stay
        event.Skip()

    # -- asking ------------------------------------------------------------- #

    def _ask(self, question: str) -> bool:
        answer = show_message_box(
            question, "Speech Models", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self
        )
        return answer == wx.YES

    def _tell(self, sentence: str, icon: int) -> None:
        show_message_box(sentence, "Speech Models", wx.OK | icon, self)


def _engine_name(engine_id: str) -> str:
    model = downloadable(engine_id)
    if model is not None:
        return model.name
    from quill.core.windows_dictation.engines import engine_info

    return engine_info(engine_id).label.split(" (")[0]


def will_offer(old_engine: str, new_engine: str, *, in_use: bool = False) -> bool:
    """Whether :func:`offer_to_remove_replaced` would ask: a switch away from a
    downloaded model still on this computer, which dictation is not holding."""
    if in_use or not old_engine or old_engine == new_engine:
        return False
    model = downloadable(old_engine)
    return model is not None and model_store.installed(model)


def offer_to_remove_replaced(
    parent: Any,
    old_engine: str,
    new_engine: str,
    announce: Callable[[str], None],
    *,
    in_use: bool = False,
) -> bool:
    """After a switch from *old_engine* to *new_engine* has been saved, offer to
    delete the old model's files. Returns whether they were deleted.

    No is the default: deleting is the one answer that costs a download to undo.
    Not asked while dictation may hold the old model (*in_use*), when there is
    nothing to delete (a built-in engine, a model not here) or nothing changed.
    The question leads with the switch, so it stands on its own when heard
    straight after the window that made it; a caller announcing the switch
    itself should skip that when :func:`will_offer` says the box will say it.
    """
    if not will_offer(old_engine, new_engine, in_use=in_use):
        return False
    model = downloadable(old_engine)
    assert model is not None  # will_offer checked
    freed = megabytes(model.disk_bytes)
    answer = show_message_box(
        f"Now using {_engine_name(new_engine)}. Delete {model.name} to free {freed}? "
        "QUILL, QUILL Lite and QUILL Transcribe share its files; any of them still set "
        f"to {model.name} will need it downloaded again.",
        "Delete Old Speech Model",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        parent,
    )
    if answer != wx.YES:
        return False
    try:
        model_store.remove(model.id)
    except model_store.ModelDownloadError:
        show_message_box(
            f"{model.name} could not be deleted; something may still be using it. "
            "Remove it in Speech Models later.",
            "Delete Old Speech Model",
            wx.OK | wx.ICON_WARNING,
            parent,
        )
        return False
    announce(f"{model.name} deleted. {freed} freed.")
    return True


def open_speech_models(
    parent: Any,
    announce: Callable[[str], None] | None = None,
    *,
    language: str = "en",
    select: str = "",
) -> str | None:
    """Show Speech Models; return the model chosen with Use for Dictation or
    Switch to Recommended Model, if any.
    *language* is the dictation language, which the recommendation follows;
    *select* is the id of the row to start on (Find speakers' models)."""
    from quill.ui.dialog_contract import show_modal_dialog

    dialog = SpeechModelsDialog(parent, announce, language=language, select=select)
    try:
        show_modal_dialog(dialog, "Speech Models")
        return dialog.chosen
    finally:
        dialog.Destroy()
