"""The Workbench frame's background lanes (#4705 row 37).

Tree loads and commands used to share one pool of two workers. Two long
commands -- a static export and a search across every site, say -- took both,
and every node opened after that sat on "Loading" until one of them finished:
the window looked frozen although the UI thread was free.

So there are two lanes. A load never waits behind a command, and a command
never waits behind a load. Each lane is wrapped for the window, so a result
that comes back after the Workbench closed is dropped (and logged to Activity)
instead of reaching freed controls.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["COMMAND_WORKERS", "LOAD_WORKERS", "task_lanes"]

#: Loads are short and may overlap (a node, and the count beside it).
LOAD_WORKERS = 2
#: Commands are the long ones: exports, imports, archives, searches.
COMMAND_WORKERS = 2

Runner = Callable[
    [str, Callable[[], Any], Callable[[Any], None], Callable[[BaseException], None]], None
]


def _runner(manager: Any) -> Runner:
    def run(
        name: str,
        work: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        manager.submit(
            name,
            lambda **_kwargs: work(),
            on_success=lambda _op, result: done(result),
            on_failure=lambda _op, error: failed(error),
        )

    return run


def task_lanes(
    window: Callable[[], Any], make: Callable[[int], Any] | None = None
) -> tuple[Runner, Runner, tuple[Any, Any]]:
    """``(run a command, run a load, the two managers to shut down on close)``."""
    from quill.ui.surface_lifetime import surface_tasks

    if make is None:
        from quill.stability.task_manager import TaskManager

        def make(workers: int) -> Any:
            return TaskManager(max_workers=workers)

    commands = surface_tasks(make(COMMAND_WORKERS), window)
    loads = surface_tasks(make(LOAD_WORKERS), window)
    return _runner(commands), _runner(loads), (commands, loads)
