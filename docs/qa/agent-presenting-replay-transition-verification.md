# Presenting: invalidate previous replay views

Presenting is still unavailable as a general setting. The existing
owner-owned AnnouncementService and AnnouncementHistory now expose local
transition generations and synchronous invalidation callbacks. Setting a new
protection policy or changing history protection invalidates an earlier review
permanently. It is not a task, permission or provider token. Different owners
have different generations; a change in one does not cancel another owner's
ordinary review.

The actual Announcement History dialog clears its old snapshot, filtered list,
search text, and explanation control before closing on either transition.
Replay, Copy, Explain, and Clear History require the original live review;
a stale Clear History confirmation cannot delete history. Newly recorded
protected entries keep only generic projected text, including explanation and
token values; an explicitly opened fresh ordinary history after exit can still
show entries recorded before protection, as before.

The actual Full QUILL Spoken Echo clears the old review control, closes its
dialog and rejects the previously queued focus callback on transitions or
normal close. Repeat Last Announcement refuses cached text captured across an
owner transition, even when protection is disabled again before delivery.
Full QUILL's ordinary announcement path projects fresh text before writing
status, Echo and unsaid-annotation logs when its existing service is protected.
A projection failure yields a generic safe sentence.

Regression tests use the real service, history, MainFrame dispatch and review
methods, with fake controls/transport and independent owners. They prove
entry/exit invalidation, stale replay/copy/explain/clear, prior raw control
clear, delayed focus refusal, initial protected cache writes and intentional
ordinary post-exit history access. Native wx/modal, Windows screen-reader
and hardware braille verification are still necessary. This is not a general
owner entry transaction: other native Accessible View dialogs, companion app
status routes, direct status-bar paths, older visual or notification history,
voice readback and asynchronous backend queues remain to be audited before
a user-facing Presenting switch. No general cache or hardware purge is claimed.
