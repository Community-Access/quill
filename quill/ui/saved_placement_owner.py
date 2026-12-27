"""App-owned saved-conversation placement and opt-in reminder timer.

No engine/agent launcher; the timer claims due placement once and writes a
content-free entry to the existing Notifications store. The app parent owns
it independently of its conversation/dialog windows. The actual AI command
constructs it without changing notification settings.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Thread
from typing import Any

import wx

from quill.core.ai.agent_saved_session_index import (
    SAVED_PREFIX,
    edit_saved_placement,
    saved_chats,
    take_due_saved_snooze,
)
from quill.core.ai.saved_task_placement import SavedTaskPlacement
from quill.core.storage import StoreUnreadableError

_INTERVAL_MS = 60_000


class SavedPlacementOwner:
    def __init__(
        self,
        parent: Any,
        directory: Path,
        *,
        open_ids: Callable[[], frozenset[str]],
        enabled: Callable[[], bool],
        notify: Callable[[int], None],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        timer_factory: Callable[[Any], Any] = wx.Timer,
        post: Callable[..., Any] = wx.CallAfter,
        submit: Callable[[Callable[[], None]], None] | None = None,
    ) -> None:
        self.directory = directory
        self.open_ids = open_ids
        self.enabled = enabled
        self.notify = notify
        self.clock = clock
        self._closed = False
        self._scanning = False
        self._post = post
        self._submit = submit or (
            lambda work: Thread(target=work, name="saved-snoozes", daemon=True).start()
        )
        self._timer = timer_factory(parent)
        parent.Bind(wx.EVT_TIMER, self._tick, self._timer)
        parent.Bind(wx.EVT_WINDOW_DESTROY, self._destroyed)
        self._parent = parent
        self.configure()

    def configure(self) -> None:
        if self._closed:
            return
        if self.enabled():
            if not self._timer.IsRunning():
                self._timer.Start(_INTERVAL_MS)
        elif self._timer.IsRunning():
            self._timer.Stop()

    def _destroyed(self, event: Any) -> None:
        event.Skip()
        if event.GetEventObject() is self._parent:
            self.close()

    def close(self) -> None:
        self._closed = True
        self._timer.Stop()

    def edit(self, identity: str, action: str) -> SavedTaskPlacement:
        """Re-resolve exact saved row after dialog user selection; no stale numeric index."""
        if self._closed or identity in self.open_ids():
            raise PermissionError("Close the selected conversation before changing its placement.")
        row = next(
            (item for item in saved_chats(self.directory) if item.session_id == identity), None
        )
        if row is None or row.placement is None:
            raise ValueError("That saved conversation or its placement is unavailable.")
        old = row.placement
        now = self.clock()
        if action == "pin":
            placement = SavedTaskPlacement(not old.pinned, old.settled, old.snoozed_until)
        elif action == "settle":
            placement = SavedTaskPlacement(old.pinned, not old.settled)
        elif action == "activate":
            placement = SavedTaskPlacement(old.pinned)
        elif action in ("hour", "day"):
            if not self.enabled():
                raise PermissionError("Turn on AI task notifications before snoozing.")
            until = now + (timedelta(hours=1) if action == "hour" else timedelta(days=1))
            placement = SavedTaskPlacement(old.pinned, snoozed_until=until)
        else:
            raise ValueError("Unknown saved conversation placement action.")
        edit_saved_placement(
            self.directory,
            SAVED_PREFIX + identity,
            placement,
            now=now,
            approved=True,
            open_ids=self.open_ids(),
        )
        self.configure()
        return placement

    def _tick(self, _event: Any = None) -> None:
        if self._closed or not self.enabled():
            self.configure()
            return
        if self._scanning:
            return
        self._scanning = True
        now, open_ids = self.clock(), self.open_ids()

        def scan() -> None:
            # Existing session listing may read larger histories; do not block
            # the screen-reader/UI thread while scanning for due IDs.
            due: tuple[str, ...] = ()
            try:
                rows = saved_chats(self.directory, open_ids=open_ids)
                due = tuple(
                    row.row_id
                    for row in rows
                    if row.placement is not None
                    and row.placement.snoozed_until is not None
                    and row.placement.snoozed_until <= now
                )
            except (OSError, ValueError, TypeError, OverflowError):
                pass
            finally:
                self._post(self._complete_scan, due)

        try:
            self._submit(scan)
        except (OSError, RuntimeError):
            self._scanning = False

    def _complete_scan(self, due: tuple[str, ...]) -> None:
        self._scanning = False
        if self._closed or not self.enabled():
            self.configure()
            return
        count = 0
        for row_id in due:
            try:
                if self.enabled() and take_due_saved_snooze(
                    self.directory,
                    row_id,
                    now=self.clock(),
                    notifications_enabled=True,
                    open_ids=self.open_ids(),
                ):
                    count += 1
            except (OSError, ValueError, TypeError, StoreUnreadableError):
                continue
        if count:
            self.notify(count)


def _open_saved_ids(directory: Path) -> frozenset[str]:
    """Existing actual conversation windows, never a guessed interface row."""
    from quill.core.ai.sessions import sessions_dir
    from quill.ui.assistant_panel import AskQuillChatDialog
    from quill.ui.hosted_ai_chat import AiChatFrame

    identities: set[str] = set()
    for window in wx.GetTopLevelWindows():
        if isinstance(window, AiChatFrame):
            same_store = getattr(window, "_store", None) == directory
        elif isinstance(window, AskQuillChatDialog):
            same_store = sessions_dir() == directory
        else:
            continue
        identity = getattr(getattr(window, "_session", None), "session_id", "")
        if same_store and identity:
            identities.add(identity)
    return frozenset(identities)


def bind_saved_placement_owner(host: Any, frame: Any) -> bool:
    """Actual hosted conversation opener; retain one owner per app parent/store."""
    directory = getattr(frame, "_store", None)
    if directory is None:
        return False
    from quill.core.ai.task_notify import LEVEL_OFF
    from quill.ui.ai_task_notify import notifier_for

    parent = host._ai_parent()
    if not parent or not callable(getattr(parent, "Bind", None)):
        return False
    notifier = notifier_for(host)
    owners = getattr(parent, "_saved_placement_owners", None)
    if owners is None:
        owners = parent._saved_placement_owners = {}
    owner = owners.get(directory)
    if owner is None:
        owner = SavedPlacementOwner(
            parent,
            directory,
            open_ids=lambda: _open_saved_ids(directory),
            enabled=lambda: notifier.level() != LEVEL_OFF,
            notify=notifier.saved_reminder_due,
        )
        owners[directory] = owner
    else:
        owner.configure()
    frame._saved_placement_owner = owner
    return True
