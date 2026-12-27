# Native agent voice output and explicit Presenting boundaries

This is an additional fail-closed output boundary, not the complete
Presenting owner transaction. Global Presenting activation remains disabled.

The existing native voice binding retains a lease on its exact owner
announcement service, settings and window. That service's actual presentation
epoch invalidates the lease on both entry and exit. An installed protected
window or owner policy also invalidates it. A stale binding stops the current
local readback and finite voice loop; it does not submit recognized text,
resume capture, apply settings, or replay old speech. Starting another
continuous conversation on the invalidated binding is also refused; reopen
a fresh unprotected window. Subsequent native reply,
narrator and ordinary fallback routes do not deliver raw text through that
binding. A generic notice is emitted once through the same current owner
announcement service, never sent to a different/stale owner. An explicitly
protected window without a native binding suppresses the raw fallback.

The actual local readback path rechecks the lease after voice resolution,
before starting a controller, after start and before fallback/completion.
A transition inside a start can require stopping that exact controller again,
because its worker may have appeared after the first Stop. A late completion
does not rearm listening. Hosted reply delivery also skips its raw on-reply
callback when protection is already known. Ordinary unprotected fresh
bindings keep their existing local voice preference and fallback behavior.

Automated coverage uses a real AnnouncementService, real Presenting policy,
real native delivery adapters and AgentLocalReadback, with synthetic
controller/catalog and no actual microphone or provider. It does not prove
hardware playback is already drained when Stop is requested. A future
complete owner transaction must wait for all real local controller/worker
drains, handle stop failures, advance each actual owner-scoped service
(in Lite the current local voice binding constructs its own braille service),
verify every raw/queued speech path, old hidden reader/cache, capture and
review surface, and only then enable a global toggle. Never infer readiness
solely from this lease or from future delivery protection.
