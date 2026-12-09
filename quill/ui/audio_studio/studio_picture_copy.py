"""Copy Picture with Description in QUILL Studio (#2280).

**Copy Picture with Description** (Ctrl+Shift+F6) copies a described picture --
the one described last, or one from the folder described last -- with its
latest description as alt text, in the format chosen
(:mod:`quill.ui.picture_copy`), so it arrives described in Word or an email.
Nothing is sent, and the picture itself is never changed: the File format
copies a reference to it, which File Explorer pastes as a new copy.

The idea is Kelly Ford's QuickDescribe (MIT); the code is QUILL's. Mixed into
``StudioAiMixin`` beside :mod:`studio_ai_pictures`, so the adapter keeps having
no command of its own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.audio_studio.studio_ai_pictures import _ASKED_ALREADY, _ok

__all__ = ["StudioPictureCopyMixin"]

_COPY_TITLE = "Copy Picture with Description"


class StudioPictureCopyMixin:
    """Copy Picture with Description. Mixed in through ``StudioAiMixin``."""

    _studio_last_folder: Path | None = None

    def cmd_studio_copy_described_picture(self) -> None:
        """Copy Picture with Description (Ctrl+Shift+F6): a described picture, its
        description as alt text, in one chosen format. Nothing is sent."""
        from quill.core.ai.picture_batch import (
            default_results_root,
            load_results,
            results_folder,
        )

        folder = self._studio_last_folder
        if folder is None:
            self._studio_copy_choose_picture([])
            return
        self._announce("Looking up the pictures described before.")  # type: ignore[attr-defined]

        def ready(_task: Any, done: Any) -> None:
            self._studio_copy_choose_picture(done)

        def failed(_task: Any, _error: BaseException) -> None:
            self._studio_copy_choose_picture([])

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Find the pictures described before",
            lambda **_kw: load_results(results_folder(default_results_root(), folder)),
            on_success=ready,
            on_failure=failed,
            ui_lifetime=self._demo_lifetime(),  # type: ignore[attr-defined]
        )

    def _studio_copy_targets(self, done: Any) -> list[tuple[str, Any]]:
        """(label, what) for every picture with a description: the last one described
        (what is None), then each described picture of the last folder."""
        targets: list[tuple[str, Any]] = []
        last = getattr(self, "_studio_last_picture", None)
        answers = getattr(self, "_studio_last_answers", None) or []
        if last is not None and answers:
            targets.append((f"The picture you described last, {last[2]}", None))
        folder = self._studio_last_folder
        for result in done or []:
            if result.descriptions and folder is not None:
                targets.append((f"{result.relative}, in {folder.name}", result))
        return targets

    def _studio_copy_choose_picture(self, done: Any) -> None:
        """Which picture, when there is more than one; then the format, then the copy."""
        import wx

        targets = self._studio_copy_targets(done)
        if not targets:
            describe = self._studio_key("studio.describe_picture")
            folder = self._studio_key("studio.describe_folder")
            keys = f" ({describe} or {folder})" if describe and folder else ""
            self._announce(  # type: ignore[attr-defined]
                f"No described picture yet. Describe a picture or a folder first{keys}."
            )
            return
        index = 0
        if len(targets) > 1:
            dialog = wx.SingleChoiceDialog(
                self.frame,  # type: ignore[attr-defined]
                "Which picture?",
                _COPY_TITLE,
                [label for label, _what in targets],
            )
            try:
                if self._show_modal_dialog(dialog, _COPY_TITLE) != _ok():  # type: ignore[attr-defined]
                    return
                index = dialog.GetSelection()
            finally:
                dialog.Destroy()
        label, what = targets[min(max(index, 0), len(targets) - 1)]
        if what is None:
            data, _at, name = self._studio_last_picture  # type: ignore[attr-defined]
            answer = self._studio_last_answers[-1][1]  # type: ignore[attr-defined]
            answer = answer.removesuffix(_ASKED_ALREADY)
            self._studio_copy_picture(data, answer, Path(name).stem, None)
            return

        def work(**_kwargs: Any) -> bytes:
            from quill.core.ai.picture_batch import read_picture

            return read_picture(Path(what.path))

        def ready(_task: Any, data: bytes) -> None:
            source = Path(what.path)
            file = source if source.suffix.lower() in (".png", ".jpg", ".jpeg") else None
            self._studio_copy_picture(data, what.descriptions[-1].text, source.stem, file)

        def failed(_task: Any, error: BaseException) -> None:
            message = str(error.args[0]) if error.args else str(error)
            self._announce(f"{label} could not be read: {message}")  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Read a described picture",
            work,
            on_success=ready,
            on_failure=failed,
            ui_lifetime=self._demo_lifetime(),  # type: ignore[attr-defined]
        )

    def _studio_copy_picture(
        self, data: bytes, description: str, name: str, file: Path | None
    ) -> None:
        from quill.ui.picture_copy import copy_picture_with_description

        copy_picture_with_description(
            self.frame,  # type: ignore[attr-defined]
            self._announce,  # type: ignore[attr-defined]
            data,
            description,
            name=name,
            file=file,
            show=self._show_modal_dialog,  # type: ignore[attr-defined]
        )
