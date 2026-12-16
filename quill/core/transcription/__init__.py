"""The shared transcript model: build it once, render it anywhere.

Developer note (transcription plan, section 2 and appendix C; phase 1).

**The model** (:mod:`.document`). A :class:`TranscriptDocument` is frozen
data: ``meta`` (title, show, source and audio addresses, duration, BCP-47
language, whether it is automatic, the engine, when it was made),
``speakers`` (id to :class:`Speaker`, whose display name is the name when
one is set and the numbered label otherwise), ``sections`` (headings, from
chapters, AI topics, the listener or fixed intervals), ``turns`` (one per
change of speaker, each split into :class:`Paragraph` s at pauses) and
``extras`` (summary, actions, highlights, keywords). Pure helpers answer the
reader's questions -- the section or turn at a time, the next speaker change,
the same speaker's next turn -- and ``rename_speaker`` returns a new
document. ``to_json`` / ``from_json`` carry a schema version for caching.

**Building one** (:mod:`.build`, :mod:`.speakers`). ``from_cues`` for feed
transcripts and anything cue-shaped (merging, paragraphs, back-channels,
speaker numbering); ``from_paragraphs`` for Transcribe a Recording;
``with_sections_from_chapters`` for Cast's chapters; ``assign_speakers`` /
``cues_with_speakers`` to give words to a diarizer's voices by overlap (the
one copy of that rule; ``post_passes.label_spans`` delegates to it).

**Writing one out** (:mod:`.options`, :mod:`.export`). Every format honours
one :class:`TranscriptRenderOptions` (show speakers, where timestamps go,
label style, contents, summary, verbatim), with presets and a mapping from
Cast's old ``transcript_detail``. ``render(doc, fmt, options)`` writes
Markdown, plain text, standalone HTML, or Word (.docx bytes). Hiding speakers or times
only changes what is written. The model keeps both.

No wx anywhere in this package; it is strict-typed and in mypy's scope.
"""

from __future__ import annotations

from quill.core.transcription.build import (
    BuildOptions,
    from_cues,
    from_file_transcript,
    from_paragraphs,
    with_sections_from_chapters,
)
from quill.core.transcription.document import (
    SCHEMA_VERSION,
    UNKNOWN_SPEAKER_ID,
    Aside,
    Paragraph,
    Section,
    Speaker,
    TranscriptDocument,
    TranscriptExtras,
    TranscriptFormatError,
    TranscriptMeta,
    Turn,
)
from quill.core.transcription.export import render
from quill.core.transcription.options import (
    PRESETS,
    TranscriptRenderOptions,
    from_legacy_detail,
    preset,
    preset_name,
)
from quill.core.transcription.read import read_transcript
from quill.core.transcription.speakers import (
    assign_speakers,
    cues_with_speakers,
    speaker_numbers,
)

from .service import transcribe

__all__ = [
    "PRESETS",
    "SCHEMA_VERSION",
    "UNKNOWN_SPEAKER_ID",
    "Aside",
    "BuildOptions",
    "Paragraph",
    "Section",
    "Speaker",
    "TranscriptDocument",
    "TranscriptExtras",
    "TranscriptFormatError",
    "TranscriptMeta",
    "TranscriptRenderOptions",
    "Turn",
    "assign_speakers",
    "cues_with_speakers",
    "from_cues",
    "from_file_transcript",
    "from_legacy_detail",
    "from_paragraphs",
    "preset",
    "preset_name",
    "read_transcript",
    "render",
    "speaker_numbers",
    "transcribe",
    "with_sections_from_chapters",
]
