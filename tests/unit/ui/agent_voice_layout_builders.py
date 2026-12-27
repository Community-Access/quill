"""Real agent learning/voice probe surfaces, built without any live service or device."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai.agent_learning_chooser import LearningCapabilities, chooser_for
from quill.core.ai.agent_looks import LOOK_IDS, LookId
from quill.core.ai.voice_commands import VoiceCommand
from quill.core.announce.service import AnnouncementService
from quill.core.settings import Settings


def learning(first_run: bool) -> Any:
    from quill.ui.agent_learning_dialog import AgentLearningDialog

    settings = Settings()
    capabilities = LearningCapabilities(
        frozenset(LOOK_IDS if not first_run else ("classic", "answer_list")),
        local_voice_input=not first_run,
        local_voice_output=not first_run,
    )
    chooser = chooser_for(settings, "classic", capabilities)
    dialog = AgentLearningDialog(
        None, chooser, first_run=first_run, announce=lambda _: None, preview=None
    )
    if not first_run:
        index = max(
            (i for i, card in enumerate(chooser.cards) if card.enabled),
            key=lambda i: len(chooser.review(chooser.cards[i].preset.id).change_rows),
        )
        dialog.cards.SetSelection(index)
        dialog._changed(None)
        assert dialog.change_checks
    return dialog


def aliases() -> Any:
    from quill.ui.agent_voice_alias_dialog import AgentVoiceAliasDialog

    return AgentVoiceAliasDialog(
        None,
        {"read my last response": VoiceCommand.READ_LAST, "where are we": VoiceCommand.STATUS},
        True,
        announce=lambda _: None,
    )


def practice(look: LookId, page: int) -> Callable[[], Any]:
    from quill.ui.agent_practice_dialog import AgentPracticeDialog

    def build() -> Any:
        dialog = AgentPracticeDialog(None, look=look, supported=LOOK_IDS, announce=lambda _: None)
        if page >= 1:
            dialog._act(dialog._run)
        if page == 2:
            dialog._act(dialog._review)
        assert dialog.pages.GetSelection() == page
        return dialog

    return build


def voice_task() -> Any:
    from quill.ui.agent_voice_host import AgentVoiceHooks
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    settings = Settings()
    settings.agent_voice_input_enabled = True
    settings.agent_voice_output_enabled = True
    hooks = AgentTaskHooks(
        announce=lambda _: None,
        connection="synthetic text connection",
        make_runner=lambda *_: None,
        make_host=lambda *_: None,
        voice=AgentVoiceHooks(settings, lambda: None, AnnouncementService([]), "quill"),
    )
    window = AgentWindow(None, hooks)
    binding = window._views._voice
    assert binding is not None
    binding.toggle_panel()
    assert binding.panel.IsShown() and not binding.panel.capture.active
    return window
