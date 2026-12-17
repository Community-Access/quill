"""Open the family agent on a single recording without forwarding a path or audio."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from typing import Any

from quill.core.transcription.reader_session import ReaderSession


def review_recording(host: Any, app: str, session: ReaderSession) -> None:
    from quill.core.transcription import recording_outline as outline

    spec = outline.task(app)
    if session.store:
        # A task window is keyed by agent id. A different episode must not
        # reactivate an older window with another transcript bound to it.
        identity = str(session.store.path) + session.store.source
        suffix = sha256(identity.encode()).hexdigest()[:16]
        spec = replace(spec, agent_id=f"{spec.agent_id}-{suffix}")
    host._open_app_task(
        spec,
        lambda ctx: outline.tools(app, session, ctx),
        instruction_help=outline.HELP,
        starter=outline.STARTER,
        context=lambda: f"The selected recording has {len(session.doc.turns)} turns.",
    )
