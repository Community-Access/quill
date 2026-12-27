# Presenting: owner-scoped announcement and task notice guard

Presenting remains unavailable as a general user-facing setting. These
changes protect two real output routes only, when their exact owner already
supplies an explicit protection context. They do not create a global switch.

* The announcement service applies its existing projection before fanout to
  speech, braille, visual status, sound, history, echo, transcript and
  notification sinks. A reentrant owner protection change during a delivery
  invalidates its earlier payload before every subsequent sink and after
  capability checks. Routine announcements stop; essential problem reporting
  keeps a generic sentence, respecting the requested channels. No original
  payload is replayed, cached dedupe stamp recorded, or raw exception exposed
  on the stale path.
* An AI task's actual originating window, owner and host govern task notices.
  While protected, a completed routine turn does not record or show a notice,
  and waiting/stopped tasks retain an opt-in generic notice without the task
  name or a sound cue. An older toast for the same owner/task closes on the
  next protected notice request. A delayed click opens only the exact current
  toast while its scope permits it. Notice activation is held while protected.
  No other owner's ordinary notification is suppressed.
* Held task updates use a generic sentence on protected capture or return,
  including when the return callback was scheduled in protected mode.

These are not a guarantee that the screen reader or a braille device has
purged already-delivered text. Sink methods may hand data to asynchronous
backend queues, and a toast already displayed cannot be retroactively hidden
from someone who has seen it. Owner-wide entry must clear or hide all earlier
echo/history/notification/status/native reader caches, invalidate pending
speech, braille, voice readback, file and clipboard commands, and close any
raw previews and approval dialogs before exposing the setting. A synchronous
owner reentrancy check does not authorize arbitrary concurrent thread changes.
There is no hardware acknowledgement of queue removal. Existing durable
records are not retroactively rewritten.

Focused regressions use the real services with fake sinks and notification
transports, temporary notification records, same-owner/cross-owner probes,
and explicit protection transition callbacks. Native Windows screen-reader
and physical braille checks, asynchronous backend queue and old-cache audit,
and activation transaction verification remain required before enabling
Presenting.
