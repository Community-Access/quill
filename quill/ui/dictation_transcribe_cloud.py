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

    def _init_cloud(self, setup_cloud: Callable[[Any], None] | None, load: bool) -> None:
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
            "up join the Speech model list. Cloud models are never chosen for you."
        )
        self.add_cloud.Bind(wx.EVT_BUTTON, lambda _e: self._on_add_cloud())
        root.Add(self.add_cloud, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, pad)

    def _load_cloud(self) -> None:
        """The cloud services set up here, read on a worker (the key store is asked)."""
        from quill.ui.update_download import thread_submit

        def work(**_kwargs: Any) -> tuple[list[tuple[str, str, str]], bool]:
            from quill.core.windows_dictation.cloud_files import (
                offered_models,
                openai_switched_off,
            )

            return offered_models(), openai_switched_off()

        def done(_name: str, result: Any) -> None:
            wx.CallAfter(self.show_cloud, list(result[0]), bool(result[1]))

        thread_submit("quill-transcribe-cloud-models", work, on_success=done)

    def show_cloud(self, rows: Sequence[tuple[str, str, str]], openai_off: bool = False) -> None:
        """Add the Gemini and Azure rows set up here, keeping the person's choice."""
        if not self:
            return
        self._cloud = list(rows)
        self._openai_off = openai_off
        self._fill_models()

    def _on_add_cloud(self) -> None:
        """Set Up Cloud Transcription, then the list again with what was set up."""
        if self._setup_cloud is None:
            return
        self._setup_cloud(self)
        if self._load_cloud_rows:
            self._load_cloud()
            self._load_openai()
        self.model.SetFocus()

    # Supplied by the dialog.
    def _fill_models(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def _load_openai(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError
