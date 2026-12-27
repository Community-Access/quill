"""Append-only live Markdown reading projection of the shared model (#5205 5.6)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.ai.chat_navigation import nest_reply_headings
from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.conversation_outline import OutlineCategory, category_for, turn_node_id
from quill.core.ai.project_transcript import turn_heading
from quill.core.ai.prompt_send import in_open_code_block


@dataclass(frozen=True, slots=True)
class DocumentBlock:
    id: str
    heading_level: int
    text: str
    record_id: str | None = None


def document_blocks(model: ConversationModel) -> tuple[DocumentBlock, ...]:
    title = " ".join(model.session.title.split()) or "AI conversation"
    blocks = [DocumentBlock(f"title:{model.session.id}", 1, title)]
    for turn in model.turns:
        tid = turn_node_id(model, turn.number)
        heading = (
            "Before first turn"
            if turn.number == 0
            else turn_heading(turn.number).removeprefix("## ")
        )
        blocks.append(DocumentBlock(tid, 2, heading))
        previous: OutlineCategory | None = None
        for record in turn.records:
            category = category_for(record)
            if category is not previous and category is not OutlineCategory.INSTRUCTION:
                heading = (
                    "Result"
                    if category in (OutlineCategory.ANSWER, OutlineCategory.PROBLEMS)
                    else str(category)
                )
                blocks.append(DocumentBlock(f"section:{record.id}", 3, heading))
            change = model.change_for(record.id)
            body = record.full_text
            if change is not None:
                body = f"Proposed {change.kind}: {change.path}. See Changes for review details."
            blocks.append(DocumentBlock(record.id, 0, body, record.id))
            previous = category
    return tuple(blocks)


def _render_block(block: DocumentBlock, heading_level: int) -> str:
    if block.heading_level:
        return f"{'#' * block.heading_level} {block.text}"
    if in_open_code_block(block.text, len(block.text)):
        longest = max((len(run) for run in re.findall(r"`+", block.text)), default=2)
        fence = "`" * max(3, longest + 1)
        return f"{fence}text\n{block.text}\n{fence}"
    return nest_reply_headings(block.text, min(heading_level + 1, 6)) or "(empty)"


def render_document_markdown(blocks: tuple[DocumentBlock, ...]) -> str:
    text: list[str] = []
    level = 1
    for block in blocks:
        if block.heading_level:
            level = block.heading_level
        text.append(_render_block(block, level))
    return "\n\n".join(text) + "\n"


@dataclass(frozen=True, slots=True)
class DocumentSpan:
    id: str
    record_id: str | None
    start: int
    end: int
    exact_body: bool


class DocumentAppendProjection:
    def __init__(self, model: ConversationModel) -> None:
        self.model = model
        self._spans: list[DocumentSpan] = []
        self._seen: set[str] = set()
        self._length = 0
        self._level = 1

    def refresh(self) -> str:
        delta: list[str] = []
        for block in document_blocks(self.model):
            if block.id in self._seen:
                continue
            self._seen.add(block.id)
            if block.heading_level:
                self._level = block.heading_level
            body = _render_block(block, self._level).replace("\r\n", "\n").replace("\r", "\n")
            prefix = "\n" if self._length else ""
            start = self._length + len(prefix)
            self._length = start + len(body) + 1
            exact = block.record_id is not None and body == self.model.record(
                block.record_id
            ).full_text.replace("\r\n", "\n").replace("\r", "\n")
            self._spans.append(
                DocumentSpan(block.id, block.record_id, start, self._length - 1, exact)
            )
            delta.append(prefix + body + "\n")
        return "".join(delta)

    def at_offset(self, offset: int) -> DocumentSpan | None:
        return next((span for span in reversed(self._spans) if span.start <= offset), None)

    def for_id(self, identity: str) -> DocumentSpan | None:
        return next((span for span in self._spans if span.id == identity), None)
