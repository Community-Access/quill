"""Filling a library prompt's placeholders: what is actually sent.

The Prompt Library (:mod:`quill.core.prompt_library`) is run two ways since
2026-10-15: on QUILL's own AI provider (Tools, AI, Prompt Library) and on the
free hosted AI, in both editors (the shared hosted-AI commands). Both fill a
prompt through :func:`fill_prompt`, so the two can never send the same prompt
differently. Kept beside the library rather than in it because that module is
at its size budget (GATE-11).

wx-free and strict-typed.
"""

from __future__ import annotations

import re

__all__ = ["PROMPTS_FILE", "fill_prompt"]

#: The file the library is kept in, under whichever app's data folder.
PROMPTS_FILE = "prompts.json"


_FIELD = re.compile(r"\{(selection|document|title|context)\}")


def fill_prompt(
    text: str, *, selection: str, document: str = "", title: str = "", context: str | None = None
) -> str:
    """Fill only the placeholders in the original template.

    A document field defaults to the input text. Only the family prompt
    library supplies context. A field name inside a replacement is ordinary
    text and must never cause more of the document to be sent.
    """
    fields = {"selection": selection, "document": document or selection, "title": title}
    if context is not None:
        fields["context"] = context
    return _FIELD.sub(lambda match: fields.get(match[1], match[0]), text)
