"""Earcons as data (#2587): the pairwise comparison, the convention, the agent cue table."""

from __future__ import annotations

from pathlib import Path

from quill.core import sound_design as design
from quill.core.ai import agent_cues
from quill.core.sound_design import BELL, GAP, Part, Recipe
from quill.core.sound_events import SoundEvent

_REPO = Path(__file__).resolve().parents[3]
_KNOWN = {event.value for event in SoundEvent}


def _two_bells(event: str, first: float, second: float, level: float = 0.44) -> Recipe:
    parts = (Part(BELL, first, 130), Part(GAP, ms=24), Part(BELL, second, 130))
    return Recipe(event, "Message", "", parts, level)


def test_no_two_cues_an_ai_task_plays_can_be_taken_for_each_other() -> None:
    roster = agent_cues.roster()

    assert len(roster) >= 5
    assert design.confusable_pairs(roster) == []


def test_the_only_close_pairs_in_the_recipes_are_the_reviewed_ones() -> None:
    """A new close pair fails here; the reviewed set may only shrink."""
    assert set(design.confusable_pairs(design.RECIPES)) == set(design.KNOWN_CLOSE)
    assert len(design.KNOWN_CLOSE) <= 1
    assert all(reason.strip() for reason in design.KNOWN_CLOSE.values())


def test_the_two_pairs_the_ink_pack_was_changed_to_avoid_are_caught() -> None:
    """The comparison finds the pairs that were found by ear."""
    wake = design.recipe_for("conversation_wake")
    review = design.recipe_for("conversation_review")
    assert wake is not None and review is not None

    old_question = _two_bells("question", 587, 880)
    old_task_complete = _two_bells("task_complete", 659, 880, 0.50)

    assert design.confusable(old_question, wake)
    assert design.confusable(old_task_complete, review)
    question = design.recipe_for("question")
    done = design.recipe_for("task_complete")
    assert question is not None and done is not None
    assert not design.confusable(question, wake)
    assert not design.confusable(done, review)


def test_a_cue_is_not_confusable_when_it_is_long_or_loud_or_starts_far_away() -> None:
    near = _two_bells("a", 587, 880)

    assert design.confusable(near, _two_bells("b", 600, 900))
    assert not design.confusable(near, _two_bells("b", 600, 900, level=0.9))  # loud
    assert not design.confusable(near, _two_bells("b", 1200, 1800))  # an octave away
    assert not design.confusable(near, _two_bells("b", 880, 587))  # the other way
    long_parts = (Part(BELL, 600, 400), Part(GAP, ms=24), Part(BELL, 900, 400))
    assert not design.confusable(near, Recipe("b", "Message", "", long_parts, 0.44))


def test_direction_reads_the_shape_of_each_recipe() -> None:
    directions = {recipe.event: design.direction(recipe) for recipe in design.RECIPES}

    assert directions["ai_thinking_started"] == design.RISING
    assert directions["ai_response_received"] == design.FALLING
    assert directions["ai_error"] == design.FALLING
    assert directions["warning"] == design.FALLING
    assert directions["question"] == design.RISING
    assert directions["task_complete"] == design.RISING
    assert directions["error"] == design.REPEATED
    assert directions["information"] == design.LEVEL


def test_every_recipe_and_every_agent_clip_is_a_sound_scheme_event() -> None:
    assert {recipe.event for recipe in design.RECIPES} <= _KNOWN
    for cue in agent_cues.AGENT_CUES:
        if cue.clip:
            assert cue.clip in _KNOWN, cue.event
            assert design.recipe_for(cue.clip) is not None, cue.event


def test_the_ten_agent_events_and_which_meet_the_convention() -> None:
    names = [cue.name for cue in agent_cues.AGENT_CUES]
    assert names == [
        "Task started",
        "Needs you",
        "Command passed",
        "Command failed",
        "Plan ready",
        "Changes ready",
        "Task done",
        "Stopped",
        "Error",
        "Limit reached",  # #2617
    ]
    meets = {cue.event for cue in agent_cues.AGENT_CUES if cue.meets}
    assert meets == {
        agent_cues.TASK_STARTED,
        agent_cues.COMMAND_FAILED,
        agent_cues.TASK_DONE,
        agent_cues.ERROR,
        agent_cues.LIMIT_REACHED,
    }
    # A row that does not meet it, or plays nothing, says why.
    assert all(cue.why.strip() for cue in agent_cues.AGENT_CUES)
    assert set(agent_cues.PRIORITY) == {cue.event for cue in agent_cues.AGENT_CUES}
    assert agent_cues.PRIORITY[agent_cues.NEEDS_YOU] == max(agent_cues.PRIORITY.values())


def test_the_design_document_carries_the_generated_table() -> None:
    text = (_REPO / "docs" / "design" / "agent-sound-cues.md").read_text(encoding="utf-8")

    assert agent_cues.design_table().strip() in text.replace("\r\n", "\n")
