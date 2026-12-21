"""A live-stream connection that is back on air gets its retry allowance back (#2720).

Fake sockets, fake encoders and fake owners only: nothing is spawned, nothing
connects and nothing is broadcast.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")  # the mixer's extra, imported by the connection module
from quill.platform.windows import live_stream_connection as lsc  # noqa: E402
from quill.platform.windows.live_stream_air import ACCEPTED_SECONDS  # noqa: E402


def _settings(**fields: object) -> SimpleNamespace:
    base = {"host": "radio.example", "secure": False, "kind": "shoutcast"}
    return SimpleNamespace(**{**base, **fields})


def _owner(popen) -> SimpleNamespace:
    return SimpleNamespace(
        ffmpeg="ffmpeg",
        _popen=popen,
        on_event=lambda *_a: None,
        copy_note=lambda sentence, _conn: sentence,
    )


def test_the_retry_allowance_starts_over_once_the_stream_is_on_air_again() -> None:
    connection = lsc.StreamConnection(
        _owner(lambda *_a, **_k: None),
        _settings(kind="icecast"),
        "secret",  # type: ignore[arg-type]
    )
    progress = SimpleNamespace(accepted_seconds=lambda counted_bytes: ACCEPTED_SECONDS + 5.0)
    connection._progress = progress  # type: ignore[assignment]
    connection.reconnects = 3
    connection._check_on_air(progress)  # type: ignore[arg-type]
    assert connection.on_air
    assert connection.reconnects == 0, "a show that dropped three times and recovered starts fresh"
