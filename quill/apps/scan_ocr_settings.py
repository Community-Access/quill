"""Accessible OCR model and setup preferences for QUILL Scan."""

from __future__ import annotations

import os
import sys
import threading
from typing import Any

import wx

from quill.core.release_assets import DownloadCancelled
from quill.io.scanning import docling_setup, model_store
from quill.io.scanning.docling_engine import discover_docling
from quill.io.scanning.models import (
    CATALOGUE,
    DOCLING_ID,
    RAPIDOCR_V6_ID,
    TESSERACT_ID,
    WINDOWS_ID,
    ModelSpec,
)
from quill.io.scanning.recognition import Preferences, engine_available, installed_engine
from quill.stability.safe_mode import should_enable_safe_mode
from quill.stability.task_manager import UiLifetimeToken
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.off_thread import shared_task_manager
from quill.ui.spoken_name import set_spoken_name

__all__ = ["ScanPreferencesDialog", "edit_preferences"]

_PAD = 8


class ScanPreferencesDialog(wx.Dialog):
    """Choose, inspect and explicitly install a local OCR model."""

    def __init__(self, parent: Any, prefs: Preferences) -> None:
        super().__init__(
            parent,
            title="QUILL Scan Preferences",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._busy: ModelSpec | None = None
        self._removing = False
        self._cancel = threading.Event()
        self._lifetime = UiLifetimeToken()
        self._last_quarter = -1
        self._host = parent
        self._saved: Preferences | None = None
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label=(
                "Recognition stays on this computer unless you deliberately use one of the AI "
                "commands. OCR Models names what each engine is good at, its privacy, licence, "
                "size and caveats. Nothing downloads just by selecting a row."
            ),
        )
        intro.Wrap(700)
        root.Add(intro, 0, wx.ALL, _PAD)

        models_label = wx.StaticText(self, label="&OCR models:")
        self.models = wx.ListBox(
            self,
            choices=[self._row_text(spec, prefs) for spec in CATALOGUE],
            style=wx.LB_SINGLE,
        )
        set_spoken_name(self.models, "OCR models")
        self.models.SetHelpText(
            "Local OCR choices in suggested order. The selected row's details appear below."
        )
        self.models.Bind(wx.EVT_LISTBOX, self._show_details)
        root.Add(models_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.models, 1, wx.EXPAND | wx.ALL, _PAD)

        details_label = wx.StaticText(self, label="Model de&tails:")
        # A plain EDIT control, not RichEdit: JAWS reads and brailles it by line
        # (the Weather 3.0.1 lesson). No app but the two editors needs RichEdit.
        self.details = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_spoken_name(self.details, "OCR model details")
        self.details.SetHelpText(
            "What the model does, recommendation, languages, speed and accuracy cautions, "
            "privacy, licence, source and local installation status."
        )
        root.Add(details_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.details, 2, wx.EXPAND | wx.ALL, _PAD)

        download_row = wx.BoxSizer(wx.HORIZONTAL)
        self.setup = wx.Button(self, label="&Set Up Model...")
        self.setup.SetHelpText(
            "Set up the selected engine after confirmation. Granite includes Python and "
            "Docling. The model files are verified with SHA-256."
        )
        self.cancel_download = wx.Button(self, label="Cancel Do&wnload")
        self.cancel_download.SetHelpText("Stop the active model download and keep what arrived.")
        self.remove = wx.Button(self, label="&Remove Model")
        self.remove.SetHelpText("Delete an optional downloaded model to free disk space.")
        for button in (self.setup, self.cancel_download, self.remove):
            download_row.Add(button, 0, wx.RIGHT, _PAD)
        self.setup.Bind(wx.EVT_BUTTON, self._on_setup)
        self.cancel_download.Bind(wx.EVT_BUTTON, lambda _event: self._cancel.set())
        self.remove.Bind(wx.EVT_BUTTON, self._on_remove)
        root.Add(download_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        progress_label = wx.StaticText(self, label="&Progress:")
        self.progress = wx.TextCtrl(self, style=wx.TE_READONLY)
        set_spoken_name(self.progress, "OCR model download progress")
        self.progress.SetHelpText(
            "How far the current model download or setup has got, in words. It is empty "
            "when nothing is downloading."
        )
        self.gauge = wx.Gauge(self, range=100)
        set_spoken_name(self.gauge, "OCR model download progress")
        self.gauge.SetHelpText(
            "The same download progress as a percentage bar. Cancel Download stops it and "
            "keeps what has arrived."
        )
        root.Add(progress_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.progress, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        tesseract = wx.StaticBox(self, label="Tesseract and Docling")
        tesseract_box = wx.StaticBoxSizer(tesseract, wx.VERTICAL)
        # Each label is created immediately before its field, so Windows pairs the
        # access key and the spoken name with the right edit box.
        fields = (
            (
                "executable",
                "Tesseract e&xecutable (optional)",
                "Tesseract executable",
                prefs.executable,
                "Leave blank for PATH, registry and common-folder discovery.",
            ),
            (
                "language",
                "Tesseract &language",
                "Tesseract language code",
                prefs.language,
                "An installed Tesseract language code, for example eng or eng+deu.",
            ),
            (
                "data",
                "Tesseract data &folder (optional)",
                "Tesseract language data folder",
                prefs.tessdata,
                "Leave blank for Tesseract's default tessdata location.",
            ),
            (
                "docling",
                "Docli&ng executable (optional)",
                "Docling executable",
                prefs.docling_executable,
                "Leave blank for PATH, or point at a separately installed docling command.",
            ),
        )
        for attribute, label, spoken, value, help_text in fields:
            tesseract_box.Add(wx.StaticText(tesseract, label=label), 0, wx.ALL, 4)
            control = wx.TextCtrl(tesseract, value=value)
            set_spoken_name(control, spoken)
            control.SetHelpText(help_text)
            setattr(self, attribute, control)
            # Statuses re-check on leaving a box, not per keystroke (each check
            # walks the registry); Use Selected Model re-checks regardless.
            control.Bind(wx.EVT_KILL_FOCUS, self._paths_changed)
            tesseract_box.Add(control, 0, wx.EXPAND | wx.ALL, 4)
        root.Add(tesseract_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer(1)
        ok = wx.Button(self, wx.ID_OK, "&Use Selected Model")
        cancel = wx.Button(self, wx.ID_CANCEL, "Close")
        ok.SetDefault()
        ok.SetHelpText("Save the selected OCR model and these engine paths.")
        cancel.SetHelpText("Close without changing the current OCR model.")
        buttons.Add(ok, 0, wx.RIGHT, _PAD)
        buttons.Add(cancel, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)

        self.SetSizer(root)
        self.SetSize(dip_size(self, 760, 820))
        self.SetMinSize(dip_size(self, 620, 620))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, cancel, modeless=False)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
        selected = next(
            (index for index, spec in enumerate(CATALOGUE) if spec.id == prefs.engine), 0
        )
        self.models.SetSelection(selected)
        self._show_details()
        self.models.SetFocus()

    def draft(self, spec: ModelSpec | None = None) -> Preferences:
        selected = spec or self.selected()
        return Preferences(
            engine=selected.id if selected is not None else WINDOWS_ID,
            executable=self.executable.GetValue().strip(),
            language=self.language.GetValue().strip() or "eng",
            tessdata=self.data.GetValue().strip(),
            docling_executable=self.docling.GetValue().strip(),
        )

    def selected(self) -> ModelSpec | None:
        index = self.models.GetSelection()
        return CATALOGUE[index] if 0 <= index < len(CATALOGUE) else None

    def _status(self, spec: ModelSpec, prefs: Preferences | None = None) -> str:
        draft = prefs or self.draft(spec)
        if spec.is_downloadable:
            if not model_store.installed(spec):
                return "Not downloaded"
            if not engine_available(draft, spec.id):
                return "Downloaded, but its OCR runtime is unavailable"
            return "Ready on this computer"
        if spec.id == DOCLING_ID and docling_setup.installed():
            found = discover_docling(draft.docling_executable)
            if found == docling_setup.executable():
                return "Installed by QUILL and tested offline"
        if engine_available(draft, spec.id):
            if spec.id == DOCLING_ID:
                return "External Docling found. Check that the model is cached."
            return "Ready on this computer"
        if spec.id == TESSERACT_ID:
            return "Set up Tesseract"
        if spec.id == DOCLING_ID:
            return (
                "Choose Install Granite Docling"
                if docling_setup.supported()
                else "Automatic setup requires Windows x64. Use manual setup or choose RapidOCR"
            )
        if spec.id == RAPIDOCR_V6_ID:
            return "Included in packaged releases; unavailable in this source environment"
        return "Windows OCR language unavailable"

    def _row_text(self, spec: ModelSpec, prefs: Preferences | None = None) -> str:
        badge = "Recommended" if spec.recommended else "Experimental" if spec.experimental else ""
        prefix = f"{badge}. " if badge else ""
        plain = f"{spec.plain_name}: " if spec.plain_name else ""
        return (
            f"{plain}{spec.name}. {prefix}{spec.tagline}. "
            f"{self._status(spec, prefs) if prefs is not None else self._status(spec)}."
        )

    def details_text(self, spec: ModelSpec) -> str:
        recommendation = "Recommended for most CPU scans." if spec.recommended else ""
        if spec.experimental:
            recommendation = "Experimental choice: compare before relying on its output."
        sizes = (
            "Setup can download several GB. Allow 12 GB of free space."
            if spec.id == DOCLING_ID
            else f"Download: {spec.download_size}. On disk: {spec.disk_size}."
        )
        rows = [
            spec.description,
            f"Good for: {spec.good_for}",
            f"Languages: {spec.languages}",
            f"Speed and quality caveats: {spec.cautions}",
            recommendation,
            f"Privacy: {spec.privacy}",
            f"Licence: {spec.licence} — {spec.licence_url}",
            f"Source: {spec.source_url}",
            f"Availability: {spec.availability}",
            sizes,
            f"Status: {self._status(spec)}.",
        ]
        rows.append(self._location(spec))
        if spec.setup:
            rows.append(f"Setup: {spec.setup}")
        return "\n".join(row for row in rows if row)

    def _location(self, spec: ModelSpec) -> str:
        """Where this model is on this computer, or what is missing (qs.md 4.5)."""
        if spec.id == TESSERACT_ID:
            return self._tesseract_location()
        if spec.id == WINDOWS_ID:
            return "Found: built into Windows."
        if spec.id == RAPIDOCR_V6_ID:
            return "Found: included with QUILL Scan."
        if spec.id == DOCLING_ID:
            found = discover_docling(self.docling.GetValue().strip())
            return f"Found: {found}" if found else "Not found: no Docling command on this computer."
        if spec.is_downloadable:
            folder = model_store.model_folder(spec)
            if model_store.installed(spec):
                return f"Found: {folder}"
            return "Not downloaded yet. Download Model saves it on this computer."
        return ""

    def _tesseract_location(self) -> str:
        # The path boxes are overrides, so they are blank when discovery works;
        # say what discovery found, or a blank box reads as "nothing installed".
        found = installed_engine(self.executable.GetValue().strip())
        if found is None:
            return (
                "Not found on PATH, in the registry or in the usual install folders. "
                "Type the folder that holds tesseract.exe into Tesseract executable."
            )
        return f"Found: {found}"

    def _paths_changed(self, event: Any) -> None:
        event.Skip()
        if self and not self.IsBeingDeleted():
            self._refresh_rows()

    def _refresh_rows(self) -> None:
        for index, spec in enumerate(CATALOGUE):
            value = self._row_text(spec)
            if self.models.GetString(index) != value:
                self.models.SetString(index, value)
        self._show_details()

    def _show_details(self, _event: Any = None) -> None:
        spec = self.selected()
        if spec is None:
            return
        self.details.SetValue(self.details_text(spec))
        idle = self._busy is None
        downloadable = spec.is_downloadable
        installed = downloadable and model_store.installed(spec)
        granite = spec.id == DOCLING_ID and docling_setup.supported()
        label = "&Download Model..." if downloadable else "&Set Up Model..."
        if granite:
            installed = docling_setup.installed()
            label = "In&stall Granite Docling..."
        self.setup.SetLabel(label)
        self.setup.Enable(idle and not installed)
        self.remove.Enable(idle and (installed or (granite and docling_setup.folder().is_dir())))
        self.cancel_download.Enable(not idle and not self._removing)

    def _tell(self, message: str, *, warning: bool = False) -> None:
        style = wx.OK | (wx.ICON_WARNING if warning else wx.ICON_INFORMATION)
        from quill.ui.dialog_contract import show_message_box

        show_message_box(message, "QUILL Scan OCR Models", style, self)

    def _ask(self, message: str) -> bool:
        from quill.ui.dialog_contract import show_message_box

        return show_message_box(
            message,
            "QUILL Scan OCR Models",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        ) in (wx.YES, wx.ID_YES)

    def _on_setup(self, _event: Any) -> None:
        spec = self.selected()
        if spec is None or self._busy is not None:
            return
        granite = spec.id == DOCLING_ID and docling_setup.supported()
        if not spec.is_downloadable and not granite:
            if spec.id == TESSERACT_ID:
                callback = getattr(self._host, "check_tesseract", None)
                if callable(callback):
                    callback(True)
                return
            self._tell(spec.setup or spec.availability)
            return
        if model_store.installed(spec) or (granite and docling_setup.installed()):
            self._tell(f"{spec.name} is already ready.")
            return
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            self._tell("Downloading OCR models is turned off in Safe Mode.", warning=True)
            return
        from quill.core.net_metered import METERED, connection_cost

        if granite:
            problem = docling_setup.space_problem()
            if problem:
                self._tell(problem, warning=True)
                return
            advice = docling_setup.ram_advice()
            warning = f"{advice}\n\n" if advice else ""
            cost = "This connection is metered. " if connection_cost() == METERED else ""
            if self._ask(
                f"{warning}{cost}Install Granite Docling 258M for offline OCR?\n\n"
                "QUILL will download and run uv, Python, Docling and PyTorch from PyPI, "
                "GitHub and PyTorch, and download IBM's Apache 2.0 model from Hugging Face. "
                "The download can be several GB. Allow at least 12 GB of free space.\n\n"
                f"Installation folder: {docling_setup.folder()}\n"
                "Setup checks a generated test image offline. Your pages stay on this computer. "
                "External installations are kept. Choose Use Selected Model to save your choice."
            ):
                self._begin_download(spec)
            return
        problem = model_store.free_space_problem(spec)
        if problem:
            self._tell(problem, warning=True)
            return
        if connection_cost() == METERED and not self._ask(
            f"This connection is metered. {spec.name} downloads {spec.download_size}. "
            "Download it anyway?"
        ):
            return
        if not self._ask(
            f"Download {spec.name}?\n\n"
            f"Source: {spec.source_url}\n"
            f"Download: {spec.download_size}. On disk: {spec.disk_size}.\n"
            f"Saved in: {model_store.model_folder(spec)}\n"
            f"Licence: {spec.licence}.\n\n"
            "Only the model files are downloaded. Scanned pages are never uploaded."
        ):
            return
        self._begin_download(spec)

    def _begin_download(self, spec: ModelSpec) -> None:
        self._busy = spec
        self._cancel.clear()
        self._last_quarter = -1
        self.gauge.SetValue(0)
        self.progress.SetValue(f"Downloading {spec.name}...")
        self._show_details()
        self.cancel_download.SetFocus()

        cancelled = self._cancel.is_set

        def work(*, progress_callback: Any, **_task: Any) -> None:
            if spec.id == DOCLING_ID:
                docling_setup.install(
                    lambda fraction, message: progress_callback((fraction, message)), cancelled
                )
                return
            model_store.download(
                spec,
                progress=lambda fraction, message: progress_callback((fraction, message)),
                should_cancel=cancelled,
            )

        # The task manager owns the worker and delivers on the UI thread; the
        # lifetime token drops a result that arrives after the dialog has gone.
        shared_task_manager().submit(
            "scan-ocr-model-download",
            work,
            on_progress=lambda _op, step: self._on_progress(*step),
            on_success=lambda _op, _result: self._download_finished(spec, None),
            on_failure=lambda _op, error: self._download_finished(spec, error),
            ui_lifetime=self._lifetime,
        )

    def _on_progress(self, fraction: float, message: str) -> None:
        if not self or self._busy is None:
            return
        value = max(0, min(100, round(fraction * 100)))
        quarter = value // 25
        self.gauge.SetValue(value)
        self.progress.SetValue(f"{message} {value}%")
        if quarter != self._last_quarter:
            self._last_quarter = quarter
            if self._busy.id == DOCLING_ID:
                self._host._announce(f"{message} {value} percent.")
            else:
                self._host._announce(f"Downloading OCR model, {value} percent.")

    def _download_finished(self, spec: ModelSpec, error: BaseException | None) -> None:
        if not self:
            return
        self._busy = None
        self._cancel.clear()
        if isinstance(error, DownloadCancelled):
            self.progress.SetValue("Download stopped. Download again to carry on.")
            self._host._announce("OCR model download stopped. What arrived is kept.")
        elif error is not None:
            self.progress.SetValue(str(error))
            self._host._announce(str(error))
        else:
            # The person's Docling executable field is theirs: it keeps
            # priority over the managed install, so setup never blanks it.
            self.gauge.SetValue(100)
            self.progress.SetValue(f"{spec.name} is ready.")
            self._host._announce(f"{spec.name} is ready for OCR.")
        self._refresh_rows()
        if spec.id == DOCLING_ID:
            self.models.SetFocus()

    def _on_remove(self, _event: Any) -> None:
        spec = self.selected()
        if spec is None or self._busy is not None:
            return
        if spec.id == DOCLING_ID and docling_setup.folder().is_dir():
            if self._ask(
                "Remove QUILL’s private Docling, Python and model files? "
                "External installations will be kept."
            ):
                self._removing = True
                self._busy = spec
                self.progress.SetValue("Removing Granite Docling...")
                self._show_details()
                self.models.SetFocus()

                def finished(error: BaseException | None) -> None:
                    self._busy = None
                    self._removing = False
                    self._refresh_rows()
                    message = (
                        "Close any running Docling tasks and try removal again."
                        if error
                        else "QUILL’s Granite Docling installation was removed."
                    )
                    self.progress.SetValue(message)
                    self._host._announce(message)

                shared_task_manager().submit(
                    "scan-docling-remove",
                    lambda **_task: docling_setup.remove(),
                    on_success=lambda _op, _result: finished(None),
                    on_failure=lambda _op, error: finished(error),
                    ui_lifetime=self._lifetime,
                )
            return
        if not spec.is_downloadable:
            return
        if not self._ask(f"Remove {spec.name} from this computer and free about {spec.disk_size}?"):
            return
        try:
            model_store.remove(spec)
        except model_store.ModelDownloadError as exc:
            self._tell(str(exc), warning=True)
            return
        self._refresh_rows()
        self._host._announce(f"{spec.name} removed.")

    def _on_ok(self, event: wx.CommandEvent) -> None:
        if self._busy is not None:
            self._tell(
                "Wait for removal to finish."
                if self._removing
                else "A model is downloading. Wait, or choose Cancel Download first.",
                warning=True,
            )
            return
        spec = self.selected()
        if spec is None:
            return
        prefs = self.draft(spec)
        if not engine_available(prefs, spec.id):
            if spec.is_downloadable and model_store.installed(spec):
                self._tell(
                    f"{spec.name} is downloaded, but its OCR runtime is unavailable. "
                    "Repair or reinstall QUILL Scan, then try again.",
                    warning=True,
                )
                return
            self._tell(
                f"{spec.name} is not ready on this computer. Set it up first, then choose "
                "Use Selected Model.",
                warning=True,
            )
            return
        self._saved = prefs
        event.Skip()

    def _on_destroy(self, event: Any) -> None:
        # Destroy events from child controls reach the dialog too; only its own counts.
        if event.GetEventObject() is not self:
            event.Skip()
            return
        self._lifetime.invalidate()
        if self._busy is not None:
            self._cancel.set()

    def saved(self) -> Preferences | None:
        return self._saved


def edit_preferences(parent: Any, prefs: Preferences) -> Preferences | None:
    with ScanPreferencesDialog(parent, prefs) as dialog:
        if show_modal_dialog(dialog, "QUILL Scan Preferences") != wx.ID_OK:
            return None
        return dialog.saved() or dialog.draft()
