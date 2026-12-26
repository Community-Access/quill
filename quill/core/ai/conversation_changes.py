"""Project-review snapshots for conversation views, never the apply authority."""

from collections.abc import Sequence

from quill.core.ai.change_set import ChangeSet, FileChange
from quill.core.ai.conversation_model import Change, ConversationModel, RecordKind, RecordState
from quill.core.ai.diff_review import DiffHunk


def _snapshot(change: FileChange, approved: bool | None) -> Change:
    hunks = tuple(
        DiffHunk(
            index,
            "changed" if hunk.old and hunk.new else "added" if hunk.new else "removed",
            tuple(hunk.old),
            tuple(hunk.new),
            hunk.old_start,
        )
        for index, hunk in enumerate(change.hunks)
    )
    accepted = None if approved is None else approved and change.accepted_count > 0
    return Change(
        change.path,
        str(change.kind),
        hunks,
        accepted,
        tuple(bool(approved and hunk.accepted) for hunk in change.hunks)
        if approved is not None
        else (),
    )


def add_review(model: ConversationModel, changes: ChangeSet) -> tuple[str, ...]:
    ids: list[str] = []
    for change in changes.files:
        record = model.append(
            RecordKind.FILE_CHANGE,
            change.row_text(),
            state=RecordState.PENDING,
            change=_snapshot(change, None),
        )
        ids.append(record.id)
    return tuple(ids)


def settle_review(
    model: ConversationModel, changes: ChangeSet, record_ids: Sequence[str], *, approved: bool
) -> None:
    # The review dialog cannot add files; mismatch is safer as a declined
    # snapshot than applying the wrong review state to the wrong identity.
    if len(record_ids) != len(changes.files):
        for record_id in record_ids:
            model.resolve_request(record_id, accepted=False)
        return
    for record_id, change in zip(record_ids, changes.files, strict=True):
        before = model.change_for(record_id)
        if before is None or before.path != change.path:
            model.resolve_request(record_id, accepted=False)
            continue
        if model.record(record_id).state != RecordState.PENDING:
            continue  # Stop already withdrew every pending record.
        snapshot = _snapshot(change, approved)
        model.set_changes(record_id, snapshot)
        model.resolve_request(record_id, accepted=bool(snapshot.accepted))
