"""Deliver skill progress and results only to the initiating library window."""

import threading
from collections.abc import Callable
from typing import Any

import wx

from quill.ui.surface_lifetime import window_is_going


def post_if_open(owner: Any, callback: Callable[..., None], *args: Any) -> None:
    def deliver() -> None:
        if not getattr(owner, "_closed", False) and not window_is_going(owner.dialog):
            callback(*args)

    wx.CallAfter(deliver)


class _SkillCancelled(Exception):
    pass


def start_skill(
    owner: Any,
    pack: Any,
    ctx: dict[str, str],
    cancel: threading.Event,
    send: Callable[[str], str],
    progress: Callable[[str], None],
    done: Callable[..., None],
    cancelled: Callable[[], None],
    failed: Callable[[str], None],
) -> None:
    from quill.core.skill_pack import run_skill

    def finish(callback: Callable[..., None], *args: Any) -> None:
        if cancel.is_set():
            cancelled()
        else:
            callback(*args)

    def worker() -> None:
        step = 0
        total = len(pack.steps)

        def request(prompt: str) -> str:
            nonlocal step
            if cancel.is_set():
                raise _SkillCancelled
            step += 1
            heading = pack.steps[step - 1].heading if step <= total else ""
            status = f"Running step {step} of {total}"
            if heading:
                status += f": {heading}"
            post_if_open(owner, progress, status + "...")
            answer = send(prompt)
            if cancel.is_set():
                raise _SkillCancelled
            return answer

        try:
            results = run_skill(pack, ctx, request)
        except _SkillCancelled:
            post_if_open(owner, cancelled)
        except Exception as exc:
            post_if_open(owner, finish, failed, str(exc))
        else:
            post_if_open(owner, finish, done, pack, results)

    threading.Thread(  # GATE-40-OK: skill pack worker bounded by steps.
        target=worker, daemon=True
    ).start()
