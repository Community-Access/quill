"""A second launch says so when the running QUILL does not take its hand-off.

A second launch queues its request (a file to open, or just "come to the
front") for the running QUILL and exits. When that QUILL is hung, minimised
to the tray with its poll stopped, or still starting, nothing happened and
nothing was said, which looks exactly like a launch that did not work
(review #2436). The running QUILL takes the queue within about a second; when
it has not within :data:`HANDOFF_WAIT_SECONDS`, the user is told the truth:
QUILL is open but has not answered, and the request is still queued, so it
opens when QUILL does answer. When it is taken, nothing is said: the window
coming forward (or the file opening) is the answer, and the screen reader
already says that.
"""

from __future__ import annotations

from quill.core import ipc

#: How long a second launch waits for the running QUILL to take its request.
#: The running QUILL polls every 0.8 s, so this is several polls.
HANDOFF_WAIT_SECONDS = 4.0

NOT_ANSWERING_FILES = (
    "QUILL is already open but has not answered yet. Your file is queued and "
    "will open as soon as QUILL responds. If QUILL stays unresponsive, close it "
    "and open the file again."
)
NOT_ANSWERING = (
    "QUILL is already open but has not answered yet. It will come to the front "
    "as soon as it responds. If it stays unresponsive, close it and start QUILL again."
)


def confirm_handoff(*, has_files: bool, slot: str = "") -> bool:
    """Wait for the running instance to take the queued request; say so if it does not.

    Returns True when the request was taken.
    """
    if ipc.wait_until_requests_taken(HANDOFF_WAIT_SECONDS, slot):
        return True
    from quill.core.native_notice import tell_user

    tell_user(NOT_ANSWERING_FILES if has_files else NOT_ANSWERING)
    return False
