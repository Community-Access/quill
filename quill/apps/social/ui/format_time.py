"""Social format time."""

from __future__ import annotations

from datetime import UTC


def _fmt_ms(ms: int | None) -> str:
    if not ms:
        return "unknown"
    from datetime import datetime

    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%d %H:%M UTC")
