"""Import OPML's first phase: read and plan the file as the window opens.

Split from :mod:`quill.ui.podcasts.opml_import_dialog` under GATE-11. The file
is read and planned the moment the window opens rather than when Import is
pressed, because the chooser (:mod:`quill.ui.podcasts.opml_import_chooser`)
needs the plan to list the podcasts. Import pressed before that finishes
waits for it, so pressing Enter straight away still imports everything.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import opml_import
from quill.core.podcasts.opml import OpmlError
from quill.core.podcasts.subscriptions import PodcastLibrary

__all__ = ["ImportPlanning"]


class ImportPlanning:
    """Mixed into :class:`OpmlImportDialog`; the attributes are the dialog's."""

    _path: Any
    _library: PodcastLibrary
    _task_manager: Any
    _chooser: Any
    _start_btn: Any
    _check_feeds: Any
    _stream_only: Any
    _preview: opml_import.ImportPlan | None
    _planning: bool
    _import_when_planned: bool
    _plan_generation: int
    _generation: int
    _running: bool
    _source_text: str

    def _announce(self, message: str) -> None: ...
    def _set_status(self, text: str, *, speak: bool = True) -> None: ...
    def _enable_import_choices(self) -> None: ...
    def _apply(self, plan: opml_import.ImportPlan) -> None: ...

    # -- phase 1: read and plan (on opening), then add -------------------

    def _start_planning(self) -> None:
        """Read and plan the file off the UI thread, so the list can show it."""
        self._plan_generation += 1
        generation = self._plan_generation
        self._preview = None
        self._planning = True
        self._chooser.load(None)
        path = self._path
        from quill.core.podcasts.models import PodcastShow

        library = PodcastLibrary(
            shows=[
                PodcastShow(id=show.id, title=show.title, feed_url=show.feed_url)
                for show in self._library.shows
            ]
        )

        def _do_plan(**_kwargs: object) -> tuple[str, opml_import.ImportPlan]:
            # File read, XML parse, and planning happen off the UI thread: a
            # 2,000-entry file is several megabytes of XML and planning walks
            # it twice. The live library is only mutated on the UI thread, and
            # applying checks it again, so a plan made a minute before Import
            # still never subscribes to anything twice.
            text = path.read_text(encoding="utf-8", errors="replace")
            return text, opml_import.parse_and_plan(library, text)

        self._task_manager.submit(
            "podcast-opml-import",
            _do_plan,
            on_success=lambda _op, outcome: (
                self._on_planned(outcome, None) if generation == self._plan_generation else None
            ),
            on_failure=lambda _op, error: (
                self._on_planned(None, error) if generation == self._plan_generation else None
            ),
        )

    def _on_planned(self, outcome: object, error: BaseException | None) -> None:
        self._planning = False
        waiting = self._import_when_planned
        self._import_when_planned = False
        if error is not None:
            message = (
                str(error)
                if isinstance(error, OpmlError)
                else f"That file could not be imported: {error}"
            )
            self._chooser.summary.SetLabel("This file could not be read.")
            self._set_status(message)
            self._running = False
            self._enable_import_choices()
            return
        text, plan = outcome  # type: ignore[misc]
        self._source_text = text
        self._preview = plan
        self._chooser.load(plan)
        if waiting:
            self._running = False
            self._on_start(None)
            return
        # Background work finishing: the list filled after the window opened,
        # and nothing on screen says so by itself. Said a beat later, after the
        # reader has spoken the first row the list just selected.
        self._chooser.say_soon(self._chooser.first_sentence())

    def _choice_changed(self) -> None:
        choice = self._chooser.choice
        label = choice.import_label() if choice is not None else "&Import"
        if self._start_btn.GetLabel() != label:
            self._start_btn.SetLabel(label)
            self._start_btn.GetParent().Layout()

    def _on_start(self, _event: object) -> None:
        if self._running:
            return
        if self._chooser.locked:
            # Ctrl+I after an import finished: this file is in already. Another
            # file comes in through Import OPML again, which resets the list.
            self._chooser._refuse_when_locked()
            return
        preview = self._preview
        if preview is None:
            # Import pressed before the file was read: import as soon as it is.
            self._running = True
            self._disable_import_choices()
            self._set_status("Reading the file...")
            if not self._planning:
                self._start_planning()
            self._import_when_planned = True
            return
        choice = self._chooser.choice
        if choice is not None and choice.nothing_chosen():
            self._set_status(
                "Nothing is included, so there is nothing to import. Press Space on a "
                "podcast, or Include All, then Import."
            )
            return
        plan = choice.restrict(preview) if choice is not None else preview
        self._running = True
        self._generation += 1
        self._disable_import_choices()
        # Silent: the finished import speaks its own sentence moments later.
        self._set_status("Importing...", speak=False)
        self._apply(plan)

    def _disable_import_choices(self) -> None:
        self._start_btn.Enable(False)
        self._check_feeds.Enable(False)
        self._stream_only.Enable(False)
        self._chooser.lock()
