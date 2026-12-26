"""Export as KNOBE and Save as KNOBE Adaptation, step by step (#4155).

:func:`run_export` is the whole conversation: the metadata form, the
destination, the review of exactly what will be written, then a verified,
atomic write. Each step is a callable the editor supplies (:class:`ExportSteps`),
so the order and every refusal are tested without a window, and the editor's
own text is never touched: the file is built from a copy of it.

A failed build returns to the form with everything the author typed; a
cancelled step says so and saves nothing.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.knobe.author import KnobeAuthoringError, KnobeFile
from quill.core.knobe.export import (
    KnobeForm,
    build_from_form,
    knobe_destination,
    review_text,
    suggested_file_name,
    write_knobe_file,
    written_sentence,
)
from quill.core.knobe.verify import KnobeReport

__all__ = [
    "ALREADY_A_KNOBE",
    "CANCELLED",
    "REVIEW_EDIT",
    "REVIEW_SAVE",
    "SAME_AS_SOURCE",
    "AdaptationContext",
    "ExportSteps",
    "cannot_link",
    "copy_for_adaptation",
    "run_export",
]

REVIEW_SAVE = "save"
REVIEW_EDIT = "edit"

CANCELLED = "Nothing was saved. Your document is unchanged."
ALREADY_A_KNOBE = (
    "This document is already a KNOBE file, and its record belongs to its author. "
    "To publish your own version of it, use Save as KNOBE Adaptation."
)
SAME_AS_SOURCE = (
    "An adaptation is saved as a separate file, so it cannot replace its source. "
    "Choose a different name."
)


def copy_for_adaptation(name: str) -> str:
    """Said when the editable copy of a source opens."""
    return (
        f"Opened an editable copy of {name}'s text, linked to it as its source. Make your "
        "changes, then choose Save as KNOBE Adaptation again to save them as a new file. "
        f"{name} is not changed."
    )


def cannot_link(name: str, report: KnobeReport) -> str:
    """Why *name* cannot be the verified source of an adaptation."""
    why = (
        "its document text cannot be told apart from its metadata"
        if report.can_be_parent
        else (report.reason or "its metadata seal does not match or its format is invalid")
    )
    return (
        f"{name} cannot be the verified source of an adaptation: {why}. Nothing was "
        "created. To credit it anyway, use Export as KNOBE and name it under Contributors "
        "or Source links, which records it as an ordinary source and not a verified one."
    )


@dataclass(frozen=True, slots=True)
class AdaptationContext:
    """What the form shows about the source of an adaptation."""

    source_name: str
    #: The source's terms and integrity, read-only above the adaptation's own.
    terms: str
    #: Why the author must acknowledge the source's text, or empty.
    caution: str


@dataclass(frozen=True, slots=True)
class ExportSteps:
    """The editor's half: each window, and how it speaks."""

    #: Show the form filled with the given values; ``None`` when cancelled.
    ask_form: Callable[[KnobeForm, AdaptationContext | None], KnobeForm | None]
    #: Ask where to save, offering the file name; ``None`` when cancelled.
    ask_destination: Callable[[str], Path | None]
    #: Show the review text; :data:`REVIEW_SAVE`, :data:`REVIEW_EDIT` or ``""``.
    review: Callable[[str], str]
    #: A file the dialog did not ask about (the name gained ``.knobe.md``) exists.
    confirm_replace: Callable[[Path], bool]
    #: Speak and show a sentence (QUILL's status line, which announces).
    say: Callable[[str], None]
    #: Show a problem in a box the author must dismiss.
    error: Callable[[str], None]
    write: Callable[[Path, KnobeFile], None] = write_knobe_file


def _same_file(one: Path, other: Path) -> bool:
    try:
        return one.resolve() == other.resolve()
    except OSError:
        return str(one).lower() == str(other).lower()


def run_export(
    body: str,
    steps: ExportSteps,
    *,
    form: KnobeForm,
    source: KnobeReport | None = None,
    source_path: Path | None = None,
    context: AdaptationContext | None = None,
    today: datetime.date | None = None,
) -> Path | None:
    """Ask, build, review and write. Returns where the file went, or ``None``."""
    adaptation = source is not None
    while True:
        answered = steps.ask_form(form, context)
        if answered is None:
            steps.say(CANCELLED)
            return None
        form = answered
        try:
            knobe = build_from_form(form, body, source=source, today=today)
        except KnobeAuthoringError as error:
            steps.error(str(error))
            continue
        chosen = steps.ask_destination(suggested_file_name(form.title))
        if chosen is None:
            steps.say(CANCELLED)
            return None
        target = knobe_destination(Path(chosen))
        if source_path is not None and _same_file(target, source_path):
            steps.error(SAME_AS_SOURCE)
            continue
        if target != Path(chosen) and target.exists() and not steps.confirm_replace(target):
            continue
        choice = steps.review(review_text(knobe, target, exists=target.exists()))
        if choice == REVIEW_EDIT:
            continue
        if choice != REVIEW_SAVE:
            steps.say(CANCELLED)
            return None
        try:
            steps.write(target, knobe)
        except (OSError, KnobeAuthoringError) as error:
            detail = getattr(error, "strerror", None) or str(error)
            steps.error(
                f"{target.name} could not be saved: {detail}. Any file already there is "
                "unchanged, and so is your document."
            )
            return None
        steps.say(written_sentence(knobe, target, adaptation=adaptation))
        return target
