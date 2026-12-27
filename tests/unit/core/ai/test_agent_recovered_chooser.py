import pytest

from quill.core.ai.agent_learning_chooser import (
    LearningCapabilities,
    accept_review,
    chooser_for,
    skip_first_run,
)
from quill.core.ai.agent_learning_commit import persist_learning, preference_snapshot
from quill.core.ai.agent_learning_preview import SystemVoicePreview
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.read_aloud import ReadAloudController, VoiceOption
from quill.core.settings import Settings


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_stale_signal_mode_and_explicit_selected_change(kind):
    live = kind()
    caps = LearningCapabilities(frozenset({"classic", "answer_list"}), True, True)
    review = chooser_for(live, "classic", caps).review("talk_listen")
    live.agent_signal_mode = "sound"
    with pytest.raises(ValueError):
        accept_review(live, "classic", review, {"voice_input"}, capabilities=caps, first_run=False)
    live.agent_signal_mode = "inherit"
    result = accept_review(
        live, "classic", review, {"voice_input"}, capabilities=caps, first_run=False
    )
    assert (
        result.look == "classic"
        and live.agent_voice_input_enabled
        and not live.agent_voice_output_enabled
    )


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_sidecar_failure_rolls_back_only_agent_preferences(kind):
    live = kind()
    caps = LearningCapabilities(frozenset({"classic", "answer_list"}))
    before = preference_snapshot(live)
    review = chooser_for(live, "classic", caps).review("answer_list")
    result = accept_review(live, "classic", review, {"look"}, capabilities=caps, first_run=False)
    saved = []
    outcome = persist_learning(
        live,
        before,
        result,
        "classic",
        save=lambda: saved.append(preference_snapshot(live)),
        save_look=lambda _: False,
    )
    assert not outcome.accepted and preference_snapshot(live) == before and saved[-1] == before


def test_first_run_skip_preserves_other_values():
    live = Settings(agent_first_run_seen=False)
    result = skip_first_run(
        live, LearningCapabilities(frozenset({"classic", "answer_list"})), screen_reader_active=True
    )
    assert result and result.look == "answer_list" and result.skipped and live.agent_first_run_seen
    assert not live.agent_voice_input_enabled and not live.agent_voice_output_enabled


class Player(ReadAloudController):
    def __init__(self):
        self.callback = None
        self.starts = 0

    def start(self, *args, **kwargs):
        self.starts += 1
        self.callback = kwargs["on_state_change"]

    def stop(self):
        pass


def test_local_preview_is_explicit_and_ignores_late_callback():
    player = Player()
    calls = []
    statuses = []

    def catalog():
        calls.append(True)
        return [VoiceOption("voice", "Local")]

    preview = SystemVoicePreview("sapi5", catalog, controller_factory=lambda: player)
    assert not calls and not player.starts
    preview.play("Sample", statuses.append)
    assert calls == [True] and player.starts == 1 and statuses == ["playing"]
    preview.stop()
    player.callback("idle")
    assert statuses == ["playing"]


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_workbench_fallback_never_claims_unavailable_pack_or_changes_global_sound(kind):
    live = kind()
    supported = frozenset({"classic", "workbench"})
    absent = LearningCapabilities(supported)
    assert chooser_for(live, "classic", absent).review("workbench").proposal is None
    fallback = LearningCapabilities(supported, current_signals=True)
    review = chooser_for(live, "classic", fallback).review("workbench")
    assert review.card.enabled and "current sounds" in review.card.preset.label
    assert review.proposal is not None and review.proposal.after.signal_pack == "current"
    before = getattr(live, "sound_pack_path", None)
    with pytest.raises(ValueError):
        accept_review(live, "classic", review, {"look"}, capabilities=absent, first_run=False)
    result = accept_review(
        live, "classic", review, {"look"}, capabilities=fallback, first_run=False
    )
    assert result.look == "workbench" and live.agent_signal_pack == "current"
    assert getattr(live, "sound_pack_path", None) == before
    assert not live.agent_voice_input_enabled and not live.agent_voice_output_enabled
