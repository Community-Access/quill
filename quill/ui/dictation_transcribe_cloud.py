"""Transcribe a Recording's cloud rows: Google Gemini, OpenAI and Microsoft Azure.

A mixin for :class:`~quill.ui.dictation_transcribe_dialog.TranscribeFileDialog`,
kept apart so the window stays within its size budget (GATE-11). It reads which
services are set up (``cloud_files.py``) on a worker, because that asks the key
store, and adds the **Add a Cloud Service...** button that opens Set Up Cloud
Transcription when the host can open it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import wx

__all__ = ["TranscribeCloudRows"]


class TranscribeCloudRows:
    """The cloud half of the Speech model list; the dialog supplies the rest."""

    _cloud: list[tuple[str, str, str]]
    _openai_off: bool
    _setup_cloud: Callable[[Any], None] | None
    _load_cloud_rows: bool
    model: Any
    _selected_model_id: str | None = None
    _safe: Callable[[], bool]

    def _init_cloud(
        self,
        setup_cloud: Callable[[Any], None] | None,
        load: bool,
        safe: Callable[[], bool] = lambda: False,
    ) -> None:
        self._safe = safe
        self._cloud_revision = 0
        self._cloud = []
        self._openai_off = False
        self._setup_cloud = setup_cloud
        self._load_cloud_rows = load

    def _add_cloud_button(self, root: Any, pad: int) -> None:
        """The button under the Speech model list, only when the host can open setup."""
        if self._setup_cloud is None:
            return
        self.add_cloud = wx.Button(self, label="Add a Cloud Ser&vice...")  # type: ignore[arg-type]
        self.add_cloud.SetHelpText(
            "Opens Set Up Cloud Transcription, where you save your own key for Google "
            "Gemini, OpenAI or Microsoft Azure. When you close it, the services you set "
            "up join the Speech model list. Sign in with the provider to obtain an API key. "
            "Azure also needs your Speech region or address. Choose a model yourself. "
            "Setup never sends your recording. Approve the cost and upload separately."
        )
        self.add_cloud.Bind(wx.EVT_BUTTON, lambda _e: self._on_add_cloud())
        root.Add(self.add_cloud, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, pad)

    def _load_cloud(self, *, online: bool = True) -> None:
        """Read keys off the UI thread. Ignore results from a previous setup."""
        from quill.ui.update_download import thread_submit

        self._cloud_revision += 1
        revision = self._cloud_revision

        def work(**_kwargs: Any) -> tuple[list[tuple[str, str, str]], bool]:
            from quill.core.windows_dictation.cloud_files import (
                offered_models,
                openai_switched_off,
                safe_mode_on,
            )

            return offered_models(), safe_mode_on() or openai_switched_off()

        def show(result: Any) -> None:
            if self and self._cloud_revision == revision:
                self.show_cloud(list(result[0]), bool(result[1]))
                # A Radio handoff cannot trigger even an online model lookup.
                if online and not self._openai_off:
                    self._load_openai()

        def done(_name: str, result: Any) -> None:
            wx.CallAfter(show, result)

        thread_submit("quill-transcribe-cloud-models", work, on_success=done)

    def _load_openai(self) -> None:
        """Read only an enabled account's live file model list on a worker."""
        from quill.ui.update_download import thread_submit

        revision = self._cloud_revision

        def work(**_kwargs: Any) -> list[str]:
            from quill.core.windows_dictation.cloud_files import openai_switched_off, safe_mode_on
            from quill.core.windows_dictation.openai_models import (
                list_transcription_models,
                load_key,
            )

            if safe_mode_on() or openai_switched_off() or self._cloud_revision != revision:
                return []
            key = load_key()
            return list_transcription_models(key)[0] if key else []

        def show(models: list[str]) -> None:
            if self and self._cloud_revision == revision and not self._openai_off:
                self.show_openai(models)

        def done(_name: str, result: Any) -> None:
            wx.CallAfter(show, list(result))

        thread_submit("quill-transcribe-openai-models", work, on_success=done)

    def show_openai(self, models: Sequence[str]) -> None:
        """Keep the actual selection when model discovery finishes."""
        if self:
            self._openai = list(models)
            self._fill_models()

    def show_cloud(self, rows: Sequence[tuple[str, str, str]], openai_off: bool = False) -> None:
        """Add the Gemini and Azure rows set up here, keeping the person's choice."""
        if not self:
            return
        self._cloud = list(rows)
        self._openai_off = openai_off
        self._fill_models()

    def _on_add_cloud(self) -> None:
        """Set Up Cloud Transcription, then the list again with what was set up."""
        if self._setup_cloud is None or self._safe():
            return
        self._setup_cloud(self)
        if not self:
            return
        from quill.core.windows_dictation.cloud_files import is_cloud_model

        if is_cloud_model(self._selected_model_id or ""):
            self._selected_model_id = None
            if not self._load_cloud_rows:
                self._fill_models()
        if self._load_cloud_rows:
            self._openai = []
            self.show_cloud([], True)
            if not self._safe():
                self._load_cloud()
        self.model.SetFocus()

    # Supplied by the dialog.
    def _fill_models(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError
