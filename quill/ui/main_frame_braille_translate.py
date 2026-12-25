"""Braille translation, off the UI thread (#4706 row 3).

Translate to braille, Translate Selection, Back-Translate, Back-Translate
(Auto-Detect Code) and Convert BRF File all wait on the liblouis worker -- a
subprocess that takes seconds on a book -- and used to wait on it in the
command handler, with the window frozen and the screen reader silent.

Each command still does exactly what it did: the same "Nothing to translate.",
the same "Detecting braille code...", the same new document tab and the same
sentence about it, the same spoken-and-shown failure. Only the waiting moved:
the worker call, the file read and the page count behind the sentence run on
the frame's task manager, and the tab opens when the answer arrives.

One translation at a time. A second request while one is running is refused
with a sentence instead of opening a second tab some seconds later.

:class:`~quill.ui.main_frame_braille.BrailleCommandsMixin` inherits this, so
the commands themselves stay where they were.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.ui.background_route import run_off_ui_thread

__all__ = ["BrailleTranslateRouteMixin"]

_TITLE = "Braille Translation"
_BUSY = "A braille translation is already running."


class BrailleTranslateRouteMixin:
    """The start-and-finish halves the translation commands share."""

    _braille_translation_running = False

    def _braille_route_free(self) -> bool:
        """True when no translation is running; otherwise say so."""
        if self._braille_translation_running:
            self._say(_BUSY)  # type: ignore[attr-defined]
            return False
        return True

    def _braille_route(
        self,
        name: str,
        work: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        """Run one stage on a worker, holding the one-at-a-time flag for it."""
        self._braille_translation_running = True

        def finished(result: Any) -> None:
            self._braille_translation_running = False
            done(result)

        def broke(error: BaseException) -> None:
            self._braille_translation_running = False
            failed(error)

        run_off_ui_thread(self, name, work, finished, broke)

    def _braille_failure(self, message: str, title: str = _TITLE) -> None:
        # A spoken-only failure (_say alone) is easy to miss entirely -- a real
        # dialog makes a specific failure (liblouis missing, a launch failure)
        # impossible to mistake for "nothing happened".
        self._say(message)  # type: ignore[attr-defined]
        wx = self._wx  # type: ignore[attr-defined]
        self._show_message_box(message, title, wx.ICON_ERROR | wx.OK)  # type: ignore[attr-defined]

    # ----------------------------------------------------------- translate --

    def _translate_and_open(
        self,
        *,
        source: str,
        table: str,
        label: Callable[[str], str],
        draft: bool = False,
        announce_start: bool = True,
    ) -> None:
        """Translate *source* on a worker; open the result in a new tab.

        *label* builds the sentence spoken about the result. It runs on the
        worker too, because counting the braille pages of a book is not free.
        """
        from quill.core import braille_worker_client as worker

        if not source.strip():
            self._say("Nothing to translate.")  # type: ignore[attr-defined]
            return
        if not self._braille_route_free():
            return
        if announce_start:
            self._say(  # type: ignore[attr-defined]
                "Translating braille to text..." if draft else "Translating to braille..."
            )

        def work() -> tuple[str, str]:
            result = (
                worker.back_translate(source, table=table)
                if draft
                else worker.forward_translate(source, table=table)
            )
            return result, (label(result) if result else "")

        self._braille_route(
            "braille-translate",
            work,
            self._braille_translated,
            lambda error: self._braille_failure(f"Translation failed: {error}"),
        )

    def _braille_translated(self, outcome: tuple[str, str]) -> None:
        result, said = outcome
        if not result:
            self._braille_failure("Translation failed: the worker returned an empty result.")
            return
        from quill.core.document import Document

        self._create_document_tab(Document(text=result), select=True)  # type: ignore[attr-defined]
        self._say(said)  # type: ignore[attr-defined]

    # -------------------------------------------------------------- detect --

    def _detect_braille_code_then(self, source: str, then: Callable[[Any], None]) -> None:
        """Detect the braille code of *source* on a worker, then call *then*.

        *then* receives the detection on the UI thread. A failure is spoken
        and shown, and *then* is never called.
        """
        from quill.core.braille_detect import detect_braille_table

        if not source.strip():
            self._say("Nothing to translate.")  # type: ignore[attr-defined]
            return
        if not self._braille_route_free():
            return
        self._say("Detecting braille code...")  # type: ignore[attr-defined]
        self._braille_route(
            "braille-detect",
            lambda: detect_braille_table(source),
            then,
            lambda error: self._braille_failure(f"Could not detect the braille code: {error}"),
        )

    # ---------------------------------------------------------- BRF on disk --

    def _convert_brf_path(self, chosen: Path) -> None:
        """Read *chosen* on a worker, detect its code, open it as text."""
        if not self._braille_route_free():
            return
        name = chosen.name

        def detected(text: str, detection: Any) -> None:
            self._translate_and_open(
                source=text,
                table=detection.table,
                draft=True,
                announce_start=False,
                label=lambda result: (
                    f"Converted {name}. Detected {detection.label}: "
                    f"{len(result.split())} words. Use Save As to export it as "
                    "Markdown, HTML, Word, or plain text."
                ),
            )

        self._braille_route(
            "braille-read-brf",
            # BRF is ASCII by definition; errors="replace" keeps a stray byte
            # from failing the whole conversion.
            lambda: chosen.read_text(encoding="utf-8", errors="replace"),
            lambda text: self._detect_braille_code_then(
                text, lambda detection: detected(text, detection)
            ),
            lambda error: self._braille_failure(
                f"Could not read {name}: {error}", "Convert BRF File"
            ),
        )
