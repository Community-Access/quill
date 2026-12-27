# Presenting: companion status and read-only conversation snapshots

The general Presenting switch remains unavailable. These guards apply only
when the actual originating owner or already installed announcement service
has explicit protection.

Companion AppShell now projects a new announcement and direct status string
before keeping a status cache or speaking it. An actual service transition
clears that same shell's old status message and native status line, and the
real VisualSink forgets its old transient message slot. There is no claim
that a screen reader has forgotten what it has already announced.

Lite's document and empty-window speech routes, direct action feedback, and
Message cell use an explicit window's existing protection. Protected action
cues are suppressed; new protected status messages are projected and old
unprotected Message-cell text is replaced with a generic sentence on read.
The settings failure remains available as before. Other ordinary windows
and their normal feedback are unchanged. Lite's shared voice, old native
status controls and pending braille/voice queues have no actual owner-bound
entry setter or verified synchronous redraw here, so this does not claim
their invalidation. A complete entry transaction must supply that link.

The shared Messages and Read as Text routes reject unverified message
snapshots when the actual parent/model or ancestor's service is protected.
A newly protected formatted preview is held in safe plain text, not rendered
from its original HTML. A read-only list/text opening in a registered Full or Lite agent uses its
actual binding, model, owner/settings and announcement epoch. Legacy Ask
explicitly associates its controller and actual Full service; its read-only
Answer List review retires all native child looks and raw subscriptions on
invalidation. Entry/exit, owner destruction or replacement, and a different
model retire the old opening, clear native controls and names, and prevent
selection/focus replay. Ordinary same-model appends preserve reading position.
Standalone and other ordinary windows retain their existing review behavior;
Lite's future global transaction must advance its actual per-binding services.
An external Markdown AccessibleHtmlDialog
also has no verified invalidation/clear contract here, so an already-open
formatted preview and all other native caches must be closed by the future
owner entry transaction.

Tests exercise the actual AppShell, Lite document/status, shared list/text
and announcement service methods with synthetic controls and fake transports,
same-owner and foreign-owner scopes, stale entry/exit, owner/model replacement,
nested native text scopes and ordinary append paths. Native destruction and
modal-control regressions also require hosted Windows confirmation.
Native Windows layout, real screen reader/braille, nested modal closure and
all backend queue invalidation remain required before enabling Presenting.
