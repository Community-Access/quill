"""Family-facing Presenting privacy policy: pure projections, no raw model writes.

The owning host must route all visible, spoken, braille, history and native
review surfaces through this policy and redraw existing material explicitly
when entering it. This module alone is not a family-wide privacy guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from quill.core.ai.conversation_model import Record
from quill.core.ai.spoken_answer import speakable_line, spoken_delivery
from quill.core.announce.message import ALL_CHANNELS, Announcement, Channel
from quill.stability.redaction import redact_presenting_text


@dataclass(frozen=True, slots=True)
class Presenting:
    enabled: bool = False

    def text(self, text: str) -> str:
        return redact_presenting_text(text) if self.enabled else text

    def record(self, record: Record) -> Record:
        """Keep stable identity and derive every protected alternate from canonical text."""
        if not self.enabled:
            return record
        full = self.text(record.full_text)
        # Every alternate is a derivative, not a separate trusted source. Even
        # when the canonical text needs no redaction, a previously cached or
        # imported alternate may contain an isolated secret fragment.
        semantic = full
        if not full.strip() and any((
            record.summary,
            record.speech_text,
            record.braille_text,
            record.classic_text,
        )):
            semantic = f"{record.kind.value} details hidden while presenting."
        speaker = self.text(record.speaker)
        classic = None
        if record.classic_text is not None:
            classic = f"{speaker}: {semantic}" if speaker else semantic
        summary = " ".join(semantic.split())
        if len(summary) > 240:
            summary = summary[:237] + "..."
        braille = speakable_line(semantic)
        if len(braille) > 120:
            braille = braille[:117] + "..."
        return replace(
            record,
            full_text=full,
            summary=summary,
            speech_text=spoken_delivery(semantic),
            braille_text=braille,
            speaker=speaker,
            classic_text=classic,
        )

    def announcement(self, message: Announcement) -> Announcement:
        """Redact every channel's payload and silence routine notification cues."""
        if not self.enabled:
            return message
        text = self.text(message.text)
        # Alternate/compacted braille may be a fragment no redactor can recognize.
        # Use the same protected semantic sentence on every text channel.
        braille = text
        channels = message.channels if message.channels is not None else ALL_CHANNELS
        if not message.severity.is_problem:
            channels = channels - {Channel.SOUND}
        return replace(
            message,
            text=text,
            braille_text=braille,
            channels=channels,
            sound_event=self.text(message.sound_event) if Channel.SOUND in channels else "",
            region=self.text(message.region),
            dedupe_key=text,
            # No arbitrary objects/secret-bearing metadata reach history/sinks.
            # The raw model and broker still retain their actual records.
            context={},
        )

    def toggle_sentence(self) -> str:
        return (
            "Presenting on. Known keys and tokens are hidden from protected presentation text."
            if self.enabled
            else "Presenting off."
        )
