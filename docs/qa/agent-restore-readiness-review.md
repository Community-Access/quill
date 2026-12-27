# Review Restore Readiness

> **Development acceptance only.** Restore Readiness review is held from the supported
> QUILL/QUILL Lite release cut. The following scenarios are retained for
> engineering and future verification, not as instructions for an available
> stable feature. No provider calls or repository actions are implied.

This is a local, read-only Phase 7 readiness review, not Restore to Before Turn.
It is intentionally available only after an actual ordinary direct project
Send was bound to the exact first user record of its conversation turn. The
ordinary Plan First requirement must be known and false at that launch. The
oldest compatible host without that contract does not expose the review.

## What to verify

1. After a completed ordinary project turn in a settled task, choose a message
   from that turn in Answer List. Open the native Messages context menu and
   choose **Review Restore Readiness**. F1 on Messages describes the action.
2. The review checks an immutable conversation/evidence snapshot and the
   existing retained checkpoint files on a bounded background worker. Up to
   64 affected paths can be considered; oversized or uncertain evidence is
   refused. It does not send to an AI or create or modify checkpoints.
3. The existing read-only accessible message viewer describes the verified
   suffix and relative file candidates, or a reason verification was refused.
   There is only Close; no restore, apply, or execution action.
4. Start another turn, switch record/look/project/window, or enable Presenting
   while the scan is waiting. Stale results must not open a dialog, change
   focus, or announce sensitive information in the wrong context.
5. A changed file, missing checkpoint copy, command/vendor effect, held or
   incomplete turn, approved plan, accepted steer, Resume, Explain, or other
   ambiguous compound stage may not be treated as a verified restore.
6. The source project and conversation remain unchanged. A later genuine
   restore requires the durable conversation transaction and exclusive
   mutation lease; this review cannot supply either.

Native Windows menu, keyboard focus, screen-reader announcement and full
generated reference/inventory verification remain required on the integrated
branch. No provider, file restoration, or external action is part of this
review's tests.

The review also requires exact accepted transaction receipts for the live direct turn. Test an unrelated file created or deleted during the turn, a person's edit to the same file after the last accepted write, intervening human edits between accepted writes, and a failed or rejected change. Unknown or conflicting provenance never becomes a restore candidate, even if the checkpoint's final hash matches disk. A rejected read-only/no-change turn may still supply no-file readiness. No existing Undo behavior changes.
