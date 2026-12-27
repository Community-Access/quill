"""Actual six-card sample and exact context rules, no audio device or provider."""

from types import SimpleNamespace

import pytest

from quill.core.ai.agent_learning_chooser import (
    LearningCapabilities,
    chooser_for,
    illustrative_sample,
)
from quill.core.ai.agent_learning_scope import LearningScope
from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.transcription_settings import EditorDictationSettings


def test_six_immutable_synthetic_samples_and_unavailable_card():
    settings = EditorDictationSettings(agent_first_run_seen=False)
    chooser = chooser_for(
        settings,
        "classic",
        LearningCapabilities(
            frozenset(LOOK_IDS),
            local_voice_input=True,
            local_voice_output=True,
            current_signals=True,
        ),
    )
    assert len(chooser.cards) == 6
    samples = []
    for card in chooser.cards:
        review = chooser.review(card.preset.id)
        assert review.proposal is not None
        sample = illustrative_sample(review)
        assert sample == card.preset.sample
        samples.append(sample)
    assert len(set(samples)) == 6
    assert settings.agent_voice_input_enabled is False
    assert settings.agent_voice_output_enabled is False
    assert settings.agent_first_run_seen is False
    unavailable = chooser_for(
        settings, "classic", LearningCapabilities(frozenset({"classic"}))
    ).review("talk_listen")
    assert unavailable.proposal is None
    assert illustrative_sample(unavailable).startswith("Illustration only; unavailable")


def build_scope():
    settings = EditorDictationSettings(agent_first_run_seen=False)
    owner = SimpleNamespace(settings=settings)
    hooks = SimpleNamespace(owner=owner, settings=settings)
    voice = SimpleNamespace(closed=False, hooks=hooks)
    window = SimpleNamespace(presenting=False, deleted=False)
    view = SimpleNamespace(window=window, model=object(), _voice=voice, look="classic")
    window._views = view
    return LearningScope.capture(view, hooks), view, hooks


def current(scope):
    return scope.current(
        live=lambda window, _: not window.deleted,
        presenting=lambda window: window.presenting,
    )


@pytest.mark.parametrize(
    "changed",
    [
        "owner",
        "settings",
        "model",
        "voice",
        "hooks",
        "view",
        "look",
        "closed",
        "deleted",
        "presenting",
    ],
)
def test_exact_origin_context_required(changed):
    scope, view, hooks = build_scope()
    assert current(scope)
    if changed == "owner":
        hooks.owner = SimpleNamespace(settings=hooks.settings)
    elif changed == "settings":
        hooks.owner.settings = EditorDictationSettings(agent_first_run_seen=False)
    elif changed == "model":
        view.model = object()
    elif changed == "voice":
        view._voice = object()
    elif changed == "hooks":
        view._voice.hooks = object()
    elif changed == "view":
        view.window._views = object()
    elif changed == "look":
        view.look = "document"
    elif changed == "closed":
        view._voice.closed = True
    else:
        setattr(view.window, changed, True)
    assert not current(scope)
