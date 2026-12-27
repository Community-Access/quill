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
        """Keep stable identity, derive alternate text from safe full text if masked."""
        if not self.enabled:
            return record
        full = self.text(record.full_text)
        changed = full != record.full_text
        # A previously compacted/spoken derivative may contain a fragment of a
        # secret no longer recognizable by redaction; derive from masked full
        # text whenever that source changed.
        speaker = self.text(record.speaker)
        classic = record.classic_text
        if classic is not None:
            classic = (
                f"{speaker}: {full}"
                if changed and speaker
                else (full if changed else self.text(classic))
            )
        braille = speakable_line(full) if changed else self.text(record.braille_text)
        if len(braille) > 120:
            braille = braille[:117] + "..."
        return replace(
            record,
            full_text=full,
            summary=" ".join(full.split()) if changed else self.text(record.summary),
            speech_text=spoken_delivery(full) if changed else self.text(record.speech_text),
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
