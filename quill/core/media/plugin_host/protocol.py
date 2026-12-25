"""The helper's wire format: one JSON object per line, over its stdin/stdout.

Pipes, not a socket: nothing listens, so the listening-sockets gate has no row
to add, and the pipe breaking is itself the crash signal (the session sees EOF
the moment the helper dies, however it died).

Player -> helper lines carry ``cmd`` and an integer ``id``; helper -> Player
lines carry ``ev``. An ``ack`` names the ``id`` it answers.
"""

from __future__ import annotations

import json
from typing import Final

from quill.core.media.plugin_host.errors import ProtocolError

#: Commands the helper accepts.
COMMANDS: Final = frozenset({
    "open",  # path, start (seconds), paused (bool)
    "play",
    "pause",
    "seek",  # pos (seconds), track (the open or cue id of the file it is for)
    "cue",  # path ("" = none), start, fade (seconds): the file that follows, opened ahead
    "speed",  # rate: time stretched, pitch kept, from the place being heard
    "chain",  # plugins: [{path, sha256, bypass, state (base64), params: {name: normalized}}]
    "filters",  # filters: [ffmpeg filter, ...] -- Player's own effects, less the limiter
    "device",  # name: the sound card to reopen on ("" = Windows' default), plugins kept
    "param",  # slot, name, value (normalized 0..1) or text
    "bypass",  # slot, on
    "describe",  # slot -> "params" event
    "state",  # slot -> "state" event (base64 plugin state)
    "restore",  # slot, state (base64) -> "params" event
    "volume",  # gain (linear)
    "stats",  # -> "stats" event
    "quit",
    # Only with QUILL_PLUGIN_HOST_DEBUG=1 (the tests): a plugin that hangs, or crashes.
    "debug_stall",
    "debug_crash",
})

#: Events the helper sends.
EVENTS: Final = frozenset({
    "ready",
    "opened",
    "ack",
    "pos",
    "eof",
    "track",  # the cued file's first block is being heard (id = the cue's, path, duration)
    "params",
    "state",
    "stats",
    "error",
    "switching",  # reopening the sound card (reason); the watchdog waits
    "device",  # now on this card (device, rate, reason)
})

Message = dict[str, object]


def encode(message: Message) -> bytes:
    """*message* as one UTF-8 line (no embedded newlines; JSON escapes them)."""
    return (json.dumps(message, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def decode(line: bytes | str) -> Message:
    """One line back into a message, or :class:`ProtocolError` if it is not one."""
    text = line.decode("utf-8", "replace") if isinstance(line, bytes) else line
    try:
        value = json.loads(text)
    except ValueError as error:
        raise ProtocolError(f"Not a helper message: {text[:80]!r}") from error
    if not isinstance(value, dict):
        raise ProtocolError("A helper message must be a JSON object.")
    kind = value.get("cmd", value.get("ev"))
    if kind not in COMMANDS and kind not in EVENTS:
        raise ProtocolError(f"Unknown helper message {kind!r}.")
    return {str(k): v for k, v in value.items()}


__all__ = ["COMMANDS", "EVENTS", "Message", "decode", "encode"]
