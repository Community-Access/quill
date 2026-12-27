"""Share the existing native task launch through the app-owned scheduler."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai.parked_presentations import ParkedPresentations
from quill.ui.agent_runtime_owner import AgentRuntimeOwner


class AgentRuntimeMixin:
    _hooks: Any
    _model: Any

    def _register_runtime(self) -> None:
        self._runtime_owner: AgentRuntimeOwner | None = getattr(self._hooks, "runtime_owner", None)
        self._runtime_key = ""
        from quill.ui.agent_native_draft import draft_lease

        lease = draft_lease(self)
        if self._runtime_owner is not None and self._hooks.submit is None:
            self._runtime_key = self._runtime_owner.register(
                self._model, close_idle=self._end_idle_runtime, request_stop=self._halt
            )
            if lease is not None:
                self._runtime_owner.retain_draft(self._runtime_key, self._model, lease)
            parked = getattr(self, "_parked", None)
            if isinstance(parked, ParkedPresentations):
                self._runtime_owner.retain_presentations(self._runtime_key, parked)
            from quill.ui.native_idle_task_revisit import install_idle_task_revisit

            install_idle_task_revisit(self, self._runtime_owner)
        elif lease is not None:
            lease.bind_local_scheduler(self._runtime_owner, getattr(self._hooks, "submit", None))

    def _end_idle_runtime(self) -> None:
        runner = getattr(self, "_runner", None)
        if runner is not None:
            runner.end()

    def _document_target_ready(self, *, announce: bool = True) -> bool:
        target = getattr(getattr(self, "_hooks", None), "document_target", None)
        if target is None or target.current():
            return True
        if announce:
            from quill.ui.document_task_target import TARGET_CHANGED

            self._hooks.announce(TARGET_CHANGED)
        return False

    def _prepare_runtime_host(self) -> Any:
        """Create the existing host bridge and bind its review to the owner, not another window."""
        import wx

        from quill.core.ai.approvals import UiThreadBridge

        self._host_bridge = UiThreadBridge(wx.CallAfter)
        host = self._hooks.make_host(self._host_bridge, self._write)  # type: ignore[attr-defined]
        presenter = getattr(host, "set_review_presenter", None)
        if getattr(self, "_runtime_key", "") and callable(presenter):
            presenter(self._present_document_review, parent=lambda: self)  # type: ignore[attr-defined]
        return host

    def _submit_prepared_runtime(
        self,
        name: str,
        work: Callable[[], Any],
        *,
        on_success: Callable[[Any], None],
        fallback_submit: Callable[..., None],
        on_failure: Callable[[BaseException], None],
    ) -> None:
        """No additional send/turn: existing runner is already broker-prepared."""
        import wx

        owner: AgentRuntimeOwner | None = getattr(self, "_runtime_owner", None)
        if owner is not None and self._runtime_key:
            try:
                owner.submit(
                    self._runtime_key,
                    name,
                    work,
                    on_success=on_success,
                    on_failure=on_failure,
                )
            except Exception as error:
                on_failure(error)
            return
        # Preserve the existing injected scheduler path for tests and callers.
        submit = self._hooks.submit or fallback_submit
        submit(
            name,
            lambda **_kwargs: work(),
            on_success=lambda _n, outcome: wx.CallAfter(on_success, outcome),
            on_failure=lambda _n, error: wx.CallAfter(on_failure, error),
        )

    def _stop_runtime(self) -> None:
        owner: AgentRuntimeOwner | None = getattr(self, "_runtime_owner", None)
        if owner is not None and self._runtime_key:
            if owner.stop(self._runtime_key):
                return
        self._halt()

    def _release_runtime(self) -> None:
        from quill.ui.agent_native_draft import draft_lease

        lease = draft_lease(self)
        if lease is not None:
            lease.close()
        owner: AgentRuntimeOwner | None = getattr(self, "_runtime_owner", None)
        if owner is not None and self._runtime_key:
            owner.release(self._runtime_key)
            self._runtime_key = ""

    def _unfinished(self) -> str:
        """What an update restart would lose here, as a clause, or "" (#2560)."""
        if not self or self.IsBeingDeleted() or not self.IsShown():
            return ""  # closing (a closed window has already stopped its task)
        if self._running:
            return f"{self.GetTitle()} is still running a task"
        if self._plan_review_waiting():
            return f"A proposed plan in {self.GetTitle()} is waiting for review"
        if self.instruction.GetValue().strip():
            return f"An instruction typed in {self.GetTitle()} has not been sent"
        return self._queue_unfinished()

    def _halt(self) -> None:
        raise NotImplementedError
