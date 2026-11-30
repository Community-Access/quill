"""The shared rule for clipboard privacy markers (#2647, #2426)."""

from __future__ import annotations

from quill.core.private_clipboard import (
    CAN_INCLUDE_IN_HISTORY,
    CAN_UPLOAD_TO_CLOUD,
    EXCLUDE_FROM_MONITOR,
    PRIVATE_MARKER_PAYLOADS,
    VIEWER_IGNORE,
    is_private_clipboard,
)


def _probe(formats: dict[str, int | None]):
    return (lambda name: name in formats), (lambda name: formats.get(name))


def test_a_plain_copy_is_not_private() -> None:
    has, read = _probe({})
    assert not is_private_clipboard(has, read)


def test_exclude_from_monitor_alone_is_private() -> None:
    has, read = _probe({EXCLUDE_FROM_MONITOR: None})
    assert is_private_clipboard(has, read)


def test_viewer_ignore_alone_is_private() -> None:
    has, read = _probe({VIEWER_IGNORE: None})
    assert is_private_clipboard(has, read)


def test_history_and_cloud_markers_refuse_only_at_zero() -> None:
    for name in (CAN_INCLUDE_IN_HISTORY, CAN_UPLOAD_TO_CLOUD):
        assert is_private_clipboard(*_probe({name: 0}))
        assert not is_private_clipboard(*_probe({name: 1}))
        assert not is_private_clipboard(*_probe({name: None}))  # unreadable is not a refusal


def test_what_we_write_is_what_we_refuse_to_read() -> None:
    written = {name: int.from_bytes(payload, "little") for name, payload in PRIVATE_MARKER_PAYLOADS}
    assert is_private_clipboard(*_probe(written))
    assert set(written) == {
        EXCLUDE_FROM_MONITOR,
        CAN_INCLUDE_IN_HISTORY,
        CAN_UPLOAD_TO_CLOUD,
        VIEWER_IGNORE,
    }
