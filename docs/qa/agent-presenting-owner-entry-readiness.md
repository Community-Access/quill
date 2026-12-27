# Presenting owner-entry readiness (Phase 7, Q21)

The approved requirement is one announced switch that masks secrets from
screen, speech and braille throughout the QUILL family. The source has useful
protected output boundaries, but there is **no user-facing entry transaction
yet**. Do not enable a setting or call a protected projection an activation.

## Verified model boundary

A protected Record now derives its summary, speech, compact braille and
Classic display from the actual scrubbed full canonical text on every read,
even when the full text is unchanged by redaction. A missing canonical
sentence with existing alternate fragments becomes a generic protected
status instead of copying the alternate. Stable record identity, turn, kind,
state, timestamp, and intentional absence of Classic output are retained.
An ordinary authoritative model and other ordinary readers are never changed.
Regression tests include unchanged non-sensitive full text with forged opaque
alternate fragments, real ordinary Classic text, bounded summaries and
braille, missing full text and exact pending/declined approval state.

## Actual unresolved owner transaction

1. **Identity and lifetime.** AgentRuntimeOwner registers prepared document
   and project workers through AgentHost and retains the exact task's parked
   requests; its native window still controls Close and Stop. Ordinary hosted
   conversations are separately constructed by build_hosted_chat_views and
   have no equivalent scoped registration for a Presenting transaction.
   Provide an owner-bound explicit entry/exit request, exact session/model
   and native lease, and invalidate when an owner closes or replaces its
   conversation. Do not infer authority from the most recent window.

2. **One read boundary, not a second task.** AgentViewsHost._classic_event
   currently subscribes directly to the raw ConversationModel; the native
   host's active panels and global _LIVE session/saved-source registry also
   refer to raw models and caches. rebuild_readers can reset the registered
   controls with a PresentedConversation but does not detach all raw Classic,
   panel and registry callbacks. Before making a window visible, freeze all
   existing reader callbacks, close old raw review panels, reset visible and
   hidden controls to the projected model, replace each raw callback with a
   safe read projection, clear previous caret/selection and session-label
   caches, then allow new owner events. On exit invalidate the old protected
   review, and deliberately rebind the ordinary authorized read interface.
   Keep broker, approval, runner and conversation persistence on the sole
   original model; a projected state never authorizes editing or running.

3. **Output registrations.** The actual announcement service and
   announcement history have explicit local generations and synchronous
   invalidation APIs. Full voice hooks share an app-level service across
   individual tasks, while Lite voice hooks supply a service that only
   mirrors braille; Lite document speech and status also use the actual app
   voice directly. Do not flip an app-level shared service from one local
   task window and accidentally suppress or expose a foreign owner. Define
   a real family/app scope and register each actual task, status, native
   speech, braille, error, history, Echo, notification and delayed callback
   to that scope with owner identity. The existing direct Lite guard does
   not establish native redraw or invalidate a prior device queue.

4. **Open dialogs and authority.** Shared text/list and Echo/history views
   can invalidate real owner-bound epoch snapshots, but the native agent
   views currently lack a universal transition source from their private
   Presenting policy. The external Markdown AccessibleHtmlDialog has no
   verified native clear/close transition acknowledgement. Identify and
   close the actual modal/copy/export/raw command-output/read-back/Aside
   and review controls before exposing the new protected state. Park
   executable approvals and document/project reviews with their exact
   original request identity; never answer or reissue them automatically.

5. **Voice and queuing.** AgentVoiceBinding currently has a close method
   for owner teardown (including continuous voice stop and panel close);
   it is not an activation/exit lease and does not establish a hardware
   acknowledgement that raw speech or braille already submitted to backend
   queues is irretrievably gone. Direct reply delivery can route into the
   continuous controller or voice panel before an announcement service
   projection. An actual scoped transition must suspend capture/voice
   callbacks, stop relevant readback, invalidate all stale deferred work,
   and prove native backend behavior. Do not claim hardware queue purge
   from a synchronous local generation.

6. **Fail closed.** Collect the actual required output/reader/broker/voice
   registrations of the selected scope; if any are missing or stale,
   refuse activation. Quiesce and invalidate all of them in the owner lane;
   if any invalidation fails, keep the protected surface hidden/held
   without claiming successful entry. Do not replace privacy detection
   with a list of hypothetical signed-up sinks. Only after real complete
   activation announce the switch using non-sensitive wording. Owner
   exit likewise cannot replay stale protected or pre-entry queued output.

7. **Acceptance.** Prove same-owner vs foreign-owner isolation, raw Classic
   append during entry/exit, hidden-panel cache and saved title removal,
   already-open text/HTML/nested modal closure, exactly one pending request
   remaining parked, stale clipboard/export/notification activation,
   concurrent reply and voice stop, error usefulness, old history and
   transient status invalidation. Run actual native Windows screen-reader
   and braille checks across every app before exposing the general switch.
   Existing offline model/sink/reader tests are partial evidence, not this
   acceptance.

No new global setter, background execution, provider call or owner policy
change was introduced by this model-only increment.
