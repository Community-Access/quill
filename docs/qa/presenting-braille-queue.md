# Owner presentation transition: pending braille queue

The shared Full announcement service now subscribes its actual
CoalescingBrailleWriter to both entry and exit of its own presentation epoch.
An entry or exit drops the pending text, clears sticky ownership, invalidates
old callbacks and requests their timer Stop. Generation-bound callbacks cannot
flush or rearm a replacement queue even if an old native timer event still runs.
The actual native owner frame destruction closes the writer and unsubscribes it.
Ordinary unprotected bursts and sticky errors remain unchanged.

Tests use the real AnnouncementService, Presenting policy and actual braille
sink installation with a deterministic synthetic timer/transport. Exercise
entry, exit, late callback after rearm, owner close and an immediate write
reentering the transition. This protects only not-yet-delivered app queue
content. It cannot recall text already handed to a display or acknowledge
physical reader/hardware drain.

QUILL Lite's ScreenReaderVoice owns a distinct coalescer; the explicit
invalidate_braille_queue method is an available future owner transaction hook.
The app does not yet invoke it as a global Presenting transition, so do not
claim automatic Lite parity or enable a global toggle. The physical screen
reader queue, hidden reader/legacy surfaces and owner-wide transaction remain
outstanding.
