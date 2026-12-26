"""Local-first agent speech policy; existing read-aloud and announce adapters deliver it.

The ordinary screen-reader interface remains independent. An agent's voice is
off unless the person chooses it or explicitly starts speaking conversation.
No unavailable local choice causes a cloud voice or model download.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from quill.core.ai.spoken_answer import speakable_answer, spoken_delivery
from quill.core.ai.voice_reply import VoiceReplyPlan, plan_voice_reply
from quill.core.announce.message import Announcement, Channel, Severity
from quill.core.read_aloud import VoiceOption
from quill.core.settings import Settings

LOCAL_AGENT_VOICE_ENGINES = ("phonon", "sapi5", "macos", "kokoro", "piper", "espeak", "dectalk")


@dataclass(frozen=True, slots=True)
class LocalVoice:
    engine: str
    voice_id: str


@dataclass(frozen=True, slots=True)
class AgentVoiceChoices:
    enabled: bool = False
    default: LocalVoice | None = None
    by_engine: Mapping[str, LocalVoice] = field(default_factory=dict)
    by_role: Mapping[str, LocalVoice] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AgentReplyDelivery:
    reply: VoiceReplyPlan
    voice: LocalVoice | None = None
    announcement: Announcement | None = None


def choose_local_voice(
    choices: AgentVoiceChoices,
    available: Mapping[str, Sequence[VoiceOption]],
    *,
    agent_engine: str,
    role: str = "",
) -> LocalVoice | None:
    """Explicit role, engine, default, then installed local-only fallback."""

    def installed(voice: LocalVoice) -> bool:
        return voice.engine in LOCAL_AGENT_VOICE_ENGINES and any(
            option.installed and option.id == voice.voice_id
            for option in available.get(voice.engine, ())
        )

    for choice in (choices.by_role.get(role), choices.by_engine.get(agent_engine), choices.default):
        if choice is not None and installed(choice):
            return choice
    for engine in LOCAL_AGENT_VOICE_ENGINES:
        for option in available.get(engine, ()):
            if option.id and option.installed:
                return LocalVoice(engine, option.id)
    return None


def plan_agent_reply(
    text: str,
    settings: Settings,
    choices: AgentVoiceChoices,
    available: Mapping[str, Sequence[VoiceOption]],
    *,
    agent_engine: str,
    role: str = "",
    conversation_mode: bool = False,
    talk_and_listen: bool = False,
    announce_default: bool = True,
) -> AgentReplyDelivery:
    """Choose one spoken path and retain a braille-readable summary.

    The input is the already-authorized, delivery-safe visible reply. Code
    block summaries and Markdown stripping use the existing speech-safe funnel.
    """
    requested = choices.enabled or conversation_mode or talk_and_listen
    voice = (
        choose_local_voice(choices, available, agent_engine=agent_engine, role=role)
        if requested
        else None
    )
    mode = "local_tts" if requested else ("announce" if announce_default else "text")
    local_settings = replace(settings, ai_voice_reply_mode=mode)
    reply = plan_voice_reply(
        text, local_settings, cloud_voice_available=False, local_tts_available=voice is not None
    )
    if reply.spoken_text:
        reply = replace(reply, spoken_text=speakable_answer(text))
    if not reply.spoken_text and not reply.announce_text:
        return AgentReplyDelivery(reply)
    if reply.spoken_text:
        # The independent agent TTS says the answer. The normal screen reader
        # must not talk over it, but braille, visual text and replay still work.
        summary = spoken_delivery(text)
        announcement = Announcement(
            summary,
            braille_text=summary,
            severity=Severity.INFO,
            channels=frozenset({Channel.BRAILLE, Channel.VISUAL, Channel.HISTORY}),
        )
        return AgentReplyDelivery(reply, voice, announcement)
    return AgentReplyDelivery(
        reply,
        announcement=Announcement(reply.announce_text, severity=Severity.INFO),
    )
