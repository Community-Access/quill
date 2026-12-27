"""Bind a reviewed local voice result to one exact native composer and range."""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.ai.voice_capture import ComposerTarget


class NativeComposerVoiceTarget:
    def __init__(
        self, composer: Callable[[], wx.TextCtrl | None], pending: Callable[[], object | None]
    ) -> None:
        self.composer = composer
        self.pending = pending
        self._revision = 0
        self._control: wx.TextCtrl | None = None
        self._snapshot: tuple[str, tuple[int, int]] | None = None
        self._empty = object()

    def changed(self) -> None:
        self._revision += 1

    def _on_text(self, event: wx.CommandEvent) -> None:
        self.changed()
        event.Skip()

    def target(self) -> ComposerTarget:
        try:
            control = self.composer()
        except RuntimeError:
            control = None
        if not self._live(control):
            control = None
        if control is not self._control:
            self.close()
            self._control = control
            self.changed()
            if control is not None:
                control.Bind(wx.EVT_TEXT, self._on_text)
        try:
            snapshot = (control.GetValue(), control.GetSelection()) if control is not None else None
        except RuntimeError:
            self.close()
            self.changed()
            control, snapshot = None, None
        if snapshot != self._snapshot:
            self._snapshot = snapshot
            self.changed()
        try:
            pending = self.pending()
        except RuntimeError:
            pending = self._empty  # owner unavailable: never permit insertion
        return ComposerTarget(
            control if control is not None else self._empty, self._revision, pending
        )

    @staticmethod
    def _live(control: wx.TextCtrl | None) -> bool:
        try:
            return bool(control and not control.IsBeingDeleted())
        except RuntimeError:
            return False

    def _validated(self, expected: ComposerTarget) -> wx.TextCtrl | None:
        if not expected.same_as(self.target()) or expected.pending_approval is not None:
            return None
        control = self._control
        try:
            if control is not None and control.IsEditable() and control.IsEnabled():
                return control
        except RuntimeError:
            pass
        return None

    def insert_selection(self, expected: ComposerTarget, text: str) -> bool:
        """Replace exactly the originally reviewed native selection, never send."""
        control = self._validated(expected)
        if control is None or self._snapshot is None or not text.strip():
            return False
        _, (start, end) = self._snapshot
        # wx positions can count UTF-16 or CRLF differently than Python
        # strings. Never slice the draft or infer a new end from len(text).
        control.Replace(start, end, text)
        self.changed()
        return True

    def append(self, expected: ComposerTarget, text: str) -> bool:
        control = self._validated(expected)
        if control is None:
            return False
        value = control.GetValue()
        selection = control.GetSelection()
        control.SetInsertionPointEnd()
        control.WriteText(("\n" if value and not value.endswith("\n") else "") + text)
        control.SetSelection(*selection)
        self.changed()
        return True

    def close(self) -> None:
        previous, self._control = self._control, None
        if previous is not None:
            try:
                previous.Unbind(wx.EVT_TEXT, handler=self._on_text)
            except RuntimeError:
                pass
        self._snapshot = None
