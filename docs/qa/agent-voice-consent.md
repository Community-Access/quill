# Agent voice consent and role verification (#5205, Q16; Phase 4)

Voice approval remains deliberately unavailable on the native task path.
The explicit local command grammar recognizes waiting-request review, but
never submits a spoken approval, generic yes, send, steer, undo, or grant.
The person can read the exact pending request, use Answer Waiting Request
(or Answer Question in the task window), and select Allow Once or Don't
Allow in the existing native approval dialog. Speech never settles that dialog. This is not an implementation of Q16's conditional
low-risk approval capability.

## Why the current broker cannot safely enable it

- `FamilyToolRegistry._resolve` in `quill/core/ai/family_tools.py`
  calculates an effective `PermissionResult` from the current agent risk,
  permission category, and command ID where applicable. The following
  `ApprovalGate._ask` / `Approver.ask` boundary in
  `quill/core/ai/approvals.py` now preserves the existing frozen effective
  verdict for actual non-gateway registry calls on the native bridge. It does
  not attach raw arguments or external engine call IDs. Gateway, direct and
  vendor questions lack this verdict at the same boundary and stay unknown.
  Static `FamilyTool.risk` has a LOW default; neither it nor the broker
  category certifies local/no-outward effects.
- A native `ApprovalRequest` holds the tool, summary and one-shot Future with
  a frozen process-local evidence snapshot and unique opaque identity.
  `AgentWindowActivityMixin._pending_requests` retains the display
  `PendingItem` by request identity. The pending queue and
  `ConversationModel.open_request` store the sentence and stable display
  record identity, not the trusted broker snapshot. Project requests
  may instead be command, file-review or question callbacks.
- `VoiceCapture` binds the capture to the current composer and pending
  model record. Although the actual native approval Future now has a unique
  opaque evidence identity, voice still has no trusted binding to it, a
  per-call local/no-outward classification, or the one-shot engine pass. A read-only
  record label or recognized utterance cannot supply that missing evidence.
- The pure `PendingVoiceApproval` helper is not wired to actual requests and
  cannot produce an Allow Once candidate from display identity, risk/category
  flags, or a claimed readback. Evidence boundary values distinguish unknown
  from manual review only; no broker-minted local/no-outward capability exists.
  A read-category tool can send its result to a provider; a rule's Ask remains
  a real question. Inferring "low risk" from display text, static defaults,
  tool names, or an agent/provider assertion would bypass the permission boundary.

Before any voice approval is activated, the existing broker must explicitly
bind the effective local/no-outward/no-destructive decision, exact request
identity and call, owner and turn, current pending Future, reviewed
confirmation and one-shot response. Missing or stale evidence must refuse.
Deny, preview-required and outward or destructive requests must remain
outside a low-risk voice approval route. Verify cancellation, replacement,
duplicate and stale captures without a live provider, microphone or user
action.

## Local narrator and reviewed insertion

The agent answer and the local Brief Me/recap narrator are distinct output
routes, not invented permission or provider roles. The native voice
preference scope may independently choose an installed local narrator
voice. If not set or unavailable, the existing connection/default/installed
ladder applies. This does not enable speech, start listening, or download a
model. Ordinary screen-reader delivery remains the fallback. Brief Me uses
only the current owner-scoped live model registry and does not claim closed
or archived history. Explicit local WAV recap export uses this narrator
choice and retains its existing destination/review safeguards.

The reviewed voice panel offers both Append reviewed text to draft and
Insert reviewed text at original selection. The latter inserts or replaces
the original native control range only when the captured composer, draft,
selection, and pending request still match; nothing is sent. A stale review
remains available for copy.
