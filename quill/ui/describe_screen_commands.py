"""Describe the Screen, the Active Window, the Focused Item or the Clipboard Picture.

Four commands, shared by QUILL and QUILL Lite (#2282), mixed into both editors
through :class:`quill.ui.hosted_ai_commands.HostedAiMixin` -- so neither editor
writes a line of them, and QUILL Lite cannot be ahead of QUILL. In QUILL each
one can also be a **system-wide** key (Tools > Global Hotkeys), and Describe the
Active Window has one by default, so "what does this inaccessible window show?"
is one keystroke from anywhere in Windows.

What happens on a press, in order, and why in that order:

1. **Safe Mode and the AI switch.** Safe Mode sends nothing anywhere; with AI
   switched off the command says where the switch is. Nothing is captured.
2. **Capture, at once.** On a worker, before any question can be asked: a
   Yes/No box is a window, and a window opened before the capture would be
   what got captured. The capture is read for text on this computer straight
   away (Windows OCR, no network) -- see "text first" in
   :mod:`quill.core.describe_screen`.
3. **The gates.** The connection must be able to see pictures (10A.8: on one
   that cannot, the switch is offered in one Yes/No and nothing is sent), and
   the first picture on each connection asks the family's picture consent, No
   the default. Refused anywhere, the capture is deleted unsent.
4. **The request** goes through the shared AI service's ``describe_image``,
   whose answer is already cleaned (#2276).
5. **The answer.** A short spoken summary -- the first sentence -- and the whole
   result in the AI Result window, read-only, with the text read on this
   computer and the AI's words each labelled. Copy and Insert Below are there;
   **Save the Picture** is the only way the pixels are ever kept.

The capture file exists only while the request runs and is deleted when it
ends, however it ends (:func:`quill.platform.windows.describe_capture.discard`).

The idea comes from Kelly Ford's QuickDescribe (TheIdeaPlace, MIT licence);
QUILL re-implements it and copies no code.
"""

from __future__ import annotations

from typing import Any

from quill.core.describe_screen import (
    MODE_TITLES,
    DescribeMode,
    describe_prompt,
    is_text_heavy,
    result_text,
    spoken_summary,
    word_count,
)
from quill.ui.hosted_ai_service_support import _call_after, _submit

__all__ = ["DescribeScreenMixin", "capture_and_read"]

_SAFE_MODE = (
    "Describing the screen is off in Safe Mode, because it sends a picture to an AI. "
    "Restart QUILL normally to use it."
)

#: Said the moment a Describe command starts: the capture and the text read on
#: this computer take a moment, and a command is never silent (the 2026-11-02
#: report behind test_lite_no_silent_command_on_empty_document.py).
_CAPTURING: dict[DescribeMode, str] = {
    "screen": "Capturing the screen.",
    "window": "Capturing the active window.",
    "focus": "Capturing the focused item.",
    "clipboard": "Reading the clipboard picture.",
}

#: What the progress announcement names, by kind.
_WORKING: dict[DescribeMode, str] = {
    "screen": "Describing the screen.",
    "window": "Describing the active window.",
    "focus": "Describing the focused item.",
    "clipboard": "Describing the clipboard picture.",
}


def _read_text(path: Any) -> str:
    """The text Windows OCR finds in *path*, or "" when it cannot run. Never raises."""
    try:
        from quill.io.ocr import ocr_image

        return str(ocr_image(path).text or "").strip()
    except Exception:  # noqa: BLE001 - reading text first is a help, never a blocker
        return ""


def capture_and_read(mode: DescribeMode) -> tuple[Any, str, bytes]:
    """``(captured, text read here, png bytes)``. Runs on a worker; raises a sentence."""
    from quill.platform.windows.describe_capture import capture, discard, sweep_stale

    sweep_stale()  # any capture a request never got to delete (a route refused silently)
    captured = capture(mode)
    try:
        picture = captured.path.read_bytes()
    except OSError:
        discard(captured)
        raise
    return captured, _read_text(captured.path), picture


class DescribeScreenMixin:
    """The four Describe commands. Needs the hosted-AI hooks of ``HostedAiMixin``."""

    def cmd_describe_screen(self) -> None:
        """Describe everything on every display."""
        self._describe_start("screen")

    def cmd_describe_window(self) -> None:
        """Describe the window in front: QUILL's own from a menu, any app's by its key."""
        self._describe_start("window")

    def cmd_describe_focus(self) -> None:
        """Describe the item that has focus, found through UI Automation."""
        self._describe_start("focus")

    def cmd_describe_clipboard_picture(self) -> None:
        """Describe the picture, or picture file, on the clipboard."""
        self._describe_start("clipboard")

    # -- the steps -------------------------------------------------------- #

    def _describe_start(self, mode: DescribeMode) -> None:
        if self._ai_safe_mode():
            self._announce(_SAFE_MODE)
            return
        if not self._ai_switched_on():
            return
        self._describe_forget()

        def captured(_name: str, result: Any) -> None:
            _call_after(self._describe_captured, mode, *result)

        def failed(_name: str, error: BaseException) -> None:
            _call_after(self._announce, str(error) or "Nothing could be captured.")

        _submit(
            "quill-describe-capture",
            lambda **_kwargs: capture_and_read(mode),
            on_success=captured,
            on_failure=failed,
        )
        self._announce(_CAPTURING[mode])

    def _describe_captured(
        self, mode: DescribeMode, captured: Any, screen_text: str, picture: bytes
    ) -> None:
        """Back on the UI thread with a capture: the gates, then the request."""
        from quill.platform.windows.describe_capture import discard

        self._describe_pending = captured
        if not self._ai_capable("pictures"):
            self._describe_forget()
            return  # nothing sent; the switch was offered (codex.md 10A.8)
        from quill.ui import hosted_ai_picture_consent

        service = self._ai_service()
        connection = str(getattr(service, "connection_in_use", "") or "")
        if connection == "auto":
            connection = str(service.auto_connection(("text", "pictures")) or "")
        if not hosted_ai_picture_consent.ask_picture_consent(self, connection):
            self._describe_forget()
            self._announce("Nothing was sent.")
            return
        # From here the request owns the file and deletes it when it ends; a new
        # press must not pull it from under a request still reading it.
        self.__dict__.pop("_describe_pending", None)
        self._announce(_WORKING[mode])
        question = describe_prompt(
            mode,
            screen_text=screen_text,
            label=str(getattr(captured, "label", "") or ""),
            focus_role=str(getattr(captured, "focus_role", "") or ""),
            focus_name=str(getattr(captured, "focus_name", "") or ""),
        )

        def done(description: str) -> None:
            discard(captured)
            self._describe_show(mode, description, screen_text, captured, picture)

        def failed(said: str) -> None:
            discard(captured)
            self._announce(said)

        service.describe_image(
            captured.path,
            question,
            on_done=done,
            on_error=failed,
            requires=("text", "pictures"),
        )

    def _describe_forget(self) -> None:
        """Delete a capture still waiting, if any: a new press replaces it."""
        from quill.platform.windows.describe_capture import discard

        pending = self.__dict__.pop("_describe_pending", None)
        discard(pending)

    def _describe_show(
        self,
        mode: DescribeMode,
        description: str,
        screen_text: str,
        captured: Any,
        picture: bytes,
    ) -> None:
        """Say the summary, then open the whole result to read."""
        from quill.core.ai.chatgpt_ai_help import IMAGE_FEATURE
        from quill.ui.hosted_ai_pad import AiResultFrame

        self.__dict__.pop("_describe_pending", None)
        label = str(getattr(captured, "label", "") or "")
        summary = spoken_summary(description) or "The AI sent back no description."
        if is_text_heavy(screen_text):
            summary = f"Mostly text, {word_count(screen_text):,} words. {summary}"
        # A result QUILL alone knows, arriving in the background: GATE-13 allows it.
        self._announce(summary)
        parent = self._ai_parent()
        restore = getattr(self, "_restore_from_tray", None)
        shown = getattr(parent, "IsShown", None)
        iconized = getattr(parent, "IsIconized", None)
        hidden = (callable(shown) and not shown()) or (callable(iconized) and iconized())
        if hidden and callable(restore):
            restore()  # a window whose owner is hidden cannot be shown on its own
        holder: dict[str, Any] = {}
        frame = AiResultFrame(
            parent,
            action=IMAGE_FEATURE,
            title=MODE_TITLES[mode],
            text=result_text(mode, description, screen_text=screen_text, label=label),
            used="",
            on_replace=None,
            on_insert=getattr(self, "_insert_below", None),
            on_again=None,
            announce=self._announce,
            on_save=lambda: self._describe_save_picture(holder.get("frame"), picture),
        )
        holder["frame"] = frame
        self._show_ai_window(frame)

    def _describe_save_picture(self, parent: Any, picture: bytes) -> None:
        """Save the Picture: the one way the described pixels are ever kept."""
        import wx

        from quill.core.storage import write_bytes_atomic
        from quill.ui.dialog_contract import show_modal_dialog

        dialog = wx.FileDialog(
            parent,
            "Save the Picture",
            defaultFile="described-picture.png",
            wildcard="PNG pictures (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            if show_modal_dialog(dialog, "Save the Picture") != wx.ID_OK:
                return
            chosen = str(dialog.GetPath())
        finally:
            dialog.Destroy()
        from pathlib import Path

        path = Path(chosen)
        if path.suffix.lower() != ".png":
            path = path.with_suffix(".png")
        try:
            write_bytes_atomic(path, picture)
        except OSError as error:
            self._announce(f"The picture could not be saved: {error}")
            return
        self._announce(f"Picture saved as {path.name}.")
