"""Quill Inkwell's clipboard history: start-up, the listener, pasting and shutdown.

The rules live in :mod:`quill.core.clipboard_history` (the service answers
every command with the text to paste and **one sentence**); this mixin is the
wiring around it:

* **Off until turned on** (IW-CLIP-3). The service is built at start-up; the
  clipboard listener runs only while the history or append mode is on
  (:func:`~quill.core.clipboard_history.presentation.watcher_wanted`), and the
  system-wide keys are registered only while the history is on
  (:mod:`quill.apps.inkwell_clipboard_keys`).
* **One sentence, through the announcement service.** Every result is said
  with ``self._announce``, which speaks and brailles it. The listener's news
  reaches the UI thread through ``wx.CallAfter``.
* **Pastes go through the text transaction** (``InkwellTextRuntime``), into
  the place that was in front when the key was pressed, and every clipboard
  change the paste made is noted as Inkwell's own
  (:meth:`ClipboardHistoryService.note_own_writes`), then ``after_paste``.
* **Safe Mode** builds nothing: no file is read, nothing listens.

Split from :mod:`quill.apps.inkwell` under GATE-11; the menu is
:mod:`quill.apps.inkwell_clipboard_menu`, Clipman is
:mod:`quill.apps.inkwell_clipman` and the window is
:mod:`quill.apps.inkwell_clipboard_window`.
"""

from __future__ import annotations

import logging
from typing import Any

import wx

from quill.apps.inkwell_clipboard_keys import InkwellClipboardKeysMixin
from quill.apps.inkwell_clipman import InkwellClipmanMixin
from quill.core.clipboard_history import presentation
from quill.core.clipboard_history.model import spoken_summary

logger = logging.getLogger(__name__)

__all__ = ["InkwellClipboardMixin"]


def _open_in_browser(address: str) -> None:
    import webbrowser

    webbrowser.open(address)


def _show_in_explorer(path: str) -> str:
    """Worker thread: a folder opens; a file is shown selected in its folder."""
    from pathlib import Path

    from quill.core.file_manager import reveal_in_file_manager
    from quill.stability.safe_subprocess import run_subprocess_safely

    target = Path(path)
    if target.is_dir():
        try:
            run_subprocess_safely(["explorer", str(target)], timeout_seconds=10)
        except Exception:  # noqa: BLE001 - Explorer that stays open has not failed
            pass
        return f"Opening the folder {target.name or target}."
    if target.exists():
        reveal_in_file_manager(target)
        return f"Showing {target.name} in File Explorer."
    return "That file or folder is not there any more."


def _clipboard_sequence() -> int:
    try:
        from quill.platform.windows.clipboard_history_windows import current_sequence

        return current_sequence()
    except Exception:  # noqa: BLE001 - not Windows
        return 0


class InkwellClipboardMixin(InkwellClipboardKeysMixin, InkwellClipmanMixin):
    """On ``QuillInkwellFrame``: the clipboard history's whole lifetime."""

    frame: Any
    _data_dir: Any
    _safe_mode: bool
    _clip_service: Any = None
    _clip_watcher: Any = None
    _clip_window: Any = None
    _clip_note: str = ""

    # -- start and stop ------------------------------------------------------- #

    def _start_clipboard_history(self) -> None:
        """Build the service; listen and take keys only if it was left on."""
        if self._safe_mode:
            return
        try:
            self._clip_service = self._build_clipboard_service()
        except Exception:  # noqa: BLE001 - the history must never stop the app opening
            logger.exception("Clipboard history could not start")
            self._clip_service = None
            return
        problem = self._clip_service.store.load_problem
        if problem:
            wx.CallAfter(self._announce, problem)  # type: ignore[attr-defined]
        self._sync_clipboard_history(announce_clashes=True)

    def _build_clipboard_service(self) -> Any:
        """The service with DPAPI storage, the real clipboard and the Copy Tray."""
        from quill.core.copy_tray import CopyTray
        from quill.platform.windows.clipboard_history_windows import build_service

        return build_service(self._data_dir, tray=CopyTray(self._data_dir))

    def _build_clipboard_watcher(self, service: Any) -> Any:
        from quill.platform.windows.clipboard_history_windows import ClipboardWatcher

        return ClipboardWatcher(service, on_outcome=self._outcome_from_listener)

    def _sync_clipboard_history(self, *, announce_clashes: bool = False) -> None:
        """Start or stop the listener, and take or give back the keys, to match."""
        service = self._clip_service
        if service is None:
            return
        wanted = presentation.watcher_wanted(service.config.enabled, service.append_mode_on)
        watcher = self._clip_watcher
        if wanted and watcher is None:
            watcher = self._build_clipboard_watcher(service)
            if watcher.start():
                self._clip_watcher = watcher
            else:
                self._announce("Inkwell could not watch the clipboard.")  # type: ignore[attr-defined]
        elif not wanted and watcher is not None:
            self._clip_watcher = None
            watcher.stop()
        clashes = self._register_clipboard_keys()
        self._sync_ctrl_v()
        if announce_clashes and clashes:
            wx.CallAfter(self._announce, presentation.clash_summary(clashes))  # type: ignore[attr-defined]

    def _stop_clipboard_history(self) -> None:
        """Shutdown: stop listening and give back every key. Safe to call twice."""
        watcher, self._clip_watcher = self._clip_watcher, None
        if watcher is not None:
            try:
                watcher.stop()
            except Exception:  # noqa: BLE001 - shutting down regardless
                logger.exception("Clipboard listener did not stop cleanly")
        self._release_clipboard_keys()

    # -- the listener's news (listener thread, then the UI thread) ------------ #

    def _outcome_from_listener(self, outcome: Any) -> None:
        wx.CallAfter(self._on_clipboard_outcome, outcome)

    def _on_clipboard_outcome(self, outcome: Any) -> None:
        """UI thread: refresh the window, say what is worth saying."""
        note = presentation.skip_note(getattr(outcome, "reason", None))
        if note:
            self._clip_note = note
            self._announce(note)  # type: ignore[attr-defined]
        window = self._clip_window
        if window is not None:
            window.refresh(note=note)
        self._notice_clipman_entries()

    # -- the service, or why not ---------------------------------------------- #

    def _clipboard_or_say(self, command: str = "always", **facts: Any) -> Any:
        """The service when *command* can act now; otherwise say why and None."""
        service = self._clip_service
        if service is None:
            self._announce(  # type: ignore[attr-defined]
                presentation.SAFE_MODE_OFF
                if self._safe_mode
                else "The clipboard tools are not available here."
            )
            return None
        reason = presentation.reason_unavailable(
            command,
            history_on=bool(service.config.enabled),
            has_marks=len(service.marks) > 0,
            paste_in_order_active=service.paste_in_order_active,
            **facts,
        )
        if reason:
            self._announce(reason)  # type: ignore[attr-defined]
            return None
        return service

    # -- on and off ----------------------------------------------------------- #

    def set_clipboard_history(self, on: bool) -> bool:
        """Turn the history on (asking about Clipman once) or off (deleting it).

        False when the person backed out, so nothing changed.
        """
        service = self._clipboard_or_say()
        if service is None:
            return False
        if on:
            if service.needs_clipman_question(self._clipman_status().running):
                sentence = service.answer_clipman_question(self._ask_clipman_question())
            else:
                sentence = service.set_enabled(True)
        else:
            if not self._confirm_history_off():
                return False
            sentence = service.set_enabled(False)
        self._clip_note = ""
        self._announce(sentence)  # type: ignore[attr-defined]
        self._sync_clipboard_history(announce_clashes=on)
        self._sync_clipboard_checks()  # type: ignore[attr-defined]
        return True

    def _ask_clipman_question(self) -> bool:
        """The Clipman question (IW-CLIP-5): True lets Inkwell keep a history too."""
        from quill.core.clipboard_history import CLIPMAN_QUESTION

        dialog = wx.MessageDialog(
            self.frame,
            CLIPMAN_QUESTION,
            "Clipman Is Running",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
        )
        dialog.SetYesNoLabels("Keep Using &Clipman", "Let &Inkwell Keep It Too")
        try:
            return self._show_modal_dialog(dialog, "Clipman Is Running") == wx.ID_NO  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()

    def _confirm_history_off(self) -> bool:
        dialog = wx.MessageDialog(
            self.frame,
            "Turning off the clipboard history deletes everything it kept, pinned "
            "entries too. Turn it off?",
            "Turn Off Clipboard History",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        try:
            answer = self._show_modal_dialog(dialog, "Turn Off Clipboard History")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
        return answer == wx.ID_YES

    # -- commands that need no window ---------------------------------------- #

    def speak_clipboard(self) -> None:
        service = self._clipboard_or_say()
        if service is not None:
            self._announce(service.speak_clipboard())  # type: ignore[attr-defined]

    def clear_clipboard(self) -> None:
        service = self._clipboard_or_say()
        if service is not None:
            self._announce(service.clear_clipboard())  # type: ignore[attr-defined]

    def toggle_append_mode(self) -> None:
        service = self._clipboard_or_say()
        if service is None:
            return
        sentence = service.toggle_append_mode()
        self._sync_clipboard_history()
        self._sync_clipboard_checks()
        self._announce(sentence)  # type: ignore[attr-defined]

    def store_slot(self, number: int, text: str | None = None) -> None:
        service = self._clipboard_or_say()
        if service is not None:
            self._announce(service.store_slot(number, text))  # type: ignore[attr-defined]

    def speak_slot(self, number: int) -> None:
        service = self._clipboard_or_say()
        if service is not None:
            self._announce(service.speak_slot(number))  # type: ignore[attr-defined]

    def paste_slot(self, number: int) -> None:
        service = self._clipboard_or_say()
        if service is not None:
            offer = service.paste_slot(number)
            self._paste_from_clipboard_tools(offer.text, offer.sentence)

    def paste_recent(self, position: int) -> None:
        service = self._clipboard_or_say("history")
        if service is not None:
            offer = service.paste_recent(position)
            if offer.image:
                self._paste_picture(self._destination_now(), offer.sentence)  # type: ignore[attr-defined]
                return
            self._paste_from_clipboard_tools(offer.text, offer.sentence)

    # -- paste in order ------------------------------------------------------- #

    def start_paste_in_order(self) -> None:
        service = self._clipboard_or_say("marks")
        if service is None:
            return
        sentence = service.start_paste_in_order()
        self._sync_ctrl_v()
        self._announce(sentence)  # type: ignore[attr-defined]

    def stop_paste_in_order(self) -> None:
        service = self._clipboard_or_say("stop")
        if service is None:
            return
        sentence = service.stop_paste_in_order()
        self._sync_ctrl_v()
        self._announce(sentence)  # type: ignore[attr-defined]

    def paste_next_marked(self) -> None:
        """The Paste Next Marked Entry key: the run's next entry, if one is running."""
        service = self._clipboard_or_say("stop")
        if service is not None:
            step = service.paste_next_marked()
            if step is not None:
                self._paste_from_clipboard_tools(step.text, step.sentence)

    def _on_ctrl_v(self) -> None:
        """Ctrl+V while Inkwell holds it: the next marked entry, or a paste that clears."""
        service = self._clip_service
        if service is None:
            return
        if service.paste_in_order_active:
            step = service.paste_next_marked()
            if step is not None:
                self._paste_from_clipboard_tools(step.text, step.sentence)
            return
        self._pass_paste_through()

    # -- pasting -------------------------------------------------------------- #

    def _paste_from_clipboard_tools(self, text: str, sentence: str) -> None:
        """Paste *text* where the key was pressed, then say *sentence*.

        Nothing to paste: only the sentence, which says why. The paste runs
        off the UI thread; Inkwell's Ctrl+V is given back while it does,
        because the transaction's own Ctrl+V must reach the program.
        """
        if not text:
            self._announce(sentence)  # type: ignore[attr-defined]
            return
        start = self._destination_now()  # type: ignore[attr-defined]
        if start is None:
            # Inkwell's own window is in front (a menu command): copy instead.
            service = self._clip_service
            said = service.copy_text(text) if service is not None else ""
            self._announce(f"{sentence}. {said}" if said else sentence)  # type: ignore[attr-defined]
            return
        self._release_ctrl_v()
        self._run_clip_task(
            "inkwell-clipboard-paste", lambda: self._paste_now(text, start), sentence
        )

    def _paste_picture(self, start: Any, sentence: str, *, bring_back: bool = False) -> None:
        """A picture is on the clipboard: press Ctrl+V where *start* is, or say where it is.

        Ctrl+V is pressed only when *start*'s window is in front again; anywhere
        else the picture stays on the clipboard and the sentence says so.
        """
        on_clipboard = f"{sentence}. It is on the clipboard; press Ctrl+V to paste it."
        if start is None:
            self._announce(on_clipboard)  # type: ignore[attr-defined]
            return

        def paste_if_there() -> None:
            now = self._destination_now()  # type: ignore[attr-defined]
            if now is None or now.window_handle != start.window_handle:
                self._announce(on_clipboard)  # type: ignore[attr-defined]
                return
            self._release_ctrl_v()
            self._run_clip_task("inkwell-clipboard-paste-picture", self._press_paste, sentence)

        if not bring_back:
            paste_if_there()
            return
        try:
            self._bring_back(start.window_handle)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - the check before pasting says if it did not
            pass
        self._after_focus_settles(paste_if_there)  # type: ignore[attr-defined]

    def _press_paste(self) -> str:
        """Worker thread: Ctrl+V into the program in front, then clear if chosen."""
        import time

        from quill.platform.windows.text_injector import send_paste_checked

        send_paste_checked()
        time.sleep(0.3)  # let the program read the clipboard before it may be cleared
        service = self._clip_service
        return service.after_paste() if service is not None else ""

    def _pass_paste_through(self) -> None:
        """Ctrl+V in append mode with clear-after-paste: paste, then clear."""
        from quill.platform.windows.text_injector import send_paste_checked

        self._release_ctrl_v()

        def paste() -> str:
            import time

            send_paste_checked()
            time.sleep(0.3)  # let the program read the clipboard before it is cleared
            service = self._clip_service
            return service.after_paste() if service is not None else ""

        self._run_clip_task("inkwell-clipboard-paste-through", paste, "")

    def _paste_now(self, text: str, start: Any) -> str:
        """Worker thread: paste through the transaction; the sentence for a refusal."""
        from quill.core.expansion.destination import refusal_sentence
        from quill.core.external_text import OperationStatus

        service = self._clip_service
        with self._clipman_paused():
            before = _clipboard_sequence()
            result = self._text_runtime().insert_text(  # type: ignore[attr-defined]
                text,
                expected_window=start.window_handle,
                expected_target=start,
                use_clipboard=True,
            )
            if service is not None:
                service.note_own_writes(before, _clipboard_sequence())
        if result.status is not OperationStatus.APPLIED:
            return refusal_sentence(result, action="pasted")
        say = getattr(self, "_say_outcome", None)  # a clip pasted: its own sound (IW-SR-7)
        if callable(say):
            wx.CallAfter(say, "", "text_pasted")
        return service.after_paste() if service is not None else ""

    def _run_clip_task(self, name: str, work: Any, sentence: str) -> None:
        """Run *work* off the UI thread; then say *sentence* and what it returned."""

        def done(_operation: str, extra: object) -> None:
            self._sync_ctrl_v()
            said = " ".join(part for part in (sentence, str(extra or "")) if part)
            if said:
                self._announce(said)  # type: ignore[attr-defined]

        def failed(_operation: str, _error: BaseException) -> None:
            self._sync_ctrl_v()
            self._announce("Could not paste. Nothing was changed.")  # type: ignore[attr-defined]

        # The manager passes its own keyword arguments; the work takes none.
        self._task_manager.submit(name, lambda **_kw: work(), on_success=done, on_failure=failed)  # type: ignore[attr-defined]

    # -- the window ----------------------------------------------------------- #

    def _clip_history_window(self) -> bool:
        """Whether Clipboard History can open: the history is on, or Clipman is here."""
        service = self._clip_service
        return service is not None and (bool(service.config.enabled) or self._clipman_view_wanted())

    def open_clipboard_history(self) -> None:
        """Clipboard > Clipboard History: the list, its search and its commands.

        With Inkwell's own history off it still opens when Clipman is on this
        computer, to show Clipman's entries (IW-CLIP-17).
        """
        service = self._clip_service
        if service is None or not self._clip_history_window():
            service = self._clipboard_or_say("history")
        if service is None:
            return
        from quill.apps.inkwell_clipboard_window import ClipboardHistoryWindow

        start = self._destination_now()  # type: ignore[attr-defined]
        window = ClipboardHistoryWindow(self.frame, self, service, note=self._clip_note)
        self._clip_window = window
        try:
            self._show_modal_dialog(window, "Clipboard History")  # type: ignore[attr-defined]
        finally:
            self._clip_window = None
            chosen = window.paste_text
            picture = window.paste_image_id
            window.Destroy()  # the run's sentence was said as it started
        self._sync_clipboard_checks()
        if picture:
            copied, sentence = service.copy_image(picture)
            if copied:
                entry = service.store.get(picture)
                said = spoken_summary(entry) if entry is not None else sentence
                self._paste_picture(start, said, bring_back=True)
            else:
                self._announce(sentence)  # type: ignore[attr-defined]
        elif chosen:
            from quill.core.expansion.destination import HeldText

            self._insert_held(HeldText(chosen, start))  # type: ignore[attr-defined]
        elif window.started_run and start is not None:
            # Back to your program, where the next Ctrl+V pastes the first entry.
            try:
                self._bring_back(start.window_handle)  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001 - staying in Inkwell is harmless
                pass

    # -- Open Link and Open Folder (IW-CLIP-9) -------------------------------- #

    def open_history_link(self, url: str) -> None:
        """Open a history entry's web address in the default browser."""
        from quill.core.url_guard import web_url

        address = web_url(url)
        if not address:
            self._announce(presentation.NOT_A_LINK)  # type: ignore[attr-defined]
            return
        try:
            _open_in_browser(address)
        except Exception:  # noqa: BLE001 - a browser that will not start is said
            self._announce("Could not open your browser.")  # type: ignore[attr-defined]
            return
        self._announce("Opening the link in your browser.")  # type: ignore[attr-defined]

    def open_history_folder(self, path: str) -> None:
        """Show a history entry's file or folder in File Explorer, off the UI thread."""
        if not path:
            self._announce(presentation.NOT_A_PATH)  # type: ignore[attr-defined]
            return

        def work(**_kw: Any) -> str:
            return _show_in_explorer(path)

        self._task_manager.submit(  # type: ignore[attr-defined]
            "inkwell-clipboard-open-folder",
            work,
            on_success=lambda _o, said: self._announce(str(said)),  # type: ignore[attr-defined]
            on_failure=lambda _o, _e: self._announce("Could not open File Explorer."),  # type: ignore[attr-defined]
        )

    def new_from_clipboard(self, text: str | None = None) -> None:
        """Turn the clipboard's text (or *text*) into a new abbreviation."""
        import uuid

        from quill.core.abbreviations import Abbreviation, save_abbreviation_library
        from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

        text = self._clipboard_text() if text is None else text  # type: ignore[attr-defined]
        if not text.strip():
            self._announce("The clipboard has no text to save.")  # type: ignore[attr-defined]
            return
        library = self._library  # type: ignore[attr-defined]
        entry = Abbreviation(id=str(uuid.uuid4()), abbreviation="", expansion=text)
        dlg = _AbbreviationEditDialog(
            self.frame,
            entry,
            categories=sorted({a.category for a in library.abbreviations if a.category}),
        )
        result = self._show_modal_dialog(dlg.dialog, "New Abbreviation")  # type: ignore[attr-defined]
        if result == wx.ID_OK and dlg.trigger_text:
            dlg.apply_to(entry)
            library.abbreviations.append(entry)
            library.abbreviations.sort(key=lambda a: a.abbreviation.lower())
            save_abbreviation_library(library, self._data_dir)
            self._library_stamp = None
            self._reload_list()  # type: ignore[attr-defined]
            self._announce(f"Saved {entry.abbreviation}.")  # type: ignore[attr-defined]
        dlg.close()
