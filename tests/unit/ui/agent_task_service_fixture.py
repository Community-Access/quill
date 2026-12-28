"""Synthetic local connection facts for real task-opener tests.

No provider or secure-store request is made. The fake belongs to the same
app host as the task, just like the shared production service.
"""

from typing import Any

from quill.core.ai.connection_choice import ConnectionFacts


class TaskRouteFacts:
    """Extend an existing fixture's selected route with explicit local facts."""

    connection_in_use: str
    own_key_provider = "openai"

    @property
    def connection(self) -> str:
        return self.connection_in_use

    def connection_model(self, connection: str) -> str:
        return f"fixture-{connection}"

    def release_facts(self) -> None:
        """The fixture has no cached or live account reads."""

    def auto_connection(self, _requires: tuple[str, ...]) -> str:
        return str(getattr(self, "request_route", self.connection_in_use))

    def connection_facts(self) -> ConnectionFacts:
        concrete = self.auto_connection(("agent_tools",))
        return ConnectionFacts(
            stored=self.connection,
            free_connected=concrete == "free",
            chatgpt_signed_in=concrete in {"chatgpt", "codex"},
            codex_available=concrete == "codex",
            copilot_signed_in=concrete == "copilot",
            copilot_available=concrete == "copilot",
            own_key_ready=concrete == "own_key",
            own_key_provider=self.own_key_provider,
        )


def bind_task_service(monkeypatch: Any, owner: Any, service: Any) -> None:
    """Install one fake service on the actual owning host and existing test seam."""
    monkeypatch.setattr(owner._ai_host(), "ai_service", service, raising=False)
    monkeypatch.setattr(owner, "_ai_service", lambda: service)
