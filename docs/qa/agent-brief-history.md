# Brief Me: settled-task history boundary (#5205, Phase 5)

## Current supported scope

Brief Me is local, explicitly requested, incremental, and limited to the
current application's live agent conversations. It includes a finished task
while its actual same-owner model is still registered. The owner-scoped
cursor uses stable live model/session and record identities; it acknowledges
only a delivered summary, not omitted rows, and excludes protected
Presenting, foreign, deleted, and closed views. The local narrator remains
optional; normal screen-reader delivery is the fallback.

It does not read closed or archived task history. This limitation is stated
in the actual Brief Me output. An apparently finished saved conversation is
not proof of a finished agent task, and an old project transcript is not a
live task. Existing explicit Saved Conversations and Task History commands
remain separate, unchanged review paths.

## Why the current persisted stores cannot provide a safe extension

- **Saved writing conversations:** `quill/core/ai/sessions.py` stores
  `WritingSession` with session and branch-turn IDs, title derived from the
  first user message, timestamps, roles and full raw message text.
  `SessionSummary` has only title, time, turn and branch counts; it has no
  exact durable owner/profile, settled-agent-task state, or Presenting
  classification. `list_sessions` scans every JSON file and deserializes
  complete messages to build that index. It is not a bounded metadata API.
  `quill/core/ai/agent_saved_session_index.py` explicitly excludes task
  history Markdown and projects saved chats as IDLE. The native session
  chooser's data-directory path and open saved-chat identity support a
  deliberate review/reopen of these chats, not a durable owner identity.
  Reopening creates new live conversation model record identities; the
  current live cursor cannot equate those with finished archived task IDs.
- **Project task transcripts:** `ProjectTaskRunner._save_history` writes
  a per-project `task-history.md` in app data via
  `quill/core/ai/project_transcript.py`. `TurnLog.number` is a task-local
  sequence and a new task can reuse it and the same filename. The document
  contains human-readable instructions, plans, questions, changes, commands,
  results and answers, not an immutable task/session/record index, exact
  owner or protected-state metadata. Checkpoint files capture restore
  evidence, not settled conversation summaries.
- **Document/app task outcomes and activity:** the actual model and
  retained AgentHost task registry are in-process; release drops the model.
  The bounded ActivityLog has agent ID, harness, timestamps, category,
  action and redacted summary, but no stable exact owner/session/task
  settlement boundary or record identity. The diagnostic failure record
  only retains some failures/declines/paused outcomes for support, not
  completed work or an owner-scoped task index.

Do not reconstruct a finished-task count or replay from those stores, group
old activity by time, infer identity from title or directory, or scan raw
private history to approximate a brief.

## Requirements for a future durable finished-task brief

Before extending the scope, establish an actual canonical owner-authorized
retention contract for **metadata only**:

1. Exact durable local owner/profile identity and stable non-reused
   task/session/record revision IDs, with a verified mapping to the running
   task and reopened view. A settings path or model/provider name is not an
   owner credential.
2. Actual settled state and bounded metadata generated at the trusted
   completion boundary, not inferred from chat content or a filename. Distinguish
   completed, stopped, failed and paused; never claim unverified actions.
3. Explicit user choice for retaining and requesting a redacted summary;
   a defined retention/deletion and Presenting policy, with protected and
   foreign entries refused. Do not copy raw prompts, attachments, answers,
   approvals or credentials into a metadata cache.
4. A bounded, read-only metadata API and validated ownership, able to select
   without deserializing unrelated raw text. Deduplicate by exact durable
   identity against current live views and keep a per-owner review cursor
   which does not acknowledge omitted or undelivered items.
5. Retain user-visible scope limits and normal screen-reader fallback; no
   provider query, automatic audio, new permission or remote sync.

Verify those with actual same-owner and foreign profiles, closed/reopened
task identities, Presenting, missing/malformed metadata, stopped/failed
outcomes, and bounded unread selection across repeated Brief requests.
Until the canonical contract is present, keep the existing live-only
implementation. No new history store or migration is introduced here.
