"""Transient explicit project context selections and pins (#2557).

This is a composer draft, not another persisted conversation model. Files are
stored as identities only and freshly previewed on every proposed send; a
pinned editor selection/heading is an explicitly captured, redacted snapshot.
No provider call or permission grant is made here.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Literal
from uuid import uuid4

from quill.core.ai.compaction import estimate_tokens
from quill.core.ai.context_builder import (
    ContextBuilder,
    ContextPreview,
    ContextRequest,
    ContextScope,
    StringContextSource,
)
from quill.core.ai.project import Project, ProjectError, scrub
from quill.core.ai.project_context import (
    MAX_ATTACHMENT_BYTES,
    MAX_ATTACHMENT_CHARS,
    preview_project_attachment,
)

_MAX_ITEMS = 8
_MAX_CONTEXT_CHARS = 24_000
_MAX_CONTEXT_BYTES = 96 * 1024


@dataclass(frozen=True, slots=True)
class ContextItem:
    id: str
    kind: Literal["file", "selection", "heading"]
    path: str
    pinned: bool = False
    snapshot: str = ""
    redacted: bool = False

    @property
    def label(self) -> str:
        kind = {"file": "File", "selection": "Selection snapshot", "heading": "Heading snapshot"}[
            self.kind
        ]
        return f"{kind}: {scrub(self.path)}" + (", pinned" if self.pinned else "")


@dataclass(frozen=True, slots=True)
class PreparedProjectContext:
    project_key: str
    revision: int
    item_ids: tuple[str, ...]
    labels: tuple[str, ...]
    preview: ContextPreview
    request_id: str = field(default_factory=lambda: uuid4().hex)


def _path(project: Project, relative: str) -> str:
    if not relative or any(ord(ch) < 32 or ord(ch) == 127 for ch in relative):
        raise ProjectError("Choose a valid project file.")
    path = project.resolve(relative)
    if not path.is_file():
        raise ProjectError("Choose a file in the project.")
    return project.relative(path)


def _bounded(text: str) -> None:
    if not text.strip():
        raise ProjectError("Choose some text to attach.")
    if len(text) > MAX_ATTACHMENT_CHARS or len(text.encode("utf-8")) > MAX_ATTACHMENT_BYTES:
        raise ProjectError("That context is too large; choose a smaller selection.")


class ProjectContextDraft:
    """Task-owned attachment identities; no persisted contents or approved grants."""

    def __init__(self, project: Project) -> None:
        self.project_key = project.key
        self._items: dict[str, ContextItem] = {}
        self._revision = 0

    @property
    def items(self) -> tuple[ContextItem, ...]:
        return tuple(self._items.values())

    def _same_project(self, project: Project) -> None:
        if project.key != self.project_key:
            raise ProjectError("The project changed. Select context for the current project.")

    def _store(self, item: ContextItem) -> ContextItem:
        if item.id not in self._items and len(self._items) >= _MAX_ITEMS:
            raise ProjectError("Remove an attachment first; at most eight can be selected.")
        if self._items.get(item.id) != item:
            self._items[item.id] = item
            self._revision += 1
        return item

    def add_file(self, project: Project, relative: str, *, pinned: bool = False) -> ContextItem:
        self._same_project(project)
        canonical = _path(project, relative)
        preview = preview_project_attachment(project, canonical)
        identity = f"file:{preview.path}"
        prior = self._items.get(identity)
        return self._store(
            ContextItem(identity, "file", preview.path, pinned or bool(prior and prior.pinned))
        )

    def add_snapshot(
        self,
        project: Project,
        relative: str,
        text: str,
        *,
        kind: Literal["selection", "heading"],
        pinned: bool = False,
    ) -> ContextItem:
        self._same_project(project)
        if kind not in ("selection", "heading"):
            raise ProjectError("Choose a selection or heading snapshot.")
        canonical = _path(project, relative)
        _bounded(text)
        source = StringContextSource(
            selection=text if kind == "selection" else "",
            current_section=text if kind == "heading" else "",
            file_name=canonical,
        )
        request = ContextRequest(
            ContextScope.SELECTION if kind == "selection" else ContextScope.CURRENT_SECTION,
            include_outline=False,
        )
        preview = ContextBuilder(source).build(request)
        clean = scrub(preview.text)
        return self._store(
            ContextItem(
                uuid4().hex,
                kind,
                canonical,
                pinned,
                clean,
                preview.redaction_triggered or clean != preview.text,
            )
        )

    def pin(self, identity: str, pinned: bool) -> None:
        item = self._items[identity]
        self._store(replace(item, pinned=pinned))

    def remove(self, identity: str) -> None:
        if identity in self._items:
            del self._items[identity]
            self._revision += 1

    def prepare(self, project: Project) -> PreparedProjectContext:
        self._same_project(project)
        revision = self._revision
        items = self.items
        blocks = []
        redacted = False
        for item in items:
            canonical = _path(project, item.path)
            if canonical != item.path:
                raise ProjectError("An attachment target changed; select it again.")
            if item.kind == "file":
                result = preview_project_attachment(project, canonical)
                if result.path != item.path:
                    raise ProjectError("An attachment target changed; select it again.")
                body = result.text
                redacted |= result.redacted
            else:
                body = item.snapshot
                redacted |= item.redacted
            blocks.append(f"Explicit context item: {item.label}\n{body}")
        if revision != self._revision:
            raise ProjectError("Context selections changed. Review before sending.")
        assembled = "\n\n".join(blocks)
        clean = scrub(assembled)
        if len(clean) > _MAX_CONTEXT_CHARS or len(clean.encode("utf-8")) > _MAX_CONTEXT_BYTES:
            raise ProjectError("The selected context is too large together; remove an item.")
        preview = ContextPreview(
            ContextScope.EXPLICIT_FILES,
            clean,
            f"{len(blocks)} selected context item(s)",
            "",
            len(clean.split()),
            estimate_tokens(clean),
            includes_full_document=any(item.kind == "file" for item in items),
            redaction_triggered=redacted or clean != assembled,
        )
        return PreparedProjectContext(
            project.key,
            revision,
            tuple(item.id for item in items),
            tuple(item.label for item in items),
            preview,
        )

    def is_current(self, project: Project, prepared: PreparedProjectContext) -> bool:
        return (
            prepared.project_key == self.project_key == project.key
            and prepared.revision == self._revision
            and prepared.item_ids == tuple(self._items)
        )

    def submitted(self, project: Project, prepared: PreparedProjectContext) -> bool:
        """Only after the host actually submitted the reviewed payload."""
        if not self.is_current(project, prepared):
            return False
        for item in tuple(self.items):
            if not item.pinned:
                self.remove(item.id)
        # A pinned-only send also consumes that exact preview. A fresh Send
        # must prepare and review the current contents, not reuse permission.
        self._revision += 1
        return True
