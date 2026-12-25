"""The AI task notice decision, as a table (#2559)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core import notification_targets
from quill.core.ai import task_notify as tn
from quill.core.quiet_hours import SILENCEABLE_KINDS, Kind

OFF, NEEDS, EVERY = tn.LEVEL_OFF, tn.LEVEL_NEEDS_YOU, tn.LEVEL_EVERY_TURN
Q, DONE, FAIL = tn.EVENT_NEEDS_YOU, tn.EVENT_FINISHED, tn.EVENT_FAILED


@pytest.mark.parametrize(
    ("event", "level", "in_front", "toasts_on", "held_back", "accepts", "record", "toast"),
    [
        # Off is the default and tells nothing, anywhere.
        (Q, OFF, False, True, False, True, False, False),
        (DONE, OFF, False, True, False, True, False, False),
        (FAIL, OFF, False, True, False, True, False, False),
        # In front, the window's own announcement already said it.
        (Q, EVERY, True, True, False, True, False, False),
        (DONE, EVERY, True, True, False, True, False, False),
        (FAIL, NEEDS, True, True, False, True, False, False),
        # Only when it needs me: questions and stopped turns, never a finished one.
        (Q, NEEDS, False, True, False, True, True, True),
        (FAIL, NEEDS, False, True, False, True, True, True),
        (DONE, NEEDS, False, True, False, True, False, False),
        # Every finished turn: all three.
        (Q, EVERY, False, True, False, True, True, True),
        (DONE, EVERY, False, True, False, True, True, True),
        (FAIL, EVERY, False, True, False, True, True, True),
        # Quiet hours hold back a finished turn's toast, never its record ...
        (DONE, EVERY, False, True, True, True, True, False),
        # ... and never a task that needs you.
        (Q, EVERY, False, True, True, True, True, True),
        (FAIL, NEEDS, False, True, True, True, True, True),
        # Do Not Disturb, Focus Assist: no toast, the record still kept.
        (Q, EVERY, False, True, False, False, True, False),
        (DONE, EVERY, False, True, False, False, True, False),
        # The app's toast switch is the last word on toasts, not on the record.
        (Q, EVERY, False, False, False, True, True, False),
        (FAIL, NEEDS, False, False, False, True, True, False),
    ],
)
def test_the_decision_table(
    event: str,
    level: str,
    in_front: bool,
    toasts_on: bool,
    held_back: bool,
    accepts: bool,
    record: bool,
    toast: bool,
) -> None:
    assert tn.should_record(event, level=level, in_front=in_front) is record
    assert (
        tn.should_toast(
            event,
            level=level,
            in_front=in_front,
            toasts_on=toasts_on,
            held_back=held_back,
            accepts=accepts,
        )
        is toast
    )


def test_levels_default_off_and_unknown_values_read_as_off() -> None:
    assert tn.DEFAULT_LEVEL == OFF
    assert tn.normalize_level("") == OFF
    assert tn.normalize_level("loud") == OFF
    assert tn.normalize_level(" Every_Turn ") == EVERY
    assert list(tn.LEVEL_LABELS) == list(tn.LEVELS)


def test_quiet_hours_hold_back_finished_only() -> None:
    assert tn.quiet_kind(DONE) == Kind.AI_TASK_FINISHED
    assert tn.quiet_kind(Q) == tn.quiet_kind(FAIL) == Kind.AI_TASK_NEEDS_YOU
    assert Kind.AI_TASK_FINISHED in SILENCEABLE_KINDS
    assert Kind.AI_TASK_NEEDS_YOU not in SILENCEABLE_KINDS


def test_the_text_is_an_outcome_and_a_name_only() -> None:
    notice = tn.notice(Q, "quill", project=True)
    assert (notice.title, notice.body) == ("Project task needs you", "quill")
    assert tn.notice(DONE, "Find and Record").title == "AI task finished"
    stopped = tn.notice(FAIL, "  Do a\nDocument Task  ")
    assert (stopped.title, stopped.body, stopped.failed) == (
        "AI task stopped",
        "Do a Document Task",
        True,
    )
    assert len(tn.notice(DONE, "x" * 500).body) == 80
    assert tn.request_name("describe_image") == "Describe image"
    assert tn.request_name("") == "AI request"
    with pytest.raises(ValueError):
        tn.notice("spoken", "x")


def test_each_app_keeps_its_own_level(tmp_path: Path) -> None:
    assert tn.load_level(tmp_path, "Quill Weather") == OFF
    tn.save_level(tmp_path, "Quill Weather", EVERY)
    tn.save_level(tmp_path, "Quill Radio", NEEDS)
    assert tn.load_level(tmp_path, "Quill Weather") == EVERY
    assert tn.load_level(tmp_path, "Quill Radio") == NEEDS


def test_the_target_names_the_app_and_the_window() -> None:
    target = notification_targets.for_ai_task("QUILL", "w3")
    assert notification_targets.parse(target)[0] == notification_targets.KIND_AI_TASK
    assert notification_targets.ai_task_parts(target) == ("QUILL", "w3")
    assert notification_targets.ai_task_parts("show:abc") == ("", "")
    assert notification_targets.for_ai_task("", "w3") == ""


def test_the_editors_share_the_setting() -> None:
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings
    from quill.core.transcription_settings import editor_fields

    assert Settings().notify_ai_task == LiteSettings().notify_ai_task == OFF
    assert editor_fields({"notify_ai_task": "needs_you"})["notify_ai_task"] == NEEDS
    assert editor_fields({"notify_ai_task": "shout"})["notify_ai_task"] == OFF
