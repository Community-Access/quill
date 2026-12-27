"""A task retains its original authorization, never a later provider choice."""

from __future__ import annotations

import threading
import weakref
from collections.abc import Callable
from typing import Any

from quill.core.ai.connection_caps import AGENT_TOOLS, AUTO, OWN_KEY
from quill.core.ai.connection_choice import ready
from quill.core.ai.stale_guard import GenerationGuard

REFUSED = (
    "This task's AI connection or permission changed. Nothing new was sent. "
    "Your draft and waiting messages are kept. Close this task and open a new one "
    "using the connection you want."
)


class TaskAuthorization:
    """One revocable owner/service/route lease, checked on the UI thread.

    Only local connection facts are read. An explicit route/account/key change
    retires the lease even if the same choice is subsequently selected.
    """

    def __init__(self, owner: Any, service: Any, connection: str) -> None:
        self._owner = owner
        self._host = owner._ai_host()
        self._service = service
        self._connection = connection
        self._revoked = threading.Event()
        self._on_revoke: weakref.WeakMethod[Any] | None = None
        self._guard: GenerationGuard | None = None
        self.extra_current: Callable[[], bool] | None = None
        self._choice = str(service.connection)
        self._model = str(service.connection_model(connection))
        self._provider = str(service.own_key_provider) if connection == OWN_KEY else ""
        self._endpoint = self._own_endpoint()
        leases = getattr(service, "_agent_task_leases", None)
        if leases is None:
            leases = weakref.WeakSet()
            service._agent_task_leases = leases
        leases.add(self)

    def _own_endpoint(self) -> str:
        if not self._provider:
            return ""
        from quill.core.ai.own_key_providers import host_for

        return str(host_for(self._provider) or "")

    def bind(self, on_revoke: Callable[[], None]) -> None:
        self._on_revoke = weakref.WeakMethod(on_revoke)  # type: ignore[arg-type]
        if self.revoked:
            self._notify_revoke()

    def bind_guard(self, guard: GenerationGuard | None) -> None:
        # This is the real family-tool generation gate for the prepared turn.
        self._guard = guard
        if self.revoked and guard is not None:
            guard.close("the task's AI authorization changed")

    def detach(self) -> None:
        self._on_revoke = None
        self.revoke()

    @property
    def revoked(self) -> bool:
        return self._revoked.is_set()

    def revoke(self) -> None:
        if self.revoked:
            return
        self._revoked.set()
        guard = self._guard
        if guard is not None:
            guard.close("the task's AI authorization changed")
        self._notify_revoke()

    def _notify_revoke(self) -> None:
        callback = self._on_revoke() if self._on_revoke is not None else None
        if callback is not None:
            import wx

            # Never cancel a UI bridge from inside its own validation callback.
            # The revoked flag blocks new effects now; Stop follows on the UI lane.
            wx.CallAfter(callback)

    def current(self) -> bool:
        if self.revoked:
            return False
        try:
            service = self._service
            if (
                self._owner._ai_host() is not self._host
                or getattr(self._host, "ai_service", None) is not service
                or not self._host.feature_enabled("hosted_ai")
                or self._owner._ai_safe_mode()
                or (self.extra_current is not None and not self.extra_current())
                or str(service.connection) != self._choice
                or str(service.connection_model(self._connection)) != self._model
                or (
                    self._connection == OWN_KEY
                    and (
                        str(service.own_key_provider) != self._provider
                        or self._own_endpoint() != self._endpoint
                    )
                )
            ):
                self.revoke()
                return False
            service.release_facts()
            facts = service.connection_facts()
            route = (
                service.auto_connection((AGENT_TOOLS,)) if self._choice == AUTO else self._choice
            )
            if (
                route == self._connection
                and ready(facts, self._connection)
                and service.can_do(AGENT_TOOLS, self._connection)
            ):
                return not self.revoked
        except Exception:  # noqa: BLE001 - unreadable local authorization is not consent
            pass
        self.revoke()
        return False


def revoke_task_authorizations(service: Any) -> None:
    """A chosen connection/account changed, including a same-provider sign-in."""
    for lease in tuple(getattr(service, "_agent_task_leases", ())):
        lease.revoke()


def recheck_task_authorizations(service: Any) -> None:
    """An explicit feature setting changed; retire only the leases it invalidated."""
    for lease in tuple(getattr(service, "_agent_task_leases", ())):
        lease.current()
