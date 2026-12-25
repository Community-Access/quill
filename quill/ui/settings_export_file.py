"""Write an exported settings file, and say so only when it was written.

Export Settings wrote straight into the chosen file and then reported
"Exported N settings" whatever happened (#4691 row 25, file branch): a full
disk, a read-only folder or a locked file raised out of the button handler,
and a write that failed half way left the previous export truncated. The write
is atomic now (a temporary file, then a rename), so the file that was there is
either replaced whole or left exactly as it was, and a failure is one sentence.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.storage import write_text_atomic

__all__ = ["write_settings_export"]


def write_settings_export(target: Path, payload: Any, say: Callable[[str], None]) -> bool:
    """Write *payload* to *target* as JSON. False, after saying why, on failure."""
    try:
        write_text_atomic(target, json.dumps(payload, indent=2), encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        reason = str(exc).strip().rstrip(".") or exc.__class__.__name__
        kept = " The file that was already there was not changed." if target.exists() else ""
        say(f"Could not export settings to {target.name}: {reason}.{kept}")
        return False
    return True
