"""A looping skill run ends on the windows' error path with its reason (#4711 B15).

Both skill windows (AI Library and Skill Library) run a pack through
``library_worker.start_skill`` and show whatever reaches its ``failed``
callback in a message box, so this drives that entry point rather than
``run_skill`` alone.
"""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

from quill.core.skill_pack import SQP_SCHEMA, parse_skill
from quill.core.skill_run_limit import MAX_RUNS_PER_STEP

_LOOPING = f"""\
---
schema: {SQP_SCHEMA}
name: Forever
---

# Step 1: Ask

Is it done?

```condition
if: "step1.output" contains "no"
then: step1
else: step2
```

# Step 2: Finish

Wrap up.
"""


def test_looping_skill_reports_why_it_stopped(wx_session_app: Any, wx_call_after: Any) -> None:
    from quill.ui.library_worker import start_skill

    wx_call_after()  # deliver the worker's outcome inline
    finished = threading.Event()
    outcome: dict[str, Any] = {}
    sent: list[str] = []

    def send(prompt: str) -> str:
        sent.append(prompt)
        return "no"

    def record(kind: str) -> Any:
        def callback(*args: Any) -> None:
            outcome[kind] = args
            finished.set()

        return callback

    owner = SimpleNamespace(_closed=False, dialog=SimpleNamespace())
    start_skill(
        owner,
        parse_skill(_LOOPING),
        {"selection": ""},
        threading.Event(),
        send,
        lambda _status: None,
        record("done"),
        record("cancelled"),
        record("failed"),
    )

    assert finished.wait(10), "the run never ended"
    assert set(outcome) == {"failed"}
    (message,) = outcome["failed"]
    assert "Forever" in message
    assert f"already run {MAX_RUNS_PER_STEP} times" in message
    assert "condition" in message
    assert len(sent) == MAX_RUNS_PER_STEP
