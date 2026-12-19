"""Properties of several rows at once in the GitHub Workbench (GitHub PRD 15, 16).

Split out of :mod:`quill.ui.github_workbench_properties` (GATE-11). Several
objects of one kind open one combined sheet ("Properties of 5 issues", Mixed
values, three-state check lists), and one change is applied to each in turn.

Loading is bounded (#4694 row 66): at most :data:`MAX_MANY` objects open
together, and a larger load shows the family's progress window with Cancel,
which stops before the next object is read. Applying keeps the sheet open
with the person's input whenever any item failed, so Retry Failed always has
a sheet to report back to (#4694 row 65).
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from typing import Any

from quill.core.github.batch import BatchItem, preview, results_text
from quill.core.github.permissions import WriteTier
from quill.core.github.sheet_catalog import SHEETS, Target
from quill.core.github.sheet_engine import (
    Loaded,
    SaveOutcome,
    load,
    load_options,
    locked_fields,
    sentence,
)
from quill.core.github.sheet_outcome import mask_secrets
from quill.core.github.sheet_replay import undo_notes
from quill.core.workbench.properties import FieldChange, FieldKind, list_states, merge_values

__all__ = ["MAX_MANY", "PROGRESS_FROM", "READ_PACE", "GitHubWorkbenchPropertiesManyMixin"]

MAX_MANY = 100
"""The most objects one combined sheet opens; each is a GitHub read of its own."""

PROGRESS_FROM = 6
"""From this many objects up, loading shows a gauge and Cancel."""

READ_PACE = 0.1
"""Seconds between one object's read and the next, so a large load is not a burst."""

_NOUNS = {"issue": "issues", "pull_request": "pull requests", "repository": "repositories"}


class _Stopped:
    """A load the person cancelled after *read* of *total* objects."""

    def __init__(self, read: int, total: int) -> None:
        self.read, self.total = read, total


class GitHubWorkbenchPropertiesManyMixin:
    """Open, and apply one change to, several objects of one kind."""

    frame: Any
    batch_pace: float
    _say: Callable[[str], None]
    _background: Callable[[str, Callable[[], Any], Callable[[Any], None]], None]

    def _many_window(self, title: str, cancel: Callable[[], None]) -> Any:
        from quill.ui.github_workbench_paging import PagingWindow

        return PagingWindow(self.frame, title, cancel, message=f"Reading {title}. Cancel stops it.")

    def _open_many(self, targets: list[Target], page: str = "", field: str = "") -> None:
        sheet = targets[0].sheet
        noun = _NOUNS.get(sheet.kind, f"{sheet.sheet.title.lower()}s")
        if len(targets) > MAX_MANY:
            self._say(
                f"Properties opens at most {MAX_MANY} {noun} together; "
                f"{len(targets)} are selected. Select fewer and try again."
            )
            return
        api = self.github_api()  # type: ignore[attr-defined]
        stop = threading.Event()
        window = (
            self._many_window(f"{len(targets)} {noun}", stop.set)
            if (len(targets) >= PROGRESS_FROM)
            else None
        )

        def work() -> Any:
            loads: list[Loaded] = []
            try:
                for index, target in enumerate(targets):
                    # Paced like other serial GitHub work; Cancel cuts the pause short.
                    if stop.is_set() or (index and stop.wait(READ_PACE)):
                        return _Stopped(index, len(targets))
                    if window is not None:
                        window.counted(index, len(targets), noun)
                    loads.append(load(api, sheet, target.ident))
                return loads, load_options(api, sheet, targets[0].ident)
            finally:
                if window is not None:
                    window.finish()

        def done(got: Any) -> None:
            if isinstance(got, _Stopped):
                self._say(
                    f"Stopped after reading {got.read} of {got.total} {noun}; no sheet was opened."
                )
                return
            self._show_many(targets, got[0], got[1], page, field)

        self._background(f"load {len(targets)} objects", work, done)

    def _show_many(
        self,
        targets: list[Target],
        loads: list[Loaded],
        choices: dict[str, dict[str, object]],
        page: str = "",
        field: str = "",
    ) -> None:
        from quill.ui.workbench_properties_sheet import PropertiesSheet

        sheet = targets[0].sheet
        objects = [found.values for found in loads]
        merged = merge_values(objects)
        counts = {
            spec.key: list_states(objects, spec.key)
            for spec in sheet.sheet.fields()
            if spec.kind is FieldKind.CHECKLIST
        }
        from quill.core.github.issue_fields_rows import with_field_page_many

        spec = with_field_page_many(sheet.sheet, objects)  # issue fields: Mixed where they differ
        keys = [field.key for field in spec.fields()]
        locked: dict[str, str] = {}
        for target, found in zip(targets, loads, strict=True):
            locked.update(locked_fields(sheet, self._context(target, found), keys))  # type: ignore[attr-defined]
        noun = _NOUNS.get(sheet.kind, f"{sheet.sheet.title.lower()}s")
        items = [
            BatchItem(sheet.title(t.ident) or t.kind, t.ident, found.values)
            for t, found in zip(targets, loads, strict=True)
        ]
        holder: dict[str, Any] = {}

        def apply(changes: Sequence[FieldChange], close: bool) -> None:
            self._apply_many(sheet.kind, noun, items, changes, choices, holder["sheet"], close)

        view = PropertiesSheet(
            self.frame.frame,
            spec,
            merged,
            title=f"Properties of {len(targets)} {noun}",
            copy_text=self.frame.copy_text,
            on_apply=apply,
            locked=locked,
            choices={k: list(v) for k, v in choices.items()},
            counts=counts,
            total=len(targets),
            start_page=page,
            start_field=field,
        )
        holder["sheet"] = view
        view.show()

    def _apply_many(
        self,
        kind: str,
        noun: str,
        items: list[BatchItem],
        changes: Sequence[FieldChange],
        choices: dict[str, dict[str, object]],
        view: Any,
        close: bool,
        reload: bool = False,
    ) -> None:
        from quill.core.github.batch import run

        words = preview(noun, items, mask_secrets(changes, SHEETS[kind].secret_fields))
        words = " ".join([words, *undo_notes(SHEETS[kind], changes)])
        target = Target(kind, items[0].ident)
        tier_of = self.tier_of  # type: ignore[attr-defined]
        if self._save_refused(f"{len(items)} {noun}", tier_of(target, changes)):  # type: ignore[attr-defined]
            return
        tier = max(tier_of(target, changes), WriteTier.ACCESS)
        if not self.confirm_tier(tier, words, str(len(items))):  # type: ignore[attr-defined]
            return
        api = self.github_api()  # type: ignore[attr-defined]
        sheet = SHEETS[kind]

        def record(item: BatchItem, done: list[FieldChange]) -> None:
            self.record_change(  # type: ignore[attr-defined]
                Target(kind, item.ident), done, sentence(item.name, SaveOutcome(done)), True
            )

        def work() -> Any:
            return run(
                api,
                sheet,
                items,
                changes,
                choices=choices,
                pace=self.batch_pace,
                done=record,
                reload=reload,
            )

        def finished(results: Any) -> None:
            text = results_text(results)
            last = text.rsplit("\n", 1)[-1]
            self._say(last + ".")
            failed = {r.name for r in results if r.status == "Failed"}
            again = [item for item in items if item.name in failed]
            # The sheet first: it closes only when every item took, so a partial
            # failure keeps the person's input there; one they closed is left alone.
            if _sheet_open(view):
                view.saved({}, last, close=close and not again)

            def retry() -> None:  # read afresh: what took the first time is not a conflict
                self._apply_many(kind, noun, again, changes, choices, view, False, reload=True)

            self.show_results(f"Changed {len(items)} {noun}", text, retry if again else None)  # type: ignore[attr-defined]

        self._background(f"change {len(items)} {noun}", work, finished)


def _sheet_open(view: Any) -> bool:
    """Whether *view*'s window still exists and is not closing.

    A destroyed wx window is falsy; ``closed_with`` stays 0 until the sheet ends.
    """
    try:
        return bool(getattr(view, "dialog", None)) and not getattr(view, "closed_with", 0)
    except RuntimeError:
        return False
