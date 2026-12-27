"""Read-only learning cards and deliberate selective application of one preview."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from quill.core.ai.agent_looks import (
    LookId,
    LookSettings,
    PreferenceField,
    PresetAvailability,
    PresetId,
    PresetProposal,
    initial_look,
    preset_cards,
    preview_preset,
)
from quill.core.ai.agent_preferences import apply_to_editor, options_for
from quill.core.transcription_settings import EditorDictationSettings


@dataclass(frozen=True)
class LearningCapabilities:
    supported: frozenset[LookId]
    local_voice_input: bool = False
    local_voice_output: bool = False
    vscode_signals: bool = False
    current_signals: bool = False

    def __post_init__(self) -> None:
        if "classic" not in self.supported:
            raise ValueError("Classic must be supported.")


@dataclass(frozen=True)
class CardReview:
    card: PresetAvailability
    proposal: PresetProposal | None
    change_rows: tuple[str, ...]
    signal_mode_before: str


@dataclass(frozen=True)
class LearningResult:
    look: LookId
    changed_fields: tuple[PreferenceField, ...] = ()
    skipped: bool = False


_LABELS: dict[PreferenceField, str] = {
    "look": "Look",
    "narration": "Spoken progress",
    "signals": "Agent signal feedback",
    "signal_pack": "Agent sound scheme",
    "voice_input": "Local voice input",
    "voice_output": "Local agent voice",
    "send_key": "Composer send key",
}


def _value(options: LookSettings, field: PreferenceField) -> str:
    value = getattr(options, field)
    if isinstance(value, bool):
        return "On" if value else "Off"
    return str(value).replace("_", " ")


class LearningChooser:
    def __init__(
        self, current: LookSettings, capabilities: LearningCapabilities, *, signal_mode: str
    ) -> None:
        self.current = current
        self.capabilities = capabilities
        self._signal_mode = signal_mode
        self.cards = preset_cards(
            capabilities.supported,
            local_voice_input=capabilities.local_voice_input,
            local_voice_output=capabilities.local_voice_output,
            vscode_signals=capabilities.vscode_signals,
            current_signals=capabilities.current_signals,
        )

    def review(self, preset_id: PresetId) -> CardReview:
        card = next((row for row in self.cards if row.preset.id == preset_id), None)
        if card is None:
            raise ValueError("Unknown preset.")
        if not card.enabled:
            return CardReview(card, None, (), self._signal_mode)
        cap = self.capabilities
        proposal = preview_preset(
            self.current,
            preset_id,
            supported=cap.supported,
            local_voice_input=cap.local_voice_input,
            local_voice_output=cap.local_voice_output,
            vscode_signals=cap.vscode_signals,
            current_signals=cap.current_signals,
        )
        rows = tuple(
            f"{_LABELS[field]}: {_value(proposal.before, field)} to {_value(proposal.after, field)}"
            for field in proposal.changed_fields
        )
        return CardReview(card, proposal, rows, self._signal_mode)


def chooser_for(
    settings: EditorDictationSettings, current_look: LookId, capabilities: LearningCapabilities
) -> LearningChooser:
    return LearningChooser(
        options_for(settings, current_look), capabilities, signal_mode=settings.agent_signal_mode
    )


def accept_review(
    settings: EditorDictationSettings,
    current_look: LookId,
    review: CardReview,
    chosen: Collection[PreferenceField],
    *,
    capabilities: LearningCapabilities,
    first_run: bool,
) -> LearningResult:
    if review.proposal is None:
        raise ValueError(review.card.unavailable_reason or "Preset unavailable.")
    if first_run and settings.agent_first_run_seen:
        raise ValueError("The first-run chooser is already complete.")
    result = apply_to_editor(
        settings,
        current_look,
        review.proposal,
        chosen,
        expected_signal_mode=review.signal_mode_before,
        supported=capabilities.supported,
        local_voice_input=capabilities.local_voice_input,
        local_voice_output=capabilities.local_voice_output,
        vscode_signals=capabilities.vscode_signals,
        current_signals=capabilities.current_signals,
    )
    if first_run:
        settings.agent_first_run_seen = True
    return LearningResult(
        result, tuple(field for field in review.proposal.changed_fields if field in chosen)
    )


def skip_first_run(
    settings: EditorDictationSettings,
    capabilities: LearningCapabilities,
    *,
    screen_reader_active: bool,
) -> LearningResult | None:
    if settings.agent_first_run_seen:
        return None
    look = initial_look(
        None,
        existing_user=False,
        screen_reader_active=screen_reader_active,
        chooser_skipped=True,
        supported=capabilities.supported,
    )
    if look is None:
        return None
    settings.agent_first_run_seen = True
    return LearningResult(look, skipped=True)


def illustrative_sample(review: CardReview) -> str:
    """Only the immutable card sample, with honest availability information."""
    card = review.card
    if card.enabled:
        return card.preset.sample
    return f"Illustration only; unavailable in this window. {card.preset.sample}"
