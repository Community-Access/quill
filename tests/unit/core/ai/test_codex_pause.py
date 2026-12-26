"""Codex is offered in this version (#2570); the pause is a switch left off.

Owner decision, 2026-12-25: Codex is not paused. Choose Your AI offers it in
both editors and every app that offers it, the AI Hub lists its engine, a task
can start on it, and someone who chose it keeps it, with nothing said.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.ai import codex_pause
from quill.core.ai.app_connections import APP_EXCLUDED_CONNECTIONS, excluded_connections
from quill.core.ai.connection_caps import AUTO, CHATGPT, CODEX
from quill.core.ai.engines import build_engine_registry
from quill.ui import hosted_ai_copilot_route as route
from quill.ui.hosted_ai_service import AiService


class _Account:
    def __init__(self) -> None:
        self.signed_in = True
        self.ended_by_openai = False
        self.model = "gpt-6"
        self.slug = "quill"

    def access_token(self) -> str:
        return "this-apps-token"


class _App:
    ai_agent_name = "QUILL"

    def __init__(self, data_dir: Path, connection: str) -> None:
        self.data_dir = data_dir
        self.saves = 0
        self.settings = SimpleNamespace(
            ai_connection=connection,
            ai_own_key_model="",
            ai_own_key_provider="openai",
            ai_copilot_model="",
            ai_codex_model="",
        )

    def save_settings(self) -> None:
        self.saves += 1


def _service(tmp_path: Path, connection: str) -> tuple[AiService, _App, list[str]]:
    app = _App(tmp_path, connection)
    service = AiService(app)
    service._chatgpt = _Account()
    said: list[str] = []
    service.route_announce = said.append
    return service, app, said


def test_codex_ships_offered() -> None:
    assert codex_pause.CODEX_PAUSED is False
    assert codex_pause.codex_paused() is False
    assert codex_pause.paused_connections() == frozenset()
    assert not hasattr(codex_pause, "LIVE_CHECK_ENV")
    assert not hasattr(codex_pause, "PAUSED_SENTENCE")


def test_every_app_that_offers_codex_offers_it_again() -> None:
    for app in ("quill", "lite", "radio", "studio", "cast", "player", ""):
        assert CODEX not in excluded_connections(app), app
    # Only an app's own reasoned list still leaves it out.
    for app, own in APP_EXCLUDED_CONNECTIONS.items():
        assert (CODEX in excluded_connections(app)) == (CODEX in own), app


def test_the_ai_hub_lists_the_codex_engine() -> None:
    assert "codex" in {h.id for h in build_engine_registry().all()}


def test_choose_your_ai_has_the_codex_row_and_a_task_can_start_on_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(route.CopilotRouteMixin, "codex_available", property(lambda _s: True))
    service, _app, _said = _service(tmp_path, CODEX)

    facts = service.connection_facts()

    assert CODEX not in facts.excluded
    assert facts.available(CODEX)
    assert CODEX in {row.connection for row in service.connection_rows()}
    assert service.agent_harness(CODEX) is not None


def test_auto_keeps_a_task_on_the_plan_when_both_are_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The plan runs tasks itself, and comes first in the registry order.
    monkeypatch.setattr(route.CopilotRouteMixin, "codex_available", property(lambda _s: True))
    service, _app, _said = _service(tmp_path, AUTO)
    assert service.auto_connection(("agent_tools",)) == CHATGPT


def test_a_stored_codex_choice_is_kept_and_nothing_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(route.CopilotRouteMixin, "codex_available", property(lambda _s: True))
    service, app, said = _service(tmp_path, CODEX)

    assert service.connection == CODEX
    assert app.settings.ai_connection == CODEX
    assert app.saves == 0
    assert said == []


def test_other_choices_are_left_alone(tmp_path: Path) -> None:
    for choice in ("free", CHATGPT, "own_key", AUTO):
        service, app, said = _service(tmp_path, choice)
        service.connection  # noqa: B018 - the read is the act under test
        assert app.settings.ai_connection == choice
        assert said == []


def test_the_switch_still_withholds_codex(monkeypatch: pytest.MonkeyPatch) -> None:
    # The one line, should a check need it again.
    monkeypatch.setattr(codex_pause, "CODEX_PAUSED", True)
    assert codex_pause.paused_connections() == frozenset({CODEX})
    assert CODEX in excluded_connections("quill")
    assert "codex" not in {h.id for h in build_engine_registry().all()}
