# Restore to Before Turn: verified readiness and the remaining transaction

> **Development acceptance only.** Restore Readiness and atomic restore exploration is held from the supported
> QUILL/QUILL Lite release cut. The following scenarios are retained for
> engineering and future verification, not as instructions for an available
> stable feature. No provider calls or repository actions are implied.

This is the read-only preparation for issue #2614, not an available Restore command.

## Verified foundations

The project runner can bind a new actual conversation turn to the existing checkpoint store using the model session ID and the first user-instruction record ID. Bound checkpoints carry a fresh UUID as well as the existing display number. The display number alone is never evidence: legacy Undo may reuse it. Bound capture reads exact bounded regular-file descriptors and verifies identity before reading; it does not trust the previous size/mtime cache. Older checkpoint records remain available to the existing Undo path but are not eligible for the new Restore readiness review.

Readiness verifies the exact closed suffix of the conversation, all matching retained bound checkpoints, their project frontier, complete before and after images, and the current affected paths through the file-only preflight. It refuses pending or running turns, incomplete or opaque snapshots, unrelated or expired checkpoint identities, accepted changes without a checkpoint, and a turn with command or vendor-tool effects. No preview changes a project file, the checkpoint index, or the conversation. Revalidation of a read-only preview does not authorize execution.

An unchanged bound turn can be a model-only readiness candidate only when the evidence proves no file changes and the checkpoint frontier has not moved. Editor Undo does not currently provide a durable model/session-to-checkpoint identity. No document Restore is offered.

## Required durable transaction before enabling Restore

The current conversation model is in memory and the project history is a Markdown record, not a durable, reconstructible model generation. It also cannot rehydrate a provider's private context or restore a previously granted permission. A durable session snapshot, independently preserved monotonic record/turn IDs and a model-reset observer contract are prerequisites. There must be a single explicit owner of the project and session mutation lease; all cooperating writer paths must participate. Arbitrary outside editors are not covered by a process-local lock.

Use the existing project checkpoint store, not a second copy of user data:

1. Prepare a versioned pending transaction journal with a fresh transaction UUID, stable session and instruction IDs, exact retained checkpoint UUIDs, complete candidate paths, expected/desired hashes, before and after checkpoint-index digests, and the old/new durable conversation generation identities. Revalidate the project root, path safety, complete blobs and model revision under the mutation lease. Pin referenced existing objects for the lifetime of the journal so retention cannot sweep them.
2. Prepare all desired replacements in temporary files on the target volume. Verify the staged bytes, record absent paths, and flush both staged contents and journal before changing any path. A stored before-copy must match its digest; a concurrent external edit or inability to acquire a needed lease stops preparation. This is not a promise of directory-wide atomic replacement.
3. Apply reviewed paths one at a time with atomic replacements or reversible tombstone renames, revalidating the expected current hash and identity just before each path operation. Record durable intent and completion entries. If a sharing violation or subsequent failure occurs, recover the exact known old images rather than guessing. On interruption, classify each path as known-old, known-new, or different; a different externally edited path is a reported recovery conflict, never overwritten.
4. Commit the checkpoint index and new durable conversation snapshot together through the transaction's explicit recovery protocol; publish its commit marker only after the states are durable. Before that marker, recovery rolls back known changes and aborts the prepared conversation state; after it, recovery rolls forward only verified known states. A model reset is published to every capable live view only after durable commit. A failed observer is explicitly detached/reconciled rather than losing the event silently.
5. Verify the recovered or committed index, project bytes and durable conversation generation before clearing the journal, tombstones and retention pins. On application startup, detect and resolve pending journals before allowing new project writes or cleanup. Preserve user changes on every ambiguous conflict. Restore never resurrects prior approvals, task grants, an external provider session, network operations, subprocesses or other outside effects.

Before activation, synthetic fault injection must cover every journal/write/commit boundary and process termination; sharing violations, stale paths and metadata, symlinks, missing objects, corrupted index, model-commit failure, retention pinning and outside edits must all fail closed. The actual native model-reset and both editor entry points require Windows verification. Until those prerequisites are implemented and proven, `RestoreReadiness.can_execute` remains false, and the original Undo operation remains separately available.

## Accepted transaction provenance

A whole-project checkpoint difference is not proof that the agent authored it. In an ordinary bound direct turn, the existing accepted ChangeSet records optional SHA-256 receipts from the exact pre-write backup bytes and staged UTF-8 bytes only after the complete transaction succeeds. The live turn binds each successful receipt set to a one-use ticket and checks continuity between consecutive accepted transactions. At close, the complete changed-path set and every relevant before/after digest must agree with that chain. An unrelated human-created or deleted file, a later human edit to a touched file, interference between accepted writes, a missing or failed receipt, or a rename whose exact provenance is not yet captured refuses readiness. Old checkpoint-only evidence cannot establish authorship. The original Undo operation and accepted-change writing behavior are unchanged.

Receipts are live in-memory evidence, not a durable journal, an exclusive editor/file mutation lease or execution authority. Even positive readiness still cannot execute; the durable transaction and native model reset listed above remain required.
