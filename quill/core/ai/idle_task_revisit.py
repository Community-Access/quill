"""Exact same-owner revisit of an existing idle task; no detach or worker launch."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from quill.core.ai.agent_host import AgentHost
from quill.core.ai.conversation_model import Change, ConversationModel, Session, Turn
from quill.core.ai.project import scrub

Revision = tuple[Session, tuple[Turn, ...], tuple[Change, ...]]


def _revision(model: ConversationModel) -> Revision:
    return model.session, model.turns, model.changes


@dataclass(frozen=True, slots=True)
class _Lease:
    model: ConversationModel
    available: Callable[[], bool]
    focus_existing: Callable[[], bool]
    view_revision: Callable[[], object]
    identity: object = field(default_factory=object)


@dataclass(frozen=True, slots=True)
class IdleTaskChoice:
    """The exact source/target leases and revisions the owner offered."""

    label: str
    source: str
    target: str
    source_identity: object = field(repr=False)
    target_identity: object = field(repr=False)
    source_revision: Revision = field(repr=False)
    target_revision: Revision = field(repr=False)
    source_view: object = field(repr=False)
    target_view: object = field(repr=False)


class IdleTaskRevisit:
    """One native owner, using its real AgentHost registration and idle state.

    All calls occur on the owner thread through the actual app. This keeps
    only the live registered view lease, never a duplicate task/session store.
    """

    def __init__(self, host: AgentHost) -> None:
        self._host = host
        self._views: dict[str, _Lease] = {}

    def register(
        self,
        model: ConversationModel,
        *,
        available: Callable[[], bool],
        focus_existing: Callable[[], bool],
        view_revision: Callable[[], object] = lambda: None,
    ) -> None:
        key = model.session.id
        if key in self._views or not self._host.can_revisit_idle(key, model):
            raise ValueError("Only an idle task registered by this owner can retain a native view.")
        self._views[key] = _Lease(model, available, focus_existing, view_revision)

    def release(self, session_id: str) -> None:
        self._views.pop(session_id, None)

    def clear(self) -> None:
        self._views.clear()

    def _idle(self, key: str, lease: _Lease | None) -> bool:
        if lease is None:
            return False
        try:
            return self._host.can_revisit_idle(key, lease.model) and lease.available()
        except (KeyError, RuntimeError, ValueError):
            return False

    def choices(self, source: ConversationModel) -> tuple[IdleTaskChoice, ...]:
        key = source.session.id
        own = self._views.get(key)
        if own is None or own.model is not source or not self._idle(key, own):
            return ()
        result: list[IdleTaskChoice] = []
        before = _revision(source)
        for target, lease in self._views.items():
            if target == key or not self._idle(target, lease):
                continue
            session = lease.model.session
            label = scrub(
                " | ".join(
                    part
                    for part in (
                        session.title or "Untitled task",
                        session.folder_or_document,
                        session.engine,
                    )
                    if part
                )
            )
            result.append(
                IdleTaskChoice(
                    f"{len(result) + 1}. {label}",
                    key,
                    target,
                    own.identity,
                    lease.identity,
                    before,
                    _revision(lease.model),
                    own.view_revision(),
                    lease.view_revision(),
                )
            )
        return tuple(result)

    def revisit(
        self, source: ConversationModel, choice: IdleTaskChoice, *, owner_confirmed: bool
    ) -> bool:
        """A real existing idle view only; no hidden window or implicit focus."""
        if not owner_confirmed or source.session.id != choice.source:
            return False
        own = self._views.get(choice.source)
        target = self._views.get(choice.target)
        if (
            own is None
            or target is None
            or own.model is not source
            or own.identity is not choice.source_identity
            or target.identity is not choice.target_identity
            or own is target
            or _revision(own.model) != choice.source_revision
            or _revision(target.model) != choice.target_revision
            or own.view_revision() != choice.source_view
            or target.view_revision() != choice.target_view
            or not self._idle(choice.source, own)
            or not self._idle(choice.target, target)
        ):
            return False
        return target.focus_existing()
