"""Shared agent look and learning presets (#5210, #5205 section 10).

Reconstructed after cloud storage rollback. This is a wx-free preference model:
previews and card selection never modify settings, activate audio, or contact an engine.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, replace
from typing import Literal

from quill.core.action_feedback import ActionFeedback
from quill.core.ai import agent_narration, prompt_send

LookId = Literal[
    "classic",
    "answer_list",
    "terminal",
    "workbench",
    "outline",
    "document",
    "changes",
    "braille_first",
    "guided",
]
PresetId = Literal["terminal", "workbench", "answer_list", "document", "talk_listen", "guided"]
SignalPackId = Literal["current", "vscode_signals"]
PreferenceField = Literal[
    "look", "narration", "signals", "signal_pack", "voice_input", "voice_output", "send_key"
]
LOOK_IDS: tuple[LookId, ...] = (
    "classic",
    "answer_list",
    "terminal",
    "workbench",
    "outline",
    "document",
    "changes",
    "braille_first",
    "guided",
)
PREFERENCE_FIELDS: tuple[PreferenceField, ...] = (
    "look",
    "narration",
    "signals",
    "signal_pack",
    "voice_input",
    "voice_output",
    "send_key",
)


@dataclass(frozen=True)
class Look:
    id: LookId
    label: str
    description: str


LOOKS: tuple[Look, ...] = (
    Look("classic", "Classic", "The familiar transcript, status and instruction field."),
    Look("answer_list", "Answer list", "Read messages by row, then review one in full."),
    Look("terminal", "Terminal", "Read tagged lines and recall past instructions."),
    Look("workbench", "Workbench", "Move between sessions, chat, changes, problems and editor."),
    Look("outline", "Outline", "Explore a tree of turns, steps, questions and results."),
    Look("document", "Document", "Review a conversation in a document with headings."),
    Look("changes", "Changes", "Review changed files and accept or reject individual hunks."),
    Look("braille_first", "Braille-first", "Read compact status and sentence-sized rows."),
    Look("guided", "Guided", "One thing at a time, with explanations and confirmation."),
)


def available_looks(supported: Collection[LookId]) -> tuple[Look, ...]:
    if "classic" not in supported:
        raise ValueError("Classic must be supported.")
    return tuple(look for look in LOOKS if look.id in supported)


def initial_look(
    stored: object,
    *,
    existing_user: bool,
    screen_reader_active: bool,
    chooser_skipped: bool,
    supported: Collection[LookId],
) -> LookId | None:
    available = {look.id for look in available_looks(supported)}
    for look in LOOKS:
        if stored == look.id:
            return look.id if look.id in available else "classic"
    if existing_user or stored is not None:
        return "classic"
    if not chooser_skipped:
        return None
    return "answer_list" if screen_reader_active and "answer_list" in available else "classic"


@dataclass(frozen=True)
class LookSettings:
    look: LookId = "classic"
    narration: str = agent_narration.DEFAULT_MODE
    signals: ActionFeedback = ActionFeedback.SOUND
    signal_pack: SignalPackId = "current"
    voice_input: bool = False
    voice_output: bool = False
    send_key: str = prompt_send.DEFAULT_MODE

    def __post_init__(self) -> None:
        if self.look not in LOOK_IDS or self.narration not in agent_narration.MODES:
            raise ValueError("Unknown look or narration")
        if not isinstance(self.signals, ActionFeedback):
            raise ValueError("Unknown signal mode")
        if self.signal_pack not in ("current", "vscode_signals"):
            raise ValueError("Unknown signal pack")
        if type(self.voice_input) is not bool or type(self.voice_output) is not bool:
            raise ValueError("Voice preferences must be boolean.")
        if self.send_key not in prompt_send.MODES:
            raise ValueError("Unknown send key.")

    @property
    def effective_narration(self) -> str:
        return agent_narration.OUTCOMES if self.look == "guided" else self.narration

    @property
    def requires_supervised(self) -> bool:
        return self.look == "guided"


@dataclass(frozen=True)
class Preset:
    id: PresetId
    label: str
    description: str
    sample: str
    settings: LookSettings


PRESETS: tuple[Preset, ...] = (
    Preset(
        "terminal",
        "Terminal",
        "For people used to a terminal: short tagged lines and instruction history.",
        "You: Fix heading levels. Run: Checking headings. Done: Two suggestions ready.",
        LookSettings("terminal", send_key=prompt_send.CTRL_ENTER),
    ),
    Preset(
        "workbench",
        "VS Code style",
        "Navigate familiar panes, review changes and hear progress.",
        "Sessions: Practice. Chat: One answer. Changes: Two suggestions. Problems: None.",
        LookSettings(
            "workbench",
            narration=agent_narration.STEPS,
            signals=ActionFeedback.BOTH,
            signal_pack="vscode_signals",
        ),
    ),
    Preset(
        "answer_list",
        "Answer list",
        "Move between full answers in a list, then review the selected answer.",
        "Message 2 of 2. Assistant: Two heading suggestions. Review the complete message.",
        LookSettings("answer_list"),
    ),
    Preset(
        "document",
        "Document",
        "Read the conversation as headings, steps, changes and results.",
        "Heading: Turn 1. Plan. Changes. Result: Two heading suggestions.",
        LookSettings("document", send_key=prompt_send.CTRL_ENTER),
    ),
    Preset(
        "talk_listen",
        "Talk and listen",
        "Prefer local voice input and agent speech, with text review and deliberate listening.",
        "Your turn. Sample response: Two heading suggestions are ready for review.",
        LookSettings("answer_list", voice_input=True, voice_output=True),
    ),
    Preset(
        "guided",
        "Guided",
        "A simple question, answer, and one explicit decision at a time.",
        "Two heading suggestions are ready. Would you like to review them? Nothing has changed.",
        LookSettings("guided", signals=ActionFeedback.SPEECH),
    ),
)


@dataclass(frozen=True)
class PresetAvailability:
    preset: Preset
    enabled: bool
    unavailable_reason: str = ""


def preset_cards(
    supported: Collection[LookId],
    *,
    local_voice_input: bool = False,
    local_voice_output: bool = False,
    vscode_signals: bool = False,
    current_signals: bool = False,
) -> tuple[PresetAvailability, ...]:
    available = {look.id for look in available_looks(supported)}
    result = []
    for preset in PRESETS:
        options = preset.settings
        reason = ""
        if options.look not in available:
            reason = "This look is not available in this window."
        elif options.voice_input and not local_voice_input:
            reason = "No installed local voice input model is available."
        elif options.voice_output and not local_voice_output:
            reason = "No installed local voice output is available."
        elif options.signal_pack == "vscode_signals" and not vscode_signals:
            if current_signals:
                preset = replace(
                    preset,
                    label="VS Code style (current sounds)",
                    description=preset.description + " The VS Code Signals pack is unavailable. "
                    "Keep using the installed current scheme; global sound settings do not change.",
                    settings=replace(options, signal_pack="current"),
                )
            else:
                reason = (
                    "VS Code Signals and a verified current agent sound scheme are unavailable."
                )
        result.append(PresetAvailability(preset, not reason, reason))
    return tuple(result)


@dataclass(frozen=True)
class PresetProposal:
    preset_id: PresetId
    before: LookSettings
    after: LookSettings
    changed_fields: tuple[PreferenceField, ...]


def preview_preset(
    current: LookSettings,
    preset_id: PresetId,
    *,
    supported: Collection[LookId],
    local_voice_input: bool = False,
    local_voice_output: bool = False,
    vscode_signals: bool = False,
    current_signals: bool = False,
) -> PresetProposal:
    card = next(
        (
            row
            for row in preset_cards(
                supported,
                local_voice_input=local_voice_input,
                local_voice_output=local_voice_output,
                vscode_signals=vscode_signals,
                current_signals=current_signals,
            )
            if row.preset.id == preset_id
        ),
        None,
    )
    if card is None or not card.enabled:
        raise ValueError(card.unavailable_reason if card else "Unknown preset.")
    after = card.preset.settings
    changed = tuple(
        field for field in PREFERENCE_FIELDS if getattr(current, field) != getattr(after, field)
    )
    return PresetProposal(preset_id, current, after, changed)


def apply_preset(
    current: LookSettings,
    proposal: PresetProposal,
    selected: Collection[PreferenceField],
    *,
    supported: Collection[LookId],
    local_voice_input: bool = False,
    local_voice_output: bool = False,
    vscode_signals: bool = False,
    current_signals: bool = False,
) -> LookSettings:
    if current != proposal.before or not set(selected) <= set(proposal.changed_fields):
        raise ValueError("Settings changed; review the preset again.")
    # Rebuild the proposal to reject hand-made or stale choices.
    if (
        preview_preset(
            current,
            proposal.preset_id,
            supported=supported,
            local_voice_input=local_voice_input,
            local_voice_output=local_voice_output,
            vscode_signals=vscode_signals,
            current_signals=current_signals,
        )
        != proposal
    ):
        raise ValueError("Preset changed; review again.")
    return replace(current, **{field: getattr(proposal.after, field) for field in selected})
